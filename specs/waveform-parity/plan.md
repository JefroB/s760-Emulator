# Implementation plan: waveform-parity

## Architecture

- Add `os/include/os_waveform.h` with a pure 288-bin streaming min/max builder. Use quotient/remainder bin boundaries so 16M-word samples need no overflowing `position * 288` and no 64-bit division. Quantize signed PCM16 to signed 8-bit only after per-bin extrema are known.
- The RAM-capacity experiment ruled out a new 576-byte CPU buffer. The work in progress emits eight completed columns at a time into a reserved Wave RAM cache: base `0x009000`, 289 words per slot (288 pairs plus exact peak), at most 32 slots, ending at `0x00B420`. This lies above the audition range and below user PCM. The cache is derived data, not sample PCM.
- Pack cache slot and validity into unused high bits of `os_loaded_sample.source_fs`; the exact peak lives in the cache's final word. Assign a free slot before permanent load and carry it with the sample struct during list compaction. Stream Roland sectors via an OS-owned sink (using the public `s760_roland_stream_sample` API); Akai/WAV use the existing PCM sink. Feed builder from the same buffers written to Wave RAM and emit in eight-word transfers during load. Cache write failure leaves sample load intact and marks cache invalid.
- `os_editor_build_waveform` reads a valid cache in 8-word bursts into the existing 144-column LCD/analysis table, combining adjacent pairs. CRT reads 288 cache words in bounded bursts when drawing. Without a cache, read two short contiguous slices distributed across each of 144 bins, at most 16 words/bin, and duplicate each bin into two CRT columns. Failed reads leave `wave_valid=0`.
- Invalidate a sample's cached envelope when editor operations alter PCM or the displayed sample duration. Keep cache on parameter-only loop changes and defragmentation that preserve sample bytes. New slices sharing PCM get no copied cache validity unless their view is identical.
- Render all 288 CRT columns adjacently with a single signed-8-bit to ±32px conversion. LCD projects each adjacent pair to one of 144 columns with min(minima)/max(maxima), using one conversion to ±11px. Preserve existing markers and UI card geometry.

## Constraints and failure handling

The code runs on MCS-96 with bounded near RAM and resident bank veneers. The verified image's bank map has a 3,840-byte veneer pool with 111 bytes free after task #447's capacity work. Waveform cache transfers use eight-word bursts; source PCM writes are split to at most 16 words. Native timing qualification measures every active transfer, including short tails. Preserve the shared checkout's unrelated edits.

## Verification

1. Pure reducer tests for eight isolated impulses, negative extrema, zero/short inputs, exact and partial bins, 16M boundary, and fixed amplitude quantization.
2. Host storage/editor tests for cache slot identity, invalidation, bounded fallback reads, and LCD pair projection.
3. OS image build for static RAM, code bank, and linker limits.
4. Native MAME screenshot and trace using the documented impulse fixture; compare with `docs/investigations/waveform-442/original-os.md`. Run the focused OS/MIDI regressions once after build.

## Limits

This reproduces the observed peak-preserving overview, not the unknown original algorithm or second zoom pane. Recording and destructive edits display the bounded fallback until their PCM is streamed through an exact builder. Physical MIDI timing remains a separate acceptance layer.
