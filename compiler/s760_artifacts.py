"""Identified artifact generations with a single atomic publication point.

Readers resolve current.json once and use that immutable generation. Unselected
generations are harmless after an interrupted publication; no old set is removed.
"""
from pathlib import Path, PurePosixPath
import hashlib
import json
import os
import tempfile

from compiler.s760_os_build import _normalize_output_path


class ArtifactError(ValueError):
    pass


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode('utf-8')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def artifact_name(name):
    if not isinstance(name, str) or '\\' in name or ':' in name:
        raise ArtifactError('artifact name must be a relative portable path')
    path = PurePosixPath(name)
    if path.is_absolute() or not path.parts or any(p in ('', '.', '..') for p in name.split('/')):
        raise ArtifactError('unsafe artifact name: ' + name)
    if path.parts[0] in ('manifest.json', 'current.json'):
        raise ArtifactError('reserved artifact name: ' + name)
    return path


def write_synced(path, payload):
    with path.open('xb') as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def publish(output, artifacts, metadata, *, project_dir=None, protected=()):
    """Publish bytes, maps and provenance together; exceptions preserve current.

    output is a dedicated directory, never an image filename. Every generated
    file is created exclusively. No caller-supplied source file is overwritten.
    """
    if not str(output).strip():
        raise ArtifactError('empty output directory')
    raw = Path(output)
    if raw.suffix.lower() in ('.img', '.iso', '.bin', '.rom'):
        raise ArtifactError('output must be an artifact directory, not firmware')
    root = raw.resolve()
    # Reuse original firmware alias checks before creating any directory.
    _normalize_output_path(root / 'current.json', project_dir)
    forbidden = {Path(p).resolve() for p in protected}
    if root in forbidden or any(p.is_relative_to(root) for p in forbidden):
        raise ArtifactError('output directory contains a protected input')
    payloads = {}
    for name, data in artifacts.items():
        artifact_name(name)
        if not isinstance(data, bytes):
            raise ArtifactError('artifact payload must be bytes: ' + name)
        if name.casefold() in {n.casefold() for n in payloads}:
            raise ArtifactError('case-insensitive artifact collision')
        payloads[name] = data
    if not payloads:
        raise ArtifactError('empty artifact set')
    manifest = canonical(dict(format='S76-artifact-set', version=1,
                              files={n: sha(b) for n, b in sorted(payloads.items())},
                              metadata=metadata))
    identity = sha(manifest)
    root.mkdir(parents=True, exist_ok=True)
    generations = root / 'generations'
    if generations.is_symlink() or (generations.exists() and generations.resolve().parent != root):
        raise ArtifactError('redirected generation directory')
    generations.mkdir(exist_ok=True)
    destination = generations / identity
    staging = Path(tempfile.mkdtemp(prefix='.stage-', dir=root))
    pointer = None
    try:
        for name, data in payloads.items():
            path = staging / name
            path.parent.mkdir(parents=True, exist_ok=True)
            write_synced(path, data)
        write_synced(staging / 'manifest.json', manifest)
        verify_generation(staging, identity)
        if destination.exists():
            verify_generation(destination, identity)
        else:
            staging.rename(destination)
        fd, temporary = tempfile.mkstemp(prefix='.current-', dir=root)
        pointer = Path(temporary)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(canonical(dict(format='S76-current', version=1, generation=identity)))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(pointer, root / 'current.json')
        return destination
    finally:
        if pointer is not None and pointer.exists():
            pointer.unlink()
        # Only delete files in the fresh private directory created above.
        if staging.exists():
            import shutil
            if staging.resolve().parent != root or not staging.name.startswith('.stage-'):
                raise ArtifactError('unexpected staging path')
            shutil.rmtree(staging)


def verify_generation(path, identity):
    path = Path(path)
    if path.is_symlink():
        raise ArtifactError('redirected artifact generation')
    raw = (path / 'manifest.json').read_bytes()
    if sha(raw) != identity:
        raise ArtifactError('manifest identity mismatch')
    data = json.loads(raw)
    if data.get('format') != 'S76-artifact-set' or data.get('version') != 1:
        raise ArtifactError('unknown artifact format')
    for name, expected in data['files'].items():
        artifact_name(name)
        artifact = path / name
        if not artifact.resolve().is_relative_to(path.resolve()) or sha(artifact.read_bytes()) != expected:
            raise ArtifactError('artifact identity mismatch: ' + name)
    actual = {p.relative_to(path).as_posix() for p in path.rglob('*') if p.is_file()}
    if actual != set(data['files']) | {'manifest.json'}:
        raise ArtifactError('artifact inventory mismatch')
    return data


def current(output):
    root = Path(output).resolve()
    pointer = json.loads((root / 'current.json').read_bytes())
    identity = pointer.get('generation', '')
    if (pointer.get('format') != 'S76-current' or pointer.get('version') != 1 or
            len(identity) != 64 or any(c not in '0123456789abcdef' for c in identity)):
        raise ArtifactError('invalid current generation')
    path = root / 'generations' / identity
    if not path.resolve().is_relative_to(root):
        raise ArtifactError('redirected current generation')
    return path, verify_generation(path, identity)
