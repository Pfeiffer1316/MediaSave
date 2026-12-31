"""Progress at the actual download, share and receipt boundaries. No network."""
import base64
from contextlib import redirect_stdout
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import MediaSave as ms


def response(data, length=None):
    stream = BytesIO(data)
    stream.headers = {} if length is None else {'Content-Length': str(length)}
    return stream


class Progress(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        for context in (
            patch.object(Path, 'home', return_value=self.base),
            patch.multiple(ms, ROOT=self.base / 'Documents' / 'MediaSave',
                           TASKS=self.base / 'tasks', BRIDGE=self.base / 'bridge',
                           PREFS=self.base / 'prefs', SESSION_DIR=self.base / 'sessions'),
        ):
            context.start()
            self.addCleanup(context.stop)

    @patch.dict(os.environ, TERM='xterm-256color', NO_COLOR='')
    @patch.object(sys, 'platform', 'ios')
    def test_only_active_phase_and_completion_phrases_use_color(self):
        tint = '\033[38;2;182;216;11m'
        reset = '\033[39m'
        for label in ('사진', '영상', '음성'):
            with self.subTest(label=label), redirect_stdout(StringIO()) as out:
                progress = ms.DownloadProgress(label)
                progress.position = '2/3 '
                progress.update(2, 5)
                progress.close(success=True)
                ms.report_downloads(2, 3)
                ms.report_downloads(3, 3)
                self.assertEqual(out.getvalue(), (
                    f'\r2/3 {tint}{label} 다운로드 중{reset}… 40%\033[K'
                    f'\r2/3 {label} 다운로드 · 100%\033[K\n'
                    '일부 다운로드 성공 · 3개 중 2개\n'
                    f'{tint}다운로드 완료{reset} · 3개\n'
                ))

    @patch.dict(os.environ, TERM='xterm-256color', NO_COLOR='')
    @patch.object(sys, 'platform', 'ios')
    def test_color_resets_before_retry_and_photos_receipt(self):
        tint = '\033[38;2;182;216;11m'
        reset = '\033[39m'
        data = b'\xff\xd8\xff' + bytes(8192)
        rows = [('image', 'one', 'retry'), ('image', 'two', None)]
        bundle = base64.b64encode(b'MediaSave7\nhttps://x.com/demo/status/123').decode()
        with redirect_stdout(StringIO()) as out, patch.object(ms, 'x_media', return_value=rows), \
                patch.object(ms, 'fetch', side_effect=[response(b'bad', 50), response(data), response(data)]), \
                patch.object(ms.os, 'system', return_value=0):
            self.assertEqual(ms.share(bundle), 0)
            names = sorted(f.name for f in ms.ROOT.iterdir())
            self.assertNotIn('사진 앱 저장 완료', out.getvalue())
            receipt = base64.b64encode('\n'.join([names[0][:37], *names]).encode()).decode()
            self.assertEqual(ms.after_save(receipt), 0)
        self.assertEqual(out.getvalue(), (
            'X 비로그인 · 미디어 확인 중…\n'
            f'\r1/2 {tint}사진 다운로드 중{reset}… 6%\033[K\n'
            '1/2 사진 · 다시 시도 중…\n'
            f'\r1/2 {tint}사진 다운로드 중{reset}… 8.2 KB\033[K'
            '\r1/2 사진 다운로드 · 100%\033[K\n'
            f'\r2/2 {tint}사진 다운로드 중{reset}… 8.2 KB\033[K'
            '\r2/2 사진 다운로드 · 100%\033[K\n'
            f'{tint}다운로드 완료{reset} · 2개\n'
            '사진 앱으로 전달 중… 2개\n'
            f'{tint}사진 앱 저장 완료{reset} · 2개\n'
            'MS-ASK · 전체 파일 삭제 여부를 선택하세요.\n'
        ))

    @patch.dict(os.environ, TERM='xterm-256color', NO_COLOR='')
    def test_plain_output_and_color_opt_out(self):
        with redirect_stdout(StringIO()) as out:
            ms.report_downloads(1, 1)
            with patch.object(sys, 'platform', 'ios'):
                with patch.dict(os.environ, NO_COLOR='1'):
                    ms.report_downloads(1, 1)
                with patch.dict(os.environ, TERM='dumb'):
                    ms.report_downloads(1, 1)
        self.assertEqual(out.getvalue(), '다운로드 완료 · 1개\n' * 3)

    def test_share_then_receipt(self):
        data = b'\xff\xd8\xff' + bytes(256 * 1024 - 3)
        rows = [('image', 'private-url', None)]
        bundle = base64.b64encode(b'MediaSave7\nhttps://x.com/demo/status/123').decode()
        out = StringIO()
        with redirect_stdout(out), patch.object(ms, 'x_media', return_value=rows), \
                patch.object(ms, 'fetch', return_value=response(data, len(data))), \
                patch.object(ms.os, 'system', return_value=0), \
                patch.object(ms.time, 'monotonic', side_effect=[0, 3, 6]):
            self.assertEqual(ms.share(bundle), 0)
        path, = ms.ROOT.iterdir()
        self.assertEqual(path.read_bytes(), data)
        log = out.getvalue()
        for part in ('25%', '50%', '75%', '100%', '다운로드 완료', '사진 앱으로 전달 중'):
            self.assertIn(part, log)
            log = log.split(part, 1)[1]
        self.assertNotIn('사진 앱 저장 완료', out.getvalue())
        self.assertNotIn('private-url', out.getvalue())
        receipt = base64.b64encode((path.name[:37] + '\n' + path.name).encode()).decode()
        with redirect_stdout(out), patch.object(ms, 'open_scriptable', return_value=0):
            self.assertEqual(ms.after_save(receipt), 0)
        self.assertIn('사진 앱 저장 완료 · 1개', out.getvalue())

    def test_instagram_web_partial(self):
        data = b'\xff\xd8\xff' + bytes(8192)
        job = ms.pending('Sample', 'p')
        request = dict(job=job, code='Sample', kind='p',
                       items=[['image', 'https://a.cdninstagram.com/first'],
                              ['video', 'https://a.cdninstagram.com/second']])
        payload = base64.urlsafe_b64encode(json.dumps(request).encode()).decode().rstrip('=')
        with redirect_stdout(StringIO()) as out, patch.object(ms, 'to_photos', return_value=0) as send, \
                patch.object(ms, 'fetch', side_effect=[response(data), response(b'invalid', 50)]):
            self.assertEqual(ms.receive(payload), 0)
        self.assertEqual(send.call_args.args[-1], 1)
        log = out.getvalue()
        self.assertIn('1/2 사진 다운로드 중… 8.2 KB', log)
        self.assertIn('2/2 영상 다운로드 중… 14%', log)
        self.assertEqual(log.count('100%'), 1)
        self.assertIn('일부 다운로드 성공 · 2개 중 1개', log)
        self.assertNotIn('다운로드 완료', log)

    def test_failed_attempts_and_retry(self):
        row = ('image', 'original', 'backup')
        tmp = self.base / 'item'
        with redirect_stdout(StringIO()) as out, patch.object(ms, 'fetch', side_effect=[
            response(b'\xff\xd8\xff', 99), response(b'bad', 3)
        ]):
            with self.assertRaises(ValueError):
                ms.download(row, tmp, ms.IG)
        self.assertIn('다시 시도', out.getvalue())
        self.assertNotIn('100%', out.getvalue())

    def test_inline_throttle_estimate_and_reset(self):
        with redirect_stdout(StringIO()) as out, patch.object(ms.sys, 'platform', 'ios'), \
                patch.object(ms.time, 'monotonic', side_effect=[0, 0.01, 0.3, 0.6, 0.61]):
            progress = ms.DownloadProgress()
            for received in (1, 2, 1, 11):
                progress.hook(dict(status='downloading', total_bytes_estimate=10,
                                   downloaded_bytes=received, filename='private-name'))
            self.assertNotIn('100%', out.getvalue())
            progress.hook(dict(status='error'))
            progress.hook(dict(status='downloading', downloaded_bytes=2_500_000))
            progress.hook(dict(status='finished'))
        log = out.getvalue()
        self.assertEqual(log.count('약 10%'), 1)
        self.assertNotIn('20%', log)
        self.assertIn('약 99%', log)
        self.assertIn('2.5 MB', log)
        self.assertEqual(log.count('100%'), 1)
        self.assertEqual(log.count('\n'), 2)
        self.assertIn('\r', log)
        self.assertNotIn('private-name', log)

    def test_video_fallback_playlist(self):
        class Downloader:
            def extract_info(self, url, download):
                hook, = client.call_args.args[0]['progress_hooks']
                for index in (1, 2):
                    hook(dict(status='downloading', downloaded_bytes=5, total_bytes=10,
                              info_dict=dict(playlist_index=index, n_entries=2)))
                    hook(dict(status='finished'))

        with redirect_stdout(StringIO()) as out, patch.object(ms, 'client') as client:
            client.return_value.__enter__.return_value = Downloader()
            ms.videos('https://x.com/demo/status/123', self.base, 'X')
        for index in (1, 2):
            self.assertIn(f'{index}/2 영상 다운로드 중… 50%', out.getvalue())
            self.assertIn(f'{index}/2 영상 다운로드 · 100%', out.getvalue())

    def test_youtube_tracks_and_merge_failure(self):
        class Downloader:
            def extract_info(self, url, download):
                return {'formats': [
                    dict(url='v', vcodec='avc1', acodec='none', width=1080, height=1920),
                    dict(url='a', vcodec='none', acodec='mp4a'),
                ]}

            def dl(self, path, track):
                hook, = client.call_args.args[0]['progress_hooks']
                hook(dict(status='downloading', downloaded_bytes=1, total_bytes=2))
                Path(path).write_bytes(b'track')
                hook(dict(status='finished'))
                return True, True

        with redirect_stdout(StringIO()) as out, patch.object(ms, 'client') as client, \
                patch.object(ms.os, 'system', return_value=1):
            client.return_value.__enter__.return_value = Downloader()
            with self.assertRaises(ms.YouTubeError):
                ms._run('https://youtu.be/EXAMPLE1234')
        log = out.getvalue()
        self.assertIn('영상 다운로드 중… 50%', log)
        self.assertIn('음성 다운로드 중… 50%', log)
        self.assertIn('합치는 중', log)
        self.assertNotIn('다운로드 완료', log)
