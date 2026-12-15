# OS Next waveform overview: Wave RAM read budget

The current overview stores 144 min/max pairs. For each column it reads at most the first 16 sample words in four-word `s760_wave_transfer` calls (`os/src/os_editor.c:45-84`). Each call maps the Wave RAM selector, acquires the RAS gate, reads words with IRQs masked, then restores the gate (`compiler/bsp/media.c:485-495`, `compiler/bsp/wave.asm:319-361,476-571`). The 2,304-word / 576-call maximum is independent of sample duration. Values are only representative of the **start** of each time bin, so peaks elsewhere in the bin are missed.

## Native MAME measurement

A scratch SDK diagnostic used the unmodified public `s760_wave_transfer` and the production `wave.asm` implementation. Its application was changed only in scratch to divide each 64-word transfer into sixteen four-word calls. The normal read, write, verify and restore sequence completed: overlay phase 5, stage 9, error 0, four overlay calls, restoration 1. A Lua observer measured emulated time at the `__s760_wave_word_active` and PA3/RAS gate transitions. Of 80 four-word calls, 48 were reads and 32 writes.

| Four-word call, 16 MHz MAME | Observed time |
| --- | ---: |
| Read while word routine is active (IRQs masked) | 77.625 µs, or 19.406 µs per word |
| Read from gate acquisition to release | 270.5 µs, or 67.625 µs per word amortized |
| Write while word routine is active | 73.375 µs |
| Write from gate acquisition to release | 266.25 µs |

The gate interval excludes C validation, media lock acquisition/release, the beginning/end of gate helper calls, bin math, and drawing. Thus **270.5 µs is a lower bound on a complete four-word read call**, and the current 576-call overview spends at least 155.8 ms in those intervals. At 144 columns, a 250 ms read-only budget permits at most six such calls, or **24 words per column**, before the excluded work. With 288 separate columns, the same ceiling is 12 words per column. The physical S-760 has not been timed by this probe.

| Sample duration | At 32 kHz: full words/column, minimum read time | At 48 kHz: full words/column, minimum read time |
| --- | ---: | ---: |
| 2 s | 445; 4.36 s | 667; 6.50 s |
| 10 s | 2,223; 21.66 s | 3,334; 32.49 s |
| 30 s | 6,667; 64.93 s | 10,000; 97.38 s |

These full-bin times use `144 × ceil(words per bin / 4) × 270.5 µs`, so they exclude the same overhead. They show that true min/max over every sample cannot meet 250 ms with the current four-word SDK path. Spread sampling can improve representativeness within that budget but does not guarantee capturing every transient. A staged or cached scan would be needed for true min/max at long durations.

The MIDI RX ring holds 128 bytes (`os/src/os_main.c:392-394`). At full 31,250-bit/s MIDI, a 127-byte usable ring fills in about 40.6 ms without foreground draining. The waveform builder does not call `hw_midi_service_nested()` between columns; that helper is used in display writers. Four-word calls keep individual IRQ-off intervals below one MIDI byte time (320 µs), but a long synchronous scan can still fill the ring. An improved builder needs explicit service/yield points or incremental work, and physical MIDI stress verification.

## Rebuild sites

The five `os_ui.c` call sites are event-driven: SysEx record (`212`), Sample-page record (`776`), selecting a different sample by click (`1114`), quick sampling (`1241`), and loading a new sample from the browser (`1409`). `os_editor_normalize()` also rebuilds after modifying audio (`os_editor.c:322`). `os_editor_auto_slice()` rebuilds only when the cached overview is invalid or belongs to another sample (`os_editor.c:141-145`). CRT and LCD drawing consume `wave_min[]`/`wave_max[]`; neither rebuilds them once per screen draw.

## Reproduction and scope

Run `python temp/work/waveform-442/bench_sdk.py --run-name native6` from the repository root, choosing an unused `native*` name. The observer report is `temp/work/waveform-442/sdk-four-word-v2/<run-name>/timing.json`; the same directory contains the boot observation. The scratch-built image is `temp/work/waveform-442/sdk-four-word-v2/build/S760DIAG.IMG` (SHA256 `fa20c4dd3e1d854998c9e5c737cc028b541b28d4c63a3b9dd78d1fc99f72a5e6`). MAME SHA256: `1c8ad3ace9a61ba76e1e53944ff97b5557f97552c41ef508a9e0ac5094452e9a`; IC15 SHA256: `ef3b095445bbc1213e1b7ab38dc32a12dc2a0cb6aee3a7b845ff648c1941efc6`. The probe uses a modified scratch diagnostic application, not a production OS Next build or a hardware measurement. MAME's modeled MMIO and CPU timing can differ from physical hardware.
