# Physical integrated GB-6, LCD and MIDI qualification — 2026-10-25

The returned run2 diagnostic disk completes the bounded integrated bring-up on
the user's physical S-760, reported GB-6-selectable patched IC15 and Gotek setup.
The journal contains these valid, checksummed observations:

| Test | Automatic measurement | Operator answer | Result |
| --- | --- | --- | --- |
| GB-6 | Four signed-direction accumulations16; button masks1 then2 | Pass | Pass |
| LCD readability | No automatic pixel check | Pass | Pass |
| MIDI attempt1 | Loopback not run | Retry | Retry retained |
| MIDI attempt2 | Exact90 3C 40 80 3C 00 returned, error0 | Pass | Pass |

Run1's three Not-tested results remain unchanged. Run2 appends exactly eight
sectors2059..2066 for its four start/completion pairs; all previous records and
every non-log byte match the prior disk. Relative to the pristine image, only
log sectors2053..2066 differ. The current returned SHA256 is
`027b82fcb9c00157c63c1a87cab5db1840c1e03ee974bb9763d12d2ed4db1f36`.
The pristine published SHA256 is
`a118462380977de5c136de2c51069193b80c96873552435f56f0db266f0a5f23`.

The [durable run2 record](../condensed/validation/s760-integrated-physical-run2-pass-2026-10-25.json)
contains exact extraction, identities, sector checks and scope. The returned
image is preserved unchanged outside maintained documentation. The user USB
image was read only during extraction/comparison. The earlier
[physical journal persistence gate](floppy-journal-persistence-2026-10-25.md)
separately establishes the requested power-cycle and preservation test.

This completes task25.2.4. LCD readability is the logged operator observation;
no new physical screenshot or pixel-parity claim is inferred. The retained MIDI
Retry was an operator setup retry, not an observed failed loopback. CRT rendering,
SCSI, audio/sampling, full panel, RAM/banking/IRQ and language examples remain
unqualified on hardware. Parent task25 and the full subsystem matrix stay open.
