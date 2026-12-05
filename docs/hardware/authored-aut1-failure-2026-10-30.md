# Authored AUT1: physical audio failure

User returned S760AUT1 after reporting audio failure. The preserved return SHA256
is `2663ceed86eed6d2c50faf72fe5bb1ce1b3fa723ef237c54a170a940bdd3a2f5`;
build `c81474c94594fd89a6c2581262489f8d` matches the delivered candidate.

The normal decoder and an independent stdlib parser agree: ten valid records,
256 stereo frames, capture error0, separate guard/ownership0, scratch restored1,
and no clipping. Only journal sectors2053–2062 changed;620 frozen files verify.
Five repaired/unrepaired corruptions are rejected by the independent audit.

Both channels range from-23 to+4. Expected-tone energy fractions are0.002119
left and0.000449 right; stable crossing counts are2/2 rather than16/32.
This is a genuine failed audio result, not missing markers or failed logging.
Earlier private-profile DUP1 measured roughly±1300 and strong expected tones.
Levels are uncalibrated, and this comparison alone does not identify the cause.

AUT1 uploads the newly generated mixer and writes relocated gains. Native
playback uses an experimental pipeline model; native capture bypasses it.
Thus native success did not establish the generated input/DC/EQ/serial path
on hardware. Missing physical playback and missing physical recording remain
distinct possibilities until isolated. No claim about cables or analog hardware
is justified by this return.

BUG-305 and task25.3.5.6 remain open. Retain the passing private-profile evidence
without extending it to the replacement. The next investigation must distinguish
audible playback from recording failure and compare the authored control/dataflow
contract with the maintained original producer evidence before another swap.

Reproduce: `python docs/firmware/os/observers/audit-authored-aut1-return.py`.
[Compact audit](../condensed/validation/s760-authored-aut1-return-2026-10-30.json).
Raw image and complete decode remain under `temp/work/authored-aut1-return-20261030/`.

## Listening confirmation

The user confirms no steady tones were audible during AUT1's three-second interval.
This adds an independent operator observation of missing playback to the low-level
captured signal. Prioritize the authored playback program/control/voice-to-output
path. This does not independently qualify the generated recording path or identify
which mixer operation is wrong; the capture may have an additional problem.

## Command omission identified in the compiled candidate

The frozen AUT1 native bus contains exactly one audio-aperture D018 write:
reset command0019. The known-working private note sequence includes000E before
the amplitude update and001B afterward. Original instructions at002D:85BA and
85E4 establish the stores; the intervening85D2 call targets46D1 and85D5 targets
46C2 (amplitude writer/delay under fetch selector001F). The trace records
post-store PCs85BF/85E9, not instruction starts. Keep that distinction in future
audits. This is physical address101018, not the resident VDP port.

The existing native audio model does not interpret these command semantics.
Consequently the native PCM pass cannot rule out this omission as a playback
prerequisite. It also does not prove that adding001B alone will fix AUT1, or
that the independently generated mixer is otherwise correct. Preserve command
ordering and settling when designing the next controlled comparison.

The reusable bounded analysis manifest is
`scripts/firmware_manifests/os_amplitude_command_window.json`. Reproduce with
`python docs/firmware/os/observers/audit-aut1-amplitude-command.py`.
It checks pinned original instructions, baseline trace and actual frozen AUT1
bus, with zero decode warnings or gaps in the declared window.
[Compact evidence](../condensed/validation/s760-aut1-amplitude-command-2026-10-30.json).
No replacement image or SDK default has been changed by this investigation.

Follow-up: [AUT2 controlled comparison](../testing/s760-authored-audio2-2026-10-30.md)
restores the complete scalar note lifecycle while retaining the identical mixer
bus projection. Its native checks pass; the physical return below fails.

## AUT2 return

Preserved return SHA256:
`6ba8fb749ec2ef528377c8fa687086ed3162603ef758c52ae8e91f4c2db27d35`.
The expected build7a92e90fde97783afac4bd5d4c71661e matches. Both the normal
decoder and independent observer validate ten records,256 frames, capture
error0, guards0 and scratch restoration. Only journal sectors2053–2062 changed.
All626 frozen hashes verify; CRC, identity, guard, raw-sample and outside-journal
corruption controls are rejected. The operator reports silence again.

| Observation | AUT1 | AUT2 |
|---|---|---|
| Channel ranges | both−23..4 | both−22..4 |
| Stable crossings |2/2|2/2|
| Expected-tone fractions L/R |0.002119 /0.000449|0.001841 /0.00002484|
| Guard errors / restored |0 / yes|0 / yes|
| Audible steady tones |none|none|

The restored scalar note lifecycle did not resolve playback with the generated
mixer. This does not prove the commands are unnecessary, nor identify one bad
mixer instruction. The next investigation must isolate the generated mixer
program/upload/output contract from the known-working compatibility profile;
another identical scalar-command rerun is not justified. Recording behavior
remains unqualified because there was no audible playback stimulus.

Reproduce:
`python docs/firmware/os/observers/audit-authored-aut1-return.py --image temp/work/authored-aut2-return-20261030/S760AUT2.IMG --package compiler/dist/s760-authored-audio2-20261030`.
The observer now accepts a package/image pair and reads the pinned build identity
from its verified package metadata. Its original AUT1 invocation still passes.
[Compact AUT2 evidence](../condensed/validation/s760-authored-aut2-return-2026-10-30.json).

Next hardware package: [ISO1 working-control/authored comparison](../testing/s760-mixer-isolation-2026-10-30.md)
adds settled program high-word observations to both captures. Its physical
result is pending; it does not claim the generated mixer is fixed.
