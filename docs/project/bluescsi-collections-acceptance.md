# Task 26.1.1 closure checklist

This gate covers the organized image-collection transport and browser, not the
Roland filesystem implementation in 26.3. Parent26.1 remains open until this
child and the complete API/compatibility matrix are satisfied.

## Historical private-profile baseline (superseded by official profile below)

Default map: HD10 at1:0, HDD512; CD20..CD60 at2:0..6:0, CD2048.
Sampler self ID7. Explicit custom maps remain supported. S7CD1.0 negotiation
must precede listing/selection. Existing SDK bounds:100 entries,40 bytes/entry,
4000-byte near listing buffer; readiness at most8 TUR/sense pairs; ticks1..32767
per handshake. No inferred format support, implicit migration or uncertain-write
retry. Names are display labels, not mount identity.

| Case | Required observation | Existing native/host | Physical |
|---|---|---|---|
| C1 | Exact capability response; six targets have expected actual classes/block sizes | Pass | Pending |
| C2 | Each collection lists A.img and B.img; select/read both, exact expected data | Pass | Pending |
| C3 | Old mount rejected after A-to-B selection, before data IO | Pass | Pending |
| C4 | Invalid selection reports failure, old handle invalid, explicit valid selection recovers | Pass | Pending |
| C5 | HDD sector write/read/reselect persists, then exact original restoration; CD writes rejected | Pass | Pending |
| C6 | Reset/close invalidate cached browser state; refresh/reselect recovers | Pass | Pending |
| C7 | Both screens show class/filename/confirmation; release-gated controls and cancel work | CRT VRAM and scripted controls pass; physical input pending | Pending |
| C8 | Power-cycle, explicitly reselect; return all12 images and verify complete hashes | Cold-boot HDD persistence/restoration pass | Pending |

No case requires catalog parsing or loading a Roland performance. Those remain
26.3/26.4 acceptance. C5 only uses a disposable authored fixture, never existing
library media. A fixture save is successful only after readback and restoration;
if recovery fails, retain the returned bytes and report failure.

## Prepared fixture

`scripts/bluescsi_collection_fixture.py create NEW_DIRECTORY` creates twelve
1MiB raw images, a candidate configuration, and a hash manifest. It refuses any
existing destination. `verify DIRECTORY` checks every full image and config.
Keep the original manifest on the PC; compare returned files against that trusted
manifest, not a manifest regenerated from returned media. The local prepared
fixture is `temp/work/collections-physical-fixture-20261031`.
These are raw patterns, not formatted Roland disks or ISO9660 volumes. They
exercise image mounting and block IO through HDD/CD target classes.

Use an isolated test card/configuration. Do not overwrite the working card's
bluescsi.ini or rearrange its libraries. The current UF2 candidate is for Pico2W;
owner confirmed Pico 2 W. The candidate has not been flashed.
`compiler/dist/s760-collections-20261031` contains S760COL1.IMG, the pinned UF2,
and the isolated test-card tree. The exact sampler disk passed C1-C6 in native
emulation, with wrong-fixture, legacy-firmware and cancel controls (four tests).
All twelve full images were unchanged, including after write/readback/restoration.
See `../condensed/validation/bluescsi-collection-campaign-2026-10-31.json`.
C7 interactive browser and C8 physical reboot/returned hashes remain pending.

## Remaining parent26.1 work

Freeze the versioned API/error/ownership contracts for the remaining mandatory
services, media revision matrix, per-service memory budgets, control ranges and
numerical tolerances before their acceptance runs. Current inventory explicitly
leaves those open. Physical collection acceptance alone will not close the parent.

## Populated-card alternative (2026-10-31)

Owner authorized adapting the existing K: card and updating its configuration.
This supersedes the isolated-card-only procedure above for this campaign, not the
acceptance criteria. S760COL2 reads real collections and only writes/restores the
verified HD10/A.img scratch sector. Explicit initial images configure all six IDs
before root discovery; existing root images and libraries remain unchanged.
Original config: K:/bluescsi-before-collections-20261031.ini.bak.
Package/procedure: compiler/dist/s760-collections-populated-20261031/README.md.
Four final native tests passed (76.42s), with independent bus observation showing
only two scratch-sector writes; negative controls sent none. All fixture bytes
were preserved. Reads sample first/last blocks, not entire library contents.
A/B full scratch hashes are verified; the whole-library baseline is incomplete.
COL2 does not issue CD writes and therefore does not physically qualify their
rejection. C7/C8 and hardware acceptance remain pending; no checkbox closed.
Evidence: ../condensed/validation/bluescsi-populated-collections-2026-10-31.json.

### 2026-10-31 — COL2 physical return: capability prerequisite unmet

Returned COL2 run1 has a valid saved journal: error2 (S760_UNSUPPORTED),
stage1 (target1), zero collection counts, reads, recoveries or scratch writes.
The capability response did not satisfy the private S7CD1.0 contract. This does
not identify the installed firmware; request installation confirmation/startup
log before changing transport or image handling. No acceptance checkbox closed.
Evidence: docs/condensed/validation/bluescsi-col2-return-2026-10-31.json.

### Current target: official firmware (owner decision 2026-10-31)

Owner selected CD1 HDD and CD2–CD6 optical. Requirement19.13/task26.1.1 updated.
Prior private-candidate passes remain historical. COL2 is retired for this setup.
Stock profile and COL3 passed host/native checks; matching INI was applied to L:
with backup on 2026-11-01. No firmware flash. COL3 hardware return passed identity,
listed four CD1 entries and completed three image read checks, then timed out
processing B.img. No scratch writes occurred. BUG-313 and the returned target log
track the status/message completion stall. Physical acceptance stays open.
See ../condensed/validation/bluescsi-col3-return-2026-11-01.json.

COL4 retains the same transport and safeguards, adding a saved snapshot before
floppy logging: entry position, transport stage, PSNS, SSTS, INTS, byte count,
status and message. This distinguishes status acquisition from ACK/message waits;
it is diagnostic instrumentation, not a claimed handshake repair.
