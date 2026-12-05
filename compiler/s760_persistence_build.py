"""Build a fresh focused persistence test using the diagnostic journal format."""
import hashlib,json,shutil
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler.s760_startup_probe import build_fixture
from compiler.s760_diagnostic_disk import prepare

def build(work,runtime):
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
    source=work/'source';source.mkdir();inputs={}
    for folder,names in [('diagnostic',['persistence.c','journal.c','journal.h','display.c','display.h']),('bsp',['basic.c','media.c','io.asm','wave.asm'])]:
        for name in names:
            p=ROOT/'compiler'/folder/name;shutil.copyfile(p,source/name);inputs[str(p.relative_to(ROOT))]=digest(p)
    inputs['runtime.json']=digest(Path(runtime)/'runtime.json')
    identity=hashlib.sha256(json.dumps(inputs,sort_keys=True).encode()).digest()[:16]
    (source/'build_id.h').write_text('static const unsigned char diagnostic_build_id[16]={'+','.join(map(str,identity))+'};\n')
    image,symbols=build_fixture(work/'fixture',runtime,application=source,cxx_banked=True,cxx_layout={'load_start':0x7000,'load_limit':0x8000})
    disk=prepare(image,work/'fixture/build.map.json',work/'S760SAVE.IMG',identity)
    m=dict(image_sha256=digest(disk),build_id=identity.hex(),inputs=inputs,symbols=symbols,scope='Confirmed two-record journal write/readback and reboot validation; physical acceptance pending')
    (work/'package.json').write_text(json.dumps(m,indent=2)+'\n');return disk,m
