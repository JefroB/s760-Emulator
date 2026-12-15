"""Build a deterministic, explicitly inventoried SDK archive; no firmware inputs."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode('utf-8')


def package(output, tools, llvm_source, inventory=None, pypcode_root=None):
    """Only paths explicitly reviewed in the inventory can enter the archive."""
    output, tools, llvm_source = map(Path, (output, tools, llvm_source))
    if output.exists():
        raise FileExistsError(output)
    inventory = Path(inventory) if inventory else ROOT / 'compiler/sdk/files.json'
    names = json.loads(inventory.read_text(encoding='utf-8'))['files']
    payload = {}
    for name in names:
        path = ROOT / name
        if (not isinstance(name, str) or '\\' in name or ':' in name
                or Path(name).is_absolute() or '..' in Path(name).parts
                or not path.resolve().is_relative_to(ROOT) or path.is_symlink()
                or name.casefold() in {n.casefold() for n in payload}):
            raise ValueError('unsafe or duplicate SDK input: ' + str(name))
        payload[name] = path.read_bytes()
    sysroot_prefix = 'compiler/sysroot/'
    sysroot_manifest = sysroot_prefix + 'manifest.json'
    if sysroot_manifest in payload:
        expected_sysroot = set(json.loads(payload[sysroot_manifest])['files'])
        packaged_sysroot = {name.removeprefix(sysroot_prefix) for name in payload
                            if name.startswith(sysroot_prefix) and name != sysroot_manifest}
        if packaged_sysroot != expected_sysroot:
            raise ValueError('SDK sysroot inventory mismatch: ' + ', '.join(sorted(packaged_sysroot ^ expected_sysroot)))
    record_bytes = (tools.parent / 'port-build.json').read_bytes()
    record = json.loads(record_bytes)
    lock = json.loads(payload['compiler/llvm/dependency-lock.json'])
    if record['result'] != 'passed' or record['revision'] != lock['revision']:
        raise ValueError('compiler build revision/result mismatch')
    if record['abi_id'] != 's760-abi-v1':
        raise ValueError('compiler ABI mismatch')
    for key, name in [('abi_contract_sha256', 'abi-v1.json'), ('abi_layout_sha256', 'layout-v1.json')]:
        if sha(payload['compiler/targets/s760/abi/' + name]) != record[key]:
            raise ValueError('compiler ABI identity mismatch')
    for name, expected in record['api']['sources'].items():
        if sha(payload[name.replace('\\', '/')]) != expected:
            raise ValueError('compiler source identity mismatch: ' + name)
    for key in ('clang', 'llc'):
        name = 'mcs96-' + key + '.exe'
        binary = (tools / name).read_bytes()
        if sha(binary) != record['binaries'][key]['sha256']:
            raise ValueError('compiler binary identity mismatch: ' + key)
        payload['compiler/llvm/bin/' + name] = binary
    # Preserve the original record verbatim: historical absolute paths are
    # provenance, never executable dependencies of the installed driver.
    payload['compiler/llvm/port-build.json'] = record_bytes
    payload['compiler/llvm/prototype-tools.json'] = canonical({
        'directory': 'compiler/llvm/bin', 'build_record_sha256': sha(record_bytes)})
    for name in lock['license_files']:
        payload['licenses/llvm/' + name] = (llvm_source / name).read_bytes()
    decoder = json.loads(payload['compiler/sdk/pypcode-lock.json'])
    if pypcode_root is None:
        pypcode_root = importlib.metadata.distribution('pypcode').locate_file('')
    pypcode_root = Path(pypcode_root).resolve()
    for name, expected in decoder['files'].items():
        path = (pypcode_root / name).resolve()
        if not path.is_relative_to(pypcode_root):
            raise ValueError('unsafe decoder path')
        data = path.read_bytes()
        if sha(data) != expected:
            raise ValueError('decoder identity mismatch: ' + name)
        payload[name] = data
    payload['sdk-manifest.json'] = canonical({
        'schema_version': 1, 'target_id': 'roland-s760-s80c196kb-v1',
        'abi_id': 's760-abi-v1', 'llvm_revision': lock['revision'],
        'files': {name: sha(data) for name, data in sorted(payload.items())},
        'scope': 'SDK package; native and physical qualification are separate',
        'python': 'CPython 3.13; separately installed, not redistributed',
        'decoder': {'version': decoder['version'], 'license': decoder['license'],
                    'lock_sha256': sha(payload['compiler/sdk/pypcode-lock.json'])},
        'licenses': {'authored': 'LICENSE', 'llvm': 'licenses/llvm/LICENSE.TXT',
                     'runtime': 'compiler/rt/LICENSE.TXT',
                     'compiler-rt': 'compiler/rt/softfloat/LICENSE.TXT'}})
    # Exclusive creation prevents accidental replacement of any existing file.
    with output.open('xb') as stream:
        with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for name, data in sorted(payload.items()):
                info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                archive.writestr(info, data)
    return json.loads(payload['sdk-manifest.json'])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--tools', type=Path, required=True)
    parser.add_argument('--llvm-source', type=Path, required=True)
    parser.add_argument('--pypcode-root', type=Path)
    args = parser.parse_args(argv)
    result = package(args.output, args.tools, args.llvm_source, pypcode_root=args.pypcode_root)
    print(json.dumps({'output': str(args.output), 'files': len(result['files'])}))


if __name__ == '__main__':
    main()
