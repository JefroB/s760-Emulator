# Original OS wave-host memory transaction contract

Reviewed2026-10-25 against original S760224.IMG SHA2563827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd. [Exact span hashes and contexts](../../condensed/validation/s760-wave-host-contract-2026-10-25.json) distinguish static firmware evidence from authored/native and physical acceptance. Addresses below are hexadecimal; fetch selector and data context are distinct.

Current qualification: [physical S760OV7 passes](../../hardware/wave-program-overlay-physical-2026-10-25.md) the small PIO program-store/copy-back experiment with initialization, single-mapping transactions and RAS_CNT acquisition/restoration. The [S760OV8 physical pass](../../hardware/sdk-wave-physical-qualification-2026-10-25.md) subsequently qualifies ordinary C/C++ wave-API defaults. Generic DMA, larger memory geometry and other SDK defaults remain open. The failure sequence below records how this bounded contract was established.

## Word PIO helpers, fetch000F

Original000F:3C78..3CA9 reads one wave word. It decrements the32-bit requested address, stores low word to C00E then high word to C00C, executes16 NOPs, performs a dummy word read from C00A, polls C000 bit0 until clear, then reads the requested word through C00A. The decrement/dummy/poll sequence must be preserved; a successful emulator array lookup is not proof a direct hardware read needs none of those steps.

Original000F:3CAA..3CD1 writes one word. It stores low address word to C00E, high to C00C, executes16 NOPs, stores a word at C008, then polls C000 bit1 until set. This is the fixed-address host port, not the C00A advancing write port used by other transfers. CPU word loads/stores are used in the original; the authored helper uses the equivalent existing IRQ/bank-preserving16-bit MMIO adapter. The diagnostic adds finite timer and poll bounds. No instruction fetch is directed at the wave aperture.

## DMA helpers, fetch005A

Original005A:73C1 sets controlBC for CPU-RAM-to-wave transfer through7401;7401 reads011D, writes the control, polls word count0118 until zero, then reads011D again. Paired005A:7113 similarly reads011D before setting count/control and after completion. Another BC producer005A:6A31..6A7B sets wave address, settles16 NOPs, programs RAM/count/control and ends with a read of011D. These are exact software sequences, not an electrical specification for all IC4 status bits.

The BSP DMA adapter used through S760FIN1 substituted writes of zero around the operation and omitted those explicit status reads. The native model completes BC/A7 immediately and returns stored register bytes on011D reads; it does not establish read-acknowledgment/arbitration parity. The physical S760OV2 run times out on the first BC store and then fails floppy DMA while saving. Whether omitted reads, source/setup timing, arbitration or another condition explains it is unresolved under BUG-273. Do not claim that changing one read alone is the verified fix.

## Qualification boundary

The small overlay disk uses the word-PIO contract locally to isolate storage/retrieval/execution from wave DMA. The scratch envelope is128 bytes at word addresses0FF0..102F. Independent native observers see real port traffic, retrieved CPU-buffer execution and exact restoration. The returned physical V7 image completes25.2.8: all bytes match, four calls return expected values, target restoration passes and only reserved log sectors change. General DMA remains unqualified. Public wave-API promotion now passes native and physical acceptance under 25.3.5.1/25.3.5.2; see [promotion ledger](../../testing/s760-toolchain-hardware-promotion-ledger.md) for remaining defaults.


## Initialization dependency discovered from physical V4

The V4 capture contains only0000/FFFF. Its initialFFFF run is word indices7..42; later readback has it17..52, matching a ten-word cyclic shift within this64-word capture. None of the authored instruction words is observed. This relation is not proof of a FIFO, latency or ignored-write mechanism. Exact raw user data remains private; [physical summary](../../condensed/validation/s760-wave-overlay-v4-physical-failure-2026-10-25.json) pins hashes/results.

The boot ROM3C96..3CB8 sets C006=0064 and clears C000/C002 plus TVF controls. That is not the normal OS wave initialization. Original OS001F:514A calls5150, then52B6, then jumps523C. The complete5150..523B wave block clears C000/C002, writes C006=0060, C004=0, C016=0, C01C=DC09, C01E=0070, initializes32 parameter-bank slots, reads C016, performs a256-iteration byte delay and writes C006=0064. The number32 is an initialization loop bound, not a polyphony claim.

Each slot programs selection/value pairs through C400-family/C014, C200-family/C010/C012 and C600-family/C01A ports with the original NOP delays. Adjacent52B6 and523C primarily target TVF D000 and MEQ D800 apertures and are separate from this focused memory experiment. Their omission here is not a claim they are unnecessary for sound playback.

[Initialization evidence](../../condensed/validation/s760-wave-initialization-contract-2026-10-25.json) records original span hashes and a read-only unmodified-OS native observation that independently matches680 ordered wave writes. ROM and OS end at the same0064 value, so merely comparing final register values misses the intermediate initialization. The native handler does not model all initialization effects and may pass memory tests when the entire block is absent.

The authored implementation reproduces this bounded wave block while preserving IRQ/bank state before PIO tests. It first shipped in V5 under BUG-276. V5 did not resolve BUG-275, while V7 later passes with this initialization retained plus the caller control below. No physical omit-initialization control has isolated the block's necessity. S760OV8 now qualifies this initialization under ordinary first-use BSP ownership, without copied application code, resolving BUG-276 for the bounded path; generic DMA BUG-273 is separate.

V5 physical follow-up: initialization alone did not resolve readback (all64 words mismatch, no execution/restoration confirmation). The original word helper holds its peripheral mapping throughout address, settling, dummy read, status polling and data access. The authored V3..V5 C adapter saved/mapped/restored the selector separately for individual accesses. V6 tests one assembly helper with a single mapping per complete word transaction, retaining initialization and snapshots. This also removes intervening call overhead; no physical selector side effect or precise latency mechanism is established. Native observers reject a deliberate same-value selector write inside the transaction even when the permissive model returns correct bytes. See [probe qualification](../../testing/s760-wave-overlay-atomic-2026-10-25.md). At V6 delivery, hardware acceptance and normal BSP promotion were pending; V7 below subsequently completes the small physical gate, and S760OV8 completes the bounded public wave-API promotion.


Physical V6 follow-up: the single-mapping helper still fails51 words before any execution and cannot confirm restoration. No authored instruction words appear in readback. The earlier original-OS write-only capture stops at its20000-row cap without establishing read transactions/results; the subsequent caller audit below replaces that limited evidence for this bounded startup path. See [V6 evidence](../../condensed/validation/s760-wave-overlay-v6-physical-failure-2026-10-25.json).

## Memory-test caller and external row-address control

The [caller audit](../../condensed/validation/s760-wave-caller-context-2026-10-25.json) pins exact aligned original spans, the schematic, tool identities and a read-only 45-second native cold boot. Original OS003B:6FB0 invokes6F90 before6FE1/7169/71FE. At6F98 it preserves processor status, reads F000, clears bit3 with F7, writes F000, and restores status. It also sets software flags at1BAA/1BA8; these flags belong to the original scheduler, not a required standalone ABI. The original later clears1BAA at6F8A, and0000:C8FC..C908 sets F000 bit3 again. The observed transition before memory tests is DD→D5; later resume is D5→DD.

The original Service Notes p18 identify IC20 PA3 as RAS_CNT; p19 routes it through the row-address control circuitry. PA4/PA5 are D_CNT/D_SEL. These are wiring labels, not a complete ASIC timing specification. Original6FE1 tests three bit4/5 configurations10,20,00, using the same memory helpers;7169 selects a configuration based on the counts. The boot ROM already leaves bits4/5 at10, so the next experiment preserves those bits. Native selection of a configuration does not establish installed hardware capacity or geometry.

The final observation counts all338030 accesses to C000..C01F through44.983333333 emulated seconds, with no global event cutoff. It includes51900 C008 writes and25940 pairs of dummy/actual C00A reads. All103780 memory-data operations occur with F000 bit3 clear. Sampled actual reads return5555,AAAA,0000 to003B:70B3 and the debugger trace verifies the comparisons. The first read uses fetch selectors000F/003B/0166/0000 and data selectors0204/02DB/0299/0400. The complete OS reaches its main screen. Transaction samples are capped per origin while counters remain uncapped. The preliminary observer incorrectly read internal CPU registers through external program memory; those fields were discarded. The final observer uses exposed CPU SP/PSW and a real stack return address.

By comparison, exact S760OV6 has F000=D9, bit3 high, in all320 word transactions. The native model stores that bit but does not apply its hardware effect to wave accesses. S760OV7 clears only bit3 across save/store/retrieve/restore, preserves other bits and caller CPU context, then restores the saved bit before journal IO. It adds gate before/during/after/state-error fields to a436-byte record while retaining old34/428-byte decoding. The skip-ras control passes the permissive guest memory test but is rejected by independent bus observation.

The returned V7 physical record now confirms D9→D1→D9, state error0, exact46-byte program recovery within the128-byte envelope, four expected CPU-RAM call results, target restoration and a valid saved Pass. This is the first successful physical configuration after the caller-context addition, resolving BUG-275 for the small PIO path. BUG-277 remains open for the native model and ordinary BSP ownership; no capacity, playback or generic DMA qualification follows. See the [physical evidence](../../condensed/validation/s760-wave-overlay-v7-physical-pass-2026-10-25.json) and [procedure](../../testing/s760-wave-overlay-ras-2026-10-25.md).

## Focused DMA candidate2026-10-28

The current experimental adapter now retains initialization/RAS ownership,
complete address-word stores,16-NOP settling and status reads before/after the
IC4 transfer in one IRQ/selector-preserving assembly helper. Polling has timer
and iteration bounds; timeout additionally disables/zeros the channel before
release. The original sequence does not prove those added abort semantics.
S760TWO1 native transfer, raw-data/guard, timeout-save and shared-media checks
pass. Hardware DMA/recovery remains open; see the
[focused procedure](../../testing/s760-two-failures-2026-10-28.md).
