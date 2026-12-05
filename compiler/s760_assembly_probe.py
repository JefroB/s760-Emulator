"""Cold IC15-loaded authored assembly qualification, with read-only Lua taps.

Image loading, named execution/result events, controller writes and rendered
pixels are separate assertions. No broad PC classifier or guest-state writes.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

from compiler.s760_os_build import build_os

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / 'compiler/examples/assembly_boot'
OBSERVER = ROOT / 'compiler/targets/s760/assembly-observer.lua'
MAME = Path(os.environ.get('S760_MAME_EXE', ROOT / 'mame-source/mames760.exe'))
ROM = Path(os.environ.get('S760_IC15_ROM', ROOT / 'roms/BOOT/Roland_S-760_v1.11.BIN'))
ORIGINAL = ROOT / 'S760224.IMG'
RUN_CONTEXT = [0, 0x10, 0x20, 0, 0, 0x10, 0x20, 0x400]
HANDOFF_CONTEXT = [0x780, 0x790, 0x7a0, 0x7b0, 0x780, 0x3f0, 0x798, 0x400]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def missing_prerequisites():
    missing = [f'missing {p}' for p in (MAME, ROM) if not p.is_file()]
    if ROM.is_file() and ROM.stat().st_size != 0x8000:
        missing.append(f'IC15 ROM must be exactly 32768 bytes: {ROM}')
    return missing


def build_fixture(work: Path, *, draw=True, bad_result=False, bad_bank=False):
    project = work / 'project'
    shutil.copytree(PROJECT, project)
    src = project / 'src/main.asm'
    text = src.read_text(encoding='utf-8-sig')
    text = text.replace('.equ DRAW,1', f'.equ DRAW,{int(draw)}')
    text = text.replace('.equ BAD_RESULT,0', f'.equ BAD_RESULT,{int(bad_result)}')
    text = text.replace('.equ BAD_BANK,0', f'.equ BAD_BANK,{int(bad_bank)}')
    src.write_text(text, encoding='utf-8')
    built = build_os(project, 'os_disk', work / 'generated.img')
    manifest = json.loads(built.build_manifest_path.read_text(encoding='utf-8'))
    symbols = {s['name']: s['logical'] for s in manifest['symbols'] if s['logical'] is not None}
    return built.output, symbols


def observe(image: Path, symbols: dict, work: Path, *, observer=OBSERVER, extra_symbols=None):
    blockers = missing_prerequisites()
    if blockers:
        raise RuntimeError('native assembly acceptance blocked: ' + '; '.join(blockers))
    work.mkdir(parents=True)
    immutable = {str(p): digest(p) for p in (ROM, MAME, image)}
    if ORIGINAL.is_file():
        immutable[str(ORIGINAL)] = digest(ORIGINAL)
    rompath = work / 'roms'
    staged = rompath / 's760/s760224.img'
    staged.parent.mkdir(parents=True)
    shutil.copyfile(image, staged)
    shutil.copyfile(observer, work / 'observe.lua')
    named={k:symbols[k] for k in ['entry_seen','loop_seen','display_written','bss_seed_written','bss_clear_written']}
    named.update(extra_symbols or {})
    if any(not isinstance(k,str) or not k.isascii() or not k.replace('_','').isalnum() or type(v) is not int or not 0<=v<=65535 for k,v in named.items()):
        raise ValueError('invalid native observer symbol')
    (work/'symbols.lua').write_text('return {'+','.join(f'[{json.dumps(k)}]={v}' for k,v in named.items())+'}\n',encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if not k.startswith('S760_')}
    env.update(S760_ROM_BOOT=str(ROM.resolve()), S760_FLOPPY=str(staged.resolve()))
    command = [str(MAME.resolve()), 's760', '-rompath', str(rompath.resolve()),
        '-nvram_directory', str((work / 'nvram').resolve()), '-cfg_directory', str((work / 'cfg').resolve()),
        '-video', 'none', '-sound', 'none', '-skip_gameinfo', '-nothrottle',
        '-autoboot_delay', '0', '-autoboot_script', str((work / 'observe.lua').resolve()), '-str', '60']
    (work / 'replay.json').write_text(json.dumps(dict(command=command, cwd=str(work.resolve()),
        environment={k:env[k] for k in ['S760_ROM_BOOT','S760_FLOPPY']}, inputs=immutable), indent=2)+'\n', encoding='utf-8')
    completed = subprocess.run(command, cwd=work, env=env, capture_output=True, text=True, timeout=90)
    (work / 'console.log').write_text(completed.stdout + completed.stderr, encoding='utf-8')
    assert all(digest(p) == h for p, h in immutable.items()), 'immutable input changed'
    assert completed.returncode == 0, completed.stderr[-2000:]
    assert (work / 'observed.json').is_file(), 'no native observation; see console.log'
    result = json.loads((work / 'observed.json').read_text(encoding='utf-8'))
    result.update(image_sha256=digest(staged), rom_sha256=digest(ROM), native_sha256=digest(MAME),
        loaded_sha256=digest(work/'loaded.bin') if (work/'loaded.bin').is_file() else None,
        symbols=symbols, observer_sha256=digest(observer), frame_sha256=digest(work/'crt.bgra'))
    (work / 'diagnostic.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    return result


def assert_execution(observation, expected_image: Path, work: Path):
    """Validate independently expected load, guest result and visible pattern."""
    o = observation
    assert o['image_sha256'] == digest(expected_image), 'image identity mismatch'
    assert o['handoff'] and o['handoff_context'] == HANDOFF_CONTEXT, 'loader handoff missing/context mismatch'
    assert (work/'loaded.bin').read_bytes() == expected_image.read_bytes()[0x4800:0x100800], 'loaded image bytes mismatch'
    assert o['entry'] and o['entry_context'] == RUN_CONTEXT, 'named entry/context missing'
    assert o['seed_writes'] == o['clear_writes'] == 16, 'BSS was not seeded then cleared by guest'
    result = o['result']
    assert result[0:2] == [0x7607, 0x5017] and result[3:] == [0xa55a, 0, 0xbeef, 0xbeef, 0], 'guest result mismatch'
    assert result[2] == o['last_loop'], 'loop result disagrees with observed writes'
    assert o['sp'] == 0x1800, 'stack not restored'
    assert o['loop_events'] >= 16 and o['first_loop'] == 1 and o['last_loop'] == o['loop_events'] % 65536, 'linked loop progress missing'
    assert o['loop_context'] == o['final_context'] == RUN_CONTEXT, 'loop bank context mismatch'
    assert o['vdp_writes'] > 65536 and o['display_loop_events'] == o['loop_events'], 'authored display writes missing'
    assert (o['width'], o['height']) == (640, 240), 'unexpected frame dimensions'
    raw = (work/'crt.bgra').read_bytes()
    assert len(raw) == 640*240*4, 'invalid actual frame size'
    for y in range(240):
        for x in range(640):
            offset = 4*(y*640+x)
            expected = b'\xff\xff\xff' if x < 64 and y < 32 else b'\0\0\0'
            assert raw[offset:offset+3] == expected, f'rendered pixel mismatch at {x},{y}'
    from PIL import Image
    Image.frombytes('RGBA', (640,240), raw, 'raw', 'BGRA').convert('RGB').save(work/'crt.png')


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', required=True, type=Path, help='fresh private output directory')
    args = parser.parse_args(argv)
    work = args.work.resolve()
    image, symbols = build_fixture(work)
    observation = observe(image, symbols, work/'native')
    assert_execution(observation, image, work/'native')
    print(json.dumps(dict(status='passed', image=str(image),
        observation=str(work/'native/diagnostic.json'), screenshot=str(work/'native/crt.png')), indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

