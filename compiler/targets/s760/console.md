# SDK console and boot-controller defaults

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

Task25.3.5.3 implements a foreground console in `s760/console.h`. The exact public
API S760UI1 image passed physical task25.3.5.4 on2026-10-25: boot-selected GB-6,
front-panel controls, default/checked LCD/CRT text and clean cold-boot transition.
Only that GB-6 + CRT profile is physically qualified. Separate panel-only, mouse
and absent-CRT configurations retain native qualification; RC100 is unsupported.

Call `s760_console_open()` and then `s760_console_line(row, text)` for eight mirrored
26-cell rows. Uppercase A-Z, digits and spaces are supported. The library validates
a fixed-near NUL-terminated string of at most26 characters before any output;
short lines erase their tail. No allocation, firmware OS call or copied test driver
is needed. `s760_console_input` returns raw panel and optional pointer state.
Application navigation and release/confirm semantics remain explicit.

The default reads the IC15 format2 live boot configuration at physical03F0:4CAA
and controller4CB2 while preserving its data mapping. Boot values0/1/2/3 mean
panel/mouse/RC100/patched GB-6. Unknown format/controller returns NOT_READY and
RC100 returns UNSUPPORTED. This contract assumes the qualified IC15 loader; it
is not an arbitrary reset-boot profile. `s760_bsp_configure(S760_AUTO)` exposes
this selection independently. No nibble-pattern auto-detection is performed.

`s760_console_open_ex(controller, policy)` accepts an explicit supported controller
and BATCH(default) or CHECKED. The latter keeps per-word readiness and ordinary
per-access helpers for comparison. Both reject invalid options and own the LCD,
panel, optional CRT and pointer handles exclusively. Panel mode and an absent
option board omit CRT/pointer; capabilities remain inspectable. Already-open
owners return BUSY. Foreground-only calls reject ISR context before hardware IO.
`close()` releases ownership but does not restore previous screen contents.

CRT transfers batch at most128 words under one saved selector/IRQ context, poll
readiness for each word and bound polling by30000 Timer1 ticks plus65535 iterations.
Command precedes high/low address; high data precedes low data. The library clears
only owned text0800..0BFF and graphics0C00..4A7F, preserving font0000..07FF and
inherited video timing. Text is published only after these planes are cleared.
The normal layout retains320x200 graphics and40x25 text. LCD initialization uses
the physically tested six-pixel cells and32-byte stride, with bounded busy-bit
polling. A display error invalidates the console until close/reopen; partial output
is possible. Batching masks IRQs per block; worst-case physical latency is not yet
qualified. No refresh-rate or performance calibration is inferred from emulation.

The older `s760_display_init` / raw bitmap interfaces retain their experimental,
native-only160x64/640x240 contract for compatibility. Normal mirrored UI clients
should use the console API. The compiler's O0 default is unchanged: qualifying
library batching does not by itself qualify a different compiler optimization default.

Build `basic.c`, `io.asm`, `console.c`, `console_io.asm` with the authored ABI runtime
and startup. SDK example builders supply them automatically. The console example
also links media/journal support solely for persistent test records.
