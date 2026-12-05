# AUD5 physical return

The preserved return has one complete failed run: error7 (timeout), final
reported position93, all256 stereo pairs(-16,-16), and guest-reported scratch
restoration. The changed display number is progress, not a new error code.

The new statistics record59 paired position polls:

| Slot | Start word | First offset | Last offset | Minimum | Maximum | Backward transitions |
| --- | --- | --- | --- | --- | --- | --- |
| 4 | 65698 | 63 | 93 | 2 | 252 | 5 |
| 20 | 65970 | 74 | 104 | 6 | 256 | 5 |

Both channels show repeated backward movement within the bounded region,
consistent with wrapping rather than a position simply stuck at86/93. The
existing wait checks the minimum of two current offsets against256; it does
not accumulate progress across backward movement. The original OS has explicit
backward-position handling. This supports correcting the completion contract,
but does not establish exact wrap length, unobserved intermediate positions,
or the validity of the captured analog samples.

Playback remains a leading suspect for flat audio: global TVF/MEQ initialization
and mixer programming/routing are known omissions. The user also suspects
playback. Isolate output generation next; neither flat input nor moving capture
positions proves the ADC or cable route is working. Do not substitute a more
permissive completion rule for audio qualification. BUG-287/288/289 stay open.

Independent validation checks build/CRC/sequence, raw samples, all2,576 frozen
package hashes and nine deliberately corrupted returns. Only reserved journal
sectors2053..2062 changed; all program/nonjournal bytes remain identical.
Source-before/source-after/preserved-copy hashes matched during acquisition.
Owned board-control bits restore; memory restoration remains guest-reported.

Fresh SHA256: `dfb81d6f7013c8bba847661015fbd18c9e53587b173bcf5dd10775c5f5ee04e5`.
Return SHA256: `904dfa3eff5ff5c34dd5c8ba48bd0147b6fbaaa27ebd2484578d35ac25f608b4`.
Build: `04555e616de075082aaa3ad81551536f`.

[Compact evidence](../condensed/validation/s760-audio5-physical-return-2026-10-27.json)
and [independent auditor](../firmware/os/observers/audit-audio5-return.py).
Raw returned media is preserved locally under temp/work/audio5-return-20261027.
