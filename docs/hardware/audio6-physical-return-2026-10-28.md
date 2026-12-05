# AUD6 return: complete log and progress, missing analog test tones

The returned image contains ten valid records and all256 raw stereo pairs.
The API reports error0/256 frames; its diagnostic correctly records Fail
because the raw data does not contain the expected tones. All512 capture
markers were replaced. Scratch memory and owned board controls restore.

| Measurement | Left | Right |
| --- | ---: | ---: |
| Minimum / maximum signed sample | -20 / 3 | -41 / -18 |
| Mean | -7.832 | -27.184 |
| Expected-tone fraction | 0.002187 | 0.000095 |
| First cursor offset | 64 | 75 |
| Last / minimum offset | 1 | 12 |
| Maximum offset | 230 | 241 |
| Backward transitions | 1 | 1 |

There were eight paired polls. The new wait no longer times out in this run;
that is bounded completion evidence, not evidence of256 correct analog frames.
The small varying data differs from AUD5's constant -16, but remains below the
required range and has negligible expected spectral content. It is consistent
with a noise-floor capture; this does not locate the missing signal or establish
a cable fault. Ordinary playback with channels0/12 passed separately; this
duplex candidate uses playback channels1/13 and slots5/21, which do not inherit
physical audibility merely from that earlier result.

Only sectors2053–2062 changed. All444 frozen hashes and eight corruption
controls verify. Returned SHA-256:
`b00c449c77384d8a1b87b961418e0c72d57537e2c4033b06ac87b1152db0e224`.
Independent stdlib-only audit:
`python docs/firmware/os/observers/audit-audio6-return.py`.
Compact evidence: `docs/condensed/validation/s760-audio6-physical-return-2026-10-28.json`.
Raw preservation: `temp/work/audio6-return-20261028/`.

Tasks25.3.5.5,25.3.5.6 and25.4.3 remain open. Next isolate the simultaneous
output/input signal path against original-OS behavior, including duplex voice
mapping and input selection/monitoring. Do not repeat this unchanged candidate,
lower the raw-data thresholds or count cursor completion as a capture pass.

Follow-up: the user heard no tone on a headphone rerun. AUD6 has only a short
capture-length playback interval, not a sustained listening phase, so that
observation does not by itself establish silent output. Fresh original-OS traces
show Sampling resets ordinary playback and does not program MIDI notes while
recording remains active; hardware simultaneous capability remains unknown.
See [original Sampling/MIDI behavior](../firmware/os/original-sampling-midi-2026-10-28.md).
