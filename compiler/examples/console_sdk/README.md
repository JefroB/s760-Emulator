# Public console hardware candidate

C and freestanding C++ use only `s760/console.h`, `s760/bsp.h` and the media API.
The builder supplies the reusable console library and separate reserved-sector
journal test support; no application display/controller MMIO or assembly is copied.

`s760_console_open()` inherits the validated IC15 boot setting. GB-6 requires the
selectable patched ROM with GB-6 selected; stock Mouse+CRT uses the mouse protocol.
Panel-only or absent display options use the front panel and LCD. RC100 is rejected.

The test asks for a startup/text observation, all four pointer directions and both
buttons (panel F2 skips), a checked-path text observation, and Value followed by
front-panel F1. On a pattern, press/release F1 to answer. Turn Value to choose
Pass, Fail, Retry or Not tested, then F1; turn Value to CONFIRM and press/release
F1 again. F2 cancels without recording an answer. The first dialog uses the front
panel; after all six pointer checks pass, the ball and its buttons also navigate
the second dialog. No Pass is preselected. Retry redraws the pattern and its count
is retained in the result. The checked clear is deliberately slower; wait for its text.
Final results go to reserved journal sectors. Stop only after Gotek activity ends
and return the used image. No audio/MIDI cable is needed.

Native input automation answers observations only for emulator testing. The real
operator's observations remain required. This candidate does not qualify video
refresh timing, higher resolution, RC100, compiler optimization policy or wave DMA.
