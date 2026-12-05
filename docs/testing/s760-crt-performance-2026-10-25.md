# CRT drawing performance benchmark — 2026-10-25

The user reported slow drawing after the physical CRT pattern/dialog pass. The authored adapter now maps MMIO once per bounded block of at most128 words, retaining readiness before every word, high/low ordering, two timeout bounds, selector/interrupt restoration and VRAM readback. The scalar control remains available. This is a local diagnostic adapter, not promotion of unqualified hardware behavior to the general BSP.

[Compact evidence](../condensed/validation/s760-crt-performance-native-2026-10-25.json) pins source/tool/runtime/ROM/native/image identities, raw Timer1 and independent native elapsed times, guards and fault controls. Native results:

| Workload | Measurement |
|---|---:|
| Scalar8 x128 words |603625 nominal microseconds|
| Batched8 x128 words |28354 nominal microseconds|
| Equal-workload speedup |21.29x|
| Prebuilt320x200 background upload |2.28 updates/s|
| Twice-sized640 buffer transfer |1.14 buffers/s|
|128x32 moving region, maximum |22.98 updates/s|
| Same region, best-effort30/s target |22.97 updates/s|

The clock assumption is16MHz crystal /16 = nominal1MHz Timer1. Intel's 80C196KB guide defines two oscillator periods per state and eight states per Timer1 tick; the service notes identify the16MHz CPU crystal. [CPU clock evidence](../hardware/cpu-power-modes.md) records the board/manual provenance; the [Intel guide](https://www.syndex.org/kernels/196/27065103.pdf), printedpp3 and§7.1, supplies the timing definition. Raw unsigned16-bit deltas are sampled and accumulated into32 bits, including multiple timer wraps within a transfer. Independent native start/end marks agree within2ms plus2%; the largest observed sample gap is1948 ticks. No oscillator calibration is claimed.

Full-buffer inputs are prebuilt, identical across updates and keep the screen from flashing. Their generation and separately measured readback are outside upload timing. Partial-region timing includes generating the moving bar and uploading it. The640 case changes only transfer length; it does not select a640 display mode. These results measure completed VRAM uploads, not monitor scan refresh, retrace synchronization, tearing, end-to-end UI page latency or maximum silicon bandwidth. A30/s target cannot overcome a slower transfer path. Native timing remains separate from the physical measurements linked below.

The exact image passes with both stock and GB-6-patched IC15. Checks cover the real cold loader, startup witnesses, zero protocol violations, unchanged inherited glyphs, exact independently rasterized final framebuffer, guards, bank/stack/IRQ state, invalid calls without VDP transactions, six journal results and unchanged bytes outside log sectors2053..2064. A direct assembly call tests restoration before C bank veneers can mask a selector defect. Busy and bad-restoration variants stop before results are written; a deliberately halved timebase is rejected by independent native elapsed-time checks for all six cases. The optimized pattern/dialog workflow also passes the independent raster/protocol observer; unpaced, wrong-colour and busy controls are detected. A host payload-format rejection test passes. No native C++ was changed for these results.

The published authored image is `compiler/dist/s760-crt-performance-20261025/S760FPS.IMG`, SHA256 `a1f05761c4c7d79267ae765db7bc291448f9954c1562caaf3f67db395fb3c7c9`. It includes sources, map, manifest, checks, native reference and instructions. Boot a writable working copy on the already tested Gotek/GB-6 setup, wait for F1 START TIMED TESTS, then press/release F1 once. The six cases run automatically. Wait for CRT SPEED RESULTS SAVED, photograph both screens, wait for drive activity to stop, power off, and return the used image under a different filename. The image retains raw draw/readback ticks, counts and nominal frequency in its journal. No MIDI cable is needed.

Extract from the repository root:

    python -m compiler.s760_crt_benchmark --extract PATH/TO/USED.IMG

Tasks25.1.4.2/.3 complete the bounded native optimization and benchmark package. The subsequent physical review below completes task25.2.7 and resolves BUG-270. [Prior physical drawing qualification](../hardware/crt-physical-qualification-2026-10-25.md) remains valid for its exact original image; BUG-269's native640/light-dark rendering gap and the full task25 subsystem matrix remain open.


Physical follow-up2026-10-25: [returned-image review](../hardware/crt-performance-physical-2026-10-25.md) completes25.2.7. Measured improvement19.02x; full3201.59/s and partial16.74/s. BUG-270 is fixed; BUG-271 tracks optimistic native timing. The native numbers above remain native historical measurements.
