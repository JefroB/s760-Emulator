# Physical CRT drawing throughput — 2026-10-25

The returned S760FPS disk validates all six automatic tests. IMG_0727 shows readable final CRT output; every displayed number agrees with the extracted journal. The same reported S-760, selectable GB-6 IC15, writable Gotek and S-video-to-HDMI setup is used; the installed ROM was not independently redumped.

| Workload | Physical result | Native reference |
| --- | ---: | ---: |
| Scalar8 x128 words |770.273ms|603.625ms|
| Batched8 x128 words |40.495ms|28.354ms|
| Equal-workload improvement |19.02x|21.29x|
| Prebuilt320x200 full-buffer uploads |1.59/s|2.28/s|
| Twice-sized640 buffer transfers |0.79/s|1.14/s|
|128x32 moving-region maximum |16.74/s|22.98/s|
| Same region, best-effort30/s target |16.75/s|22.97/s|

Batching substantially reduces the measured authored transfer overhead. Full-buffer uploads still take about628ms each; the partial-region update takes about60ms. Updating changed regions is therefore useful for interactive UI work. This experiment does not identify maximum silicon bandwidth, total generated-page latency or monitor refresh. The640 case keeps the normal display mode and only changes transfer length. The30/s target is limited by the actual upload workload.

Full320 readback took853.959ms, measured separately from four uploads;640-size readback took1716.560ms. Partial readbacks took139.797ms and139.448ms. Raw tick conversion assumes nominal1MHz Timer1 and is not external clock calibration. The largest sampled gap was2467ticks, below one16-bit timer wrap. Native timings are optimistic by workload-dependent amounts (physical upload duration1.28..1.44 times native); BUG-271 tracks the discrepancy without assigning an unproven cause.

Only reserved journal sectors2053..2064 changed. All program/non-log bytes remain identical to the qualified pristine image, all six attempts are automatic Pass, and the build identifier matches. Guard/state and transfer readback checks passed as recorded by the guest. The final photograph supports readable output; no independent physical capture of every timed pixel update or tearing behavior was supplied.

Pristine image SHA256: `a1f05761c4c7d79267ae765db7bc291448f9954c1562caaf3f67db395fb3c7c9`. Returned SHA256: `684f8e5da0a3fefbbb0ce56e1db6e5c3917d36d377d3f2997f084736a4e0fe17`. [Compact evidence](../condensed/validation/s760-crt-performance-physical-2026-10-25.json) retains raw payloads/counts, comparisons and photo identity. The returned binary and original photo are preserved unchanged in ignored scratch. Reproduce extraction with `python -m compiler.s760_crt_benchmark --extract PATH/TO/USED.IMG`.

Task25.2.7 is complete for this bounded physical measurement/review. BUG-270's per-transfer overhead is fixed with a19.02x physical improvement. BUG-271, BUG-269 and the full task25 hardware/subsystem gate remain open. See [native benchmark design and validation](../testing/s760-crt-performance-2026-10-25.md).
