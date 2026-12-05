# ISO1: working control, authored mixer and settled readback

**Physical return:** working control passes; authored profile fails audio.
All800 high words match. Capture, guards and restoration pass in both stages.
See [physical comparison](../hardware/mixer-isolation-physical-2026-10-30.md).

Delivered new image `K:/S760ISO1.IMG`; existing images/results were preserved.
SHA256: `266eb74dca4e193c20e1b61b6ab1ca0a8e826330eb1ef184f0dae6d4d51ec193`.
Build: `664301436be8b8f4d948a90b425fa680`.

This private diagnostic provisions the locally captured working mixer for its
control stage. It must remain outside distributable SDK resources. The second
stage uses AUT2's authored program, coefficient map and scalar note lifecycle.
The purpose is to distinguish failed upload/readback from a loaded program that
does not produce sound. [AUT1/AUT2 returns](../hardware/authored-aut1-failure-2026-10-30.md)
both failed with operator-confirmed silence.

Keep output1 connected to sampling inputL and output2 to inputR, at the same
levels used for the earlier passing duplex test. Disconnect external sources.

1. Cold boot ISO1. At **1 OF 2 WORKING CONTROL**, press F1 or GB-6 button1.
   Listen during the three-second tone interval; this stage uses the working
   compatibility setup. It saves its capture, guards and mixer readback.
2. At **2 OF 2 AUTHORED MIXER**, press F1 or GB-6 button1 again. Listen during
   the second three-second tone interval. This stage tests the authored setup.
3. Wait for **BOTH MIXER TESTS SAVED**, then wait for Gotek activity to stop.
   Power off and return this same image. Report which stage produced steady
   tones: first, second, both or neither.

The Gotek writes between stages. There is no multi-minute preparation scan.
F2 cancels at a stage prompt. A capture-I/O or restoration error stops the
sequence to preserve results; photograph the screen if this occurs.

Each stage reads all200 settled program **high words** before and after note
setup. It saves these measurements alongside256 stereo capture frames, guard
and restoration results. These reads do not establish low-word readback or
complete instruction semantics. A mismatch remains a reportable measurement;
the extractor does not discard it as an invalid audio result.

## Verification and interpretation

- Both stock-ROM and GB-6 runs complete; silence, swap and wrong frequency
  are rejected in both captures. Cancel/protected cases leave the disk unchanged.
-28 records cover two separate runs: tests160–164 and280–281 per run. Only
  journal sectors2053–2080 change. All800 saved high words match native commits
  and the expected profile words. Physical readback is still required.
- After checking and excluding the diagnostic readback bursts and the wrapper's
  explicit zero high words on gain stores, the control's complete transaction
  sequence matches the captured working contract. Ordinary note RMW reads remain
  checked. The authored stage matches AUT2's532 commits and40 scalar writes/voice.
- Recording ownership, bounds, calibration timing, cleanup and restoration are
  independently checked for both stages. Native capture uses injected ADC data;
  this diagnostic does not claim native PCM/silicon playback acceptance.
-42 audio/mixer tests and30 firmware-analyzer tests pass.245 code sections and
  43,334 instructions independently decode;635 frozen file hashes verify.
- CRC, build identity, case identity, raw-sample and outside-journal corruptions
  are rejected. A repaired-CRC readback mutation is retained and reports exactly
  one mismatch, demonstrating that failed measurements remain available.

If the first stage sounds and the second does not, the same-session control
supports focusing on the authored mixer path. Matching high words would narrow
that further without proving the low words or arithmetic correct. If both are
silent, inspect the control's results before blaming the authored program alone.
Playback and capture conclusions remain separate.

Frozen source/build/runtime and seven native scenarios are in
`compiler/dist/s760-mixer-isolation1-20261030/`. The source snapshots include
private compatibility resources. No supported SDK default is promoted.

Preserve a returned image before extraction, then run:

```powershell
python docs/firmware/os/observers/audit-mixer-isolation-return.py temp/work/<return>/S760ISO1.IMG --package compiler/dist/s760-mixer-isolation1-20261030
```

[Compact verification](../condensed/validation/s760-mixer-isolation-2026-10-30.json).
Task25.3.5.6 and BUG-305 remain open after the authored stage's physical failure.
