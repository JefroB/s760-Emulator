"""Link the out-of-tree prototype into isolated Clang/llc host tools.

The pinned baseline source/binaries remain unchanged. LLVM's normal host link
inputs are discovered from Ninja, not guessed. A separately compiled copy of
Clang Targets.cpp adds the explicit target; the prototype registers its actual
LLVM TargetMachine/MC/AsmPrinter before the host tool entry point.
"""
import argparse
import ctypes
from ctypes import wintypes
import difflib
import json
from pathlib import Path
import subprocess

from compiler.llvm import check_port
from compiler.llvm.bootstrap import ROOT, LOCK, check_source, msvc_environment, run, sha256


def windows_arguments(text):
    function=ctypes.windll.shell32.CommandLineToArgvW
    function.restype=ctypes.POINTER(wintypes.LPWSTR)
    function.argtypes=[wintypes.LPCWSTR,ctypes.POINTER(ctypes.c_int)]
    count=ctypes.c_int();array=function(text,ctypes.byref(count))
    if not array:raise RuntimeError('invalid Windows command line')
    try:return [array[i] for i in range(count.value)]
    finally:
        free=ctypes.windll.kernel32.LocalFree
        free.argtypes=[ctypes.c_void_p];free.restype=ctypes.c_void_p
        free(ctypes.cast(array,ctypes.c_void_p))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dependency',type=Path,default=ROOT/'temp/work/llvm-20.1.8')
    parser.add_argument('--work',type=Path,required=True)
    args=parser.parse_args(argv)
    work=args.work.resolve();dep=args.dependency.resolve()
    if not work.is_relative_to(ROOT/'temp'):parser.error('output must be inside workspace temp')
    work.mkdir(parents=True,exist_ok=True)
    lock=json.loads(LOCK.read_text(encoding='utf-8'));check_source(dep/'src',lock)
    if not (dep/'verify-result.json').is_file():raise RuntimeError('qualified baseline dependency required')
    overlay=Path(__file__).parent/'overlay'
    hashes=json.loads(Path(__file__).with_name('upstream-files.json').read_text(encoding='utf-8'))
    original=dep/'src/clang/lib/Basic/Targets.cpp'
    if sha256(original)!=hashes['clang/lib/Basic/Targets.cpp']:raise RuntimeError('upstream frontend registration source differs')
    old=original.read_text(encoding='utf-8')
    include='#include "Targets/MSP430.h"'
    start='std::unique_ptr<TargetInfo> AllocateTarget(const llvm::Triple &Triple,\n                                           const TargetOptions &Opts) {'
    if old.count(include)!=1 or old.count(start)!=1:raise RuntimeError('pinned frontend patch anchors differ')
    new=old.replace(include,include+'\n#include "Targets/MCS96.h"').replace(start,start+'''
  if (Triple.getArchName() == "mcs96")
    return std::make_unique<MCS96TargetInfo>(Triple, Opts);
''')
    patched=work/'Targets.cpp';patched.write_text(new,encoding='utf-8')
    patch=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),
        fromfile='a/clang/lib/Basic/Targets.cpp',tofile='b/clang/lib/Basic/Targets.cpp'))
    (work/'clang-target-info.patch').write_text(patch,encoding='utf-8')
    check_port.main(['--dependency',str(dep),'--work',str(work/'api')])
    api=json.loads((work/'api/api-check.json').read_text(encoding='utf-8'))
    env,cl,linker=msvc_environment()
    common=api['commands'][-1]['command'][:-2]
    # The final two arguments in the API check are its source and /Fo output.
    common+=['/I'+str(overlay/'clang/lib/Basic'),'/I'+str(dep/'src/clang/lib/Basic')]
    run(common+[patched,'/Fo'+str(work/'Targets.obj')],work,work/'compile-registration.log',env)
    exception_source=dep/'src/clang/lib/CodeGen/CGException.cpp'
    if sha256(exception_source)!=hashes['clang/lib/CodeGen/CGException.cpp']:
        raise RuntimeError('upstream exception frontend source differs')
    exception_old=exception_source.read_text(encoding='utf-8')
    anchor='return Address(EHSelectorSlot, Int32Ty, CharUnits::fromQuantity(4));'
    if exception_old.count(anchor)!=1:raise RuntimeError('pinned exception alignment patch anchor differs')
    exception_new=exception_old.replace(anchor,'return Address(EHSelectorSlot, Int32Ty, CharUnits::fromQuantity(EHSelectorSlot->getAlign().value()));')
    exception_copy=work/'CGException.cpp';exception_copy.write_text(exception_new,encoding='utf-8')
    (work/'clang-eh-alignment.patch').write_text(''.join(difflib.unified_diff(exception_old.splitlines(True),exception_new.splitlines(True),fromfile='a/clang/lib/CodeGen/CGException.cpp',tofile='b/clang/lib/CodeGen/CGException.cpp')),encoding='utf-8')
    run(common+['/I'+str(dep/'src/clang/lib/CodeGen'),exception_copy,'/Fo'+str(work/'CGException.obj')],work,work/'compile-eh-alignment.log',env)
    atomic_frontend=dep/'src/clang/lib/CodeGen/CGAtomic.cpp'
    if sha256(atomic_frontend)!=hashes['clang/lib/CodeGen/CGAtomic.cpp']:raise RuntimeError('upstream atomic frontend source differs')
    atomic_frontend_old=atomic_frontend.read_text(encoding='utf-8')
    failure_anchor='llvm::SwitchInst *SI = CGF.Builder.CreateSwitch(FailureOrderVal, MonotonicBB);'
    if atomic_frontend_old.count(failure_anchor)!=1:raise RuntimeError('pinned atomic failure ordering anchor differs')
    atomic_frontend_new=atomic_frontend_old.replace(failure_anchor,'FailureOrderVal = CGF.Builder.CreateIntCast(FailureOrderVal, CGF.Builder.getInt32Ty(), false);\n  '+failure_anchor)
    atomic_frontend_copy=work/'CGAtomic.cpp';atomic_frontend_copy.write_text(atomic_frontend_new,encoding='utf-8')
    (work/'clang-atomic-failure-width.patch').write_text(''.join(difflib.unified_diff(atomic_frontend_old.splitlines(True),atomic_frontend_new.splitlines(True),fromfile='a/clang/lib/CodeGen/CGAtomic.cpp',tofile='b/clang/lib/CodeGen/CGAtomic.cpp')),encoding='utf-8')
    run(common+['/I'+str(dep/'src/clang/lib/CodeGen'),atomic_frontend_copy,'/Fo'+str(work/'CGAtomic.obj')],work,work/'compile-atomic-frontend.log',env)
    literal_source=dep/'src/clang/lib/Lex/LiteralSupport.cpp'
    if sha256(literal_source)!=hashes['clang/lib/Lex/LiteralSupport.cpp']:raise RuntimeError('upstream literal source differs')
    literal_old=literal_source.read_text(encoding='utf-8')
    literal_anchor='llvm::APInt LitVal(PP.getTargetInfo().getIntWidth(), 0);'
    if literal_old.count(literal_anchor)!=1:raise RuntimeError('pinned literal patch anchor differs')
    literal_new=literal_old.replace(literal_anchor,'llvm::APInt LitVal(isOrdinary() ? PP.getTargetInfo().getIntWidth() : std::max(PP.getTargetInfo().getIntWidth(), getCharWidth(Kind, PP.getTargetInfo())), 0);')
    literal_copy=work/'LiteralSupport.cpp';literal_copy.write_text(literal_new,encoding='utf-8')
    (work/'clang-character-width.patch').write_text(''.join(difflib.unified_diff(literal_old.splitlines(True),literal_new.splitlines(True),fromfile='a/clang/lib/Lex/LiteralSupport.cpp',tofile='b/clang/lib/Lex/LiteralSupport.cpp')),encoding='utf-8')
    run(common+[literal_copy,'/Fo'+str(work/'LiteralSupport.obj')],work,work/'compile-literal-width.log',env)
    atomic_source=dep/'src/llvm/lib/CodeGen/AtomicExpandPass.cpp'
    if sha256(atomic_source)!=hashes['llvm/lib/CodeGen/AtomicExpandPass.cpp']:raise RuntimeError('upstream atomic expansion source differs')
    atomic_old=atomic_source.read_text(encoding='utf-8')
    atomic_anchor='Type::getInt32Ty(Ctx), (int)toCABI'
    if atomic_old.count(atomic_anchor)!=2:raise RuntimeError('pinned atomic ordering patch anchors differ')
    atomic_new=atomic_old.replace(atomic_anchor,'Type::getIntNTy(Ctx, TLI->getTargetMachine().getTargetTriple().getArchName() == "mcs96" ? 16 : 32), (int)toCABI')
    atomic_copy=work/'AtomicExpandPass.cpp';atomic_copy.write_text(atomic_new,encoding='utf-8')
    (work/'llvm-atomic-order-width.patch').write_text(''.join(difflib.unified_diff(atomic_old.splitlines(True),atomic_new.splitlines(True),fromfile='a/llvm/lib/CodeGen/AtomicExpandPass.cpp',tofile='b/llvm/lib/CodeGen/AtomicExpandPass.cpp')),encoding='utf-8')
    run(common+[atomic_copy,'/Fo'+str(work/'AtomicExpand.obj')],work,work/'compile-atomic-width.log',env)
    init=work/'register.cpp'  
    init.write_text('''extern "C" {
void LLVMInitializeMCS96TargetInfo(); void LLVMInitializeMCS96Target();
void LLVMInitializeMCS96TargetMC(); void LLVMInitializeMCS96AsmPrinter();
}
namespace { const bool Registered=[] {
LLVMInitializeMCS96TargetInfo();LLVMInitializeMCS96Target();
LLVMInitializeMCS96TargetMC();LLVMInitializeMCS96AsmPrinter();return true;
}(); }
''',encoding='utf-8')
    run(common+[init,'/Fo'+str(work/'register.obj')],work,work/'compile-initializer.log',env)
    binary=work/'bin';binary.mkdir(exist_ok=True)
    observations={}
    for tool in ['clang','llc']:
        entries=json.loads(subprocess.check_output(['ninja','-t','compdb','-x',
            f'CXX_EXECUTABLE_LINKER__{tool}_Release'],cwd=dep/'build',text=True,encoding='utf-8'))
        if len(entries)!=1 or entries[0]['output']!=f'bin/{tool}.exe':raise RuntimeError('ambiguous upstream host link rule')
        command=entries[0]['command'].split(' -- ',1)[1].split(' && ',1)[0]
        inputs=windows_arguments(command.replace('\n',' ').replace('\r',' '))
        if Path(inputs[0]).name.lower()!='link.exe':raise RuntimeError('expected MSVC linker')
        output=binary/f'mcs96-{tool}.exe'
        managed=[]
        for token in inputs[1:]:
            option=token.lower()
            if option.startswith('/out:'):managed.append('/out:'+str(output))
            elif option.startswith('/pdb:'):managed.append('/pdb:'+str(binary/f'mcs96-{tool}.pdb'))
            elif option.startswith('/implib:'):managed.append('/implib:'+str(binary/f'mcs96-{tool}.lib'))
            elif option.startswith('/manifestfile:'):managed.append('/manifestfile:'+str(binary/f'mcs96-{tool}.manifest'))
            else:managed.append(token)
        objects=[str(work/'api/backend.obj'),str(work/'register.obj'),str(work/'AtomicExpand.obj')]
        if tool=='clang':objects[:0]=[str(work/'Targets.obj'),str(work/'CGException.obj'),str(work/'CGAtomic.obj'),str(work/'LiteralSupport.obj')]
        run([linker,*objects,*managed,'/MANIFEST:EMBED'],dep/'build',work/f'link-{tool}.log',env)
        observations[tool]=dict(path=str(output),sha256=sha256(output),upstream_link=entries[0])
    abi=json.loads((ROOT/'compiler/targets/s760/target.json').read_text(encoding='utf-8'))['abi']
    result=dict(abi_id=abi['id'],abi_contract_sha256=sha256(ROOT/'compiler/targets/s760/abi/abi-v1.json'),abi_layout_sha256=sha256(ROOT/'compiler/targets/s760/abi/layout-v1.json'),result='passed',scope='host target linkage; native qualification separate',
        revision=lock['revision'],binaries=observations,patch_sha256=sha256(work/'clang-target-info.patch'),
        api=api,eh_alignment_patch_sha256=sha256(work/'clang-eh-alignment.patch'),atomic_frontend_patch_sha256=sha256(work/'clang-atomic-failure-width.patch'),character_patch_sha256=sha256(work/'clang-character-width.patch'),atomic_patch_sha256=sha256(work/'llvm-atomic-order-width.patch'),upstream_source_unchanged=True)
    check_source(dep/'src',lock)
    (work/'port-build.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    Path(__file__).with_name('prototype-tools.json').write_text(json.dumps(dict(directory=str(binary),build_record_sha256=sha256(work/'port-build.json')),indent=2)+'\n',encoding='utf-8')
    return 0


if __name__=='__main__':raise SystemExit(main())
