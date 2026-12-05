# Repeated external-input capture: bounded hardware pass

S760IN4 passes all three rounds on the declared S-760 setup. Each captures256
stereo frames with error0, no retained markers/clipping, a zero bad flag and
scratch restoration. Its frozen application checks the outside-buffer guards;
this return reports them intact. BND2 separately retains the full704-word
boundary witness.

| Round | Left signed range / AC RMS | Right signed range / AC RMS |
| --- | --- | --- |
| Disconnected quiet | 28..39 / 2.290 | -1..6 / 1.257 |
| Source on L | -17002..17398 / 11086.221 | -4..8 / 1.913 |
| Source on R | 47..65 / 4.304 | -17664..18114 / 11528.456 |

The active channel rises well above its baseline while the opposite channel
stays near noise. Independent raw-data checks meet the declared span, baseline
contrast, channel-isolation, marker and clipping thresholds. This establishes
bounded external-source capture and repeated acquisition, not exact waveform,
absolute gain/sample-clock calibration, all buffer extents or duplex playback.

The shared fix invalidates wave/profile initialization after releasing capture.
The next use reacquires hardware state without reopening the journal. The old
per-round media lifetime implicitly did this; the reused session previously
skipped it. S760IN3's two preserved attempts show quiet noise followed by flat
later data. S760IN4 restores signal with initialization reacquisition. This
qualifies that lifecycle correction, without isolating a single hardware
register within the complete reset/profile sequence.

Only journal sectors2053–2082 change. Independent stdlib audit verifies30 paired
records, all307 frozen hashes and nine rejected corruptions, including a changed
automatic verdict. Returned SHA-256:
`c41401b2b437e9b5498ea8413209a67e6fa048128451028a499daaa0405bbb5f`.
Delivered SHA-256:
`015c069422d2286185d59ef92656c662706aba8a594abdfba02acbab05ba496b`.
Reproduce: `python docs/firmware/os/observers/audit-input4-return.py`.
Compact evidence: `docs/condensed/validation/s760-external-input4-return-2026-10-28.json`.
Raw preservation: `temp/work/input4-return-20261028/S760IN4-returned.IMG`.

Twenty-one focused regressions pass, including repeated acquisition, a removed
reinitialization control rejected on both later rounds by the independent bus
oracle, frozen BND1/BND2 replays, fresh shared bounds and retained media tests.
Six exact-image workflows and twelve round audits pass; journal reads remain77.
BUG-293 is fixed. Task25.4.3.8 closes this bounded physical gate; parent25 and
the duplex/authored-profile gates remain open. The broader backend run still
has failures requiring review and does not establish a clean full regression.
