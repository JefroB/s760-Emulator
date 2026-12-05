# S760AUD5 position diagnostic

This is a narrowly scoped follow-up to AUD4 for task25.3.5.5, requested after
the recording-contract audit. It records information the AUD4 return lacks.
It does not qualify the unresolved recording endpoints, completion behavior,
global TVF/MEQ startup or mixer program. Physical audio remains unqualified.

Boot **S760AUD5.IMG**, keep the existing loopback connections and level settings,
and press F1 once at the ready screen. Wait for the saved-result screen and for
Gotek activity to stop. Power off, then return the used image on K:.
An AUDIO FAILED result is still useful: the complete raw capture and position
statistics are saved on failure too. No MIDI or SCSI cable is needed.

The only driver behavior added is diagnostic bookkeeping during the existing
bounded wait. Register programming, capture bounds, timeout, stop/restore and
audio acceptance are unchanged. Bookkeeping adds polling overhead, so timing
cannot be treated as identical to AUD4. No backward movement is automatically
accepted as a successful recording, and no pass threshold was lowered.

Summary schema3 extends the existing32 words with ten little-endian uint32
values: first, last, minimum, maximum and backward-transition count for slot4,
then the same for slot20. Word52 is the number of paired polls. Positions are
absolute wave-word addresses after the existing selector-read conversion.
Raw samples remain in records161..164. Older schema1/2 decoding is retained.

Qualification checks native normal/failure/control workflows, saved statistics
against independent bus reads, and a separate generated-code control with
scripted backward positions. That scripted control proves the counter logic,
not hardware wrapping. Native ADC injection is not physical loopback evidence.
The complete suite reports and immutable build inputs are frozen with the disk.

The original review remains applicable:
[audio qualification correction](../firmware/os/audio-qualification-review-2026-10-27.md).
Task25.3.5.5,25.3.5.6 and25.4.3 remain open pending their full acceptance.
