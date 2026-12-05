# Public SDK wave-memory promotion

Tasks 25.3.5.1 and 25.3.5.2 are complete for the bounded wave API. The returned
S760OV8 image passed [physical qualification](../hardware/sdk-wave-physical-qualification-2026-10-25.md).
The parent 25.3.5 remains open for controller, display and optimization defaults.

The [V7 physical pass](../hardware/wave-program-overlay-physical-2026-10-25.md)
qualified the bounded diagnostic combination. `s760_wave_transfer` now owns
that initialization and word-PIO protocol inside the BSP. Application C/C++
code supplies a media handle, word address, aligned buffer, byte count and
timeout. It needs no private initialization, gate or MMIO routine. The separate
`s760_wave_transfer_dma_experimental` preserves the legacy native DMA experiment;
it is never selected as a fallback.

The first valid transfer under an owner performs the 680-write initialization.
Invalid requests and active audio are rejected first. Each transfer clears only
F000 bit 3, preserves other bits, and restores the incoming bit on success or
failure. Each word keeps its device mapping through address setup, sixteen NOPs,
dummy read when needed, ready polling and data. Read-address decrement handles
32-bit borrow. Polling is bounded by caller ticks and an iteration cap, with
no automatic write retry. A transfer error may leave partial data; applications
still own allocation and content recovery. Initialization and each word exclude
IRQs; physical worst-case latency is not established.

## Verification

The [compact record](../condensed/validation/s760-sdk-wave-promotion-native-2026-10-25.json)
identifies sources, runtime, SDK archive, firmware, native executable and
controls. The source-first build checks linked instructions against the pinned
MCS96 disassembler. No native executable or original firmware was modified.

- The isolated installed SDK verifies 562 files and builds both ordinary public
  clients with `python -I -S`. The C client makes three transfers and C++ makes
  two; twenty invalid requests cause no observed hardware writes or initial
  initialization. Caller selectors, stack and IRQ/WSR checks pass.
- The exact new image passes stock and GB-6 IC15 cold boots. Independent
  observation sees 680 ordered initialization writes once, 320 PIO transactions,
  no selector changes within them, and D1 during every transaction. Five D1/D9
  acquisition/restoration pairs replace the diagnostic's single outer pair.
- All 46 compiled routine bytes are retrieved before four independently traced
  calls from CPU RAM 0x39BC. Results are 8835/7669/9C32/1234. The native 128-byte
  scratch envelope is restored exactly; adjacent bytes and all disk sectors
  except reserved journal 2053/2054 remain unchanged.
- Eleven wave tests cover the positive, eight negative controls, and O0/O2
  native address-carry/audio-busy/media-handoff checks. Timeout restores the
  gate and saves a failure; missing dummy reads or wrong code/results cannot
  pass. The omitted-init and selector-churn controls expose model permissiveness
  and are rejected by independent host oracles. The missing-gate case is also
  rejected by the application and bus oracle.
- Sixteen legacy media/DMA/audio regressions, four host decoder checks, and
  four SDK packaging/relocation/rejection tests pass: 35 focused tests total.
  The host-only decoder run deselects the older eleven-case diagnostic native
  matrix; a fresh legacy positive build/stock boot additionally passes after
  fixing BUG-278's extracted-label collision. Success and timeout CRT frames
  were inspected.

The two client files under `compiler/examples/wave_sdk` contain only public
API calls. Display, journal and read-only measurement plumbing remain in the
acceptance harness. This does not promote the diagnostic CRT adapter to a
normal display-library default.

Reproduce with `tests/toolchain/test_wave_sdk.py`,
`tests/toolchain/test_bsp_media.py`, the host cases in
`tests/toolchain/test_wave_overlay.py`, and `tests/toolchain/test_sdk_package.py`.
The packaged example is `compiler/sdk/run_example.py wave-sdk` with explicit
runtime, MAME, ROM and fresh work directory arguments; see the SDK example guide.
The C++ clients use the common C ABI/runtime and do not require C++ library
objects. External ROM and MAME paths remain explicit prerequisites.

## Physical candidate

Use a new writable copy of
`compiler/dist/s760-sdk-wave-20261025/S760OV8.IMG` on the same Gotek and
GB-6-selectable IC15 setup. No audio or MIDI cable is needed. Boot, wait for the
prompt, and press/release **front-panel F1 once**. Expected final screen:
`OVERLAY PASSED LOG SAVED`, ERROR 0000, CALLS 0004, RESTORED 0001,
FAILED STAGE 0000, IDX FFFF / N 0000. Wait for Gotek activity to stop, photograph
both screens, power off and return the used image even on failure.

The extra C/C++ counts, twenty rejected requests and caller-state check are
in the 444-byte journal result; the visible result retains the V7 layout.
Extract with `python -m compiler.s760_overlay_probe --extract PATH/TO/S760OV8.IMG`.

- Image SHA256: `1da91f8a2fb8e0f62ef4b6197ed2080fd1eb194ac8fad1c19805d004781d5294`.
- Build ID: `13d62f6ece82fe5c39be515980f92a40`.

The gate lifetime and initialization timing differ from V7; the separate
S760OV8 physical return now qualifies this bounded API path. The log confirms
3 C / 2 C++ transfers, 20 rejected requests, zero state errors, exact data,
four correct results and successful restoration. Only the reserved log sectors
changed. BUG-276 is fixed for this path; BUG-277 remains open for the permissive
native RAS_CNT model. Capacity/aliasing, a 16 MiB split, direct CPU instruction
fetch from sample RAM, concurrent playback and physical latency remain
unqualified. No compiler instruction defect was inferred from the model mismatch.
