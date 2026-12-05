# SDK collection browser example

Uses the public media browser and mirrored CRT/LCD console. `application.c`
reads the panel Value knob, F1/F2 and configured pointer/GB-6 controls. `browser.c`
keeps navigation/confirmation separate from raw input so it can be tested.

Value or vertical pointer motion changes the collection/image. F1 enters the
collection, selects an image, then confirms mounting on a separate screen.
Release between presses; an initially held button is ignored. F2 cancels or
returns. An error screen supports F1 refresh or F2 back. Empty collections are
shown explicitly. Only changed text rows are sent to the console.

HD10 and CD20 through CD60 use the SDK default map. Before mounting, the class
is labeled EXPECTED; a successful mount verifies the device class. Display
names are uppercased/sanitized and truncated to 26 cells. They are not identity:
selection uses the current index. The index and full 40-bit byte size are hex.
The example selects images but does not read their Roland catalogs or write them.

Build with the packaged BSP console/media sources and runtime. The native test
`tests/toolchain/test_collection_ui.py` demonstrates source assembly and explicit
layout: initialized load bytes at 7000..7FFF, near data regions 3000..3FFF and
8000..AFFF. The 100-entry snapshot alone needs 4000 bytes; do not assume the
original 4 KiB test data window is sufficient for the whole application.

The opt-in emulator collection profile is separate from real BlueSCSI firmware.
Physical use requires the compatible configured-directory candidate and matching
ImgDir configuration. This example does not flash firmware or migrate an SD card.
Native qualification uses scripted UI events plus actual console writes and CRT
VRAM checks. Physical input behavior and LCD raster rendering of this particular
example remain unqualified; the console/input foundations have separate evidence.
