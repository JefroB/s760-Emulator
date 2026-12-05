# Media, sample memory and audio example

Authored C++ calls the C BSP and assembly MMIO/IRQ bridges. It exercises floppy
and SCSI blocks, sample-memory DMA, stereo PCM playback, ADC capture and real
timer/MIDI activity. The observer checks actual media, speaker samples and wave
RAM independently. See [the API contract](../../targets/s760/bsp-media.md) and
run `python -m pytest tests/toolchain/test_bsp_media.py -q`.
