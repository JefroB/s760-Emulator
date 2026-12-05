// Custom select CFG/PHI insertion follows the pinned LLVM MSP430 target pattern.
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// S-760 prototype LLVM target. SelectionDAG/PEI interfaces follow LLVM20.1.8.
// Final byte encoding belongs to the Python source-first assembler.
#include "MCS96.h"
#include "llvm/CodeGen/AsmPrinter.h"
#include "llvm/CodeGen/Passes.h"
#include "llvm/CodeGen/CallingConvLower.h"
#include "llvm/CodeGen/MachineFrameInfo.h"
#include "llvm/CodeGen/MachineInstrBuilder.h"
#include "llvm/CodeGen/MachineRegisterInfo.h"
#include "llvm/CodeGen/SelectionDAGISel.h"
#include "llvm/CodeGen/TargetLoweringObjectFileImpl.h"
#include "llvm/CodeGen/TargetPassConfig.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/MC/MCAsmInfoELF.h"
#include "llvm/MC/MCInstPrinter.h"
#include "llvm/MC/MCInstrInfo.h"
#include "llvm/MC/MCRegisterInfo.h"
#include "llvm/MC/MCStreamer.h"
#include "llvm/MC/MCContext.h"
#include "llvm/MC/MCSubtargetInfo.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/Format.h"
#include "llvm/ADT/StringExtras.h"
#include "llvm/IR/Comdat.h"
#include "llvm/IR/Intrinsics.h"
#include "llvm/IR/IntrinsicInst.h"
#include <map>
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
#define DEBUG_TYPE "mcs96"

#define GET_REGINFO_MC_DESC
#include "MCS96GenRegisterInfo.inc"
#define GET_INSTRINFO_MC_DESC
#define GET_INSTRINFO_CTOR_DTOR
#include "MCS96GenInstrInfo.inc"
#define GET_SUBTARGETINFO_MC_DESC
#include "MCS96GenSubtargetInfo.inc"

#define GET_REGINFO_TARGET_DESC
#include "MCS96GenRegisterInfo.inc"
#define GET_SUBTARGETINFO_TARGET_DESC
#define GET_SUBTARGETINFO_CTOR
#include "MCS96GenSubtargetInfo.inc"
static bool CC_MCS96_ByVal(unsigned N,MVT V,MVT L,CCValAssign::LocInfo I,
 ISD::ArgFlagsTy F,CCState &S) {
  S.addLoc(CCValAssign::getMem(N,V,S.AllocateStack(2,Align(2)),L,I));return true;
}
#include "MCS96GenCallingConv.inc"

[[noreturn]] static void fail(const Twine &Why) { report_fatal_error("MCS96 prototype: " + Why); }
MCS96RegisterInfo::MCS96RegisterInfo() : MCS96GenRegisterInfo(0) {}
const MCPhysReg *MCS96RegisterInfo::getCalleeSavedRegs(const MachineFunction *) const {
  static const MCPhysReg None[] = {0};
  return None; // FP is always saved/restored explicitly by the frame lowering.
}
const uint32_t *MCS96RegisterInfo::getCallPreservedMask(const MachineFunction &, CallingConv::ID CC) const {
  if (CC != CallingConv::C && CC != CallingConv::Fast) fail("unsupported calling convention");
  return CSR_FP_RegMask;
}
BitVector MCS96RegisterInfo::getReservedRegs(const MachineFunction &) const {
  BitVector R(getNumRegs());
  for (unsigned N : {MCS96::RZ,MCS96::RZL,MCS96::SP,MCS96::SPL,MCS96::FP,MCS96::FPL,MCS96::BP,MCS96::BPL,MCS96::FLAGS}) R.set(N);
  return R;
}
const TargetRegisterClass *MCS96RegisterInfo::getPointerRegClass(const MachineFunction &, unsigned) const {
  return &MCS96::GR16RegClass;
}
Register MCS96RegisterInfo::getFrameRegister(const MachineFunction &) const { return MCS96::FP; }
bool MCS96RegisterInfo::eliminateFrameIndex(MachineBasicBlock::iterator I, int,
                                           unsigned Operand, RegScavenger *) const {
  auto &MI=*I; auto &MF=*MI.getParent()->getParent();
  int64_t Offset=MF.getFrameInfo().getObjectOffset(MI.getOperand(Operand).getIndex()) +
                 MI.getOperand(Operand+1).getImm();
  if (!isInt<16>(Offset)) fail("frame displacement exceeds near addressing");
  bool Realigned=MF.getFrameInfo().getMaxAlign()>Align(2);
  bool Argument=MF.getFrameInfo().isFixedObjectIndex(MI.getOperand(Operand).getIndex());
  MI.getOperand(Operand).ChangeToRegister(Realigned && !Argument?MCS96::BP:MCS96::FP,false);
  MI.getOperand(Operand+1).setImm(Offset);
  return false;
}
MCS96InstrInfo::MCS96InstrInfo() : MCS96GenInstrInfo(MCS96::ADJDOWN,MCS96::ADJUP) {}
unsigned MCS96InstrInfo::insertBranch(MachineBasicBlock &B,MachineBasicBlock *True,
 MachineBasicBlock *False,ArrayRef<MachineOperand> Cond,const DebugLoc &L,int *Bytes) const {
  if (!True || Cond.size()>1 || (Cond.empty() && False)) fail("invalid inserted branch");
  unsigned Count=1;
  if (Cond.empty()) BuildMI(B,B.end(),L,get(MCS96::JMP)).addMBB(True);
  else {
    BuildMI(B,B.end(),L,get(MCS96::BCC)).addMBB(True).add(Cond[0]);
    if (False) {BuildMI(B,B.end(),L,get(MCS96::JMP)).addMBB(False);++Count;}
  }
  if (Bytes) *Bytes=8*Count;return Count;
}
void MCS96InstrInfo::copyPhysReg(MachineBasicBlock &B, MachineBasicBlock::iterator I,
 const DebugLoc &D, MCRegister To, MCRegister From, bool Kill, bool, bool) const {
  bool Word=MCS96::GR16RegClass.contains(To) && MCS96::GR16RegClass.contains(From);
  if (!Word && !(MCS96::GR8RegClass.contains(To) && MCS96::GR8RegClass.contains(From)))
    fail("unsupported physical register copy");
  BuildMI(B,I,D,get(Word?MCS96::MOV16rr:MCS96::MOV8rr),To).addReg(From,getKillRegState(Kill));
}
void MCS96InstrInfo::storeRegToStackSlot(MachineBasicBlock &B, MachineBasicBlock::iterator I,
 Register R, bool Kill, int FI, const TargetRegisterClass *RC, const TargetRegisterInfo *, Register,
 MachineInstr::MIFlag Flag) const {
  BuildMI(B,I,DebugLoc(),get(RC==&MCS96::GR16RegClass?MCS96::STORE16:MCS96::STORE8))
    .addReg(R,getKillRegState(Kill)).addFrameIndex(FI).addImm(0).setMIFlag(Flag);
}
void MCS96InstrInfo::loadRegFromStackSlot(MachineBasicBlock &B, MachineBasicBlock::iterator I,
 Register R, int FI, const TargetRegisterClass *RC, const TargetRegisterInfo *, Register,
 MachineInstr::MIFlag Flag) const {
  BuildMI(B,I,DebugLoc(),get(RC==&MCS96::GR16RegClass?MCS96::LOAD16:MCS96::LOAD8),R)
    .addFrameIndex(FI).addImm(0).setMIFlag(Flag);
}
void MCS96FrameLowering::emitPrologue(MachineFunction &MF, MachineBasicBlock &B) const {
  const auto &T=*MF.getSubtarget<MCS96Subtarget>().getInstrInfo(); auto I=B.begin();
  uint64_t Size=MF.getFrameInfo().getStackSize();
  if (Size>0x7fff) fail("fixed frame exceeds bounded near representation");
  BuildMI(B,I,DebugLoc(),T.get(MCS96::PUSH)).addReg(MCS96::FP);
  BuildMI(B,I,DebugLoc(),T.get(MCS96::MOV16rr),MCS96::FP).addReg(MCS96::SP);
  if (MF.getFrameInfo().getMaxAlign()>Align(2)) {
    unsigned Alignment=MF.getFrameInfo().getMaxAlign().value();
    if (Alignment>0x8000) fail("frame alignment exceeds near-address representation");
    BuildMI(B,I,DebugLoc(),T.get(MCS96::PUSH)).addReg(MCS96::BP);
    BuildMI(B,I,DebugLoc(),T.get(MCS96::MOV16rr),MCS96::BP).addReg(MCS96::SP);
    BuildMI(B,I,DebugLoc(),T.get(MCS96::AND16ri),MCS96::BP).addReg(MCS96::BP).addImm((-Alignment)&0xffff);
    BuildMI(B,I,DebugLoc(),T.get(MCS96::MOV16rr),MCS96::SP).addReg(MCS96::BP);
  }
  if (Size) BuildMI(B,I,DebugLoc(),T.get(MCS96::SUB16ri),MCS96::SP).addReg(MCS96::SP).addImm(Size);
}
void MCS96FrameLowering::emitEpilogue(MachineFunction &MF, MachineBasicBlock &B) const {
  const auto &T=*MF.getSubtarget<MCS96Subtarget>().getInstrInfo(); auto I=B.getFirstTerminator();
  if (MF.getFrameInfo().getMaxAlign()>Align(2))
    BuildMI(B,I,DebugLoc(),T.get(MCS96::LOAD16),MCS96::BP).addReg(MCS96::FP).addImm(-2);
  BuildMI(B,I,DebugLoc(),T.get(MCS96::MOV16rr),MCS96::SP).addReg(MCS96::FP);
  BuildMI(B,I,DebugLoc(),T.get(MCS96::POP),MCS96::FP);
}
MachineBasicBlock::iterator MCS96FrameLowering::eliminateCallFramePseudoInstr(
 MachineFunction &MF, MachineBasicBlock &B, MachineBasicBlock::iterator I) const {
  const auto &T=*MF.getSubtarget<MCS96Subtarget>().getInstrInfo();
  int64_t Amount=I->getOperand(0).getImm();
  if (Amount<0 || Amount>0x7fff || (Amount&1)) fail("invalid outgoing argument frame");
  if (Amount) BuildMI(B,I,I->getDebugLoc(),T.get(I->getOpcode()==MCS96::ADJDOWN?MCS96::SUB16ri:MCS96::ADD16ri),MCS96::SP)
    .addReg(MCS96::SP).addImm(Amount);
  return B.erase(I);
}

MCS96TargetLowering::MCS96TargetLowering(const TargetMachine &TM, const MCS96Subtarget &ST)
 : TargetLowering(TM) {
  addRegisterClass(MVT::i8,&MCS96::GR8RegClass);addRegisterClass(MVT::i16,&MCS96::GR16RegClass);
  computeRegisterProperties(ST.getRegisterInfo());
  setStackPointerRegisterToSaveRestore(MCS96::SP);
  setMinStackArgumentAlignment(Align(2));
  setMinimumJumpTableEntries(UINT_MAX);
  setMaxAtomicSizeInBitsSupported(0);
  setOperationAction(ISD::ATOMIC_FENCE,MVT::Other,Custom);
  setOperationAction(ISD::SIGN_EXTEND_INREG,MVT::i1,Expand);
  for (unsigned Op:{ISD::SHL_PARTS,ISD::SRL_PARTS,ISD::SRA_PARTS,ISD::UADDO_CARRY,ISD::USUBO_CARRY})
    setOperationAction(Op,MVT::i16,Expand);
  setOperationAction(ISD::VASTART,MVT::Other,Custom);
  setOperationAction(ISD::VAARG,MVT::Other,Expand);
  setOperationAction(ISD::VACOPY,MVT::Other,Expand);
  setOperationAction(ISD::VAEND,MVT::Other,Expand);
  setBooleanContents(ZeroOrOneBooleanContent);
  for (MVT VT : {MVT::i8,MVT::i16}) {
    setOperationAction(ISD::BR_CC,VT,Custom);setOperationAction(ISD::SETCC,VT,Expand);
    setOperationAction(ISD::SELECT,VT,Expand);setOperationAction(ISD::SELECT_CC,VT,Custom);
    for (unsigned Op : {ISD::MUL,ISD::SDIV,ISD::UDIV,ISD::SREM,ISD::UREM})
      setOperationAction(Op,VT,LibCall);
    for (unsigned Op : {ISD::ROTL,ISD::ROTR,ISD::FSHL,ISD::FSHR,ISD::BSWAP,ISD::CTPOP,ISD::CTLZ,ISD::CTTZ,ISD::CTLZ_ZERO_UNDEF,ISD::CTTZ_ZERO_UNDEF,ISD::MULHU,ISD::MULHS,ISD::UMUL_LOHI,ISD::SMUL_LOHI,ISD::SDIVREM,ISD::UDIVREM})
      setOperationAction(Op,VT,Expand);
  }
  setOperationAction(ISD::INTRINSIC_WO_CHAIN,MVT::Other,Custom);
  setOperationAction(ISD::EH_SJLJ_LONGJMP,MVT::Other,Custom);
  setOperationAction(ISD::STACKSAVE,MVT::Other,Custom);
  setOperationAction(ISD::DYNAMIC_STACKALLOC,MVT::i16,Custom);
  setOperationAction(ISD::STACKRESTORE,MVT::Other,Custom);
  setOperationAction(ISD::BRCOND,MVT::Other,Expand);
  setOperationAction(ISD::BR_JT,MVT::Other,Expand);
  setOperationAction(ISD::GlobalAddress,MVT::i16,Custom);
  setOperationAction(ISD::GlobalTLSAddress,MVT::i16,Custom);
  setOperationAction(ISD::ExternalSymbol,MVT::i16,Custom);
  setTruncStoreAction(MVT::i16,MVT::i8,Expand);
  for (MVT VT:MVT::integer_valuetypes()) {
    setLoadExtAction(ISD::EXTLOAD,VT,MVT::i1,Promote);
    setLoadExtAction(ISD::ZEXTLOAD,VT,MVT::i1,Promote);
    setLoadExtAction(ISD::SEXTLOAD,VT,MVT::i1,Promote);
  }
}
const char *MCS96TargetLowering::getTargetNodeName(unsigned N) const {
  switch(N) {
  case MCS96ISD::RET:return "MCS96::RET";case MCS96ISD::CALL:return "MCS96::CALL";
  case MCS96ISD::WRAP:return "MCS96::WRAP";case MCS96ISD::CMP:return "MCS96::CMP";
  case MCS96ISD::BR_CC:return "MCS96::BR_CC";default:return nullptr;
  }
}
SDValue MCS96TargetLowering::LowerOperation(SDValue V, SelectionDAG &D) const {
  SDLoc L(V);
  switch(V.getOpcode()) {
  case ISD::ATOMIC_FENCE:return D.getNode(MCS96ISD::FENCE,L,MVT::Other,V.getOperand(0));
  case ISD::STACKSAVE:return D.getCopyFromReg(V.getOperand(0),L,MCS96::SP,MVT::i16);
  case ISD::STACKRESTORE:return D.getNode(MCS96ISD::STACKSET,L,MVT::Other,V.getOperand(0),V.getOperand(1));
  case ISD::DYNAMIC_STACKALLOC: {
    uint64_t Alignment=V.getConstantOperandVal(2);Alignment=std::max<uint64_t>(Alignment,2);
    if (Alignment>0x8000) fail("dynamic alignment exceeds near representation");
    SDValue Size=V.getOperand(1),Raw=Size;
    // SelectionDAGBuilder rounds the size up to the target stack alignment.
    // Keep the pre-round value: ffff + 1 can wrap to zero in a near size_t.
    if (Size.getOpcode()==ISD::AND) {
      auto *Mask=dyn_cast<ConstantSDNode>(Size.getOperand(1));auto Add=Size.getOperand(0);
      if (Mask && Add.getOpcode()==ISD::ADD) if (auto *Pad=dyn_cast<ConstantSDNode>(Add.getOperand(1))) {
        uint64_t P=Pad->getZExtValue();
        if (P && isPowerOf2_64(P+1) && Mask->getZExtValue()==(0xffff^P)) Raw=Add.getOperand(0);
      }
    }
    return D.getNode(MCS96ISD::STACKALLOC,L,D.getVTList(MVT::i16,MVT::Other),V.getOperand(0),Size,D.getTargetConstant(Alignment,L,MVT::i16),Raw);
  }
  case ISD::SELECT_CC: {
    auto CC=cast<CondCodeSDNode>(V.getOperand(4))->get();
    auto Glue=D.getNode(MCS96ISD::CMP,L,MVT::Glue,V.getOperand(0),V.getOperand(1));
    return D.getNode(MCS96ISD::SELECT_CC,L,V.getValueType(),V.getOperand(2),V.getOperand(3),D.getConstant(CC,L,MVT::i8),Glue);
  }
  case ISD::VASTART: {
    int FI=D.getMachineFunction().getInfo<MCS96FunctionInfo>()->VarArgsFI;
    const Value *Source=cast<SrcValueSDNode>(V.getOperand(2))->getValue();
    return D.getStore(V.getOperand(0),L,D.getFrameIndex(FI,MVT::i16),V.getOperand(1),MachinePointerInfo(Source));
  }
  case ISD::EH_SJLJ_LONGJMP: fail("standalone sjlj.longjmp is not implemented; use the versioned resident SJLJ runtime");
  case ISD::INTRINSIC_WO_CHAIN: {
    if (V.getConstantOperandVal(0)!=Intrinsic::eh_sjlj_lsda) fail("unsupported target intrinsic");
    auto *S=D.getMachineFunction().getContext().getOrCreateSymbol("SJLJ_private_"+D.getMachineFunction().getName().str());
    return D.getNode(MCS96ISD::WRAP,L,MVT::i16,D.getMCSymbol(S,MVT::i16));
  }
  case ISD::FRAMEADDR: {
    if (V.getConstantOperandVal(0)!=0) fail("nonlocal frameaddress is not implemented");
    D.getMachineFunction().getFrameInfo().setFrameAddressIsTaken(true);
    return D.getCopyFromReg(D.getEntryNode(),L,MCS96::FP,MVT::i16);
  }
  case ISD::RETURNADDR: {
    if (V.getConstantOperandVal(0)!=0) fail("nonlocal returnaddress is not implemented");
    D.getMachineFunction().getFrameInfo().setReturnAddressIsTaken(true);
    SDValue FP=D.getCopyFromReg(D.getEntryNode(),L,MCS96::FP,MVT::i16);
    return D.getLoad(MVT::i16,L,D.getEntryNode(),D.getNode(ISD::ADD,L,MVT::i16,FP,D.getConstant(2,L,MVT::i16)),MachinePointerInfo());
  }
  case ISD::GlobalTLSAddress: // Single execution-context TLS: ordinary near storage.
  case ISD::GlobalAddress: {
    auto *G=cast<GlobalAddressSDNode>(V);
    return D.getNode(MCS96ISD::WRAP,L,MVT::i16,D.getTargetGlobalAddress(G->getGlobal(),L,MVT::i16,G->getOffset()));
  }
  case ISD::ExternalSymbol:return D.getNode(MCS96ISD::WRAP,L,MVT::i16,
    D.getTargetExternalSymbol(cast<ExternalSymbolSDNode>(V)->getSymbol(),MVT::i16));
  case ISD::BR_CC: {
    auto CC=cast<CondCodeSDNode>(V.getOperand(1))->get();
    SDValue Glue=D.getNode(MCS96ISD::CMP,L,MVT::Glue,V.getOperand(2),V.getOperand(3));
    return D.getNode(MCS96ISD::BR_CC,L,MVT::Other,V.getOperand(0),V.getOperand(4),D.getConstant(CC,L,MVT::i8),Glue);
  }
  default: fail(Twine("unsupported custom lowering opcode ")+Twine(V.getOpcode()));
  }
  llvm_unreachable("fatal lowering returned");
}
MachineBasicBlock *MCS96TargetLowering::EmitInstrWithCustomInserter(MachineInstr &MI,MachineBasicBlock *B) const {
  if (MI.getOpcode()!=MCS96::SELECT8 && MI.getOpcode()!=MCS96::SELECT16) fail("unknown custom insertion");
  auto &MF=*B->getParent();const auto &T=*MF.getSubtarget().getInstrInfo();auto Next=std::next(B->getIterator());
  auto *False=MF.CreateMachineBasicBlock(B->getBasicBlock());
  auto *Merge=MF.CreateMachineBasicBlock(B->getBasicBlock());
  // Selection can occur while outgoing argument slots are already allocated.
  // Both new blocks inherit that active frame, including nested selections.
  unsigned CallFrame=B->getCallFrameSize();
  for (auto I=B->begin(); &*I!=&MI; ++I) {
    if (I->getOpcode()==MCS96::ADJDOWN) CallFrame+=I->getOperand(0).getImm();
    if (I->getOpcode()==MCS96::ADJUP) CallFrame-=I->getOperand(0).getImm();
  }
  False->setCallFrameSize(CallFrame);Merge->setCallFrameSize(CallFrame);
  MF.insert(Next,False);MF.insert(Next,Merge);
  Merge->splice(Merge->begin(),B,std::next(MI.getIterator()),B->end());
  Merge->transferSuccessorsAndUpdatePHIs(B);
  B->addSuccessor(False);B->addSuccessor(Merge);False->addSuccessor(Merge);
  BuildMI(*B,B->end(),MI.getDebugLoc(),T.get(MCS96::BCC)).addMBB(Merge).addImm(MI.getOperand(3).getImm());
  BuildMI(*Merge,Merge->begin(),MI.getDebugLoc(),T.get(TargetOpcode::PHI),MI.getOperand(0).getReg())
    .addReg(MI.getOperand(2).getReg()).addMBB(False).addReg(MI.getOperand(1).getReg()).addMBB(B);
  MI.eraseFromParent();return Merge;
}
static SDValue extendArg(SDValue V, const CCValAssign &A, const SDLoc &L, SelectionDAG &D) {
  if (V.getValueType()==A.getLocVT()) return V;
  unsigned Op=A.getLocInfo()==CCValAssign::SExt?ISD::SIGN_EXTEND:
              A.getLocInfo()==CCValAssign::ZExt?ISD::ZERO_EXTEND:ISD::ANY_EXTEND;
  return D.getNode(Op,L,A.getLocVT(),V);
}
SDValue MCS96TargetLowering::LowerFormalArguments(SDValue Chain, CallingConv::ID CC, bool VarArg,
 const SmallVectorImpl<ISD::InputArg> &Ins,const SDLoc &L,SelectionDAG &D,SmallVectorImpl<SDValue> &Values) const {
  if (CC!=CallingConv::C && CC!=CallingConv::Fast) fail("unsupported formal calling convention");
  auto &MF=D.getMachineFunction();SmallVector<CCValAssign,8> Assign;
  CCState State(CC,VarArg,MF,Assign,*D.getContext());State.AnalyzeFormalArguments(Ins,CC_MCS96);
  if (Assign.size()!=Ins.size()) fail("formal argument assignment count mismatch");
  for (unsigned Index=0;Index<Assign.size();++Index) {
    const auto &A=Assign[Index];
    if (!A.isMemLoc()) fail("argument unexpectedly assigned to register");
    bool ByVal=Ins[Index].Flags.isByVal();
    int FI=MF.getFrameInfo().CreateFixedObject(2,A.getLocMemOffset()+4,true);
    SDValue V=D.getLoad(A.getLocVT(),L,Chain,D.getFrameIndex(FI,MVT::i16),MachinePointerInfo::getFixedStack(MF,FI));
    if (V.getValueType()!=A.getValVT()) V=D.getNode(ISD::TRUNCATE,L,A.getValVT(),V);
    Values.push_back(V);
  }
  if (VarArg) MF.getInfo<MCS96FunctionInfo>()->VarArgsFI=
    MF.getFrameInfo().CreateFixedObject(2,State.getStackSize()+4,true);
  return Chain;
}
bool MCS96TargetLowering::CanLowerReturn(CallingConv::ID CC,MachineFunction &MF,bool VarArg,
 const SmallVectorImpl<ISD::OutputArg> &Out,LLVMContext &C,const Type *) const {
  if (CC!=CallingConv::C && CC!=CallingConv::Fast) return false;
  SmallVector<CCValAssign,4> A;CCState S(CC,VarArg,MF,A,C);return S.CheckReturn(Out,RetCC_MCS96);
}
SDValue MCS96TargetLowering::LowerReturn(SDValue Chain,CallingConv::ID CC,bool VarArg,
 const SmallVectorImpl<ISD::OutputArg> &Out,const SmallVectorImpl<SDValue> &Values,
 const SDLoc &L,SelectionDAG &D) const {
  SmallVector<CCValAssign,4> A;CCState S(CC,VarArg,D.getMachineFunction(),A,*D.getContext());
  S.AnalyzeReturn(Out,RetCC_MCS96);SDValue Glue;SmallVector<SDValue,8> Ops(1,Chain);
  for (unsigned I=0;I<A.size();++I) {
    Chain=D.getCopyToReg(Chain,L,A[I].getLocReg(),extendArg(Values[I],A[I],L,D),Glue);
    Glue=Chain.getValue(1);Ops.push_back(D.getRegister(A[I].getLocReg(),A[I].getLocVT()));
  }
  Ops[0]=Chain;if (Glue) Ops.push_back(Glue);return D.getNode(MCS96ISD::RET,L,MVT::Other,Ops);
}
SDValue MCS96TargetLowering::LowerCall(CallLoweringInfo &C,SmallVectorImpl<SDValue> &Values) const {
  if (C.CallConv!=CallingConv::C && C.CallConv!=CallingConv::Fast) fail("unsupported call convention");
  C.IsTailCall=false;
  auto &D=C.DAG;const auto &L=C.DL;auto &MF=D.getMachineFunction();
  SmallVector<CCValAssign,8> A;CCState S(C.CallConv,C.IsVarArg,MF,A,*D.getContext());S.AnalyzeCallOperands(C.Outs,CC_MCS96);
  if (A.size()!=C.Outs.size()) fail("call argument assignment count mismatch");
  SDValue Chain=C.Chain;
  SmallVector<SDValue,8> ArgumentValues(C.OutVals.begin(),C.OutVals.end());
  for (unsigned I=0;I<C.Outs.size();++I) if (C.Outs[I].Flags.isByVal()) {
    unsigned Size=C.Outs[I].Flags.getByValSize();
    if (Size>0x7fff) fail("aggregate copy exceeds bounded stack-frame representation");
    Align Alignment=C.Outs[I].Flags.getNonZeroByValAlign();
    int Copy=MF.getFrameInfo().CreateStackObject(Size,Alignment,false);
    auto Address=D.getFrameIndex(Copy,MVT::i16);
    for (unsigned Byte=0;Byte<Size;) {
      bool Word=Byte+1<Size && Alignment>=Align(2);MVT VT=Word?MVT::i16:MVT::i8;
      auto Offset=D.getConstant(Byte,L,MVT::i16);
      auto Src=D.getNode(ISD::ADD,L,MVT::i16,C.OutVals[I],Offset);
      auto Dest=D.getNode(ISD::ADD,L,MVT::i16,Address,Offset);
      auto Load=D.getLoad(VT,L,Chain,Src,MachinePointerInfo());
      Chain=D.getStore(Load.getValue(1),L,Load,Dest,MachinePointerInfo());Byte+=Word?2:1;
    }
    ArgumentValues[I]=Address;
  }
  unsigned Bytes=S.getStackSize();Chain=D.getCALLSEQ_START(Chain,Bytes,0,L);
  SDValue SP=D.getCopyFromReg(Chain,L,MCS96::SP,MVT::i16);SmallVector<SDValue,8> Stores;
  for (unsigned I=0;I<A.size();++I) {
    if (!A[I].isMemLoc()) fail("unsupported call argument assignment");
    SDValue Address=D.getNode(ISD::ADD,L,MVT::i16,SP,D.getConstant(A[I].getLocMemOffset(),L,MVT::i16));
    Stores.push_back(D.getStore(Chain,L,extendArg(ArgumentValues[I],A[I],L,D),Address,MachinePointerInfo()));
  }
  if (!Stores.empty()) Chain=D.getNode(ISD::TokenFactor,L,MVT::Other,Stores);
  SDValue Callee=C.Callee;
  if (auto *G=dyn_cast<GlobalAddressSDNode>(Callee)) Callee=D.getTargetGlobalAddress(G->getGlobal(),L,MVT::i16,G->getOffset());
  else if (auto *E=dyn_cast<ExternalSymbolSDNode>(Callee)) Callee=D.getTargetExternalSymbol(E->getSymbol(),MVT::i16);
  SmallVector<SDValue,4> Ops{Chain,Callee,D.getRegisterMask(MF.getSubtarget().getRegisterInfo()->getCallPreservedMask(MF,C.CallConv))};
  Chain=D.getNode(MCS96ISD::CALL,L,D.getVTList(MVT::Other,MVT::Glue),Ops);
  SDValue Glue=Chain.getValue(1);
  Chain=D.getCALLSEQ_END(Chain,D.getConstant(Bytes,L,MVT::i16,true),D.getConstant(0,L,MVT::i16,true),Glue,L);
  Glue=Chain.getValue(1);A.clear();CCState Ret(C.CallConv,false,MF,A,*D.getContext());Ret.AnalyzeCallResult(C.Ins,RetCC_MCS96);
  for (auto &R:A) {
    SDValue V=D.getCopyFromReg(Chain,L,R.getLocReg(),R.getLocVT(),Glue);
    Chain=V.getValue(1);Glue=V.getValue(2);
    if (R.getValVT()!=R.getLocVT()) V=D.getNode(ISD::TRUNCATE,L,R.getValVT(),V);
    Values.push_back(V);
  }

  return Chain;
}

MCS96Subtarget::MCS96Subtarget(const Triple &T,StringRef CPU,StringRef FS,const TargetMachine &TM)
 : MCS96GenSubtargetInfo(T,CPU,CPU,FS),TL(TM,*this) {
  if (!CPU.empty() && CPU!="generic" && CPU!="s80c196kb") fail("unsupported CPU");
  ParseSubtargetFeatures(CPU.empty()?"s80c196kb":CPU,CPU.empty()?"s80c196kb":CPU,FS);
}
namespace llvm { void initializeMCS96LegacySelectorPass(PassRegistry &); }
namespace {
class MCS96Selector final : public SelectionDAGISel {
public:
  MCS96Selector(MCS96TargetMachine &T,CodeGenOptLevel O):SelectionDAGISel(T,O) {}
  bool SelectAddr(SDValue V,SDValue &Base,SDValue &Offset) {
    SDLoc L(V);Offset=CurDAG->getTargetConstant(0,L,MVT::i16);
    if (auto *FI=dyn_cast<FrameIndexSDNode>(V)) {
      Base=CurDAG->getTargetFrameIndex(FI->getIndex(),MVT::i16);return true;
    }
    if (V.getOpcode()==ISD::ADD && isa<ConstantSDNode>(V.getOperand(1))) {
      Base=V.getOperand(0);Offset=CurDAG->getTargetConstant(V.getConstantOperandVal(1),L,MVT::i16);
      if (auto *FI=dyn_cast<FrameIndexSDNode>(Base)) Base=CurDAG->getTargetFrameIndex(FI->getIndex(),MVT::i16);
      return true;
    }
    Base=V;return true;
  }
  void Select(SDNode *N) override {
    if (N->isMachineOpcode()) {N->setNodeId(-1);return;}
    if (N->getOpcode()==ISD::EH_SJLJ_SETUP_DISPATCH) {
      int FI=CurDAG->getMachineFunction().getFrameInfo().getFunctionContextIndex();
      CurDAG->SelectNodeTo(N,MCS96::SJSETUP,MVT::Other,
        CurDAG->getTargetFrameIndex(FI,MVT::i16),CurDAG->getTargetConstant(28,SDLoc(N),MVT::i16),N->getOperand(0));return;
    }
    if (N->getOpcode()==ISD::EH_SJLJ_SETJMP || N->getOpcode()==ISD::EH_SJLJ_LONGJMP)
      fail("standalone SJLJ intrinsic requires an implemented runtime lowering");
    if (N->getOpcode()==MCS96ISD::WRAP && isa<GlobalAddressSDNode>(N->getOperand(0)) &&
        isa<Function>(cast<GlobalAddressSDNode>(N->getOperand(0))->getGlobal())) {
      CurDAG->SelectNodeTo(N,MCS96::MOVFUNC,MVT::i16,N->getOperand(0));return;
    }
    if (N->getOpcode()==MCS96ISD::WRAP && isa<MCSymbolSDNode>(N->getOperand(0))) {
      CurDAG->SelectNodeTo(N,MCS96::MOV16ri,MVT::i16,N->getOperand(0));return;
    }
    if (N->getOpcode()==MCS96ISD::WRAP && N->getOperand(0).getOpcode()==ISD::TargetGlobalTLSAddress) {
      CurDAG->SelectNodeTo(N,MCS96::MOV16ri,MVT::i16,N->getOperand(0));return;
    }
    if (N->getOpcode()==ISD::FrameIndex) {
      auto V=CurDAG->getTargetFrameIndex(cast<FrameIndexSDNode>(N)->getIndex(),MVT::i16);
      CurDAG->SelectNodeTo(N,MCS96::LEA,MVT::i16,V,CurDAG->getTargetConstant(0,SDLoc(N),MVT::i16));return;
    }
    SelectCode(N);
  }
  #include "MCS96GenDAGISel.inc"
};
class MCS96LegacySelector final : public SelectionDAGISelLegacy {
public:
  static char ID;
  MCS96LegacySelector(MCS96TargetMachine &T,CodeGenOptLevel O)
    :SelectionDAGISelLegacy(ID,std::make_unique<MCS96Selector>(T,O)) {}
};
char MCS96LegacySelector::ID;
class MCS96PassConfig final : public TargetPassConfig {
public:
  MCS96PassConfig(MCS96TargetMachine &T,PassManagerBase &P):TargetPassConfig(T,P) {}
  void addIRPasses() override {addPass(createAtomicExpandLegacyPass());TargetPassConfig::addIRPasses();}
  bool addInstSelector() override {
    addPass(new MCS96LegacySelector(getTM<MCS96TargetMachine>(),getOptLevel()));return false;
  }
};
}
INITIALIZE_PASS(MCS96LegacySelector,"mcs96-isel","MCS96 DAG instruction selection",false,false)
namespace {
class MCS96ObjectFile final : public TargetLoweringObjectFileELF {
public:
  void getNameWithPrefix(SmallVectorImpl<char> &Out,const GlobalValue *G,const TargetMachine &T) const override {
    TargetLoweringObjectFileELF::getNameWithPrefix(Out,G,T);
    if (G->hasLocalLinkage() && !Out.empty() && Out.front()=='.') {
      std::string Name(Out.begin(),Out.end());Name="MC96_private_global_"+Name.substr(1);
      Out.clear();Out.append(Name.begin(),Name.end());
    }
  }
};
}
MCS96TargetMachine::MCS96TargetMachine(const Target &T,const Triple &TT,StringRef CPU,StringRef FS,
 const TargetOptions &O,std::optional<Reloc::Model> RM,std::optional<CodeModel::Model> CM,CodeGenOptLevel OL,bool)
 :CodeGenTargetMachineImpl(T,"e-m:e-p:16:16-i16:16-i32:16-i64:16-f32:16-f64:16-a:8-n8:16-S16",TT,CPU,FS,O,
    RM.value_or(Reloc::Static),getEffectiveCodeModel(CM,CodeModel::Small),OL),
  Obj(std::make_unique<MCS96ObjectFile>()),Sub(TT,CPU,FS,*this) {
  if (TT.getArchName()!="mcs96") fail("exact mcs96 target triple required");
  initAsmInfo();
}
MachineFunctionInfo *MCS96TargetMachine::createMachineFunctionInfo(BumpPtrAllocator &A,const Function &F,const TargetSubtargetInfo *ST) const {
  return MCS96FunctionInfo::create<MCS96FunctionInfo>(A,F,ST);
}
MCS96TargetMachine::~MCS96TargetMachine()=default;
TargetPassConfig *MCS96TargetMachine::createPassConfig(PassManagerBase &P) {return new MCS96PassConfig(*this,P);}

// MC descriptors and the source-first printer are below. This prototype has no
// competing native byte encoder or ELF object writer.
namespace {
class MCS96AsmInfo final : public MCAsmInfo {
public:
  explicit MCS96AsmInfo(const Triple &) {
    CodePointerSize=CalleeSaveStackSlotSize=2;
    CommentString=";";AlignmentIsInBytes=true;
    Data8bitsDirective="\t.byte\t";Data16bitsDirective="\t.word\t";
    Data32bitsDirective="\t.long\t";Data64bitsDirective="\t.quad\t";
    HasSingleParameterDotFile=false;SupportsDebugInformation=false;
    ExceptionsType=ExceptionHandling::SjLj;
  }
};
class MCS96MCPrinter final : public MCInstPrinter {
public:
  MCS96MCPrinter(const MCAsmInfo &A,const MCInstrInfo &I,const MCRegisterInfo &R):MCInstPrinter(A,I,R) {}
  std::pair<const char *,uint64_t> getMnemonic(const MCInst &) const override {
    return {"",0};
  }
  void printInst(const MCInst *,uint64_t,StringRef,const MCSubtargetInfo &,raw_ostream &) override {
    fail("MC instruction emission is unsupported; use the source-first assembly printer");
  }
};
class MCS96Printer final : public AsmPrinter {
  unsigned Serial=0;
  std::map<std::string,unsigned> Files;
  std::vector<std::pair<std::string,std::string>> FunctionPointers;
  void line(const Twine &S) {OutStreamer->emitRawText(S);}
  void stackGuard(unsigned Bytes,StringRef Register="0x18") {
    auto Good=label(),Low=label();
    auto Bad="MC96_stack_failure_"+getSymbol(&MF->getFunction())->getName().str()+"_"+std::to_string(Serial++);
    auto Stop=Bad+"_loop";line(".local "+Bad);line(".local "+Stop);
    line("CMP #8192,"+Register);line("JNH "+Low);line("LJMP "+Bad);line(Low+":");
    // Reserve 256 bytes for two asynchronous IRQ context frames and the
    // stack-free terminal path. Handler C frames obey this same guarded floor.
    line("CMP #"+Twine(std::min<unsigned>(0xffff,0x1108+Bytes))+","+Register);line("JC "+Good);
    line(Bad+":");line("DI");line("LD #2,0x20");line(Stop+":");line("LJMP "+Stop);line(Good+":");
  }
  std::string reg(unsigned R) const {
    std::string Text;raw_string_ostream O(Text);O<<"0x"<<utohexstr(TM.getMCRegisterInfo()->getEncodingValue(R));return O.str();
  }
  std::string operand(const MachineOperand &O) {
    if (O.isReg()) return reg(O.getReg());
    if (O.isImm()) return std::to_string(O.getImm());
    if (O.isGlobal()) {
      std::string S=getSymbol(O.getGlobal())->getName().str();
      if (O.getOffset()) S+="+"+std::to_string(O.getOffset());return S;
    }
    if (O.isSymbol()) return O.getSymbolName();
    if (O.isMBB()) return O.getMBB()->getSymbol()->getName().str();
    if (O.isMCSymbol()) return O.getMCSymbol()->getName().str();
    fail("unsupported assembly operand");return {};
  }
  std::string label() {
    std::string Name="MC96_private_"+std::to_string(getFunctionNumber())+"_"+std::to_string(Serial++);
    line(".local "+Name);return Name;
  }
  void source(const DebugLoc &Location) {
    if (!Location || Location.getLine()==0) return;
    const auto *File=Location->getFile();if (!File) return;
    std::string Name=(File->getDirectory()+"/"+File->getFilename()).str();
    for (char &C:Name) if (C=='\\') C='/';
    if (Name.find('"')!=std::string::npos || Name.find('\n')!=std::string::npos) fail("unsupported source filename");
    auto [I,New]=Files.emplace(Name,Files.size()+1);
    if (New) line(".file "+Twine(I->second)+",\""+Name+"\"");
    line(".loc "+Twine(I->second)+","+Twine(Location.getLine())+","+Twine(Location.getCol()));
  }
  void binding(const GlobalValue &G,StringRef Name) {
    if (G.hasLocalLinkage()) line(".local "+Name);
    else if (G.isWeakForLinker()) line(".weak "+Name);
    else line(".global "+Name);
    if (G.hasHiddenVisibility()) line(".hidden "+Name);
  }
public:
  MCS96Printer(TargetMachine &T,std::unique_ptr<MCStreamer> S):AsmPrinter(T,std::move(S)) {}
  StringRef getPassName() const override {return "MCS96 source-first prototype printer";}
  void emitGlobalAlias(const Module &,const GlobalAlias &G) override {
    const auto *Target=dyn_cast<GlobalValue>(G.getAliasee()->stripPointerCasts());
    if (!Target) fail("unsupported non-symbol global alias");
    StringRef Name=getSymbol(&G)->getName();binding(G,Name);
    line(".type "+Name+(G.getValueType()->isFunctionTy()?",function":",object"));
    line(".equ "+Name+","+getSymbol(Target)->getName());
  }
  bool runOnMachineFunction(MachineFunction &M) override {
    SetupMachineFunction(M);const auto &F=M.getFunction();
    for (const auto &B:F) for (const auto &I:B) if (const auto *II=dyn_cast<IntrinsicInst>(&I))
      if (II->getIntrinsicID()==Intrinsic::eh_sjlj_setjmp || II->getIntrinsicID()==Intrinsic::eh_sjlj_longjmp)
        fail("standalone SJLJ setjmp/longjmp is unsupported; refusing generic fallback");
    StringRef Name=getSymbol(&F)->getName();
    std::string Section=".section .text."+Name.str()+",align=2";
    std::string Group=F.hasComdat()?",group="+F.getComdat()->getName().str():"";
    Section+=Group;
    line(Section);binding(F,Name);line(".type "+Name+",function");line(Name+":");
    line(".cfi_startproc");line(".cfi_def_cfa 0x18,2");
    // Check the entire static frame, alignment padding and largest outgoing
    // call frame before the first push. Eight bottom bytes remain emergency
    // space for the hardware return PC/guard, inside the fixed board stack.
    unsigned Padding=M.getFrameInfo().getMaxAlign()>Align(2)?M.getFrameInfo().getMaxAlign().value()+1:0;
    stackGuard(M.getFrameInfo().getStackSize()+2+Padding+M.getFrameInfo().getMaxCallFrameSize()+2);
    for (auto &B:M) {
      auto BN=B.getSymbol()->getName();line(".local "+BN);line(BN+":");
      if (&B!=&M.front()) {
        line(".cfi_def_cfa 0x6e,4");line(".cfi_offset 0x6e,-4");
        if (M.getFrameInfo().getMaxAlign()>Align(2)) line(".cfi_offset 0x6c,-6");
      }
      for (auto &I:B) if (!I.isDebugInstr()) {source(I.getDebugLoc());emitInstruction(&I);}
    }
    line(".cfi_endproc");line(".size "+Name+",.-"+Name);
    if (!M.getLandingPads().empty()) {
      auto Dispatch="SJLJ_private_dispatch_"+Name.str();
      line(".align 2");line(".local "+Dispatch);line(".type "+Dispatch+",function");line(Dispatch+":");
      int FI=M.getFrameInfo().getFunctionContextIndex();
      int64_t Offset=M.getFrameInfo().getObjectOffset(FI);
      // Resident runtime installs a one-based call-site number and restores FP/SP/banks.
      line("LD "+Twine(Offset+2)+(M.getFrameInfo().getMaxAlign()>Align(2)?"[0x6c],0x20":"[0x6e],0x20"));
      for (const auto &LP:M.getLandingPads()) for (auto *Begin:LP.BeginLabels) {
        unsigned Site=M.getCallSiteBeginLabel(Begin);if (!Site) fail("missing SJLJ call-site identity");
        auto Next=label();line("CMP #"+Twine(Site)+",0x20");line("JNE "+Next);
        line("LJMP "+LP.LandingPadLabel->getName());line(Next+":");
      }
      line("LCALL __s760_sjlj_invalid");line("LJMP "+Dispatch);
      line(".section .data.sjlj."+Name+",kind=data,align=2"+Group);
      auto Table="SJLJ_private_"+Name.str();line(".local "+Table);line(Table+":");
      // Versioned prototype LSDA: magic, version, context bytes, site/type counts.
      unsigned Count=0;for (const auto &LP:M.getLandingPads()) Count+=LP.BeginLabels.size();
      line(".word 0x9601,1,36,"+Twine(Count)+","+Twine(M.getTypeInfos().size()));
      for (const auto &LP:M.getLandingPads()) for (auto *Begin:LP.BeginLabels) {
        line(".long "+Twine(M.getCallSiteBeginLabel(Begin)));
        line(".word "+Twine(LP.TypeIds.size()));
        for (int Type:LP.TypeIds) {
          if (Type<0) fail("exception filters require a future LSDA revision");
          line(".word "+Twine(Type));
        }
      }
      for (const auto *Type:M.getTypeInfos())
        line(Type?".word "+getSymbol(Type)->getName():Twine(".word 0"));
    }
    if (!FunctionPointers.empty()) {
      line(".section .data.funcptr."+Name+",kind=data,align=2"+Group);
      for (const auto &P:FunctionPointers) {line(P.first+":");line((StringRef(P.second).starts_with("SJLJ_private_dispatch_")?".unwindaddr ":".funcaddr ")+P.second);}
      FunctionPointers.clear();
    }
    return false;
  }
  void targetConstant(const Constant *C) {
    const Value *V=C->stripPointerCasts();
    if (auto *E=dyn_cast<ConstantExpr>(V); E && E->getOpcode()==Instruction::PtrToInt) V=E->getOperand(0)->stripPointerCasts();
    if (const auto *F=dyn_cast<Function>(V)) {line(".funcaddr "+getSymbol(F)->getName());return;}
    if (const auto *S=dyn_cast<ConstantStruct>(C)) {
      const auto *Layout=getDataLayout().getStructLayout(S->getType());uint64_t End=0;
      for (unsigned N=0;N<S->getNumOperands();++N) {
        uint64_t Offset=Layout->getElementOffset(N);if (Offset>End) line(".zero "+Twine(Offset-End));
        targetConstant(cast<Constant>(S->getOperand(N)));
        End=Offset+getDataLayout().getTypeAllocSize(S->getOperand(N)->getType()).getFixedValue();
      }
      auto Size=Layout->getSizeInBytes();if (Size>End) line(".zero "+Twine(Size-End));return;
    }
    if (const auto *A=dyn_cast<ConstantArray>(C)) {
      for (const auto &E:A->operands()) targetConstant(cast<Constant>(E.get()));return;
    }
    if (const auto *A=dyn_cast<ConstantDataSequential>(C)) {
      // Generic ELF streaming folds repeated nonzero bytes into .zero N,V;
      // the authored dialect deliberately gives .zero only zero-fill meaning.
      for (unsigned N=0;N<A->getNumElements();++N) targetConstant(A->getElementAsConstant(N));
      return;
    }
    emitGlobalConstant(getDataLayout(),C);
  }
  void emitGlobalVariable(const GlobalVariable *G) override {
    if (G->isDeclaration()) {line((G->hasExternalWeakLinkage()?".weak ":".extern ")+getSymbol(G)->getName());return;}
    if (G->getName()=="llvm.used" || G->getName()=="llvm.compiler.used") {
      // Carry semantic retention into S76O/archive extraction rather than
      // silently dropping the frontend's used metadata. No section GC yet.
      const auto *A=dyn_cast<ConstantArray>(G->getInitializer());
      if (!A) fail("unsupported used-list representation");
      line(".section .runtime.used,kind=data,align=2");
      for (const auto &E:A->operands()) targetConstant(cast<Constant>(E.get()));
      return;
    }
    if (G->getName()=="llvm.global_ctors" || G->getName()=="llvm.global_dtors") {
      bool Init=G->getName()=="llvm.global_ctors";
      // GlobalOpt can statically initialize all vptrs and leave a zero-element
      // ConstantAggregateZero, rather than a ConstantArray. It has no hooks.
      if (const auto *T=dyn_cast<ArrayType>(G->getValueType());T && T->getNumElements()==0) return;
      const auto *A=dyn_cast<ConstantArray>(G->getInitializer());
      if (!A) fail("unsupported constructor-list representation");
      for (const auto &E:A->operands()) {
        const auto *S=cast<ConstantStruct>(E.get());
        const auto *F=dyn_cast<GlobalValue>(S->getOperand(1)->stripPointerCasts());
        if (!F) fail("constructor entry must reference a target function");
        auto Priority=cast<ConstantInt>(S->getOperand(0))->getZExtValue();
        if (Priority>65535) fail("constructor priority exceeds the target range");
        // The linker retains all sections, including associated data. Carry
        // priorities in the section names for stable cross-unit ordering.
        line(Twine(Init?".section .init_array":".section .fini_array")+
             (Priority==65535?Twine(""):Twine(".")+Twine(Priority))+
             ",kind=data,align=2");
        line(".funcaddr "+getSymbol(F)->getName());
      }
      return;
    }
    if (G->getName().starts_with("llvm.")) fail("unimplemented semantic global metadata");
    StringRef Name=getSymbol(G)->getName();
    bool Zero=G->getInitializer()->isNullValue();
    bool TypeMetadata=G->isConstant() && (Name.starts_with("_ZTV") || Name.starts_with("_ZTI") ||
                      Name.starts_with("_ZTS") || Name.starts_with("_ZTT") || Name.starts_with("_ZTC"));
    std::string S=".section "+std::string(TypeMetadata?".rodata.":Zero?".bss.":".data.")+Name.str()+
      (Zero?",kind=bss,align=":",kind=data,align=")+std::to_string(G->getAlign().valueOrOne().value());
    if (G->hasComdat()) S+=",group="+G->getComdat()->getName().str();
    line(S);binding(*G,Name);line(".type "+Name+",object");line(Name+":");
    auto Size=getDataLayout().getTypeAllocSize(G->getValueType());
    if (Size.isScalable()) fail("scalable global unsupported");
    if (Zero) line(".zero "+Twine(Size.getFixedValue()));
    else targetConstant(G->getInitializer());
    line(".size "+Name+","+Twine(Size.getFixedValue()));
  }
  void emitInstruction(const MachineInstr *I) override {
    unsigned O=I->getOpcode();
    auto A=[&](unsigned N){return operand(I->getOperand(N));};
    auto Memory=[&](unsigned Base){return A(Base+1)+"["+A(Base)+"]";};
    switch(O) {
    case MCS96::STACKALLOC: {
      auto Good=label(),Bad=label(),Stop=label();
      if (I->getOperand(1).getReg()!=I->getOperand(3).getReg()) {
        line("CMP "+A(3)+","+A(1));line("JNC "+Bad);
      }
      line("LD 0x18,"+A(0));line("SUB "+A(1)+","+A(0));line("JC "+Good);
      line(Bad+":");line("DI");line("LD #2,0x20");line(Stop+":");line("LJMP "+Stop);line(Good+":");
      line("AND #"+Twine((-I->getOperand(2).getImm())&0xffff)+","+A(0));
      stackGuard(MF->getFrameInfo().getMaxCallFrameSize()+2,A(0));line("LD "+A(0)+",0x18");return;
    }
    case MCS96::STACKSET:
      stackGuard(MF->getFrameInfo().getMaxCallFrameSize()+2,A(0));line("LD "+A(0)+",0x18");return;
    case TargetOpcode::KILL:case TargetOpcode::IMPLICIT_DEF:return; // liveness/undef metadata, no instruction bytes
    case TargetOpcode::EH_LABEL:line(".local "+A(0));line(A(0)+":");return;
    case MCS96::MOVFUNC: {
      auto Pool=label();FunctionPointers.emplace_back(Pool,A(1));
      line("LD "+Pool+"[0],"+A(0));return;
    }
    case MCS96::SJSETUP: {
      auto Pool=label();auto Dispatch="SJLJ_private_dispatch_"+MF->getName().str();
      FunctionPointers.emplace_back(Pool,Dispatch);
      line("LD "+Pool+"[0],0x20");line("ST 0x20,"+Memory(0));
      line("ST 0x6c,"+Twine(I->getOperand(1).getImm()+4)+"["+A(0)+"]");return;
    }
    case MCS96::MOV16rr:case MCS96::MOV8rr:
      line(Twine(O==MCS96::MOV16rr?"LD ":"LDB ")+A(1)+","+A(0));
      if (O==MCS96::MOV16rr && I->getOperand(0).getReg()==MCS96::FP && I->getOperand(1).getReg()==MCS96::SP)
        line(".cfi_def_cfa 0x6e,4");
      return;
    case MCS96::MOV16ri:case MCS96::MOV8ri:
      line(Twine(O==MCS96::MOV16ri?"LD #":"LDB #")+A(1)+","+A(0));return;
    case MCS96::ZEXT:case MCS96::AEXT:case MCS96::SEXT:
      line(Twine(O==MCS96::SEXT?"LDBSE ":"LDBZE ")+A(1)+","+A(0));return;
    case MCS96::LOAD16:case MCS96::LOAD8:case MCS96::LOADZX:case MCS96::LOADSX:
      line(Twine(O==MCS96::LOAD16?"LD ":O==MCS96::LOAD8?"LDB ":O==MCS96::LOADZX?"LDBZE ":"LDBSE ")+Memory(1)+","+A(0));
      if (O==MCS96::LOAD16 && I->getOperand(0).getReg()==MCS96::BP && I->getOperand(1).isReg() && I->getOperand(1).getReg()==MCS96::FP && I->getOperand(2).getImm()==-2) line(".cfi_restore 0x6c");return;
    case MCS96::STORE16:case MCS96::STORE8:
      line(Twine(O==MCS96::STORE16?"ST ":"STB ")+A(0)+","+Memory(1));return;
    case MCS96::PUSH:
      line("PUSH "+A(0));if (I->getOperand(0).getReg()==MCS96::FP) {
        auto E=getSymbol(&MF->getFunction())->getName().str()+".entered";
        line(".local "+E);line(E+":");line(".cfi_offset 0x6e,-4");
      } else if (I->getOperand(0).getReg()==MCS96::BP) line(".cfi_offset 0x6c,-6");return;
    case MCS96::POP:
      line("POP "+A(0));if (I->getOperand(0).getReg()==MCS96::FP) {line(".cfi_def_cfa 0x18,2");line(".cfi_restore 0x6e");}return;
    case MCS96::FENCE:line("; compiler memory barrier: in-order uncached CPU");return;
    case MCS96::RET:line("RET");return;
    case MCS96::CALLi:line("LCALL "+A(0));return;
    case MCS96::CALLr: {
      auto Dispatch=label();auto End=label();line("LCALL "+Dispatch);line("LJMP "+End);line(Dispatch+":");line("BR ["+A(0)+"]");line(End+":");return;
    }
    case MCS96::JMP:line("LJMP "+A(0));return;
    case MCS96::BCC: {
      const char *Inverse=nullptr;
      switch(static_cast<ISD::CondCode>(I->getOperand(1).getImm())) {
      case ISD::SETEQ:Inverse="JNE";break;case ISD::SETNE:Inverse="JE";break;
      case ISD::SETLT:Inverse="JGE";break;case ISD::SETLE:Inverse="JGT";break;
      case ISD::SETGT:Inverse="JLE";break;case ISD::SETGE:Inverse="JLT";break;
      case ISD::SETULT:Inverse="JC";break;case ISD::SETULE:Inverse="JH";break;
      case ISD::SETUGT:Inverse="JNH";break;case ISD::SETUGE:Inverse="JNC";break;
      default:fail("unsupported branch condition");
      }
      auto L=label();line(Twine(Inverse)+" "+L);line("LJMP "+A(0));line(L+":");return;
    }
    case MCS96::CMP16:case MCS96::CMP8:
      line(Twine(O==MCS96::CMP16?"CMP ":"CMPB ")+A(1)+","+A(0));return;
    case MCS96::LEA:
      line("LD "+A(1)+","+A(0));if (I->getOperand(2).getImm()) line("ADD #"+A(2)+","+A(0));return;
    default:break;
    }
    const char *Name=nullptr;bool Immediate=false;
    switch(O) {
    #define ALU(Name_,Width,Asm) \
      case MCS96::Name_##Width##rr:Name=Asm;break; \
      case MCS96::Name_##Width##ri:Name=Asm;Immediate=true;break;
    ALU(ADD,16,"ADD") ALU(SUB,16,"SUB") ALU(AND,16,"AND") ALU(OR,16,"OR") ALU(XOR,16,"XOR")
    ALU(ADD,8,"ADDB") ALU(SUB,8,"SUBB") ALU(AND,8,"ANDB") ALU(OR,8,"ORB") ALU(XOR,8,"XORB")
    #undef ALU
    #define SHIFT(Name_,Width,Asm) case MCS96::Name_##Width##rr:line(Twine(Asm)+" "+A(0)+","+A(2));return; case MCS96::Name_##Width##ri:line(Twine(Asm)+" "+A(0)+",#"+A(2));return;
    SHIFT(SHL,16,"SHL") SHIFT(SHR,16,"SHR") SHIFT(SHRA,16,"SHRA")
    SHIFT(SHL,8,"SHLB") SHIFT(SHR,8,"SHRB") SHIFT(SHRA,8,"SHRAB")
    #undef SHIFT
    default:fail(Twine("unimplemented machine opcode ")+Twine(O));
    }
    line(Twine(Name)+" "+(Immediate?"#":"")+A(2)+","+A(0));
  }
};
}
Target &llvm::getTheMCS96Target() {static Target T;return T;}
extern "C" LLVM_EXTERNAL_VISIBILITY void LLVMInitializeMCS96TargetInfo() {
  RegisterTarget<Triple::UnknownArch,false> T(getTheMCS96Target(),"mcs96","S-760 S80C196KB prototype","MCS96");
}
extern "C" LLVM_EXTERNAL_VISIBILITY void LLVMInitializeMCS96Target() {
  RegisterTargetMachine<MCS96TargetMachine> T(getTheMCS96Target());
  initializeMCS96LegacySelectorPass(*PassRegistry::getPassRegistry());
}
extern "C" LLVM_EXTERNAL_VISIBILITY void LLVMInitializeMCS96TargetMC() {
  auto &T=getTheMCS96Target();
  TargetRegistry::RegisterMCAsmInfo(T,[](const MCRegisterInfo &,const Triple &TT,const MCTargetOptions &)->MCAsmInfo*{return new MCS96AsmInfo(TT);});
  TargetRegistry::RegisterMCInstrInfo(T,[]()->MCInstrInfo*{auto *I=new MCInstrInfo();InitMCS96MCInstrInfo(I);return I;});
  TargetRegistry::RegisterMCRegInfo(T,[](const Triple &)->MCRegisterInfo*{auto *R=new MCRegisterInfo();InitMCS96MCRegisterInfo(R,0);return R;});
  TargetRegistry::RegisterMCSubtargetInfo(T,[](const Triple &TT,StringRef CPU,StringRef FS)->MCSubtargetInfo*{
    return createMCS96MCSubtargetInfoImpl(TT,CPU.empty()?"s80c196kb":CPU,CPU.empty()?"s80c196kb":CPU,FS);});
  TargetRegistry::RegisterMCInstPrinter(T,[](const Triple &,unsigned V,const MCAsmInfo &A,const MCInstrInfo &I,const MCRegisterInfo &R)->MCInstPrinter*{
    return V==0?new MCS96MCPrinter(A,I,R):nullptr;});
}
extern "C" LLVM_EXTERNAL_VISIBILITY void LLVMInitializeMCS96AsmPrinter() {
  RegisterAsmPrinter<MCS96Printer> P(getTheMCS96Target());
}
