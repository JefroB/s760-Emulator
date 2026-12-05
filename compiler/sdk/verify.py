"""Verify an installed SDK against its exact file inventory."""
import hashlib
import json
from pathlib import Path


def verify(root):
    root = Path(root).resolve()
    manifest = json.loads((root / 'sdk-manifest.json').read_text(encoding='utf-8'))
    files = manifest['files']
    actual = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    if actual != set(files) | {'sdk-manifest.json'}:
        raise ValueError('SDK file inventory mismatch')
    for name, expected in files.items():
        path = root / name
        if not path.resolve().is_relative_to(root) or path.is_symlink():
            raise ValueError('unsafe SDK path: ' + name)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('SDK identity mismatch: ' + name)
    return manifest


if __name__ == '__main__':
    manifest = verify(Path(__file__).resolve().parents[2])
    print('Verified', len(manifest['files']), 'SDK files')
