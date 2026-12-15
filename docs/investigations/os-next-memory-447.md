# OS Next memory headroom for waveform parity (#447)

The OS Next build in `temp/work/memory-447/os-build3` succeeds. Its linker map is
`fixture/build.map.json`; the emitted image is `S760NEXT.IMG`. These measurements
are from that map, not estimates from C host structure sizes.

| Owner or range | Before | After | Change |
| --- | ---: | ---: | ---: |
| Four setlist snapshots (`os_setlist_slot`) | 4 x 62 = 248 B | 4 x 48 = 192 B | -56 B |
| Ten Mark/Jump bookmarks (`os_mark_bookmark`) | 10 x 6 = 60 B | 10 x 4 = 40 B | -20 B |
| Editor instance (`.bss.s_editor_instance`) | 746 B | 670 B | -76 B |
| Engine instance (`.bss.s_engine_instance`) | 2,718 B | 2,510 B | -208 B |
| Resident veneer capacity | 4,480 B | 4,544 B | +64 B |
| Resident veneer requirement | 4,533 B | 4,525 B | -8 B |
| Last near-data region ending at `0x93C0` | 0 B free (`0x93C0`) | 240 B free (`0x92D0`) | +240 B |

Setlist mute values are Boolean, so each snapshot now uses a 16-bit mask for
all 16 parts. Mark/Jump stores its valid bit in the screen byte; valid screen
IDs are below `0x80`. The `os_editor_init` zero fill still leaves every mark
invalid. The four setlist slots and ten marks retain their capacities. The
512-byte sector scratch, 320-byte BlueSCSI row storage, and 2,048-byte CD/DSP/OTA
scratch retain separate ownership and are unchanged.

All 16 part display names are fixed in the current UI: `os_engine.c` only copied
them into each `os_part_config`, and `os_lcd.c` was the sole reader. The LCD now
uses one shared label table with the same strings. Removing the redundant
13-byte name field from each part saves 208 B of engine state; the 32-byte
pointer table moves from engine initialization to LCD rendering without adding
a second copy. The smaller initializer is inlined by the compiler, removing one
bank veneer entry (8 B). No editable name state or storage-backed name was
overlaid. Other near buffers (loaded sample names, browse rows, sector/CD
scratch, and LCD framebuffer) remain live and distinct.

## Physical placement and collision audit

The resident fetch3 selector maps logical `0xE080..0xF240` to physical
`0x2080..0x3240`. The generated veneer code occupies `0x2080..0x322D` (4,525 B),
leaving 19 B inside its reserved pool. CPU vectors reserve `0x2000..0x2080`.
The first ordinary near-data region now starts at `0x3240`; `.bss.checks` begins
at `0x3262`. The board linker's physical ownership validation passed with
all sections and reservations present. Simply moving the veneer start down to
`0xE000` failed against the CPU vectors, so the start remains `0xE080`.

The final near-data region is `0x8000..0x93C0`, with its last placed section
ending at `0x92D0`. The compiler's first-fit placement can change with later
source edits, so subsequent work should recheck the linker map rather than
assume the 240-byte margin persists.

## Verification

- `python os/build_os.py --output temp/work/memory-447/os-build3 --runtime temp/work/memory-447/os-build/rt`: built a 1,474,560-byte image with 17,072 symbols.
- `pytest tests/test_os_manual_parity.py tests/test_os_interactive_workflows.py tests/test_os_graphical_lcd.py tests/test_os_waveform_parity.py`: 6 passed. Manual parity checks 48-byte setlist slots, 4-byte bookmarks, empty-mark behavior, and independent recall of all 16 parts in all four slots. The graphical LCD test exercises the shared part-label rendering path.

An additional host line-coverage run fast-failed (`0xC0000409`) without a
diagnostic, and the MAME panel journey stayed on screen 0. That journey also
stayed on screen 0 with the previous matching image/map build from
`temp/work/os-next`, so it does not establish a regression from this change.
Neither check is counted as a pass. The memory and image-build criteria for
resuming waveform work are satisfied; the veneer pool has only 19 B of growth
capacity and should be watched during #446.
