// Prototype S-760 LLVM backend. Final instruction bytes are encoded by S76O.
#ifndef LLVM_LIB_TARGET_MCS96_H
#define LLVM_LIB_TARGET_MCS96_H
#include "llvm/CodeGen/CodeGenTargetMachineImpl.h"
#include "llvm/CodeGen/SelectionDAGTargetInfo.h"
#include "llvm/CodeGen/TargetFrameLowering.h"
#include "llvm/CodeGen/TargetInstrInfo.h"
#include "llvm/CodeGen/TargetLowering.h"
#include "llvm/CodeGen/TargetRegisterInfo.h"
#include "llvm/CodeGen/TargetSubtargetInfo.h"
#include "llvm/MC/TargetRegistry.h"
#include <memory>

#define GET_REGINFO_ENUM
#include "MCS96GenRegisterInfo.inc"
#define GET_INSTRINFO_ENUM
#include "MCS96GenInstrInfo.inc"
#define GET_SUBTARGETINFO_ENUM
#include "MCS96GenSubtargetInfo.inc"
#define GET_REGINFO_HEADER
#include "MCS96GenRegisterInfo.inc"
#define GET_INSTRINFO_HEADER
#include "MCS96GenInstrInfo.inc"
#define GET_SUBTARGETINFO_HEADER
#include "MCS96GenSubtargetInfo.inc"

namespace llvm {
namespace MCS96ISD {
enum : unsigned { FIRST = ISD::BUILTIN_OP_END, RET, CALL, WRAP, CMP, BR_CC, SELECT_CC, FENCE, STACKALLOC, STACKSET };
}
Target &getTheMCS96Target();
class MCS96Subtarget;
class MCS96FunctionInfo final : public MachineFunctionInfo {
public:
  int VarArgsFI=0;
  explicit MCS96FunctionInfo(const Function &,const TargetSubtargetInfo *) {}
};

class MCS96RegisterInfo final : public MCS96GenRegisterInfo {
public:
  MCS96RegisterInfo();
  const MCPhysReg *getCalleeSavedRegs(const MachineFunction *) const override;
  const uint32_t *getCallPreservedMask(const MachineFunction &, CallingConv::ID) const override;
  BitVector getReservedRegs(const MachineFunction &) const override;
  const TargetRegisterClass *getPointerRegClass(const MachineFunction &, unsigned = 0) const override;
  Register getFrameRegister(const MachineFunction &) const override;
  bool eliminateFrameIndex(MachineBasicBlock::iterator, int, unsigned, RegScavenger *) const override;
};

class MCS96InstrInfo final : public MCS96GenInstrInfo {
  MCS96RegisterInfo RI;
public:
  MCS96InstrInfo();
  const MCS96RegisterInfo &getRegisterInfo() const { return RI; }
  void copyPhysReg(MachineBasicBlock &, MachineBasicBlock::iterator,
    const DebugLoc &, MCRegister, MCRegister, bool, bool = false, bool = false) const override;
  void storeRegToStackSlot(MachineBasicBlock &, MachineBasicBlock::iterator,
    Register, bool, int, const TargetRegisterClass *, const TargetRegisterInfo *, Register,
    MachineInstr::MIFlag = MachineInstr::NoFlags) const override;
  void loadRegFromStackSlot(MachineBasicBlock &, MachineBasicBlock::iterator,
    Register, int, const TargetRegisterClass *, const TargetRegisterInfo *, Register,
    MachineInstr::MIFlag = MachineInstr::NoFlags) const override;
  unsigned getInstSizeInBytes(const MachineInstr &) const override { return 8; }
    unsigned insertBranch(MachineBasicBlock &,MachineBasicBlock *,MachineBasicBlock *,
      ArrayRef<MachineOperand>,const DebugLoc &,int * = nullptr) const override;
};

class MCS96FrameLowering final : public TargetFrameLowering {
  bool hasFPImpl(const MachineFunction &) const override { return true; }
public:
  MCS96FrameLowering() : TargetFrameLowering(StackGrowsDown, Align(2), 0, Align(2)) {}
  bool hasReservedCallFrame(const MachineFunction &) const override { return false; }
  void emitPrologue(MachineFunction &, MachineBasicBlock &) const override;
  void emitEpilogue(MachineFunction &, MachineBasicBlock &) const override;
  MachineBasicBlock::iterator eliminateCallFramePseudoInstr(MachineFunction &,
    MachineBasicBlock &, MachineBasicBlock::iterator) const override;
};

class MCS96TargetLowering final : public TargetLowering {
public:
  MCS96TargetLowering(const TargetMachine &, const MCS96Subtarget &);
  MVT getScalarShiftAmountTy(const DataLayout &, EVT) const override { return MVT::i16; }
  SDValue LowerOperation(SDValue, SelectionDAG &) const override;
  MachineBasicBlock *EmitInstrWithCustomInserter(MachineInstr &,MachineBasicBlock *) const override;
  SDValue LowerFormalArguments(SDValue, CallingConv::ID, bool,
    const SmallVectorImpl<ISD::InputArg> &, const SDLoc &, SelectionDAG &,
    SmallVectorImpl<SDValue> &) const override;
  bool CanLowerReturn(CallingConv::ID, MachineFunction &, bool,
    const SmallVectorImpl<ISD::OutputArg> &, LLVMContext &, const Type *) const override;
  SDValue LowerReturn(SDValue, CallingConv::ID, bool,
    const SmallVectorImpl<ISD::OutputArg> &, const SmallVectorImpl<SDValue> &,
    const SDLoc &, SelectionDAG &) const override;
  SDValue LowerCall(CallLoweringInfo &, SmallVectorImpl<SDValue> &) const override;
  const char *getTargetNodeName(unsigned) const override;
};

class MCS96Subtarget final : public MCS96GenSubtargetInfo {
  MCS96InstrInfo II;
  MCS96FrameLowering FL;
  MCS96TargetLowering TL;
  SelectionDAGTargetInfo DI;
public:
  MCS96Subtarget(const Triple &, StringRef, StringRef, const TargetMachine &);
  void ParseSubtargetFeatures(StringRef, StringRef, StringRef);
  const MCS96InstrInfo *getInstrInfo() const override { return &II; }
  const MCS96RegisterInfo *getRegisterInfo() const override { return &II.getRegisterInfo(); }
  const MCS96FrameLowering *getFrameLowering() const override { return &FL; }
  const MCS96TargetLowering *getTargetLowering() const override { return &TL; }
  const SelectionDAGTargetInfo *getSelectionDAGInfo() const override { return &DI; }
};

class MCS96TargetMachine final : public CodeGenTargetMachineImpl {
  std::unique_ptr<TargetLoweringObjectFile> Obj;
  MCS96Subtarget Sub;
public:
  MCS96TargetMachine(const Target &, const Triple &, StringRef, StringRef, const TargetOptions &,
    std::optional<Reloc::Model>, std::optional<CodeModel::Model>, CodeGenOptLevel, bool);
  ~MCS96TargetMachine() override;
  MachineFunctionInfo *createMachineFunctionInfo(BumpPtrAllocator &,const Function &,const TargetSubtargetInfo *) const override;
  const MCS96Subtarget *getSubtargetImpl(const Function &) const override { return &Sub; }
  TargetLoweringObjectFile *getObjFileLowering() const override { return Obj.get(); }
  TargetPassConfig *createPassConfig(PassManagerBase &) override;
};
} // namespace llvm
#endif
