# Audio qualification review after AUD4

The repeated hardware failures warrant correcting the qualification contract
before issuing another candidate. This review changes no firmware, BSP,
emulator executable or delivered disk. The AUD4 return remains preserved.

## Confirmed endpoint discrepancy

The original OS constructs the recording start descriptor at 0074:665C and
the end descriptor at 667B. For start S and allocation extent N, these are
S<<8 and (S+N-1)<<8. Stereo's second start is the first end plus one word
(6693). Routine66CD writes (S-1)<<8 to parameters3/4 and the end descriptor
unchanged to parameters5/6. Routine677D subtracts another word from that end
descriptor before writing integer parameters0/1.

The preserved original trace independently checks the formula: left start8,
right start7FE608, extent7FE600, left parameters5/6=7FE60700 and
parameters0/1=7FE606. Both stereo channels match. AUD4's formula instead
produces parameters5/6=(S+N)<<8 and parameters0/1=S+N-1. It is one word
higher at both endpoints. This is a confirmed difference, not proof that it
caused the timeout or that decrementing these values alone fixes capture.

The audio protocol oracle used start+255 and start+256 for a256-frame buffer,
the same values as the BSP. Its bounds check therefore did not independently
establish agreement with the original descriptors. Earlier successful native
checks remain reproducible, but their recording-boundary qualification claim
is withdrawn. Task25.3.5.5 is reopened.

## Completion needs separate evidence

Original routine0074:5CE5 compares current and previous positions, branches on
backward movement, and can stop or revise the endpoint. Routine6369 explicitly
calculates distance across the end/start descriptors when the position moves
below the previous block position. AUD4's wait loop only tests whether the
current position minus start has reached the requested frame count.

The native ADC writes through parameter0/1 inclusively, increments the position
once per frame, and then leaves it at endpoint+1. It neither wraps this capture
position nor implements the original descriptor-based progress protocol.
Therefore its successful wait cannot qualify hardware completion. The physical
return contains only the final position86 and raw flat samples; it cannot tell
whether the position stalled, wrapped, or followed another device behavior.
No success threshold has been lowered, and flat data is still a failure.

## Playback audit is also incomplete

Original001F:52B6 initializes global TVF registersD014=17,D016=0,D018=19 and
all32 channels. Original523C configures the MEQ aperture, including
D800=0004 then0104, D804=0206 and24 paired clearing transactions. These
global writes appear in the preserved stock trace. AUD4 added selected-channel
setup but does not provide this global initialization. The separately identified
200-entry mixer program and per-note routing commands also remain unresolved.
These are separate prerequisites; none is established as the sole physical cause.

## Evidence and release gate

[Independent audit](observers/audit-audio-boundaries.py) pins the original OS,
decodes366 instructions, checks both captured stereo descriptor sets, rejects
the BSP endpoint formula, records original global startup writes, and verifies
all frozen AUD4 package hashes. It imports no compiler decoder or BSP oracle.
[Compact evidence](../../condensed/validation/s760-audio-boundary-audit-2026-10-27.json)
contains identities and instruction/bus witnesses; raw captures remain local.

Replay from the repository root:

```powershell
python docs/firmware/os/observers/audit-audio-boundaries.py
```

Before another general loopback candidate: reconcile the bounded recording
descriptor/completion contract; derive endpoint expectations independently;
qualify generated calls and failure cleanup; resolve global playback and mixer
startup. If a narrowly scoped hardware observation is still necessary, it must
record position history and explicitly distinguish that measurement from audio
acceptance. Repeating an identical test or swapping cables cannot resolve the
known software-contract gaps. BUG-287/288/289 and task25 remain open.
