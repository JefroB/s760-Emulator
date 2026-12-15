# ABI-v1 startup and interrupt lifecycle

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

`compiler/s760_startup.py` supplies authored startup/table and IRQ generators.
`initialization_sections(modules)` moves initialized bytes and relocation sites
into distinct load sections, retaining each variable's linked RAM run address.
`startup_source` emits linked `(source, destination, size)` copy records and
`(destination, size)` zero records. Empty tables are valid. The normal board
linker checks each load/run section and all physical aliases and reservations.
The startup adapter must place load bytes in readable near storage; implicit
far copies are not supported by this interface (task15 supplies far access).

`coalesce_rows(copies, zeros, address)` merges rows whose linked ranges are
exactly contiguous: for a copy row, both the load range and the run range must
be contiguous. It never bridges a gap, keeps COMDAT duplicate rows in order,
rejects partially overlapping copy rows, and keeps each size at 0xFFFF or less.
`build_fixture(..., compact_startup=True)` uses it (OS Next, task #449). First
placement puts copy destinations together, then zero-filled sections, widest
alignment first. Then it places load images in run-address order. The fixture
links once with empty tables to get the final addresses, then relinks with the
coalesced rows. The build fails if any symbol outside crt0/entry moves between
the two links. Fixtures without the flag keep one row per section and are
byte-identical to builds before this change.

An entry shim runs at disk C000 or experimental native ROM 2080 and jumps into
the final resident fetch window before establishing other selectors. Startup
disables interrupts, establishes all selectors, SP/FP/BP, masks, WSR and pending
state, copies data, clears BSS, installs vectors, calls runtime initialization,
and enters `int s760_main(void)` using the ordinary stack ABI. Normal return
passes its status to `s760_exit`. There are no original OS runtime calls.
IC15-loaded disks still require the identified IC15 boot ROM for loading.

The native example preconditions RAM with two seed-dependent byte sequences,
including initialized run storage, BSS, heap and stack. It then starts twice,
corrupting globals between entries. Both entries copy relocated pointers from
independent load storage, clear zero storage, and reinitialize runtime metadata.
The observer only reads state. ROM examples execute the exact generated EPROM;
disk examples pass through the real IC15 loader and compare every loaded byte.
ROM reset mapping remains a native experimental profile, not physical evidence.

## Memory ownership

All addresses here are hexadecimal. The current adapter owns register/SFR state
below0100, selector/control registers0100..011f, control RAM0120..01ff,
stack1000..1fff, vector/CCR window2000..207f, near data3000..3fff, heap4000..4fff,
and DMA reservationFC000..FFFFF. Allocated code/load sections additionally appear
in the link map. The example's boot counter is0120, inside its control ownership.
Results are normal linked BSS, not host-injected records.

Compiler guards reserve1000..1107 for the canary/emergency region and256 bytes
for IRQ entry/failure. Guarded C stack frames stay at or above1108 and at or
below2000, including outgoing call arguments and alignment. An IRQ consumes66
bytes before a C callback: hardware PC2, PUSHA4, caller-save GP40, BP/FP4 and
selectors16. The wrapper checks space before the remaining pushes, then checks
the declared callback budget and an additional nested-frame/callback budget
before enabling nesting. Insufficient space terminates with reason2. This is
shared stack ownership, not a separate IRQ stack; callbacks also obey compiler
guards. A callback budget is an application obligation covering its call graph,
dynamic allocations and bridge assembly. Observed SP minima are not worst-case
stack proofs. Larger/unbounded handlers require separate analysis and a valid
budget before use.

## IRQ policy

Verified vector addresses are2000+2*level for mask0 levels0..7 and
2030+2*(level-8) for mask1 levels8..14. The initial table sends unconfigured
sources to the terminal unhandled-source path. The generated wrappers support
ADC level1, HSO level3 and software-timer level5. Native acceptance exercises
ADC's unhandled path, software-pending HSO entry, and actual timer1/HSO-generated
level5 events. General peripheral configuration belongs to the BSP tasks.
IC4's special203A arbitration interface is not enabled by this timer profile.

Hardware entry pushes only PC. The wrapper's first instruction is PUSHA, then
it saves every ABI caller-save word, FP/BP and all eight selectors. Entry consumes
the pending bit in the identified CPU model; the wrapper also clears only its
own pending bit before nesting, acknowledging/coalescing arrivals to that point.
Other pending sources survive. It establishes the callback's complete selector
context before calling C, even if the foreground was between selector writes.
It restores the exact saved selectors, registers, masks, WSR and flags in
reverse order, then POPA/RET from resident code. The wrapper and vector targets
must be resident in every declared fetch context. Data0 must stay fixed at0,
and callers may not switch away the wrapper's resident fetch window. Bank APIs
must retain these invariants; arbitrary remapping is not safe.

Nesting is off by default. A wrapper may enable only strictly higher-priority
mask0 sources after saving context and acknowledging its source. Maximum depth
is two. Same/lower-priority nesting configuration is rejected; excess depth is
a terminal reason9. Mask1 remains excluded until the saved incoming state is
restored. Each invocation owns a stack frame; there is no singleton save area.

Allowed ISR work is bounded, nonthrowing computation; integer/soft-float and
memory helpers operating on owned buffers; and the masked fixed-near atomic
operations. Foreground/ISR shared objects require atomic access or exclusion.
No hosted/blocking calls, heap initialization, non-reentrant allocation,
setjmp/longjmp across IRQs, C++ static initialization, exceptions/unwinding or
termination hooks are allowed across this boundary. ISR attempts to use the
language exit interfaces terminate with reason9. C++ boundary enforcement and
full constructor/destructor integration remain tasks17/18.

## Observable lifecycle

`s760_runtime_init` initializes stack/heap and invokes an optional C init hook.
The init hook is called before application entry; the public hooks are seams
for later C++ integration, not a C++ runtime implementation. Normal exit invokes
the fini hook, quick exit invokes only the quick hook, and immediate exit calls
neither. Each disables interrupts and records four16-bit words at
`s760_exit_record`: magic760D, status/reason, kind, IRQ depth. Kinds1/2/3/4 mean
normal/quick/immediate/terminal fault. Unhandled IRQ is reason7, invalid IRQ
lifecycle/depth is9, and IRQ budget failure is2. All stop at the exact linked
`s760_terminal_loop`. Existing abort/runtime faults instead use the separate
DEAD magic and reason in `__s760_failure_*` and their exact failure loop.

Run `python -m compiler.s760_startup_probe --runtime <runtime-build> --work
<fresh-directory> --profile disk --mode irq`. Runtime objects come from
`python -m compiler.s760_runtime_build --work <fresh-runtime-directory>`.
The probe's authored source, image, map, tables, command, input hashes and native
observations remain in that private work directory. Physical qualification,
full C++ initialization/termination and the installed SDK remain separate gates.
