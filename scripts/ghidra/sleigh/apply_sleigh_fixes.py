"""Compile and apply maintained MCS-96 SLEIGH corrections.

Fixes:
- BUG-086: SKIP length corrected to 2 bytes.
- BUG-179: IDLPD consumes an 8-bit key (Intel 1991 Handbook, 3-20).
  Legal keys preserve flags; invalid keys reset. Supersedes the old one-byte
  interpretation of the inconsistent KB User's Guide summary table.
- BUG-084: PUSHA pushes flags word before extension word; extension word uses INT_MASK1 (RAM 0x13)
  and WSR (RAM 0x14); clears PSW and INT_MASK1. POPA restores extension first, then flags.
- BUG-185: Arithmetic flags use the mathematical sign; carry/borrow preserve
  intermediate carry and chained zero. SUBB writes its result and three-operand
  aliases retain their sources until flags have been computed.
- BUG-187: EXT/EXTB extract a narrow temporary before sign extension.
- BUG-190/192/196: Defined shift/NORML execution, divide quotient/remainder
  placement and KB overflow limits, and algebraic long-comparison flags.
- BUG-200: Concrete flag-stack bytes use PSW high / INT_MASK low; pushing
  clears both fields. Extension-word WSR low / INT_MASK1 high is retained.
"""
from pathlib import Path
import shutil
import subprocess
import sys
import pypcode

SLEIGH_DIR = Path(__file__).resolve().parent
SPEC_FILE = SLEIGH_DIR / 'MCS96.slaspec'
SINC_FILE = SLEIGH_DIR / 'MCS96.sinc'

PYPCODE_DIR = Path(pypcode.__file__).resolve().parent
TARGET_LANG_DIR = PYPCODE_DIR / 'processors/MCS96/data/languages'
SLEIGH_BIN = PYPCODE_DIR / 'bin/sleigh.exe'


def compile_sla(target_sla: Path):
    if not SLEIGH_BIN.is_file():
        raise FileNotFoundError(f'sleigh.exe not found at {SLEIGH_BIN}')
    cmd = [str(SLEIGH_BIN), str(SPEC_FILE), str(target_sla)]
    print(f'Compiling {SPEC_FILE} -> {target_sla}...')
    subprocess.check_call(cmd)
    print('Compilation successful.')


def install_to_pypcode():
    if not TARGET_LANG_DIR.is_dir():
        raise FileNotFoundError(f'Target pypcode languages directory not found at {TARGET_LANG_DIR}')

    target_sinc = TARGET_LANG_DIR / 'MCS96.sinc'
    target_sla = TARGET_LANG_DIR / 'MCS96.sla'

    # Backup originals if not already backed up
    sinc_orig = TARGET_LANG_DIR / 'MCS96.sinc.orig'
    sla_orig = TARGET_LANG_DIR / 'MCS96.sla.orig'
    if not sinc_orig.is_file() and target_sinc.is_file():
        shutil.copyfile(target_sinc, sinc_orig)
    if not sla_orig.is_file() and target_sla.is_file():
        shutil.copyfile(target_sla, sla_orig)

    # Copy sinc and compile sla directly in target directory
    shutil.copyfile(SINC_FILE, target_sinc)
    compile_sla(target_sla)
    print(f'Installed patched MCS96.sinc and compiled MCS96.sla to {TARGET_LANG_DIR}.')


if __name__ == '__main__':
    install_to_pypcode()
