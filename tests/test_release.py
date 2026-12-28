"""Offline release checks using the standard library and temporary directories."""
import base64
from hashlib import sha256
import json
from pathlib import Path
import plistlib
import re
import shlex
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tools'))
import MediaSave as ms
import package

class Packages(unittest.TestCase):
    def test_zip_contents(self):
        package.validate_inputs()
        for filename, mapping in ((package.FULL,package.INSTALL_FILES), (package.UPDATE,package.UPDATE_FILES)):
            with self.subTest(filename=filename), ZipFile(package.OUT / filename) as z:
                self.assertEqual(z.namelist(), list(mapping))
                self.assertIsNone(z.testzip())
                for member,path in mapping.items():
                    self.assertEqual(z.read(member), (ROOT / path).read_bytes())

    def test_checksums(self):
        names = []
        for line in (package.OUT / 'SHA256SUMS.txt').read_text().splitlines():
            expected,filename = line.split('  ')
            names.append(filename)
            self.assertIn(filename, (package.FULL,package.UPDATE))
            self.assertEqual(expected, sha256((package.OUT / filename).read_bytes()).hexdigest())
        self.assertEqual(names, [package.FULL,package.UPDATE])

    def test_local_links(self):
        for md in [*ROOT.glob('*.md'), *(ROOT/'docs').glob('*.md')]:
            for target in re.findall(r'\]\(([^)]+)\)',md.read_text(encoding='utf-8')):
                uri = urlsplit(target)
                if uri.scheme or not uri.path:
                    continue
                path = (md.parent / uri.path).resolve()
                self.assertTrue(path.is_relative_to(ROOT) and path.exists(),target)

    def test_shortcut_sources(self):
        def source(stem):
            obj = plistlib.loads((ROOT/'src'/'shortcuts'/(stem+'.plist')).read_bytes())
            self.assertEqual(obj['WFWorkflowName'],stem)
            return obj
        launcher, receiver = source('앨범에 저장'), source('MediaSave7')
        self.assertIn('ActionExtension',launcher['WFWorkflowTypes'])
        self.assertEqual(receiver['WFWorkflowTypes'],[])
        self.assertEqual(launcher['WFWorkflowActions'][0]['WFWorkflowActionParameters']['WFTextActionText'], 'MediaSave7')
        actions = receiver['WFWorkflowActions']
        ids = [a['WFWorkflowActionIdentifier'] for a in actions]
        self.assertFalse(any('delete' in i for i in ids))
        self.assertEqual(ids.count('is.workflow.actions.savetocameraroll'),1)
        self.assertEqual(ids.count('is.workflow.actions.openurl'),1)
        self.assertIn('--finish',str(actions[ids.index('is.workflow.actions.openurl')-1]))
        self.assertEqual(ids[receiver['WFWorkflowImportQuestions'][0]['ActionIndex']], 'is.workflow.actions.file.getfoldercontents')
        apps = {a['WFWorkflowActionParameters']['WFSelectedApp']['BundleIdentifier']
                for a in actions if a['WFWorkflowActionIdentifier'].endswith('.openapp')}
        self.assertEqual(apps,{'com.burbn.instagram','com.atebits.Tweetie2','com.google.ios.youtube'})

class Behavior(unittest.TestCase):
    def test_return_is_app_only(self):
        samples = {'X':'https://x.com/example/status/123', 'IG':'https://instagram.com/reel/SAMPLE/', 'YT':'https://youtu.be/EXAMPLE1234'}
        for code, url in samples.items():
            with self.subTest(code=code), patch.object(ms.os,'system',return_value=0) as call:
                self.assertEqual(ms.return_app_id(ms.parse(url)[2]),code)
                self.assertEqual(ms.resume_app(code),0)
                call.assert_called_once()
                command,uri=shlex.split(call.call_args.args[0])
                self.assertEqual(command,'open')
                self.assertEqual(urlsplit(uri).scheme,'shortcuts')
                self.assertEqual(parse_qs(urlsplit(uri).query),{'input':['text'],'name':['MediaSave7'],'text':['APP_'+code]})
        with patch.object(ms.os,'system') as call:
            self.assertEqual(ms.resume_app('https://example.invalid'),1)
            call.assert_not_called()

    def test_high_resolution_before_muxed_file(self):
        low=dict(url='low',vcodec='avc1',acodec='mp4a',height=640,width=360)
        high=dict(url='high',vcodec='vp9',acodec='none',height=3840,width=2160,fps=30)
        very_high=dict(high, url='high60', fps=60)
        audio=dict(url='sound',vcodec='none',acodec='mp4a',abr=128)
        videos,sound=ms.yt_formats({'formats':[low,high,audio,very_high]})
        self.assertEqual(videos,[very_high,high])
        self.assertEqual(sound,[audio])

    def test_cleanup_only_after_receipt(self):
        for complete in (False,True):
            with self.subTest(complete=complete), TemporaryDirectory() as d:
                base = Path(d)
                with patch.object(Path,'home',return_value=base), patch.multiple(ms, ROOT=base/'Documents'/'MediaSave',PREFS=base/'prefs',TASKS=base/'tasks'), patch.object(ms,'resume_app',return_value=0):
                    ms.ROOT.mkdir(parents=True)
                    ms.remember_cleanup(ms.folder_id())
                    tag = 'MS8_'+'a'*32+'_'
                    media = ms.ROOT/(tag+'001.jpg')
                    media.write_bytes(b'example')
                    previous = ms.ROOT/'old.jpg'
                    previous.write_bytes(b'old')
                    nested = ms.ROOT/'folder'
                    nested.mkdir()
                    child = nested/'child.txt'
                    child.write_text('protected')
                    ms.stage_batch(tag,'https://x.com/example/status/123',1)
                    late = ms.ROOT/'new.jpg'
                    late.write_bytes(b'later')
                    payload = tag+'\n'+(media.name if complete else 'unknown.jpg')
                    receipt = base64.b64encode(payload.encode()).decode()
                    self.assertEqual(ms.after_save(receipt),0)
                    self.assertEqual(media.exists(),not complete)
                    self.assertEqual(previous.exists(),not complete)
                    self.assertTrue(child.exists() and late.exists())
                    with self.assertRaises((FileNotFoundError,ValueError)):
                        ms.after_save(receipt)

if __name__=='__main__':
    unittest.main()
