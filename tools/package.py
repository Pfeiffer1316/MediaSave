"""Build the v8.0 offline packages from the signed files. No network or credentials."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'downloads'
FULL = 'MediaSave-iOS-8.0.zip'
UPDATE = 'AlbumSave-8.0.zip'
INSTALL_FILES = {
    'MediaSave.py': 'src/MediaSave.py',
    'MediaSave7.shortcut': 'install/MediaSave7.shortcut',
    '앨범에 저장.shortcut': 'install/앨범에 저장.shortcut',
    'MediaSaveIG78.scriptable': 'install/MediaSaveIG78.scriptable',
    '설치안내.txt': 'docs/install-ko.txt',
}
UPDATE_FILES = {
    'MediaSave.py': 'src/MediaSave.py',
    'MediaSave7.shortcut': 'install/MediaSave7.shortcut',
    '설치안내.txt': 'docs/upgrade-ko.txt',
}

def validate_inputs():
    compile((ROOT / 'src/MediaSave.py').read_bytes(), 'MediaSave.py', 'exec')
    metadata = json.loads((ROOT / INSTALL_FILES['MediaSaveIG78.scriptable']).read_bytes())
    if metadata['name'] != 'MediaSaveIG78' or metadata['script'].encode() != (ROOT / 'src/MediaSaveIG78.js').read_bytes():
        raise ValueError('Scriptable export differs from the checked-in JavaScript source')
    for path in ('install/MediaSave7.shortcut', 'install/앨범에 저장.shortcut'):
        if not (ROOT / path).read_bytes().startswith(b'AEA1'):
            raise ValueError('Expected signed Shortcut container: ' + path)

def pack(dest, files):
    with ZipFile(dest, 'w') as z:
        for name, path in files.items():
            info = ZipInfo(name, date_time=(2026, 12, 28, 2, 7, 0))
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, (ROOT / path).read_bytes())
    with ZipFile(dest, 'r') as z:
        if z.namelist() != list(files) or z.testzip() is not None:
            raise ValueError('Unexpected ZIP layout or bad checksum')
        for name, path in files.items():
            if z.read(name) != (ROOT / path).read_bytes():
                raise ValueError('Incorrect ZIP entry: ' + name)

def main():
    validate_inputs()
    OUT.mkdir(parents=True, exist_ok=True)
    pack(OUT / FULL, INSTALL_FILES)
    pack(OUT / UPDATE, UPDATE_FILES)
    with (OUT / 'SHA256SUMS.txt').open('w', encoding='utf-8', newline='\n') as out:
        for name in (FULL, UPDATE):
            out.write(f'{sha256((OUT / name).read_bytes()).hexdigest()}  {name}\n')
    print('Verified', FULL, 'and', UPDATE)

if __name__ == '__main__':
    main()
