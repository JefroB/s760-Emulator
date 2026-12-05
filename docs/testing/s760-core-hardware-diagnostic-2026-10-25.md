# Bounded CPU, language, RAM and bank diagnostic

Task 25.1.4.12 delivers `compiler/dist/s760-core-20261025/S760CORE.IMG`.
Native qualification and physical task 25.2.9 are complete for the bounded
GB-6/Gotek test. The [physical report](../hardware/core-physical-qualification-2026-10-25.md)
records all five passing cases and the unchanged bytes outside the journal.
The [validation record](../condensed/validation/s760-core-native-2026-10-25.json)
identifies the exact image, sources, runtimes, observers and acceptance results.

## Hardware procedure

1. Copy a fresh, writable `S760CORE.IMG` to the Gotek USB drive. Keep the original
   delivered image as the comparison baseline. Select this image and cold boot
   the S-760 using the existing GB-6-selectable IC15 ROM, with GB-6 + CRT selected.
2. Wait for `S760 CORE TEST` on the LCD and CRT. Press and release front-panel F1
   or GB-6 button 1 once to start. F2 or GB-6 button 2 cancels before journal writes.
3. Leave the same disk image selected. `WAIT SEVERAL MINUTES` covers preparation
   of the journal; subsequent screens identify each case and result save.
   These tests require no audio or MIDI cables and no manual answer dialogs.
4. Wait for `CORE PASSED LOG SAVED` or `CORE FAILED LOG SAVED`, and for Gotek
   activity to stop. Photograph both screens, power off, and return the used image.
   On `STOPPED SAVE UNCONFIRMED`, photograph the I/O and test codes and return
   the image as well; earlier completed records may still be useful.

The program writes only its reserved diagnostic journal. It does not format the
disk or touch SCSI media. Do not replace a returned image with a fresh copy before
extracting its evidence. A failed case stops later cases.

- Fresh image SHA256: `94546653063ac10b0f29be67764de628f812312a5c0bd57ed0feea7c581525ec`
- Build ID: `2b500e2d78af408578d7480a28f69eee`
- Image size: 1,474,560 bytes.

From the repository root, extract and independently evaluate a return with:

```powershell
python -m compiler.s760_core_probe extract K:/S760CORE.IMG --build-id 2b500e2d78af408578d7480a28f69eee
```

Acceptance also requires comparing the entire returned image against the fresh
delivery. For one complete run, only sectors 2053 through 2062 may differ. Check
record order, CRCs, identity, pairing and all raw values; a photographed Pass alone
does not close the physical task. Preserve the returned file and its hash first.

## Cases and coverage limits

| Decimal ID / displayed hex | Case | Saved result words |
| --- | --- | ---: |
| 130 / 0082 | C/assembly/C++ calls, type widths, assembly ABI canaries and global construction | 8 |
| 131 / 0083 | Selected 16/32-bit arithmetic, shifts, signed quotient/remainder and unsigned edge values | 62 |
| 132 / 0084 | 64 owned RAM words: distinct patterns, adjacent guards, saved contents and restoration | 69 |
| 133 / 0085 | C++ construction, virtual dispatch, RTTI cast, array allocation/deallocation and exception cleanup | 9 |
| 134 / 0086 | Recursive calls between two mapped code banks and a zero-depth indirect call, with visit counts | 5 |

The RAM case covers 128 bytes of declared CPU scratch RAM, not installed memory
capacity. The bank test places A and B at logical 8000 with distinct fetch selectors
0100/0110. Native observation checks the actual PCs and contexts on all eight visits,
along with stack, interrupt-enable state, WSR and all eight caller selectors before
and after each case. Physical payloads retain the before/after selector values.

This disk does not qualify every instruction/flag, interrupt delivery or latency,
all C/C++ features, finalization, installed RAM capacity, sample-memory capacity,
audio, SCSI or simultaneous subsystem operation. Those task-25 gates stay open.
The fixture explicitly uses O2; the normal compiler default remains O0. The
existing public console API supplies the qualified controller selection and
batched LCD/CRT output without application-level display/controller MMIO.

## Evidence and implementation

The application is in `compiler/diagnostic/core/`; the builder, host arithmetic
oracle and decoder are in `compiler/s760_core_probe.py`. Each start record is
persisted before entering a test. Each completion stores actual result words and
caller selectors. The host computes expectations independently using Python
integer arithmetic and explicit ABI/runtime expectations.

Payload version 1 consists of four little-endian 16-bit header words (version,
count, first bad index, reserved zero), eight selectors before and eight after,
then the result words. A successful comparison uses bad index FFFF. The payload
length must be exactly `40 + 2 * count`; the largest case is 178 bytes. The journal
keeps automatic results separate from operator observations; these cases have no
operator verdict. The decoder rejects a guest Pass that disagrees with its oracle.

All 36 tests in `tests/toolchain/test_core_diagnostic.py` and
`tests/toolchain/test_diagnostic_disk.py` passed with no skips. Controls include
cancel and write protection with no writes, arithmetic/guard/C++/bank faults saved
as Fail, blank and wrong-build images, and a coordinated guest-code/expected-table
fault rejected by the independent host oracle despite a guest Pass. The initial
bank mutation exposed a missing terminal-path case (BUG-279); the final test adds
that path and detects the mutation at result index 2.

The exact delivery disk additionally passes cold boots with stock v1.11 and the
GB-6-selectable IC15 ROM. Both produce all 153 expected words and change only the
ten reserved sectors. Input is supplied through external panel/GB-6 controls;
observers do not force PC, registers or RAM. Independent disassembly covers 30,868
instructions across 360 code sections. The native executable and original
ROM/system image are unchanged. Native evidence does not imply physical parity.

The final observer waits longer on the early I/O-error phase so its photograph
contains the complete error text. The protected-media and both exact delivery
boots were rerun after that observer-only adjustment; target disk bytes did not
change. Final normal and fault screens were visually reviewed.

Rebuild into a new directory with the qualified runtime libraries:

```powershell
python -m compiler.s760_core_probe build --work temp/work/core-rebuild --runtime temp/work/sdk-console-20261025/delivery-libraries/c --cxx-runtime temp/work/sdk-console-20261025/delivery-libraries/cxx
python -m pytest tests/toolchain/test_core_diagnostic.py tests/toolchain/test_diagnostic_disk.py -q
```

The package freezes source, build-map, disassembly and compiler/runtime identities.
Its local reproduction also requires the existing native emulator, user-supplied
firmware inputs and configured compiler dependencies. Original Roland firmware is
not included in the package.

## Physical return

The returned image SHA256 is
`286fb8a4d33ad396bb8eb30903c64324a7e7e22a6d983abb138f46c8b19af45d`.
All153 raw result words, five selector-restoration comparisons and ten journal
records pass independent checks. Only sectors2053..2062 change. No photographs
were provided; this is automatic core-test acceptance, without a new display
appearance claim. The [physical record](../condensed/validation/s760-core-physical-pass-2026-10-25.json)
supersedes the pending status in the frozen native package. Broader task25 gates
and the coverage limits above remain open.
