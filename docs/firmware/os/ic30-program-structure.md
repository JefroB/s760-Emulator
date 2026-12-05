# IC30 program structure: established consumers and unresolved execution

The pinned OS program and its CPU-side consumer tables establish useful
constraints without inventing DSP opcodes. These are static relationships,
correlated with the earlier physical routing campaign. They are not a complete
instruction set or a new hardware qualification.

## Routing fields and schedule

There are 24 four-tag routing groups, containing 96 distinct program slots.
Each group supplies two primary/secondary pairs. For all **48 pairs**, the
secondary slot is `(primary + 2) modulo 192`. Two pairs wrap from the end of
that schedule to its beginning. Among candidate periods from the largest
referenced slot plus one through the 200 uploaded slots, only 192 satisfies
all pairs.

The CPU's known routing routine changes bits 16–23 of the primary word and
bits 24–31 of the secondary word. Both fields initially select the same
destination (0 for left, 1 for right). It first writes 80 into the secondary
field, then the destination into the primary field, then the destination into
the secondary field, preserving other bits with live reads. MIX1 physically
verified selected changed destinations and restoration.

A delayed read/modify/write or arithmetic pipeline is a plausible explanation
for the two-slot relationship. **Neither a two-cycle silicon latency nor a
192-instruction execution period follows from this static relationship alone.**
In particular, do not discard uploaded slots 192–199: they contain the same
word and have no consumers in the known routing/EQ tables, but calling that
word a NOP or treating the slots as unexecuted padding remains unjustified.

The offline routing planner checks destination bounds and preserves unrelated
bits for arbitrary supplied words. It is not a hardware driver: a real driver
must use mapped, protected live reads rather than cache program words.

## Interleaved EQ consumers

For each of eight output sections, let S be the high-band feedback coefficient
slot. The high band's three coefficients bind to S+4, S+2, S; the low band's
bind to S+6, S+1, S+3. All eight sections share this structure. Thus the
numerically recovered first-order sections are interleaved in the instruction
schedule; treating each coefficient triple as three consecutive instructions
would be wrong. Coefficient semantics alone do not determine instruction
source selection, accumulation, state addresses or when results are stored.

## Global assignment is a separate program transformation

The existing [startup analysis](os-startup-audio-control.md) identified the
three assignment templates. The new audit revalidates 12 CPU instruction
anchors and correlates each template with the main program:

| Mode | Selection | Program slots differing from initial upload | Enabled coefficient positions |
|---|---|---|---|
|0|CPU RAM 1BA4 is not 1 and parameter 0299:8FB8 is nonzero|0|all six|
|1|CPU RAM 1BA4 is not 1 and parameter 0299:8FB8 is zero|9|all six|
|2|CPU RAM 1BA4 equals 1|4|positions 2 and 3 only|

Every mode writes nine program words and six coefficient values, even where
they match the initial upload. Across the differing words, mode1 changes
bits represented by mask007F0060; mode2 changes mask00620040. These masks
describe observed differences, not permitted arbitrary modifications. RAM
1BA4 is a startup latch of the output-mode parameter, as established below.
Mode coefficients are zero or numerical unity1400 under the recovered model.

An authored replacement must account for the supported global assignment
path as well as voice routing. This does not add every original output mode
as a new compiler acceptance gate or claim that rewriting these templates
with opaque constants would constitute an authored DSP program.

## Output-mode producer and selection

Startup 0000:C136/C13A selects data bank0299. C19F/C1A4 copies byte8FB6
into CPU RAM1BA4. The intervening 003B:59C0,5968,59F3 and58BA calls
preserve selector010C: their temporary bank selections are bracketed by
PUSH/POP. The EEPROM helpers reached by58BA operate on PORT1/PORT2;
their bounded data-pointer loops do not target the selector. This establishes
the startup producer; it does not enumerate every later writer of1BA4.

System Parameter1 screen0121, tuple027C:8202, binds8FB6 to metadata
02DB:5B36 with bounds0..3 and display routine01EC:AFED. That routine
indexes four ten-byte strings at02DB:5B4E: **4st, MIX, 1st+6outs, 8outs**.
Thus template2 is selected by the startup-latched **MIX** value1.
The separate8FB8 assignment field uses01EC:B011 and four-byte labels
02DB:5B76: **A/B** (0), **C/D** (1). For non-MIX modes, A/B selects
template1 and C/D selects template0. These are original UI labels and CPU
selection semantics, not a recovered definition of each internal DSP bit.

This prevents conflating the four user output modes with the three mixer
program templates. Other configuration paths may distinguish non-MIX modes;
the common template selection does not prove identical complete behavior.

## Verification and next discriminating work

`compiler/s760_mixer_program_contract.py` embeds no firmware instructions.
The auditor pins OS SHA
`3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd`,
checks the relationships, and exports only derived facts. Nine focused tests
include six rejected structural mutations, changed-image rejection and 1,536
arbitrary-word routing plans preserving unrelated bits. The original-table
audit additionally checks all 384 channel/side/destination combinations.

```powershell
python docs/firmware/os/observers/audit-mixer-program-structure.py
python -m pytest tests/toolchain/test_mixer_program_contract.py tests/toolchain/test_mixer_math.py -q
```

The combined run has 19 passing tests. See
[compact evidence](../../condensed/validation/s760-mixer-program-structure-2026-10-29.json).

The current PCM evidence uses one underlying program with supported parameter
changes. It cannot distinguish alternative meanings of low-word control
bits or reveal internal accumulator/state timing. Do not label the offline
planner an emulator, promote guessed instruction names, or issue another
identical MIX1 test. The next investigation must follow the original global
remaining runtime assignment producers and compare their valid program variants, then design
discriminating measurements using those established paths. Any eventual
instruction experiment needs a bounded stimulus and verified restoration;
an invented NOP is not an acceptable starting point.

Task25.3.5.6.3, the authored program and final SDK/hardware gates remain open.


## Follow-up search boundaries

The accepted decoded-region inventory contains one direct RAM1BA4 writer,
0000:C1A4, and the9DA5 consumer. This is not an exhaustive whole-image writer
claim. A numeric8FB6 reference in001F:4FF5 instead clears bank02BE channel
state, because4FD2/4FD6 select02BE; it is not the system output-mode producer.
Likewise, instruction targets containing8FB6 must not be treated as data
references. Startup9CA1/9CA5/9CA9 reaches0166:9D84 through the existing
CDED banked-call dispatcher after the primary mixer upload and other global
setup. This corroborates assignment as a separate post-upload transformation.

Comparing valid templates isolates low control-bit differences: mode1 changes
bits5/6 at slots152,153,157,161; mode2 changes bit6 at152,153. Other changes
are in the byte16..23 field at151,165,169,174,178 (mode1) or165,169 (mode2).
These are candidates for controlled inference, not decoded operations. The
existing physical campaign does not vary these templates and cannot select
between alternative meanings of those bits. No instruction interpreter or
silicon qualification is claimed from matching one existing program.


Expanded producer review2026-10-29: [Gemini's inventory and candidate map](ic30-isa-and-producers.md)
adds input gain/EQ, preview, input monitor and analog/digital switching paths.
All89 counted indexed accesses in the specified512KB interval independently
decode at valid instruction boundaries; all10 EQ structures satisfy the
reported field relationships. This does not exclude indirect accesses or
code elsewhere in the payload. Partial-word update sequences establish CPU
usage, not a unique full-word hardware latch implementation. The proposed
IRAM roles and pipeline timing remain hypotheses; see the
[independent review](ic30-gemini-review-2026-10-29.md). The completed Gemini
structure/arithmetic run passes22 tests. Authored program acceptance stays open.
