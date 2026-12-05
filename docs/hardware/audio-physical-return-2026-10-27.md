# S760AUD1 physical return — 2026-10-27

The analog recording test **fails**. Every one of the 512 returned sample words
is `5AA5`, the marker written into the capture buffers before recording. This is
not a recording of digital silence. The API reports success and 256 frames,
but the raw data supplies no evidence that either capture buffer was updated.
The diagnostic correctly saves an overall Fail. Task 25.4.3 and BUG-287 stay open.

The user's setup is GB-6 + CRT, 32 MB RAM and Gotek, with intended output1→input1
and output2→input2 loopback through a patchbay. Those jack numbers are the correct
first stereo pair; actual patchbay routing is unverified. This result cannot
identify the cable path or prove playback reached the output jacks.

The [independent evidence record](../condensed/validation/s760-original-recording-2026-10-27.json)
checks the preserved return against the pristine package:

- Build `10cf242bf7bd54f1efbd44074be00967`; ten complete, CRC-valid paired
  records, run1/attempt1, with matching build identity and sequence.
- Test160 is Fail; tests161–164 contain raw data, not separate subsystem verdicts.
- Both channels: minimum=maximum=23205, zero crossings=0, clipped samples=0.
  Guest checksum0 agrees with the constant data. All 512 words equal the marker.
- The guest reports scratch restoration and expected BUSY/cleanup results.
  There is no independent physical memory snapshot beyond its saved data.
- Exactly 1,396 bytes change, confined to journal sectors2053–2062. All bytes
  outside those ten sectors match the pristine image.

Pristine SHA256:
`873748df25c6881aebef15cba9d4f29be8d5e481e737de3abc3bbb35d0c32e58`.
Return SHA256:
`21c42bbd3e1917d241316a35a38e81407ab8d7851bbff62ea4222d1cb8d541f2`.
The K:/S760AUD1.IMG return is preserved locally at
`temp/work/audio-physical-20261027/S760AUD1-returned.IMG` with provenance and
production decode. The frozen original remains unchanged.

The subsequent [original-OS recording trace](../firmware/os/original-recording-contract.md)
establishes omitted recording controls and a different current-position read
protocol in the BSP. The native ADC model currently accepts that incomplete
setup (BUG-288). These are concrete software discrepancies to resolve before
asking for another identical hardware run; the decisive physical cause remains
unconfirmed. Keep the same intended first-pair wiring until corrected software
and a new raw capture can distinguish routing from recording setup.
