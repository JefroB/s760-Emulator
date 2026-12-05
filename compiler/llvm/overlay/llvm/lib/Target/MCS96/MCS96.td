// S-760 prototype instruction/register descriptions. No byte encoder here.
include "llvm/Target/Target.td"
def sub_lo : SubRegIndex<8>;
class ByteReg<int E,string N> : Register<N> { let Namespace="MCS96"; let HWEncoding=E; }
class WordReg<int E,string N,Register L> : RegisterWithSubRegs<N,[L]> {
 let Namespace="MCS96"; let HWEncoding=E; let SubRegIndices=[sub_lo];
}
def RZL : ByteReg<0,"r00l">;
def RZ : WordReg<0,"r00",RZL>;
def SPL : ByteReg<24,"r18l">;
def SP : WordReg<24,"r18",SPL>;
def R20L : ByteReg<32,"r20l">;
def R20 : WordReg<32,"r20",R20L>;
def R22L : ByteReg<34,"r22l">;
def R22 : WordReg<34,"r22",R22L>;
def R24L : ByteReg<36,"r24l">;
def R24 : WordReg<36,"r24",R24L>;
def R26L : ByteReg<38,"r26l">;
def R26 : WordReg<38,"r26",R26L>;
def R40L : ByteReg<64,"r40l">;
def R40 : WordReg<64,"r40",R40L>;
def R42L : ByteReg<66,"r42l">;
def R42 : WordReg<66,"r42",R42L>;
def R44L : ByteReg<68,"r44l">;
def R44 : WordReg<68,"r44",R44L>;
def R46L : ByteReg<70,"r46l">;
def R46 : WordReg<70,"r46",R46L>;
def R48L : ByteReg<72,"r48l">;
def R48 : WordReg<72,"r48",R48L>;
def R4AL : ByteReg<74,"r4al">;
def R4A : WordReg<74,"r4a",R4AL>;
def R4CL : ByteReg<76,"r4cl">;
def R4C : WordReg<76,"r4c",R4CL>;
def R4EL : ByteReg<78,"r4el">;
def R4E : WordReg<78,"r4e",R4EL>;
def R50L : ByteReg<80,"r50l">;
def R50 : WordReg<80,"r50",R50L>;
def R52L : ByteReg<82,"r52l">;
def R52 : WordReg<82,"r52",R52L>;
def R54L : ByteReg<84,"r54l">;
def R54 : WordReg<84,"r54",R54L>;
def R56L : ByteReg<86,"r56l">;
def R56 : WordReg<86,"r56",R56L>;
def R58L : ByteReg<88,"r58l">;
def R58 : WordReg<88,"r58",R58L>;
def R5AL : ByteReg<90,"r5al">;
def R5A : WordReg<90,"r5a",R5AL>;
def R5CL : ByteReg<92,"r5cl">;
def R5C : WordReg<92,"r5c",R5CL>;
def R5EL : ByteReg<94,"r5el">;
def R5E : WordReg<94,"r5e",R5EL>;
def BPL : ByteReg<108,"r6cl">;
def BP : WordReg<108,"r6c",BPL>;
def FPL : ByteReg<110,"r6el">;
def FP : WordReg<110,"r6e",FPL>;
def FLAGS : Register<"flags"> {let Namespace="MCS96";}
def GR16 : RegisterClass<"MCS96",[i16],16,(add R20,R22,R24,R26,R40,R42,R44,R46,R48,R4A,R4C,R4E,R50,R52,R54,R56,R58,R5A,R5C,R5E,RZ,SP,BP,FP)>;
def GR8 : RegisterClass<"MCS96",[i8],8,(add R20L,R22L,R24L,R26L,R40L,R42L,R44L,R46L,R48L,R4AL,R4CL,R4EL,R50L,R52L,R54L,R56L,R58L,R5AL,R5CL,R5EL,RZL,SPL,BPL,FPL)>;
def CSR_FP : CalleeSavedRegs<(add FP,BP,SP,RZ)>;
def RetCC_MCS96 : CallingConv<[
 CCIfType<[i8],CCPromoteToType<i16>>,
 CCIfType<[i16],CCAssignToReg<[R20,R22,R24,R26]>>
]>;
def CC_MCS96 : CallingConv<[
 CCIfByVal<CCCustom<"CC_MCS96_ByVal">>,
 CCIfType<[i8],CCPromoteToType<i16>>,
 CCIfType<[i16],CCAssignToStack<2,2>>
]>;
def SDTWrap : SDTypeProfile<1,1,[SDTCisSameAs<0,1>,SDTCisPtrTy<0>]>;
def SDTCmp : SDTypeProfile<0,2,[SDTCisSameAs<0,1>]>;
def SDTBranch : SDTypeProfile<0,2,[SDTCisVT<0,OtherVT>,SDTCisVT<1,i8>]>;
def Ret : SDNode<"MCS96ISD::RET",SDTNone,[SDNPHasChain,SDNPOptInGlue,SDNPVariadic]>;
def Call : SDNode<"MCS96ISD::CALL",SDTypeProfile<0,-1,[SDTCisVT<0,iPTR>]>,[SDNPHasChain,SDNPOutGlue,SDNPOptInGlue,SDNPVariadic]>;
def Wrap : SDNode<"MCS96ISD::WRAP",SDTWrap>;
def Compare : SDNode<"MCS96ISD::CMP",SDTCmp,[SDNPOutGlue]>;
def Branch : SDNode<"MCS96ISD::BR_CC",SDTBranch,[SDNPHasChain,SDNPInGlue]>;
def CallStart : SDNode<"ISD::CALLSEQ_START",SDCallSeqStart<[SDTCisVT<0,i16>,SDTCisVT<1,i16>]>,[SDNPHasChain,SDNPOutGlue]>;
def CallEnd : SDNode<"ISD::CALLSEQ_END",SDCallSeqEnd<[SDTCisVT<0,i16>,SDTCisVT<1,i16>]>,[SDNPHasChain,SDNPOptInGlue,SDNPOutGlue]>;
def Addr : ComplexPattern<iPTR,2,"SelectAddr",[],[]>;
def mem : Operand<iPTR> {let MIOperandInfo=(ops GR16,i16imm);}
def branchdest : Operand<OtherVT>;
class I<dag O,dag N,list<dag> P=[]> : Instruction {
 let Namespace="MCS96";let OutOperandList=O;let InOperandList=N;let Pattern=P;
 let AsmString="";let Size=8;let hasSideEffects=0;let mayLoad=0;let mayStore=0;
}
let mayLoad=1 in def MOVFUNC : I<(outs GR16:$dst),(ins i16imm:$symbol)>;
let hasSideEffects=1,mayLoad=1,mayStore=1,Defs=[R20,FLAGS] in def SJSETUP : I<(outs),(ins mem:$context)>;
def MOV16rr : I<(outs GR16:$dst),(ins GR16:$src)>;
def MOV8rr : I<(outs GR8:$dst),(ins GR8:$src)>;
def MOV16ri : I<(outs GR16:$dst),(ins i16imm:$value),[(set GR16:$dst,imm:$value)]>;
def MOV8ri : I<(outs GR8:$dst),(ins i8imm:$value),[(set GR8:$dst,imm:$value)]>;
def : Pat<(Wrap tglobaladdr:$x),(MOV16ri tglobaladdr:$x)>;
def : Pat<(Wrap texternalsym:$x),(MOV16ri texternalsym:$x)>;
def : Pat<(trunc GR16:$x),(EXTRACT_SUBREG GR16:$x,sub_lo)>;
def ZEXT : I<(outs GR16:$dst),(ins GR8:$src),[(set GR16:$dst,(zext GR8:$src))]>;
def AEXT : I<(outs GR16:$dst),(ins GR8:$src),[(set GR16:$dst,(anyext GR8:$src))]>;
def SEXT : I<(outs GR16:$dst),(ins GR8:$src),[(set GR16:$dst,(sext GR8:$src))]>;
let mayLoad=1 in {
 def LOAD16 : I<(outs GR16:$dst),(ins mem:$addr),[(set GR16:$dst,(load Addr:$addr))]>;
 def LOAD8 : I<(outs GR8:$dst),(ins mem:$addr),[(set GR8:$dst,(load Addr:$addr))]>;
 def LOADZX : I<(outs GR16:$dst),(ins mem:$addr),[(set GR16:$dst,(zextloadi8 Addr:$addr))]>;
 def LOADSX : I<(outs GR16:$dst),(ins mem:$addr),[(set GR16:$dst,(sextloadi8 Addr:$addr))]>;
}
let mayStore=1 in {
 def STORE16 : I<(outs),(ins GR16:$src,mem:$addr),[(store GR16:$src,Addr:$addr)]>;
 def STORE8 : I<(outs),(ins GR8:$src,mem:$addr),[(store GR8:$src,Addr:$addr)]>;
}
let Defs=[FLAGS],Constraints="$dst = $lhs" in def ADD8rr : I<(outs GR8:$dst),(ins GR8:$lhs,GR8:$rhs),[(set GR8:$dst,(add GR8:$lhs,GR8:$rhs))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SUB8rr : I<(outs GR8:$dst),(ins GR8:$lhs,GR8:$rhs),[(set GR8:$dst,(sub GR8:$lhs,GR8:$rhs))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def AND8rr : I<(outs GR8:$dst),(ins GR8:$lhs,GR8:$rhs),[(set GR8:$dst,(and GR8:$lhs,GR8:$rhs))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def OR8rr : I<(outs GR8:$dst),(ins GR8:$lhs,GR8:$rhs),[(set GR8:$dst,(or GR8:$lhs,GR8:$rhs))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def XOR8rr : I<(outs GR8:$dst),(ins GR8:$lhs,GR8:$rhs),[(set GR8:$dst,(xor GR8:$lhs,GR8:$rhs))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SHL8ri : I<(outs GR8:$dst),(ins GR8:$lhs,i16imm:$count),[(set GR8:$dst,(shl GR8:$lhs,(i16 imm:$count)))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SHR8ri : I<(outs GR8:$dst),(ins GR8:$lhs,i16imm:$count),[(set GR8:$dst,(srl GR8:$lhs,(i16 imm:$count)))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SHRA8ri : I<(outs GR8:$dst),(ins GR8:$lhs,i16imm:$count),[(set GR8:$dst,(sra GR8:$lhs,(i16 imm:$count)))]>;
let Defs=[FLAGS] in def CMP8 : I<(outs),(ins GR8:$lhs,GR8:$rhs),[(Compare GR8:$lhs,GR8:$rhs)]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def ADD16rr : I<(outs GR16:$dst),(ins GR16:$lhs,GR16:$rhs),[(set GR16:$dst,(add GR16:$lhs,GR16:$rhs))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SUB16rr : I<(outs GR16:$dst),(ins GR16:$lhs,GR16:$rhs),[(set GR16:$dst,(sub GR16:$lhs,GR16:$rhs))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def AND16rr : I<(outs GR16:$dst),(ins GR16:$lhs,GR16:$rhs),[(set GR16:$dst,(and GR16:$lhs,GR16:$rhs))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def OR16rr : I<(outs GR16:$dst),(ins GR16:$lhs,GR16:$rhs),[(set GR16:$dst,(or GR16:$lhs,GR16:$rhs))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def XOR16rr : I<(outs GR16:$dst),(ins GR16:$lhs,GR16:$rhs),[(set GR16:$dst,(xor GR16:$lhs,GR16:$rhs))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SHL16ri : I<(outs GR16:$dst),(ins GR16:$lhs,i16imm:$count),[(set GR16:$dst,(shl GR16:$lhs,(i16 imm:$count)))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SHR16ri : I<(outs GR16:$dst),(ins GR16:$lhs,i16imm:$count),[(set GR16:$dst,(srl GR16:$lhs,(i16 imm:$count)))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SHRA16ri : I<(outs GR16:$dst),(ins GR16:$lhs,i16imm:$count),[(set GR16:$dst,(sra GR16:$lhs,(i16 imm:$count)))]>;
let Defs=[FLAGS] in def CMP16 : I<(outs),(ins GR16:$lhs,GR16:$rhs),[(Compare GR16:$lhs,GR16:$rhs)]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def ADD8ri : I<(outs GR8:$dst),(ins GR8:$lhs,i8imm:$rhs),[(set GR8:$dst,(add GR8:$lhs,(i8 imm:$rhs)))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SUB8ri : I<(outs GR8:$dst),(ins GR8:$lhs,i8imm:$rhs),[(set GR8:$dst,(sub GR8:$lhs,(i8 imm:$rhs)))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def AND8ri : I<(outs GR8:$dst),(ins GR8:$lhs,i8imm:$rhs),[(set GR8:$dst,(and GR8:$lhs,(i8 imm:$rhs)))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def OR8ri : I<(outs GR8:$dst),(ins GR8:$lhs,i8imm:$rhs),[(set GR8:$dst,(or GR8:$lhs,(i8 imm:$rhs)))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def XOR8ri : I<(outs GR8:$dst),(ins GR8:$lhs,i8imm:$rhs),[(set GR8:$dst,(xor GR8:$lhs,(i8 imm:$rhs)))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def ADD16ri : I<(outs GR16:$dst),(ins GR16:$lhs,i16imm:$rhs),[(set GR16:$dst,(add GR16:$lhs,(i16 imm:$rhs)))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SUB16ri : I<(outs GR16:$dst),(ins GR16:$lhs,i16imm:$rhs),[(set GR16:$dst,(sub GR16:$lhs,(i16 imm:$rhs)))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def AND16ri : I<(outs GR16:$dst),(ins GR16:$lhs,i16imm:$rhs),[(set GR16:$dst,(and GR16:$lhs,(i16 imm:$rhs)))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def OR16ri : I<(outs GR16:$dst),(ins GR16:$lhs,i16imm:$rhs),[(set GR16:$dst,(or GR16:$lhs,(i16 imm:$rhs)))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def XOR16ri : I<(outs GR16:$dst),(ins GR16:$lhs,i16imm:$rhs),[(set GR16:$dst,(xor GR16:$lhs,(i16 imm:$rhs)))]>;
let isBranch=1,isTerminator=1,isBarrier=1 in def JMP : I<(outs),(ins branchdest:$dst),[(br bb:$dst)]>;
let isBranch=1,isTerminator=1,Uses=[FLAGS] in def BCC : I<(outs),(ins branchdest:$dst,i8imm:$cc),[(Branch bb:$dst,imm:$cc)]>;
let isReturn=1,isTerminator=1,isBarrier=1,Uses=[SP] in def RET : I<(outs),(ins),[(Ret)]>;
let isCall=1,hasSideEffects=1,Uses=[SP],Defs=[FLAGS] in {
 def CALLi : I<(outs),(ins i16imm:$target),[(Call imm:$target)]>;
 def CALLr : I<(outs),(ins GR16:$target),[(Call GR16:$target)]>;
}
def : Pat<(Call tglobaladdr:$target),(CALLi tglobaladdr:$target)>;
def : Pat<(Call texternalsym:$target),(CALLi texternalsym:$target)>;
let isPseudo=1,Defs=[SP],Uses=[SP] in {
 def ADJDOWN : I<(outs),(ins i16imm:$a,i16imm:$b),[(CallStart timm:$a,timm:$b)]>;
 def ADJUP : I<(outs),(ins i16imm:$a,i16imm:$b),[(CallEnd timm:$a,timm:$b)]>;

}
let isPseudo=1,Defs=[FLAGS] in def LEA : I<(outs GR16:$dst),(ins mem:$addr)>;
let Defs=[SP],Uses=[SP],mayStore=1 in def PUSH : I<(outs),(ins GR16:$src)>;
let Defs=[SP],Uses=[SP],mayLoad=1 in def POP : I<(outs GR16:$dst),(ins)>;
def MCS96InstrInfo : InstrInfo;
def MCS96 : Target {let InstructionSet=MCS96InstrInfo;}
def : Processor<"generic",NoItineraries,[]>;
def : Processor<"s80c196kb",NoItineraries,[]>;

// Selects become explicit CFG/PHI diamonds before register allocation.
def SDTMCS96Select : SDTypeProfile<1,3,[SDTCisSameAs<0,1>,SDTCisSameAs<0,2>,SDTCisVT<3,i8>]>;
def SelectCC : SDNode<"MCS96ISD::SELECT_CC",SDTMCS96Select,[SDNPInGlue]>;
let usesCustomInserter=1,Uses=[FLAGS] in {
 def SELECT8 : I<(outs GR8:$dst),(ins GR8:$yes,GR8:$no,i8imm:$cc),[(set GR8:$dst,(SelectCC GR8:$yes,GR8:$no,imm:$cc))]>;
 def SELECT16 : I<(outs GR16:$dst),(ins GR16:$yes,GR16:$no,i8imm:$cc),[(set GR16:$dst,(SelectCC GR16:$yes,GR16:$no,imm:$cc))]>;
}
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SHL8rr : I<(outs GR8:$dst),(ins GR8:$lhs,GR16:$count),[(set GR8:$dst,(shl GR8:$lhs,GR16:$count))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SHR8rr : I<(outs GR8:$dst),(ins GR8:$lhs,GR16:$count),[(set GR8:$dst,(srl GR8:$lhs,GR16:$count))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SHRA8rr : I<(outs GR8:$dst),(ins GR8:$lhs,GR16:$count),[(set GR8:$dst,(sra GR8:$lhs,GR16:$count))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SHL16rr : I<(outs GR16:$dst),(ins GR16:$lhs,GR16:$count),[(set GR16:$dst,(shl GR16:$lhs,GR16:$count))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SHR16rr : I<(outs GR16:$dst),(ins GR16:$lhs,GR16:$count),[(set GR16:$dst,(srl GR16:$lhs,GR16:$count))]>;
let Defs=[FLAGS],Constraints="$dst = $lhs" in def SHRA16rr : I<(outs GR16:$dst),(ins GR16:$lhs,GR16:$count),[(set GR16:$dst,(sra GR16:$lhs,GR16:$count))]>;

// In-order uncached CPU: fences constrain compiler/scheduler memory motion.
def Fence : SDNode<"MCS96ISD::FENCE",SDTNone,[SDNPHasChain,SDNPMayLoad,SDNPMayStore,SDNPSideEffect]>;
let hasSideEffects=1,mayLoad=1,mayStore=1 in def FENCE : I<(outs),(ins),[(Fence)]>;

def : Pat<(sext_inreg GR16:$x,i8),(SEXT (EXTRACT_SUBREG GR16:$x,sub_lo))>;

// Choosing zero for unconstrained high bits is a valid any-extending load.
def : Pat<(i16 (extloadi8 Addr:$addr)),(LOADZX Addr:$addr)>;

// Dynamic allocation checks subtraction/near bounds before changing SP.
def StackAlloc : SDNode<"MCS96ISD::STACKALLOC",SDTypeProfile<1,3,[SDTCisVT<0,i16>,SDTCisVT<1,i16>,SDTCisVT<2,i16>,SDTCisVT<3,i16>]>,[SDNPHasChain]>;
def StackSet : SDNode<"MCS96ISD::STACKSET",SDTBrind,[SDNPHasChain]>;
let hasSideEffects=1,Defs=[SP,FLAGS],Uses=[SP],Constraints="@earlyclobber $dst" in
def STACKALLOC : I<(outs GR16:$dst),(ins GR16:$size,i16imm:$align,GR16:$raw),[(set GR16:$dst,(StackAlloc GR16:$size,timm:$align,GR16:$raw))]>;
let hasSideEffects=1,Defs=[SP,FLAGS] in
def STACKSET : I<(outs),(ins GR16:$src),[(StackSet GR16:$src)]>;
