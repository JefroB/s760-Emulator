# Calls, assembly bridges and unwind ABI v1

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

The normative rules are `abi-v1.json` and `layout-v1.json`. Revision1 is a new
C/C++/assembly convention, unrelated to Roland's private callable interfaces.
Objects bearing the old draft identity must be rebuilt; relabelling is invalid.
The compiler verifies its binary/source identity, contract/layout hashes and
`__S760_ABI_VERSION__`. Its S76O producer is `s760-clang-20.1.8-mcs96/abi1`.

## Calls and frames

The stack grows downward and remains two-byte aligned. At a normal entry SP
points to the return PC; argument0 is atSP+2. The prologue pushes FP6E, then sets
FP=SP, so fixed arguments are atFP+4. Each scalar is divided into little-endian
16-bit words in consecutive two-byte slots. Narrow fixed arguments are extended
as declared; variadic arguments use C/C++ default promotions. The first argument
occupies the lowest stack address; the caller reclaims all outgoing slots.

Scalar results up to64 bits occupy words20/22/24/26, low word first. Floating
results carry their IEEE bit representations in the same registers. A record
result uses a hidden first near pointer to caller-provided aligned storage;
there is no result-register promise for that return.

Every aggregate argument occupies one near-pointer slot. The caller owns a
separate copy with the type's required alignment; the callee may modify that
copy. This rule also applies to variadic aggregates and member-function-pointer
values, and matches the pinned frontend's generic va_arg indirection. Nontrivial
C++ caller-created temporaries use the selected Itanium lifetime conventions.
The compiler must not pass an aggregate's original mutable source in place of
its copy. Independent assembly probes deliberately mutate parameter copies and
verify the originals remain intact. `va_list` is a near char cursor; va_start
points after the fixed slots, va_copy copies the cursor and va_end is a no-op.

General bytes20..27 and40..5F are caller-saved. BP6C and FP6E are preserved. SP18,
the zero/SFR range and all unallocated registers are reserved; an assembly bridge
preserves every non-caller-saved register it touches. Arithmetic flags are volatile,
but interrupt-enable bit0200, interrupt masks, window state and all eight selectors
are preserved across ordinary calls. All pointer-callable entries are even and
resident in every declared ABI fetch context; use FUNC16, not a generic data word,
for a code pointer. Direct instruction targets need not satisfy that pointer tag
constraint. The linker rejects incompatible ABI objects and odd canonical entries.

A fixed frame requiring alignment greater than two saves BP atFP-2, rounds its
new BP downward to the requested alignment and addresses locals relative to BP.
Fixed incoming arguments still use FP. The epilogue restores BP fromFP-2, SP fromFP
and then FP. Frame reservation includes object alignment; unsupported dynamic or
oversized frames fail rather than advertising a valid frame. General dynamic
allocation/large-frame optimization remains11.x.

C names retain their source spelling; C++ uses the pinned frontend's Itanium
mangling and object model. Vtable slots and offset-to-top entries are two bytes.
Member pointers carry canonical entries/virtual offsets and signed this adjustment;
the native probes include virtual dispatch and a nonzero multiple-inheritance
adjustment. Production RTTI, initialization guards, destructors and complete C++
acceptance remain16?18 even though their ABI representations are defined here.

## Writing an assembly bridge

`bridge.inc` provides local register and slot constants. Declare a public function
with `.align 2`, `.global name` and `.type name,function`. Read argument0 at2[SP]
for a frameless routine. Preserve BP/FP/SP, nonvolatile register bytes, masks and
selectors; use only caller-saved registers as scratch unless explicitly saving
others. A by-value aggregate slot contains its copy pointer. A variadic aggregate
has exactly that representation. A hidden aggregate-result pointer is argument0.

Use `.funcaddr name` for callable pointers; the layout must mark the section as
stable callable and prove residency in all declared contexts. An indirect native
call uses LCALL to a resident dispatch instruction followed by BR through the
register, ensuring hardware creates a valid code-space return address. Do not
push a data-space immediate as a synthetic code return address.

Source files/lines use canonical `.file`/`.loc`. CFI register numbers are hardware
byte addresses. CFA isSP+2 at entry andFP+4 after the normal prologue; saved FP is
CFA-4 and saved BP (when present) CFA-6. Every machine-block entry with an active
frame reinstates those rules, independent of earlier printed return paths.

Link exactly one runtime identity anchor from `compiler/rt/abi-v1.asm` (or a real
runtime exporting the same absolute revision). Every compiled object retains a
reference to `__s760_runtime_abi_v1`; the linker requires its absolute value1.
A draft/v2 runtime, absent anchor or wrong revision is rejected before image output.
The anchor alone is not a C/C++ runtime library. Assembly-only image reconstruction
continues without a language-runtime dependency.

## IRQ boundary

The native MCS-96 entry model pushes only the interrupted PC. It does not supply
a complete C frame or automatically preserve the selector state. An IRQ wrapper's
first instruction is PUSHA: save PSW plus WSR/INT_MASK1 and mask interrupts. It then
saves word registers20/22/24/26 and40..5E, BP6C, FP6E, and selectors0100..010E.
That is64 software bytes plus the hardware PC's2 bytes. It acknowledges its source
and calls only nonthrowing ISR-safe code on a fixed near stack with an explicitly
reserved worst-case nesting budget. It must not remap the stack's data selector.

Restore in reverse order and finish with POPA then RET from resident code. Nesting
is disabled until the complete context is saved and acknowledged; opt-in nesting
requires an explicit bounded callback budget and the depth-two policy. No blocking
calls, non-reentrant allocation, local-static initialization or exception transfer
may cross an IRQ boundary. The implementation and memory/ISR contract are in
`compiler/targets/s760/startup-and-irq.md`; physical parity is task25. The rules
here follow the identified native take_interrupt/kb_push_flags implementation and
prior instruction qualification, not a newly claimed physical measurement.

## SJLJ boundary

LLVM's36-byte function context retains previous-frame, call-site, exception data,
personality/LSDA and five near jump-buffer words. The target words are FP at26,
dispatch at28, SP at30, BP at32 and extension pointer at34. A24-byte resident
extension records revision/size, eight selectors, IRQ depth and flags. The resident
runtime restores selectors, SP, FP and BP before branching to the handler dispatch.
The target LSDA has magic9601/version1; all call-site/action/type records survive
canonical object transport. This is a target LSDA, not GNU binary compatibility.

Personality calls use the Itanium-shaped C interface: 16-bit version,16-bit action
flags,64-bit exception class, near UnwindException pointer and near opaque context.
The16-bit reason code uses the standard0..8 values. The unwind header is14 bytes:
exception class8, cleanup pointer2 and two private words. The target runtime
implements two-phase typed search/cleanup, adjusted catch parameters, primary
ownership and independent dependent transports for bare/exception_ptr rethrow.
Each registered frame has an owned selector/mask/cursor sidecar. Resident transfer
excludes IRQs while restoring that state, then restores SP/FP/BP and branches
to the raw dispatch. Exception allocation, registration and propagation in an
ISR fail with fault10; exceptions may not cross an interrupt boundary.

The earlier feasibility-only unsigned/catch-all spike remains historical;
it does not qualify the full runtime. See [C++ exceptions](../cxx17-unwind.md)
for resource limits, metadata validation, termination choices and native tests.
