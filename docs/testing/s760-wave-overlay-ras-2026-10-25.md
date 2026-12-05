# Wave-memory RAS_CNT caller-context probe

S760OV7 passed the small physical wave-storage/copy-back experiment on2026-10-25. The returned journal and both photographs complete task25.2.8; see the [physical qualification](../hardware/wave-program-overlay-physical-2026-10-25.md). Integration into normal SDK defaults remains25.3.5. The package's original native-only metadata records its delivery state; the dated physical evidence records the later acceptance without altering the tested package.

The [original-OS audit](../firmware/os/wave-host-memory-contract.md#memory-test-caller-and-external-row-address-control) found that the memory-test caller clears F000 bit3, identified as IC20 PA3/RAS_CNT by the service schematic. All103780 original memory-data accesses in the bounded native capture have that bit low. Exact V6 has it high throughout320 transactions. V7 is the first physical pass after adding this missing caller context; BUG-277 still tracks its ordinary BSP ownership and the emulator's permissive behavior. The exact electrical mechanism is not established.

V7 acquires that one bit after the journal Start record, keeps it low through initial save, test writes, retrieval and restoration, then restores the saved bit before journal IO. Short helpers preserve caller IRQ/WSR/selector state; they do not add a long interrupt-disabled interval. All unrelated latch bits, including memory configuration bits4/5, are preserved. V6's word-transaction source is byte-for-byte unchanged and the680-write initialization sequence remains unchanged. The436-byte result adds gate before/during/after/state-error words after the existing snapshots; old34/428-byte records remain readable.

## Hardware procedure

Use a fresh writable copy of `compiler/dist/s760-wave-overlay-ras-20261025/S760OV7.IMG` on the same Gotek and GB-6-selectable IC15 setup. No audio, MIDI or SCSI cable is needed. Boot, wait for the F1 prompt, and press/release F1 once. Wait for the final result and for Gotek activity to stop, photograph both screens, power off, and return the used image even if it fails.

Expected success: `OVERLAY PASSED LOG SAVED`, ERROR0000, CALLS0004, RESTORED0001, FAILED STAGE0000, IDXFFFF/N0000. A mismatch prevents execution. An apparent restoration through an unresolved read path does not independently establish physical preservation.

Extract from the repository root with:

```text
python -m compiler.s760_overlay_probe --extract PATH/TO/S760OV7.IMG
```

Image SHA256: `7c520f61f911d34db2430bfc7656f75e83d9ad59fceb66307770d841b6876f81`.

## Native acceptance

The [compact qualification record](../condensed/validation/s760-wave-overlay-ras-native-2026-10-25.json) pins image, ROMs, runtime, compiler inputs, observer and test identities. Exact-image stock/GB-6 cold boots pass with four independently traced CPU-RAM entries, expected outputs, scratch/neighbor restoration and changes confined to log sectors2053/2054. Independent observation sees320 transactions with bit3 low, no intervening selector writes and actual F000 writes D1 then D9. Guest telemetry independently agrees: before D9, during D1, after D9, state error0.

Ten native controls cover missing RAS acquisition, forced write timeout, missing dummy read, corrupt retrieved code, incorrect expected result, logging failure, combined corruption/logging failure, close failure, missing initialization and selector churn. All expected outcomes and gate cleanup checks pass. The skip-ras control still executes successfully in the model, but the independent observer sees320 accesses with bit3 high and rejects its hardware contract. All controls use the identified GB-6 ROM; the positive image also passes stock. Three host decoder tests pass; eleven native pytest parametrizations are deselected because that matrix is executed separately. Normal and failed CRT results were visually reviewed.

Reproduction uses `compiler.s760_overlay_probe.execute` with the qualified runtime library, a fresh output directory and the desired mutation. Set `S760_IC15_ROM` before importing the probe to select a ROM. Pass `existing` with the qualified build directory to test the identical image under another ROM.

Tasks25.1.4.10 and25.1.4.11 cover the audit and native candidate. The subsequent physical return completes25.2.8 and resolves BUG-275 for this bounded PIO diagnostic: four calls, zero mismatches, scratch restoration, D9/D1/D9 control telemetry and only log-sector changes. Direct execution from wave RAM, installed capacity,16MiB partition, concurrent playback, generic DMA repair and normal SDK-default promotion remain unqualified.
