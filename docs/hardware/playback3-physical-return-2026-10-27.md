# PLY3 clean SDK comparison

The returned disk contains one complete run:

| Test | Path | Operator answer |
| --- | --- | --- |
| 190 | SDK-only left | SILENT |
| 191 | SDK-only right | SILENT |
| 192 | Reference left | HEARD TONE |
| 193 | Reference right | HEARD TONE |
| 194 | Scratch restoration and byte-preservation self-check | Automatic Pass |

The SDK cases ran first, before reference loading, with the auxiliary voice-start
write now supplied by the shared BSP. They still fail audible playback. The
reference cases continue to produce audible output. This means that integrating
the start transaction alone is insufficient; it does not invalidate the earlier
PLY2 comparison in which that transaction made the reference setup audible.

The remaining differences include global TVF/MEQ initialization, mixer program
and per-note operations, activity selection and routing. The SDK's right case
uses its stereo channel12, while the reference pans channel0 right. Thus this
return does not isolate one missing global register or prove that the full
original mixer program is necessary. A controlled comparison must keep voice,
pan and activity selection matched while varying the remaining setup.

All ten records match the build, sequence and CRCs. Only journal2053..2062
changed; all program/reference bytes remain identical. All16,387 frozen-package
hashes verify, and seven deliberately corrupted returns are rejected. Scratch
restoration is guest-reported on hardware; no raw audio recording was supplied.
Source-before/source-after/preserved-copy hashes matched during acquisition.

Build: `d1b192989314f0690fb40c1d70555034`.
Fresh SHA256: `b0feaade63ba9a34032776a067f24411cb8bc7ac273206e4ea10326c6ed3bc1f`.
Return SHA256: `f34c896e5146776f45d0674a7e1f92c30cece95ab304359cd813f2b3cfd3b554`.

BUG-289 and task25.3.5.6 remain IN-PROGRESS/open. The62 software checks establish
generated-call, protocol and provisional native behavior; they do not override
this failed physical SDK qualification. BUG-287/capture and parent25.4.3 remain
open. BUG-290 remains fixed: reference loading and saved answers completed.

[Compact evidence](../condensed/validation/s760-playback-control3-return-2026-10-27.json).
