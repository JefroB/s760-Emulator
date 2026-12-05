# Final combined hardware return: DMA-stage stall (2026-10-28)

Returned S760FIN1.IMG SHA256: `b50f76e1bda61f517c111d56aea286b421a28d9c701cf62ab11193bd62cbac3e`.
Delivered SHA256: `2865d2ca1ff14f7e13569a0f6f5b76a4fa06479fb9fe02274db7b3f43df0f6c4`.
Build: `7a7eb6104f66e4b4a5c56ae9612eaa94`.

The user reports the experimental DMA screen stopped with no Gotek activity.
The preserved return has 61 valid consecutive journal records; only sectors
2053–2113 differ from the frozen baseline. There are 30 completed test attempts
(including one operator-requested playback retry). Completed core, IRQ, systems,
playback, CRT and copy-back execution checks pass. Test220 records error0,
restored1 and four successful CPU-RAM calls. Test221 has only its begin record;
there is no saved DMA result, audio capture group or final summary.

This establishes a physical DMA-stage stall, not its precise instruction or bus
cause. The approval selection is not separately journaled. Native DMA success
therefore does not qualify the physical transfer or its timeout recovery. A
hardware bus hold that prevents CPU execution is a hypothesis, not a finding.

BUG-296 tracks investigation. Task25/25.4 remain open. Preserve this return;
next diagnostic must isolate DMA setup/direction with durable progress before
activation and bounded recovery where the hardware permits it, and allow the
remaining capture/duplex groups to run independently of experimental DMA.

Raw image and full decoder report are preserved under
`temp/work/final-return-20261028-dma/`. No returned bytes were modified.
