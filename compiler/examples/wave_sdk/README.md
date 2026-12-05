# Public wave-memory clients

`client.c` and `cpp_client.cpp` call only `s760_wave_transfer` from the installed
header. The BSP supplies initialization, word PIO, bounded readiness polling,
RAS_CNT ownership and failure cleanup. Applications must own a media handle,
exclusive aligned RAM buffer and sample-memory range. Active audio is rejected.

Run the `wave-sdk` SDK example to combine these ordinary clients with the
instrumented overlay acceptance host. It alternates C and C++ transfers,
rejects twenty invalid requests before initialization, retrieves a compiled
46-byte routine, executes it from CPU RAM four times, restores the 128-byte
sample-memory envelope and saves a journal. The harness supplies display/log
and read-only observations; neither client copies diagnostic assembly or MMIO.

The exact S760OV8 installed-SDK image passed on physical hardware on 2026-10-25,
qualifying this bounded public API path (task 25.3.5.2). Capacity beyond this
small range, playback concurrency and IRQ latency need separate physical evidence. Wave RAM is storage here, not direct CPU
instruction memory. `s760_wave_transfer_dma_experimental` explicitly retains
the unqualified legacy DMA path for native experiments.
