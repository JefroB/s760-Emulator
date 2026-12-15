# Native qualification workflow

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

Run from the repository root with the pinned compiler dependencies, native MAME
executable and private firmware prerequisites provisioned. The complete suite
also includes the application's local MIDI/socket regressions. Use a new work
directory for each attempt:

```powershell
python -m compiler.s760_acceptance --work temp/work/my-native-qualification
```

This acceptance command runs the full repository suite in private scratch. It
records `matrix.json`, `frozen-inputs.json`, `command.json`, `repository.xml`,
`exit.json` and the suite-level `acceptance.json`. An ordinary pytest exit0 with
required skips or xfails cannot qualify. Missing mandatory cases and changed
input hashes also prevent acceptance. A failed native oracle or evidence audit
makes the overall command fail even if pytest has completed successfully.

After the suite passes, the audit validates native C++ lifetime/unwind records,
all four optimization modes, mixed-unit modes, BSP/device negative controls,
media byte/PCM observations, bank-aware traces and clean installed SDK examples.
It publishes `native-qualification-WORKNAME-{repository.xml,observations.json,
qualification.json,gates.json}` under `compiler/targets/s760/evidence/`.
Only the final gate report establishes combined host/native qualification.

Read that report alongside its exact input identities. Historical reports do
not qualify changed compiler, runtime, native source or executable inputs.
Rebuild affected native binaries before rerunning when their source changes.
Do not replace original firmware or copy it into SDK distributions.

Physical S-760 qualification remains a separate gate. Emulator acceptance does
not establish physical timing, ASIC or analog behavior. Hardware follow-up must
cover cold boot and all language/IRQ/banking examples, LCD/CRT, mouse/GB-6 inputs,
MIDI/timer, floppy/SCSI writes, sample-memory DMA, stereo playback and sampling,
with identified board/ROM/memory configuration and genuine captures. See task25.

The legacy direct compatibility builder still has BUG-255's multi-file output
publication limitation. Use the generation-based project driver or fresh example
work directories; this qualification does not represent that legacy issue as fixed.
