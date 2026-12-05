"""Build a private authored read-only disk with independently known sectors."""
from pathlib import Path
import json,shutil,zlib,hashlib
from compiler.s760_compile import ROOT,digest
from compiler.s760_startup_probe import build_fixture
LBAS=[0,2052,2069,2070,2087,2088]
def sector(lba):
    b=bytearray((i*37+lba*11+17)&255 for i in range(512));b[:8]=b'S76READ1';b[8:10]=lba.to_bytes(2,'little');return bytes(b)
def build(work,runtime,mutation=None,selector=0x400):
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False);source=work/'source';source.mkdir()
    for n in ['read_only.c','display.c','display.h']:shutil.copyfile(ROOT/'compiler/diagnostic'/n,source/n)
    for n in ['basic.c','media.c','io.asm','wave.asm']:shutil.copyfile(ROOT/'compiler/bsp'/n,source/n)
    if mutation:
        p=source/('media.c' if mutation=='dma-stall' else 'io.asm');s=p.read_text()
        replacements={'missing-pulse':(' STB 0x44,0xf000[0]',' NOP'),
                      'wrong-mask':(' ANDB #0xfd,0x44',' ANDB #0xfc,0x44'),
                      'missing-ack':(' LDB 0x11d[0],0x44',' NOP'),
                      'early-result':(' LD 0x118[0],0x4a',' LD #1,0x4a'),
                      'dma-stall':('write?0xfa:0xd7','write?0xfa:0xd6')}
        old,new=replacements[mutation];assert old in s;s=s.replace(old,new);p.write_text(s)
    vectors=[b'' if lba==0 else sector(lba) for lba in LBAS]
    crcs=[0]+[zlib.crc32(v) for v in vectors[1:]]
    def header():
        (source/'read_vectors.h').write_text('#include <s760/media.h>\n#define READ_CASES 6\n#define READ_TEST_SELECTOR '+str(selector)+'\nint __s760_floppy_block_wait(s760_media,unsigned,unsigned,void *,unsigned,unsigned);\nstatic const unsigned read_lbas[6]={'+','.join(map(str,LBAS))+'};\nstatic const uint32_t read_crcs[6]={'+','.join(str(v)+'UL' for v in crcs)+'};\n')
    header();first,_=build_fixture(work/'bootstrap',runtime,application=source,cxx_banked=True,cxx_layout={'load_start':0x7000,'load_limit':0x8000})
    boot=first.read_bytes()[:512];crcs[0]=zlib.crc32(boot);header()
    image,symbols=build_fixture(work/'fixture',runtime,application=source,cxx_banked=True,cxx_layout={'load_start':0x7000,'load_limit':0x8000})
    raw=bytearray(image.read_bytes());assert raw[:512]==boot
    m=json.loads((work/'fixture/build.map.json').read_text())
    assert all(s['file_offset']+s['initialized']<=2052*512 for s in m['sections'] if s['initialized'])
    for lba,v in zip(LBAS[1:],vectors[1:]):raw[lba*512:(lba+1)*512]=v
    out=work/'S760READ.IMG'
    with out.open('xb') as f:f.write(raw)
    manifest=dict(image_sha256=digest(out),scope='read-only known bytes/CRC; no journal or writes',lbas=LBAS,crcs=crcs,symbols=symbols,mutation=mutation,selector=selector,
                  sources={str(p.relative_to(source)):digest(p) for p in source.iterdir() if p.is_file()})
    (work/'package.json').write_text(json.dumps(manifest,indent=2));return out,manifest
