# Original OS Sampling versus MIDI playback

Task25.3.5.5/25.3.5.6; observed stock OS2.24 behavior, not proof of silicon
duplex capability. Two fresh native runs use unchanged IC15/OS and the existing
ROBO_TVF disk, loaded through ordinary UI controls. MIDI program/CC/note events
and mouse input drive the guest. Read-only bus taps record bank-qualified writes;
no guest RAM, CPU state or firmware is patched.

Both runs first play a normal note through wave slot4/channel0. Entering
Sampling resets all32 wave slots and downstream channels. A two-second MIDI
note experiment on the Sampling screen yields zero observed audio transactions.
Arming recording installs mode8 controls on slots4/20. Its start/stop commits
are0074:65FE/6603 and6615/661A, with C002/C000=0010 then0000.

| Run | Input model | Recording interval | MIDI sent during later stage |
| --- | --- | ---: | --- |
| First | Disabled | 0.032936875 seconds | Recording had already ended; deferred notes then start slots4/5 |
| Second | Explicit injected PCM | 2.886795625 seconds | No playback transactions while Sampling remains active |

The second run is important: a note played after an early recording stop must
not be mistaken for simultaneous playback. Screens confirm Sampling/recording
states. Modeled input establishes an exercised OS control path; it is not
analog evidence. The observed workflow suspends/defer normal MIDI playback
while Sampling owns the wave engine. Other OS modes and hardware duplex ability
remain unknown. This does not prove the hardware cannot implement duplex.

AUD6 instead assumes recording4/20 and ordinary playback5/21 can run together.
The trace does not validate that assumption. Earlier SDK playback0/12 remains
physically qualified; its success cannot qualify this simultaneous combination.

The user also reports no headphone tone during AUD6. Its code stops output
when the256-frame capture completes, approximately5.8ms at nominal44.1kHz;
the native accepted interval checks279 speaker samples (about6.3ms). There was
no seconds-long listening interval. Absence of an audible sustained tone is
therefore recorded without calling it proof of a silent output path. Hardware
duration itself was not measured. AUD6's raw input still lacks the test tones.

Next qualify capture alone with an independently supplied known analog source,
using the original record slots/profile and explicit raw-PCM/guard/restoration
checks. Keep simultaneous-duplex support and its physical gate open rather than
lowering capture thresholds or repeating a short self-loopback test unchanged.

Independent reduction:
`python docs/firmware/os/observers/audit-original-duplex.py`.
Compact evidence: `docs/condensed/validation/s760-original-sampling-midi-2026-10-28.json`.
Observer: `trace-original-duplex.py` in the same observers directory.
Raw runs: `temp/work/original-duplex2-20261028/` and
`temp/work/original-duplex-adc-20261028/`. The initial sandbox-denied MIDI run
is retained separately and supplies no observations.
