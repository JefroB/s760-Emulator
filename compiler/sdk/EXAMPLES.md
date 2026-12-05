# Installed examples and templates

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

Use CPython 3.13 x64. All commands work outside the repository and use only the
extracted SDK, the separately built SDK libraries, and the explicitly named
native executable and private IC15 ROM. No original OS disk is used. Keep all
outputs outside the installation. See `examples/assembly/README.md` for the
assembly/display project and its independent result/pixel oracle.

First build the libraries into a new directory:

```powershell
python -I -S D:/SDK/installed/compiler/sdk/build_libraries.py --output D:/projects/libraries
```

Build and run every other supplied example with fresh work directories:

```powershell
$cases = 'c-packets','c-irq','cxx-headers','cxx-comdat','mixed-banked','bsp-mouse','bsp-gb6','media-9','media-18','wave-sdk'
foreach ($case in $cases) {
    python -I -S D:/SDK/installed/compiler/sdk/run_example.py $case --work "D:/projects/runs/$case" --runtime D:/projects/libraries/c --cxx-runtime D:/projects/libraries/cxx --mame D:/native/mames760.exe --rom D:/private/Roland_S-760_v1.11.BIN
    if ($LASTEXITCODE -ne 0) { throw "Example failed: $case" }
}
```

| Case | Template directory under the SDK | Independent expected observations |
|---|---|---|
| c-packets | compiler/examples/c_native/packets | Four translation/assembly units; packet/ABI/64-bit arithmetic results computed by `expected_packets` in `s760_c_probe.py`; exact volatile byte/word bus sequence, including 0x11, 0x3456, 0x33, 0xcba9 |
| c-irq | generated `program.c` and startup assembly in its work directory | Nested IRQ depths 1/2, 80 foreground division witnesses, atomic total `80 + 3 * high_count`, restored register/selector/PSW witnesses; see `assert_startup` |
| cxx-headers | compiler/examples/cxx_runtime/headers | Class/template and freestanding-library results `[16,32767,65535,24,53,6,12,17,1,1,0,1,0,1,12,12,1,13,13,0]` |
| cxx-comdat | compiler/examples/cxx_unwind/comdat | Multi-file inline/template exception cleanup; `[71,81,1,42,71,81,0,3]` |
| mixed-banked | compiler/examples/cxx_unwind/mixed | Mixed assembly/C/C++ typed throws, cleanup order, virtual calls and exact bank restoration; independent `MIXED` record in `s760_cxx_unwind_probe.py` |
| bsp-mouse / bsp-gb6 | compiler/examples/bsp_basic | Actual input events, LCD/CRT pixels, timer and MIDI; serial bytes `[0x90,0x3c,0x64]`, exact stage `[1,2,3,4]`, all MMIO mappings restored; full API results in `s760_bsp_probe.assert_results` |
| wave-sdk | compiler/examples/wave_sdk | Ordinary C/C++ public wave calls, twenty rejected requests, four retrieved-code calls, scratch restoration, initialization/gate/state bus oracles and saved journal |
| media-9 / media-18 | compiler/examples/bsp_media | 720 KiB/1.44 MiB generated sample floppies, generated writable SCSI disk and 2048-byte-sector CD; exact pattern writes/exports, explicit experimental wave-DMA guards, stereo playback PCM, capture values 1234/-2345; `s760_media_probe.assert_results` |

Copy an application template to a project directory and pass `--source` to use
that copy (all cases except c-irq). For example:

```powershell
Copy-Item -Recurse D:/SDK/installed/compiler/examples/cxx_unwind/comdat D:/projects/comdat
python -I -S D:/SDK/installed/compiler/sdk/run_example.py cxx-comdat --source D:/projects/comdat --work D:/projects/comdat-run --runtime D:/projects/libraries/c --cxx-runtime D:/projects/libraries/cxx --mame D:/native/mames760.exe --rom D:/private/Roland_S-760_v1.11.BIN
```

Changing application behavior also requires an independently justified expected
result; the supplied acceptance observers intentionally reject changed results.
Generated work retains application source, compiler commands, canonical objects,
explicit section layout, exact disk, bank-aware map, disassembly, native replay
command, input hashes and raw observations. The final `sdk-example.json` is
written only after the native oracle and memory checks pass. Builds use fresh
work directories; they do not replace an existing project build.

Each generated project enforces its explicit region, stack, heap, reserved IRQ
and bank layout. In addition the runner limits total initialized sections to
0xFC000 bytes and zero fill to 8192 bytes, recording actual totals. C/C++ startup
uses a shared guarded near stack, a 256-byte reserved IRQ budget and nesting
depth at most two; callback budgets remain author obligations, not inferred
worst-case stack measurements. The assembly template has tighter 16 KiB/16-byte
initialized/zero-fill limits. These examples establish the tested native model;
physical S-760 timing, ASIC and analog behavior remain pending.

The `wave-sdk` case uses only the C runtime library plus freestanding C++ callers;
its `--cxx-runtime` argument is accepted for runner consistency but not linked.
The emitted build/S760DIAG.IMG is an authored hardware candidate. Native success
does not replace testing that exact image on the physical sampler.

`console-sdk` builds the ordinary C/C++ controller/display candidate. It accepts
optional `--nvram <128-byte persisted EEPROM>` and `--pointing-device mouse|gb6`
for external hardware configuration. Neither changes live guest memory. The
selected IC15 ROM must support the saved controller setting. The output is
`build/S760UI1.IMG`. Compare its default and checked rendering and return the
used disk for physical acceptance. See `compiler/examples/console_sdk/README.md`.
