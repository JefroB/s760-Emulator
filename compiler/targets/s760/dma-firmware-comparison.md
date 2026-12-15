# DMA startup comparison — 2026-10-24

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

Physical IMG_0711.jpeg (preserved with hash under
`temp/work/diag25-physical-dma-timeout/`) reports ERROR0007 APP0004 LOG0001
LBA0804 FDC0006 ST0028 MSR0011 DMA0202. This is a timeout in the descriptor
read (LBA2052), before journal validation or any journal write. The old DMA
value combines separate byte reads; 0202 is an observation of that software
readback, not a verified physical register value.

IC15 v1.11 (SHA256 ef3b095445bbc1213e1b7ab38dc32a12dc2a0cb6aee3a7b845ff648c1941efc6)
uses ST word instructions at ROM4F74 and4F9E for count0118 and address011A,
then a byte store at4FA3 for address-high011C and4FAB for control011D.
ROM4EA4 requests0200 bytes;4EAD selectsD7 for floppy read. The authored BSP
previously split count/address word stores and count reads into byte accesses.

The new ABI leaf write16 matches the word bus transaction and preserves data
selector3/interrupt state like the existing read16 helper. DMA setup/reset now
uses word stores; completion and failure snapshots use word reads. A SET field
records the count read immediately after setup, before enabling DMA. This is a
firmware-supported correction candidate, not proof of the physical root cause.
Read/write commands, media geometry and timeout budget are unchanged to keep
this experiment attributable. Timing, seek completion and other controller
semantics remain candidates if physical failure persists. The native emulator
was not changed to make the candidate pass.


## Word-access physical follow-up

IMG_0712.jpeg shows the same first-read DMA timeout, but SET0200 and DMA0200.
This establishes the software readback at those two points; it does not establish
continuous bus activity or prove the DMA controller's internal configuration.
The word-access candidate did not resolve BUG-265.

ROM4D7B waits for the seek interrupt path, and4D94..4D9C checks returned status
20. The BSP previously discarded both seek-result bytes. The follow-up checks
seek-end status and requested cylinder, and displays combined status/cylinder
as SEEK. A proposed MSR drive-busy polling experiment failed natively because
the model retains its busy bit until SENSE INTERRUPT; that experiment was
rejected, not packaged and not used to change the model.

The diagnostic now requests a bounded64-window transfer wait (each30000 timer
counts) using accumulated wrap-safe deltas and an independent poll cap. This
is an experiment with transfer timing, not a measured physical duration. The
public s760_floppy_block tick contract remains one caller-supplied interval;
the extended wait is an internal entry used explicitly by the diagnostic.
Seek command/result handshakes keep their original bounds. If failure persists,
the new SEEK field distinguishes rejected seek results from transfer waiting.


## Queued interrupt result follow-up

IMG_0713.jpeg changes the failure to ERROR000A/FDC000A, SEEK00C1, SET0000.
The new guard catches a nonmatching interrupt result before DMA. In the 765
family status layout, C1 is consistent with a ready-change/reset notification
for drive1; it is not the requested drive0 seek completion at cylinder39.
The family documentation is supporting context, not independent qualification
of every uPD72068 behavior on this board:
[NEC application note](https://gryzor.info/imgs/c/cb/UPD765_App_Note_Mar79.pdf)
and [NEC datasheet mirror](https://www.alldatasheet.net/html-pdf/129527/NEC/UPD765A/114/2/UPD765A.html).

The next candidate repeatedly issues SENSE INTERRUPT, drains two-byte statuses
for unrelated notifications, handles80 as the one-byte no-pending result, and
accepts only drive0 seek-end20 (head bit ignored) with the requested cylinder.
An abnormal drive0 completion is rejected; unrelated/mismatching results cannot
be converted into a pass. The loop has both accumulated timer and4096-query
bounds; timeout retains the last status/cylinder and reports FDC000B. No result
bytes are fabricated and no observer writes guest state. Native testing uses
the existing model; its immediate seek response does not simulate the physical
multi-notification queue and therefore cannot prove this physical fix.


## Read-result handling after seek progress

IMG_0714.jpeg shows SEEK3920: drive0 seek-end at cylinder39 hex. The bounded
notification drain reached the intended completion on hardware. The descriptor
read still stops at ERROR0007/FDC0006, DMA0200/SET0200, MSR00C0.

The previous completion loop only watched DMA count. The next candidate also
recognizes a ready controller-to-CPU result phase ((MSR&E0)==C0), excluding
non-DMA data execution (bit5 set), and reads the result bytes even when DMA
has not consumed data. It handles a one-byte invalid-command80 result, retains
all seven normal result bytes, and rejects status errors or a nonzero remaining
count. LCD N/R0/R1/R2 show result count and raw status bytes. This exposes the
controller's reason for early completion; it does not assert why physical
transfer failed. Firmware49ED uses the same direction/readiness mask before
reading result bytes. Physical result interpretation remains pending.


## Missing address mark result and controller initialization

IMG_0715.jpeg shows N0007/R00040/R10001/R20000, SEEK3920, DMA0200/SET0200.
The complete controller result is now captured. NEC's 765-family datasheet
Table3 (p9) identifies ST1 bit0 as Missing Address Mark, with ST2 bit0 also
set when a data address mark is missing after an ID address mark was found.
This result is consistent with failure to find readable ID address marks;
it does not isolate the root cause on the72068 board.
[NEC datasheet](https://muckypaws.com/wp-content/uploads/2024/02/upd765b.pdf).

The authored code omitted initialization present in the original IC15:
- ROM4B09 reads03 BF02 from file6904 and sends it as SPECIFY.
- ROM4B85 sends auxiliary4F and drains its response.
- ROM4C85 sends auxiliary1E, drains its response, waits for idle and settles
  with50 calls to the256-iteration delay at4A57 before proceeding.
- Density selection remains4B for HD /0B for DD, matching ROM4E1A..4E3D.

The candidate adds these observed operations after reset. Its authored settle
leaf follows the50x256 iteration pattern; different call/prologue overhead
means this is not a claim of identical cycle count or calibrated delay.
Stage000D is SPECIFY,000E format select,000F motor-enable/idle,0010 settling.
The native S-760 model records auxiliary1E motor state but its fast DMA path
does not enforce motor or address-mark timing. Its successful read is therefore
not proof that prior native qualification established physical initialization.
No native model behavior was changed. Physical retest remains required.


## Initialization physical follow-up and recalibration

IMG_0716.jpeg repeats the seven-byte missing-address-mark result after the
initialization candidate. The SPECIFY/format/motor additions did not resolve it.

The original startup continues at ROM4A35 by calling recalibration4C21, sending
07/00, waiting for its interrupt result and establishing track0 before target
seeks. The authored driver omitted recalibration and software-reset the
controller after every successful sector operation. Matching the controller's
reported seek cylinder did not independently establish physical head position.

The next candidate initializes, enables motor and settles once per controller
session, issues RECALIBRATE, and requires drive0 seek-end with PCN0 before any
target seek. CAL displays that result. Successful operations disable DMA and
retain controller state; explicit reset, close, other shared reset users or
I/O errors invalidate the initialized state and require recalibration next time.
The existing bounded pending-notification drain is used for both operations.
Stages0011/0012/0013/0014 identify recalibrate command, result read, result check
and completion-search timeout. The same request geometry and density remain.
Physical head-position recovery is a hypothesis to test, not an established
cause of the prior missing-address-mark result.


## DMA completion with end-of-cylinder result

IMG_0717.jpeg shows CAL0020/SEEK3920, DMA0000 and result40/80/00.
ST1 bit7 is End of Cylinder (NEC765-family datasheet Table3, p9); the count
completed, but contents have not passed descriptor validation because the BSP
returned I/O failure. No journal write has occurred. This progress follows the
recalibration/state-retention candidate; the individual cause is not isolated.

ROM4F1D..4F2E sets read EOT to18 (HD) or9 (DD), GPL54 and DTL00. The authored
single-block command instead used EOT=current sector, GPL1B, DTLFF. At descriptor
sector1, that prematurely declares the end of track. The next candidate matches
the original read parameters while preserving the512-byte DMA count and strict
status/incomplete-transfer rejection. Write commands retain their existing
single-sector EOT pending separate hardware evidence; no EOC exception is added.
A read-only Lua tap verifies the first actual HD command emitted in native
execution against46 00 39 00 01 02 12 54 00. LCD IC4 replaces redundant ST:
its high byte snapshots0115, low byte011D before cleanup, for termination diagnosis.
This snapshot is observation, not independent proof of IC4 signal wiring.
