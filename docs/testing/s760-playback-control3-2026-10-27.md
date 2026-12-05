# S760PLY3 clean SDK playback comparison

Boot **S760PLY3.IMG** and listen through outputs1/2 or headphones. Press F1 to
start, then answer four questions:

1. **SDK PLAYBACK CONTROL**: left, then right.
2. **REFERENCE PLAYBACK CONTROL**: left, then right.

Use Value/the GB-6 ball to choose HEARD TONE, SILENT, RETRY or NOT TESTED. Press
F1, select CONFIRM, then press F1 again. Each tone stops after approximately20
seconds. Allow LOADING REFERENCE WAIT to finish. After PLAYBACK ANSWERS SAVED,
wait for Gotek activity to stop, power off and return the used image on K:.
If stopped, photograph the ERROR BLOCK/EVENT FDC/ST DMA lines; F1 cannot resume.

The SDK cases run first on a cold boot. They call the ordinary public
`s760_audio_play` API with a tone buffer on one side and a zero buffer on the
other. There is no private voice-start call, reference replay or manual routing
in those cases. The shared BSP now supplies the original auxiliary-parameter2
start transaction implicitly, through the same19-instruction mapping/IRQ-safe
sequence that made PLY2's reference control audible. Duplex callers receive it
for playback slots5/21; recording slots are unchanged.

The reference cases then use the known-working private setup. Their original
resources remain confined to the local test image/package, not SDK defaults.
This ordering prevents a prior reference setup from making the SDK cases pass.
Only the reference cases read the reserved resources:32 bounded reads per full
run. Corrupting a reference block still lets both SDK cases complete before the
reference loader rejects it.

Public API defaults and existing boundaries/completion are otherwise unchanged.
The native renderer still ignores the auxiliary start bank; independent bus
checks reject a compiled omission even when native PCM and injected ADC pass.
The reference resources and explicit clock/board ownership remain as documented
for PLY2. Wave scratch is restored after the questions; reference mixer state
lasts until power-off. This is a boot-isolated diagnostic.

## Qualification

The shared change passes62 checks:26 audio,35 media/integrated/SDK regressions
and one mixed C/C++ caller test. The C++ test independently observes the correct
auxiliary transactions for solo4/20 and duplex5/21, word accesses, mapping and
masked IRQ state. Its initial expected interrupt polarity was wrong (512 versus
the established masked value0); that test-only expectation was corrected and
rerun, retaining the failed report and the unchanged driver.

Ten diagnostic workflows verify answers, retries, cancellation, protection,
cutoff, reference corruption and GB-6. Independent audits check selected-channel
tone content, silence after stop, wave restoration, journal integrity,4,948
reference transactions, exact SDK start transactions and absence of reference
setup in the SDK cases. All authored sections and six audio helpers are decoded
independently. Native answers and native sound remain synthetic evidence;
hardware qualification of the clean SDK path is pending.

The prior PLY2 [physical result](../hardware/playback2-physical-pass-2026-10-27.md)
qualifies audible left/right reference playback. This disk determines whether
the supported SDK boot profile still needs any additional global/mixer setup.
Capture and complete task25 acceptance remain separate open work.
