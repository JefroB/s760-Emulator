# S760IN3 first return: setup-confounded analog result

Thirty complete records report256 frames/error0, no retained markers or
clipping, and scratch restoration in every round. Quiet data varies at low
level (L18..43, R-9..11) and passes. Both channels are constant -6 in the left
round and1 in the right round; those signal checks fail. These values establish
neither valid analog capture nor a particular driver fault.

The user reports leaving the stereo cable connected instead of following the
disconnected-baseline/single-input sequence and will rerun the same image.
Channel-isolation acceptance stays open. Investigate repeated-capture setup
if the controlled rerun reproduces flat data; the setup report does not itself
explain those values.

Only journal sectors2053–2082 change. Independent stdlib audit verifies all306
frozen hashes, journal CRC/build/sequence/pairing, raw PCM summaries and eight
rejected corruptions. Returned SHA-256:
`a6904e620754a13a25b3bbc429d2369ee3680c6b106c1b0baddbf5f83663dae9`.
Reproduce: `python docs/firmware/os/observers/audit-input3-return.py`.
Compact evidence: `docs/condensed/validation/s760-external-input3-return-2026-10-28.json`.
Raw preservation: `temp/work/input3-return-20261028/S760IN3-returned.IMG`.

Use the [controlled procedure](../testing/s760-external-input3-2026-10-28.md).
A rerun appends records. Preserve both attempts and evaluate the latest
complete group separately; do not delete or waive the first failed attempt.
