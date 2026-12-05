# ISO1: working control passes, authored mixer fails after matching high-word upload

The returned two-stage diagnostic separates the working compatibility profile
from the authored profile in one hardware session. The control captures strong
expected tones; the authored stage captures only a near-silent signal. All800
saved program high words match their expected values, including the authored
program before and after note setup. Capture error, guard error and restoration
checks pass in both stages.

| Measurement | Working control | Authored profile |
|---|---|---|
| Left range |−1307..1298|−9..16|
| Right range |−1328..1343|−9..15|
| Expected-tone energy fraction L/R |0.996604 /0.987197|0.002539 /0.000794|
| Stable crossings L/R |16 /32|1 /1|
| Frames / capture error |256 /0|256 /0|
| Guard errors / restored |0 /yes|0 /yes|
| High-word mismatches before /after notes |0 /0|0 /0|

This rules out an incorrect **high-word** upload as the explanation for this
return. The control confirms that the setup can produce and capture the tones
in this session. It does not establish physical low-word or coefficient
readback, validate the authored program's execution model, or isolate one
instruction/control bit. The authored scalar note lifecycle remains different
from the complete compatibility implementation; the current result must not be
stated as proof that all non-mixer prerequisites are identical.

The next investigation should check low-word/coefficient delivery where readable
and discriminate the authored arithmetic, dataflow, control and output schedule
against the working program. Repeating the same scalar lifecycle change is not
justified. The native program model predicted playback for this authored image;
the physical result demonstrates that it is insufficient as a silicon oracle.
Native injected ADC capture likewise cannot qualify this replacement.

## Provenance and independent checks

- Returned `S760ISO1.IMG` SHA256:
  `525f804c9401bc58ad6999cbdc4f99d14fa9360058025b512bb50b0490f73a6e`.
- Build `664301436be8b8f4d948a90b425fa680`; pristine SHA256:
  `266eb74dca4e193c20e1b61b6ab1ca0a8e826330eb1ef184f0dae6d4d51ec193`.
-28 records validate; only journal sectors2053–2080 change. All635 frozen
  package hashes verify. Both decoders agree on captures, channel statistics,
  checksums, stable crossings and all four readback groups.
- The independent stdlib parser rejects CRC, identity, case-header, raw-sample
  and outside-journal corruption controls. A repaired-CRC readback mutation is
  retained as a measurement and reports exactly one mismatch. The same parser
  also confirms both captures pass in the native reference return.

Reproduce against a preserved return:

```powershell
python docs/firmware/os/observers/audit-mixer-isolation-return.py temp/work/mixer-isolation-return-20261030/S760ISO1.IMG --package compiler/dist/s760-mixer-isolation1-20261030
python docs/firmware/os/observers/audit-mixer-isolation-raw.py temp/work/mixer-isolation-return-20261030/S760ISO1.IMG --package compiler/dist/s760-mixer-isolation1-20261030
```

Raw image, full captures and decoder outputs remain preserved under
`temp/work/mixer-isolation-return-20261030/`.
[Compact physical evidence](../condensed/validation/s760-mixer-isolation-return-2026-10-30.json).
[Test design and package](../testing/s760-mixer-isolation-2026-10-30.md).
BUG-305/task25.3.5.6 remain open; no SDK default or parent acceptance was promoted.
