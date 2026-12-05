add_llvm_component_group(MCS96)
set(LLVM_TARGET_DEFINITIONS MCS96.td)
tablegen(LLVM MCS96GenInstrInfo.inc -gen-instr-info)
tablegen(LLVM MCS96GenRegisterInfo.inc -gen-register-info)
tablegen(LLVM MCS96GenSubtargetInfo.inc -gen-subtarget)
tablegen(LLVM MCS96GenDAGISel.inc -gen-dag-isel)
tablegen(LLVM MCS96GenCallingConv.inc -gen-callingconv)
add_public_tablegen_target(MCS96CommonTableGen)
add_llvm_target(MCS96CodeGen
  MCS96AsmPrinter.cpp
  LINK_COMPONENTS AsmPrinter CodeGen CodeGenTypes Core MC SelectionDAG Support Target TargetParser
  ADD_TO_COMPONENT MCS96)
