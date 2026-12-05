# Audio interface contracts: wider decompiler-led investigation

ISO1's working control produces strong tones while the authored stage is
near-silent despite matching high-word readback. Startup and per-note commands
alone are insufficient scope. The research boundary is the supported signal
path through sample RAM/IC20 voice scheduling, IC29 filter/amplitude processing,
IC30 mixing/EQ, output assignment, clocks and board gating. This is focused
audio research, not a claim to understand the complete OS.

## Three identities must remain distinct

Read-only observation of the unchanged original OS, exercised by24 ordinary
scheduled MIDI notes, confirms all24 logical channels:

| Identity | Established relationship | Evidence layer |
|---|---|---|
| Logical voice / TVF channel | R84,0..23; D040 receives that value |5,000 native original-OS channel writes across24 channels |
| Per-channel word offset | R86=2×R84 |24 routing events plus original instruction anchors |
| IC20 voice slot | channel+4 for0..11; channel+8 for12..23 |24 original-OS position writes and002D:9B31..9B3F |
| IC30 input-event position | Separate conditional order, described below |Static candidate interpretation; absolute hardware phase unresolved |

The bounded original loops at002D:9AFB/9B1C explicitly double the logical index
and bound it below24. Helper9B31 adds4, adds4 again above channel11, then shifts
by4 for the IC20 slot-window address. The observed position-store trace PC9ACF
is the **post-instruction** address of the store at9ACA. No firmware or guest
register was forced. WSR0 and data-window selector0400 were recorded and checked.

For example, playback logical channels1/13 use IC20 slots5/21 and TVF channels
1/13. This confirms those existing BSP choices in the bounded setup; it does
not make those numbers the chronological IC30 input-event ordinals.

## A conditional counterexample to the current playback model

The retained candidate interpretation of the original program includes two
deferred voice scratch paths. Under its192-slot envelope and bit1-event
hypothesis, the two surviving absolute phases are0 and96. At phase0, the
event-order list is logical channels20,21,22,23,0,1,...,19: a four-voice rotation
from the authored model's synthetic0,1,...,23 supply order. At phase96, the
half-frame is rotated again. Both place test channels1/13 at event ordinals
5/17, in opposite order.

The authored program enables its own channel1/13 gains at ordinals1/13.
With the synthetic identity input order, the mathematical test produces the
expected stereo samples. With **either** original-compatible candidate order,
the same program and gains produce zeros on all modeled outputs. Thus the
passing model test did not establish the upstream channel-to-input contract.
`compiler/s760_mixer_voice_order.py` derives these constraints; the offline
renderer now accepts an explicit input permutation. Its retained default
identity order is documented as a synthetic mathematical fixture.

This is a consistency failure between assumptions, not measured IC29 bus timing
or proof that a four-position change alone will fix the hardware. The input
event role, operand timing, deferred-cell interpretation and192-slot envelope
are still assumptions. Low-word/coefficient delivery, bit7, arithmetic limits,
serial output timing and recording behavior remain separate open questions.
No SDK default or new hardware disk was changed by this research.

## Decompiler correction and reusable inputs

The decompiler previously labeled numericD018/D034/D036 operands as resident
VDP ports regardless of data mapping. That mislabels the audio command and
amplitude target writes. BUG-306 fixes this by leaving unqualified aliases
unresolved and accepting explicit region MMIO contexts from versioned metadata.
Fetch page alone never selects a data context. Generated JSON and pseudocode
retain the required condition and its evidence.

The analysis manifest `os_audio_interface_research.json` now covers routing,
amplitude command/writer, channel-slot callers, board mute/clock selection and
clock latching. The contexts in `s760_mmio_contexts.json` name IC20 host ports,
TVF/amplitude ports and the mixer host interface only under an explicit caller
mapping. Six regenerated routines contain182 decoded instructions with zero
warnings. Six unresolved external edges remain visible. Exported source rebuilds
the identified OS image byte-for-byte; this verifies preservation, not semantics.

## Remaining research in dependency order

1. Establish the upstream input delivery/phase contract, starting from the
   original program's CPU channel bindings and deferred paths. Keep both phase
   alternatives visible until independent evidence distinguishes them.
2. Check low-word/coefficient delivery and distinguish instruction/control
   hypotheses using the working program's producer-to-consumer paths. Do not
   accept agreement with the candidate interpreter as hardware proof.
3. Trace clock/rate producers alongside playback increment, capture clock,
   coefficient-table selection, mute and ownership transitions. Preserve the
   current44.1kHz scope of physical evidence; other rates remain explicitly
   unqualified until tested.
4. Reintegrate only the supported, justified contracts into ordinary SDK calls,
   then use a batched physical comparison to qualify playback and capture.

Reproduce the bounded views with the normal analyzer, exporter and decompiler
against the new manifest. The current private generated project is under
`temp/work/audio-interface-research2-20261030/`. Auditors:

```powershell
python docs/firmware/os/observers/audit-audio-interface-order.py
python docs/firmware/os/observers/audit-audio-channel-identity.py
```

The unchanged-OS observer is `trace-audio-channel-identity.py --mode stock --work
temp/work/<fresh-name>`; the existing auditor pins the current capture path.
Raw trace contains8,880 events. Five altered index/context/channel controls are
rejected.47 focused research/decompiler checks and36 export/layout/schedule
checks pass (overlapping suites; not an aggregate unique-test count).

[Conditional order evidence](../../condensed/validation/s760-audio-interface-order-2026-10-30.json).
[Original CPU channel evidence](../../condensed/validation/s760-audio-channel-identity-2026-10-30.json).
[Physical ISO1 comparison](../../hardware/mixer-isolation-physical-2026-10-30.md).
Task25/25.3.5.6 and BUG-305 remain open. Classified-byte coverage was not
recomputed; overall OS semantic understanding remains unquantified.

### 2026-10-31 input-phase correction / ISO2 candidate

The earlier comparison rotated phase labels without the corresponding input delay. Replay now normalizes both: the retained phases share consumer order 20,21,22,23,0..19. Forty-eight channel/phase probes verify conditional gain ownership. Original dated evidence is preserved; see docs/condensed/validation/s760-audio-interface-order-2026-10-31.json. This does not prove electrical input timing.

ISO2 changes four compiled live gain selectors only; the working control and 200 program words match ISO1. Twenty-six focused tests and seven native controls pass; two return parsers reject five corruption controls. Physical result pending. Procedure: docs/testing/s760-mixer-isolation2-2026-10-31.md. Task 25.3.5.6.3.5.2 stays open; low-word/coefficient execution and wider clock/output ownership remain open. No SDK default or coverage count promoted.

### 2026-10-31 ISO2 physical return

Both working-control and corrected authored stages pass physical stereo capture. Expected-tone fractions: control .996691/.987340, authored .996553/.987200; stable crossings16/32 both. All800 high words match, capture/guard errors0, restoration1. Two parsers validate28 records and only sectors2053–2080 changed;635 frozen hashes verify. Four gain-selector changes restore bounded authored output; this supports the input-binding correction without proving absolute phase or all channels/rates. Integrate into the shared profile before promoting defaults or closing task25. See docs/hardware/mixer-isolation2-physical-2026-10-31.md.

### 2026-10-31 AUT3 standalone physical pass

User-returned AUT3 passes from cold boot without the compatibility-control stage. Two decoders agree on10 records/256 frames; expected-tone fractions .996582/.987318, stable crossings16/32, capture/guard errors0, restoration1. Only2053–2062 change;329 package hashes verify and five corruption controls reject. Shared authored binding/lifecycle now has bounded standalone physical qualification for logical1/13 at44.1kHz. BUG-305 fixed for this case. Broader channel/phase, rate/EQ and parent task25 gates remain open; full regressions still running. Evidence: docs/hardware/authored-shared-physical-2026-10-31.md.
