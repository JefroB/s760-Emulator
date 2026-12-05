"""Reproduce the pinned Windows LLVM dependency without changing the host install.

Upstream source and build outputs stay in an explicit workspace directory. The
bootstrap verifies revision and source cleanliness before configuration, records
commands/environment/tool identities, and never treats MSP430 as an S-760 target.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
LOCK = Path(__file__).with_name('dependency-lock.json')


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def output(command, **kwargs):
    return subprocess.check_output(command, text=True, encoding='utf-8', errors='replace', **kwargs).strip()


def msvc_environment():
    candidates = sorted(Path('C:/Program Files/Microsoft Visual Studio').glob(
        '*/Community/VC/Auxiliary/Build/vcvars64.bat'), reverse=True)
    if not candidates:
        raise RuntimeError('Visual Studio x64 C++ build tools (vcvars64.bat) required')
    command = f'cmd.exe /d /s /c ""{candidates[0]}" >nul && set"'
    values = output(command)
    env = os.environ.copy()
    for line in values.splitlines():
        if '=' in line and not line.startswith('='):
            key, value = line.split('=', 1)
            env[key.upper()] = value
    # The Windows developer toolchain must precede unrelated Unix link.exe shims.
    cl = Path(shutil.which('cl.exe', path=env.get('PATH', env.get('Path'))))
    linker = cl.with_name('link.exe')
    if not linker.is_file() or not env.get('INCLUDE') or not env.get('LIB'):
        raise RuntimeError('incomplete MSVC x64 developer environment')
    return env, cl, linker


def run(command, work, log, env=None):
    print(json.dumps({'command': [str(x) for x in command], 'log':str(log)}), flush=True)
    start = time.monotonic()
    with log.open('w', encoding='utf-8') as stream:
        completed = subprocess.run([str(x) for x in command], cwd=work, env=env,
                                   stdout=stream, stderr=subprocess.STDOUT)
    record = dict(command=[str(x) for x in command], cwd=str(work), exit_code=completed.returncode,
                  elapsed_seconds=round(time.monotonic()-start, 3), log=str(log))
    log.with_suffix('.json').write_text(json.dumps(record, indent=2)+'\n', encoding='utf-8')
    if completed.returncode:
        raise RuntimeError(f'command exited {completed.returncode}; see {log}')
    return record


def check_source(source, lock):
    revision = output(['git', '-C', str(source), 'rev-parse', 'HEAD'])
    if revision != lock['revision']:
        raise RuntimeError(f'expected LLVM {lock["revision"]}, found {revision}')
    dirty = output(['git', '-C', str(source), 'status', '--porcelain', '--untracked-files=normal'])
    if dirty:
        raise RuntimeError('upstream source has changes; baseline build requires clean pinned source')
    markers = {'llvm':'CMakeLists.txt', 'clang':'CMakeLists.txt',
               'cmake':'Modules/CMakePolicy.cmake', 'third-party':'unittest/CMakeLists.txt'}
    for folder in lock['source_directories']:
        if not (source/folder/markers[folder]).is_file():
            raise RuntimeError(f'incomplete sparse checkout: {folder}')
    return revision


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--phase', choices=['fetch','configure','build','verify'], required=True)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args(argv)
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    work = args.work.resolve()
    if not work.is_relative_to(ROOT/'temp'):
        parser.error('--work must be inside this repository temp directory')
    work.mkdir(parents=True, exist_ok=True)
    lock = json.loads(LOCK.read_text(encoding='utf-8'))
    source = work/'src'; build = work/'build'
    if args.phase == 'fetch':
        if not source.exists():
            run(['git','-c','core.longpaths=true','clone','--depth','1','--single-branch',
                 '--branch',lock['tag'],'--filter=blob:none','--sparse',lock['repository'],source],
                work,work/'clone.log')
        run(['git','-c','core.longpaths=true','-C',source,'sparse-checkout','set',
             *lock['source_directories']], work, work/'checkout.log')
        check_source(source, lock)
        return 0
    check_source(source, lock)
    env, cl, linker = msvc_environment()
    tools = dict(cl=str(cl), linker=str(linker), cmake=output(['cmake','--version']).splitlines()[0],
                 ninja=output(['ninja','--version']), python=sys.version, cl_sha256=sha256(cl),
                 windows_sdk=env.get('WINDOWSSDKVERSION', ''),
                 msvc_tools=env.get('VCTOOLSVERSION', ''))
    if args.phase == 'configure':
        command = ['cmake','-S',source/'llvm','-B',build,'-G','Ninja',
                   f'-DCMAKE_C_COMPILER={cl}', f'-DCMAKE_CXX_COMPILER={cl}', f'-DCMAKE_LINKER={linker}']
        command += [f'-D{k}={v}' for k,v in lock['configuration'].items()]
        record = run(command,work,work/'configure.log',env)
    elif args.phase == 'build':
        record = run(['cmake','--build',build,'--parallel',str(args.jobs),'--target',
                      *lock['build_targets']],work,work/'build.log',env)
    else:
        observations = {}
        for tool in lock['build_targets']:
            binary = build/'bin'/f'{tool}.exe'
            observations[tool] = dict(path=str(binary),sha256=sha256(binary),
                version=output([str(binary),'--version'],env=env))
        if 'MSP430' not in observations['llc']['version']:
            raise RuntimeError('expected baseline MSP430 target not registered')
        if 'MCS96' in observations['llc']['version']:
            raise RuntimeError('baseline must not claim a custom target has been built')
        record = dict(result='passed', binaries=observations,
            licenses={p:sha256(source/p) for p in lock['license_files']},
            scope='Pinned upstream build only; no S-760 backend or language readiness inferred')
    record.update(revision=lock['revision'],lock_sha256=sha256(LOCK),tools=tools,
                  timestamp=datetime.now(timezone.utc).isoformat())
    (work/f'{args.phase}-result.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
