"""Pinned static catalog-dispatch observations; no runtime mapping claim."""
import json
from pathlib import Path
import pytest

analyze = pytest.importorskip("decompiler.analyze_firmware_routines").analyze
ROOT=Path(__file__).resolve().parents[1]

def test_catalog_dispatch_bytes_and_decode():
    rom = ROOT/'roms/System/S760224.IMG'
    if not rom.is_file():
        pytest.skip(f"Local Roland system image required: {rom}")
    data=rom.read_bytes()
    manifest=json.loads((ROOT/'scripts/firmware_manifests/os_catalog_research.json').read_text())
    region=analyze(data,manifest)['regions'][0]
    assert not region['warnings']
    assert len(region['instructions'])==45
    decoded={i['file_offset']:i for i in region['instructions']}
    rows=[(0x49b32,0x7f,0x504,0x8000,0xa800,0xffff),
          (0x49b4d,0x1ff,0x50c,0x8800,0xa802,0xfffe),
          (0x49b68,0x3ff,0x52c,0x9000,0xa804,0xfffd),
          (0x49b83,0xfff,0x56c,0x9800,0xa806,0xfffc),
          (0x49b9e,0x1fff,0x66c,0xa000,0xa808,0xfffb)]
    for off,mask,base,ram,slot,marker in rows:
        for n,(opcode,value,register,mnemonic) in enumerate([(0x61,mask,0x36,'AND'),(0xa1,base,0x30,'LD'),(0xa1,ram,0x32,'LD'),(0xa1,slot,0x34,'LD'),(0xa1,marker,0x44,'LD')]):
            pos=off+4*n
            expected=bytes([opcode,value&255,value>>8,register])
            assert data[pos:pos+4]==expected
            assert decoded[pos]['bytes']==expected.hex()
            assert decoded[pos]['mnemonic']==mnemonic
    assert data[0x49bb4:0x49bb9]==bytes.fromhex('f9 20 01 f8 f0')
