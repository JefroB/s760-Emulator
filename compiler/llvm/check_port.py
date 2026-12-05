"""Compile prototype target sources against the pinned generated LLVM headers.

This is a host API check, not target execution or a complete backend build.
It does not modify the baseline upstream checkout.
"""
import argparse
import json
from pathlib import Path
import sys
from compiler.llvm.bootstrap import ROOT, msvc_environment, run, sha256


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dependency',type=Path,default=ROOT/'temp/work/llvm-20.1.8')
    parser.add_argument('--work',type=Path,required=True)
    args=parser.parse_args(argv)
    work=args.work.resolve();dep=args.dependency.resolve()
    if not work.is_relative_to(ROOT/'temp'):
        parser.error('output must be inside workspace temp')
    work.mkdir(parents=True,exist_ok=True)
    env,cl,_=msvc_environment()
    overlay=Path(__file__).parent/'overlay'
    backend=overlay/'llvm/lib/Target/MCS96'
    generator=dep/'build/bin/llvm-tblgen.exe'
    results=[]
    for filename,option in [('InstrInfo','instr-info'),('RegisterInfo','register-info'),
                            ('SubtargetInfo','subtarget'),('DAGISel','dag-isel'),('CallingConv','callingconv')]:
        results.append(run([generator,f'-gen-{option}','-I',dep/'src/llvm/include',backend/'MCS96.td',
            '-o',work/f'MCS96Gen{filename}.inc'],work,work/f'generate-{filename}.log',env))
    common=[str(cl),'/nologo','/std:c++17','/EHs-c-','/GR-','/MD','/bigobj','/c',
        '/D_CRT_SECURE_NO_WARNINGS','/DNOMINMAX','/D_GNU_SOURCE',
        '/I'+str(dep/'src/llvm/include'),'/I'+str(dep/'build/include'),
        '/I'+str(dep/'src/clang/include'),'/I'+str(dep/'build/tools/clang/include'),
        '/I'+str(backend),'/I'+str(work)]
    frontend=work/'frontend.cpp'
    frontend.write_text('#include "'+(overlay/'clang/lib/Basic/Targets/MCS96.h').as_posix()+'"\n',encoding='utf-8')
    for name,source in [('frontend',frontend),('backend',backend/'MCS96AsmPrinter.cpp')]:
        results.append(run(common+[source,'/Fo'+str(work/(name+'.obj'))],work,work/(name+'.log'),env))
    record=dict(result='passed',scope='host API compilation only; no target execution',commands=results,
        tablegen_sha256=sha256(generator),python=sys.version,
        sources={str(p.relative_to(ROOT)):sha256(p) for p in overlay.rglob('*') if p.is_file()})
    (work/'api-check.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    return 0


if __name__=='__main__':raise SystemExit(main())
