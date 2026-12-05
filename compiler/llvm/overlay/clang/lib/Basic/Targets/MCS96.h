//===-- MCS96.h - S-760 prototype Clang target --------------------*- C++ -*-===//
// Adapted target type declarations from LLVM20.1.8 MSP430.h. That file is
// Apache-2.0 WITH LLVM-exception; preserve the upstream license notices.
// The calling convention and instruction set are not the MSP430 ABI/ISA.
#ifndef LLVM_CLANG_LIB_BASIC_TARGETS_MCS96_H
#define LLVM_CLANG_LIB_BASIC_TARGETS_MCS96_H

#include "clang/Basic/MacroBuilder.h"
#include "clang/Basic/TargetInfo.h"
#include "clang/Basic/TargetOptions.h"
#include "llvm/ADT/APFloat.h"
#include "llvm/TargetParser/Triple.h"

namespace clang::targets {
class LLVM_LIBRARY_VISIBILITY MCS96TargetInfo final : public TargetInfo {
public:
  MCS96TargetInfo(const llvm::Triple &T, const TargetOptions &) : TargetInfo(T) {
    // The freestanding board has one C execution context. TLS objects retain
    // distinct storage duration/linkage but use its single fixed-near instance.
    TLSSupported = true;
    IntWidth = IntAlign = ShortWidth = ShortAlign = 16;
    LongWidth = FloatWidth = 32;
    LongLongWidth = DoubleWidth = LongDoubleWidth = 64;
    LongAlign = LongLongAlign = FloatAlign = DoubleAlign = LongDoubleAlign = 16;
    PointerWidth = PointerAlign = SuitableAlign = 16;
    SizeType = UnsignedInt;
    IntPtrType = PtrDiffType = SigAtomicType = WCharType = WIntType = SignedInt;
    IntMaxType = SignedLongLong;
    Char16Type = UnsignedShort; // Same C type as the sysroot's uint_least16_t.
    Char32Type = UnsignedLong;
    LongDoubleFormat = &llvm::APFloat::IEEEdouble();
    MaxAtomicPromoteWidth = 0; // Masked helper sequences are never lock-free.
    MaxAtomicInlineWidth = 0;
    resetDataLayout("e-m:e-p:16:16-i16:16-i32:16-i64:16-f32:16-f64:16-a:8-n8:16-S16");
  }

  void getTargetDefines(const LangOptions &, MacroBuilder &Builder) const override {
    Builder.defineMacro("__MCS96__");
    Builder.defineMacro("__S80C196KB__");
    Builder.defineMacro("__S760__");
    Builder.defineMacro("__S760_ABI_VERSION__", "1");
    Builder.defineMacro("__S760_COMPILER_PROTOTYPE__", "1");
  }
  bool hasFeature(llvm::StringRef Feature) const override {
    return Feature == "mcs96" || Feature == "s80c196kb";
  }
  bool isValidCPUName(llvm::StringRef CPU) const override {
    return CPU.empty() || CPU == "generic" || CPU == "s80c196kb";
  }
  bool setCPU(const std::string &CPU) override { return isValidCPUName(CPU); }
  void fillValidCPUList(llvm::SmallVectorImpl<llvm::StringRef> &Values) const override {
    Values.push_back("s80c196kb");
  }
  bool allowsLargerPreferedTypeAlignment() const override { return false; }
  llvm::ArrayRef<Builtin::Info> getTargetBuiltins() const override { return {}; }
  llvm::ArrayRef<const char *> getGCCRegNames() const override {
    static const char *const Registers[] = {
      "r20", "r22", "r24", "r26", "r40", "r42", "r44", "r46",
      "r48", "r4a", "r4c", "r4e", "r50", "r52", "r54", "r56",
      "r58", "r5a", "r5c", "r5e", "sp", "fp"
    };
    return Registers;
  }
  llvm::ArrayRef<GCCRegAlias> getGCCRegAliases() const override { return {}; }
  bool validateAsmConstraint(const char *&, ConstraintInfo &) const override {
    return false; // Target inline-asm constraints require backend qualification.
  }
  std::string_view getClobbers() const override { return ""; }
  BuiltinVaListKind getBuiltinVaListKind() const override {
    return CharPtrBuiltinVaList;
  }
  int getEHDataRegisterNumber(unsigned RegNo) const override {
    return RegNo < 2 ? 0x20 + 2 * RegNo : -1;
  }
};
} // namespace clang::targets
#endif
