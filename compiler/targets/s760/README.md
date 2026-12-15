# S-760 target contract

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

The [basic BSP contract](bsp-basic.md) defines the versioned C/C++ API,
supported optional controllers, device ownership, bounded waits and authored
native peripheral examples. The [media/audio contract](bsp-media.md) defines
standalone floppy/SCSI, sample DMA, stereo playback and capture ownership/tests.

The [C++17 runtime contract](cxx17-runtime.md) describes the task17 mandatory
library inventory, lifetime/termination ordering, bounded allocation, RTTI and
exception-storage policy. Full unwind and full C++ qualification remain separate.

`target.json` is the versioned development contract, not a claim that the SDK
already implements it. The ABI-v1 and memory contracts have passed their declared spec gates; their explicit resource limits still apply. Full C++17 requires exceptions and RTTI. Optional
C11 omissions are listed separately from unfinished required implementation.

`capabilities.json` connects required capabilities to acceptance gates in
`gates.json`. Buildable, native-qualified and hardware-qualified status are
computed separately from qualification records; pending evidence is never a pass.

```powershell
python compiler/s760_qualify_toolchain.py --gate target-contract --records path/to/record.json
python compiler/s760_qualify_toolchain.py --require cxx17 --records path/to/records.json
python compiler/s760_qualify_toolchain.py --require sdk --level hardware --records path/to/records.json
```

The evaluator returns 0 for a selected passing scope, 1 for invalid input or a
failed gate, and 2 for pending/blocked evidence. Missing required capabilities
include their next action. It never invokes a host compiler or changes target
profiles to make a gate pass. This is the initial evidence evaluator; the full
compile/run acceptance driver is delivered in later milestones.

Capability selection defaults to the buildable level; `--level native` and
`--level hardware` select the broader acceptance scope. The report always shows
all three levels independently.

Qualification records use `qualification-record.schema.json`. The standard-library
validator implements the schema keywords used by that file, avoiding a new SDK
dependency. Records bind relevant input and evidence files to SHA-256 hashes.
Host test gates additionally compare the reported counts and required test cases
with the identified JUnit XML. Native/physical gates require their own observer
evidence and cannot be closed by host test records. When a gate declares automated
tests, its identified JUnit report must also match the claimed counts and required
case IDs, regardless of evidence layer. Function-family IDs may match parameterized
cases; exact parameter IDs remain available for required boundaries.

Each gate specifies required input paths, expected evidence layer, required
features, accepted build modes and prerequisites. Changing a relevant file makes
old evidence stale. A newer record supersedes an older record for the same gate;
future-dated records and ambiguous equal-timestamp records are rejected.

Logs and local firmware-derived artifacts belong in ignored private work space.
Only metadata/hashes and project-authored source belong in the distributable
contract. Original ROM/OS files are never output destinations.


The [ISA inventory and audit](isa-audit.md) now has independent Intel-derived
instruction forms and vectors. Host encoding checks do not close the native
`isa-audit` gate by themselves. The completed task 2 record combines independent
vectors/decoder checks, bounded native execution across all permitted source forms,
and board-correct CCR/VPP/reset/checkpoint checks. Physical acceptance remains later.
Replay `evidence/ccr-board-20261021-qualification.json` for the current scope. `isa-manifest.json` is part of the assembler target's
identified inputs; changing it invalidates existing host-baseline evidence.


The [authored expression dialect](assembly-expressions.md) describes task3's AST,
scope and binding rules, independent typed fixups, final operand validation and
explicit-width policy. New consumers iterate `EncodedInstruction.fixups`; the
single-site triple remains a compatibility view. Read the qualification record
for current acceptance; the unchanged legacy export path remains separate.


Source-first v3 and the canonical [S76O v1 object format](assembly-objects.md)
add bounded macro/conditional expansion, wide/string data, BSS reservations,
compiler/debug/unwind metadata and strict identity-bound ingestion. COMDAT
membership is preserved; archive extraction/selection is task5. Object publication
validates before atomically replacing a `.s76o` destination.
