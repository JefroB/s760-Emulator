# External-source return: audio present, guard acceptance fails

The user substituted another source for a malfunctioning RS-09. A particular
synthesizer is not required by this diagnostic. The image preserves two complete
three-round attempts (six runs/60 records), all of which must remain visible.

| Attempt / round | Left signed range | Right signed range | Left/right AC RMS |
| --- | --- | --- | --- |
| 1 quiet | 24..41 | 0..9 | 3.885 / 1.392 |
| 1 left | -4..62 | -22..24 | 12.263 / 7.994 |
| 1 right | -3..69 | -34..45 | 13.236 / 13.923 |
| 2 quiet | -12634..14136 | -12284..13670 | 8142.787 / 7954.727 |
| 2 left | -12643..14085 | -12187..13525 | 9368.066 / 9129.698 |
| 2 right | -12564..14118 | -11827..13230 | 8188.862 / 7885.387 |

Every run reports error0/256 frames, scratch restoration, no remaining markers
and no clipping. The second attempt establishes substantial varying captured
audio, rather than the earlier noise-floor/flat data. It does not establish
channel isolation: both recorded sides contain strong signal even in its quiet
round. Whether both inputs remained connected, the quiet prompt was followed,
or another routing condition exists requires connection clarification. Do not
attribute this to the replacement source or infer a mapping defect yet.

There is also an independent driver correctness failure. The first quiet round
has sample spans17/9 and no clipping, so it passes the frozen program's quiet
statistics. Its expected BUSY/stop codes, error and restored flag all pass, yet
`audio_bad=1`. Inspecting the frozen application leaves the outside-capture
memory comparison as the source of that flag. This infers a guard violation;
the affected word/count were not logged, so the precise endpoint or root cause
is not proven. The original descriptor discrepancy remains relevant and open.
No acceptance threshold is lowered and no full capture pass is recorded.

Only journal sectors2053–2112 change. All300 frozen hashes and eight corrupted
variants verify independently. Returned SHA-256:
`d5a47f3d248f874c1a7d4ea8e270feccc8f22f8cff114d4679f6f1f28ae15e41`.
Reproduce: `python docs/firmware/os/observers/audit-input1-return.py`.
Compact evidence: `docs/condensed/validation/s760-external-input-return-2026-10-28.json`.
Raw image preserved under `temp/work/input1-return-20261028/`.

The extractor initially rejected six runs because it assumed one attempt.
BUG-291 is fixed: repeated complete groups retain separate verdicts and an
explicit latest verdict; nine tests pass, including partial-attempt rejection.
This is a host extraction fix, with no modification to returned disk bytes or
the frozen hardware image. BUG-287 and task25.3.5.5 remain open for guard/boundary
resolution, channel qualification and required final acceptance.
