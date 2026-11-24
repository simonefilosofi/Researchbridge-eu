"""Restore bundled public branding; never overwrite an existing different asset."""
import hashlib, json, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def restore():
    archive = ROOT/'web/assets/organisation_assets.zip'
    manifest = json.loads((ROOT/'submission-manifest.json').read_text())['files']
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=manifest[str(archive.relative_to(ROOT))]:
        raise ValueError('Branding archive checksum mismatch')
    with zipfile.ZipFile(archive) as package:
        for entry in package.infolist():
            path = Path(entry.filename)
            if path.is_absolute() or '..' in path.parts or path.parts[:3]!=('web','assets','organisations'):
                raise ValueError('Unexpected branding archive member')
            content = package.read(entry); target = ROOT/path
            if target.exists():
                if target.read_bytes()!=content: raise ValueError('Existing branding asset differs: '+str(path))
                continue
            target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(content)
    return len(package.infolist())

if __name__=='__main__': print('Organisation assets ready:',restore())
