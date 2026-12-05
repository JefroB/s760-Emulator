# S760SYS2 physical return — 2026-10-26

Subsequent evidence: [SYS3 passes the bounded SCSI gate](systems3-physical-qualification-2026-10-26.md)
after extending the target-processing deadline. The original SYS2 failures below
remain preserved; unsolicited BlueSCSI eject events persist separately.

The returned image preserves two runs. Run 1 was interrupted after 18 completed
cases and the start of ID4 discovery; the user reports BlueSCSI was disconnected.
Run 2 completes all 21 cases, with 18 passing verdicts and three SCSI failures.
One passing verdict is the correct observation that ID0 is absent, not a tested
device. Task 25.4.2.2 and the parent gates remain open.

The [raw records and independent audit](../condensed/validation/s760-systems2-physical-return-2026-10-26.json)
identify the exact image and retain both runs. Neither was overwritten. All 79
records have valid identities, ordering and CRCs. Only journal sectors 2053–2131
changed, totaling 4,926 bytes; program, descriptor, unused journal and all 32
floppy scratch sectors match the pristine image. All 451 frozen package hashes
verify. Eight checksum-correct contradictory-evidence controls are rejected.

## Confirmed observations

Both runs pass the earlier core/IRQ, GB-6, display, MIDI, panel, floppy and RAM
address checks. Each run's 233 core/IRQ words satisfy the independent oracle.
The panel reports all 14 switch identities and both encoder directions. Floppy
scratch has 64 pattern readback comparisons and restoration; the RAM probe checks
26 addresses across 32 MiB and restores the saved words. These remain bounded
checks, not whole-memory, DMA, audio or concurrency qualification.

Run 2 reports these raw INQUIRY and READ CAPACITY results:

| SCSI ID | Type | Block bytes | Blocks | Subsequent result |
| --- | --- | ---: | ---: | --- |
| 0 | Absent | — | — | Correct optional-absence observation |
| 1 | CD | 2,048 | 359,699 | Sector-zero read times out before status |
| 2 | HDD | 512 | 1,228,896 | Two matching sector-zero reads pass |
| 3 | CD | 2,048 | 264,706 | Sector-zero read times out before status |
| 4 | HDD | 512 | 1,228,896 | Two matching sector-zero reads pass |
| 5 | HDD | 512 | 1,228,896 | Sector zero passes; scratch test partially completes |
| 6 | CD | 2,048 | 195,975 | Two matching sector-zero reads pass |

IDs 4/5 now report the expected 512-byte geometry and 629,194,752-byte capacity
after the filename correction in BUG-283. This is actual target-response
evidence, not merely a calculation from filenames. Filesystem/sample parsing is
not tested. ID4's physical success does not fix the native attachment BUG-281.

## ID5 scratch result

After the explicit disposable-disk confirmation, LBA 8's write/read/restore cycle
passes. At LBA 31, the recorded 512-byte pattern CRC also equals the independently
computed expected CRC, but the operation returns timeout 7 before status.
Both touched sectors record successful restoration and original/restored CRC
`b2aa7578`. LBA 32 and the final block are not reached. These are device-side
readback observations. The subsequent returned SD-card comparison below also
confirms whole-image restoration.

| LBA | Expected and observed pattern CRC32 | Operation | Restoration |
| --- | --- | --- | --- |
| 8 | `a5f26694` | Pass | Pass |
| 31 | `b595fc75` | Timeout before status | Pass |

## Initial transport review, before the SD-card return

All three failures have transport stage 5, all requested bytes transferred,
zero remaining transfer count, no captured status/message, `PSNS=09`, `SSTS=85`,
`INTS=10`, and `SERR=00`. Under the
[controller register definitions](https://raw.githubusercontent.com/NetBSD/src/trunk/sys/dev/ic/mb89352reg.h),
this snapshot is DATA IN with BSY set, REQ/ACK clear, FIFO empty, transfer count
zero and a controller command-done interrupt. Controller transfer completion
does not establish a successful SCSI status phase.

This differs from SYS1's initial INQUIRY failure. The SYS2 phase wait has a
single 30,000-TIMER1-tick bound; delayed target completion is one hypothesis,
not an established cause. The actual BlueSCSI debug log is needed to distinguish
latency from another handshake issue. L: was not mounted during this review.
BUG-282 retains this physical failure and the independent native-model gap.
At that point no additional driver change or hardware pass was inferred from
these records alone; the subsequent target log provides the evidence below.

## Subsequent BlueSCSI log and media review

The card returned on L: supplies the [independent target log correlation](../condensed/validation/s760-systems2-bluescsi-log-2026-10-26.json).
All three failed READ(10) commands coincide with BlueSCSI detecting **Eject
button2**, reopening ID3's CD image and receiving our bus reset before that
operation finishes. The log records49ms between opening and image readiness;
reset occurs31ms after the button event in each case. Full requested data counts
are logged, but successful SCSI status is absent for these three commands.

| Failed command | Button event ms | Image open ms | Reset ms | Image ready ms |
| --- | ---: | ---: | ---: | ---: |
| ID1, LBA0,2048 bytes | 395925 | 395930 | 395956 | 395979 |
| ID3, LBA0,2048 bytes | 403652 | 403657 | 403683 | 403706 |
| ID5, LBA31,512 bytes | 427870 | 427875 | 427901 | 427924 |

This supports a target-processing deadline correction in the shared BSP. It
does not establish why BlueSCSI reports the eject events, or constitute a pass
for the failed transfers. The public driver now allows32 timeout windows for
target processing, as it already does for selection, with explicit timer-wrap
accounting and a poll ceiling. Short byte/ACK waits and no-write-retry behavior
remain intact. SYS3 will test this correction without changing the card config.

All32 logged commands agree with the diagnostic sequence. The only four writes
are ID5 LBAs8 and31 (pattern then restore); all four receive GOOD status.
Both `HD40_512 600MB.hda` and `HD50_512 600MB.hda` remain629,194,752 bytes and hash
to `04b88a995691af20008060067ce64885a6292f95f1f2aa34a858cb7491e1da91`, identical
to their preserved pre-test hashes. This confirms restoration beyond the two
recorded sector CRCs. The card's config and images were read only during review.

BlueSCSI documents automatic button assignment and eject/reinsert behavior in
its [button reference](https://bluescsi.com/docs/Buttons). Its `lastlog.txt`
contains a different device configuration and is preserved as provenance only.
The user confirms no physical BlueSCSI button was pressed during the test.
BUG-285 tracks the unsolicited events separately from the BSP timeout; their
electrical or firmware cause has not been isolated.
Physical25.4.2.2 and the native asynchronous-model gap remain open.

Returned image SHA256:
`e9a8ae560471bc967ae66249cff395e8a6041afa5713416b0889cf2e5ad29474`.
Build ID: `a7fe42e0a3b4392b302870f35d0a0533`.
