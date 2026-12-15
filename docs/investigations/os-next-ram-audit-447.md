# OS Next near-RAM audit: further savings (#447 follow-up)

Source: linker map `temp/work/memory-447/os-build3/fixture/build.map.json`
(the build recorded in [os-next-memory-447.md](os-next-memory-447.md)), plus
`os/build_os.py`, `compiler/s760_startup.py`, and the OS headers. The figures
come from the map. "Est." marks a projected saving that has not been built.

## Current near-window layout (run context, logical = physical for data window 0)

| Range | Owner | Notes |
| --- | --- | --- |
| `0x0000..0x0120` | Register file / SFRs | fixed |
| `0x0120..0x0200` | `control` reservation | fixed |
| `0x0080..0x0D00` | Resident code at fetch `0xC000+` | fixed-address placements leave holes (finding 7) |
| `0x0D00..0x0E82` | `.data.s760_bank_state` (386 B) | 16 frames x 24 B |
| `0x1000..0x2000` | Stack (4,096 B) | high-water not measured (finding 8) |
| `0x2000..0x2080` | CPU vectors | fixed |
| `0x2080..0x3240` | Bank-veneer pool (4,525 / 4,544 B) | 398 entries, about 11.4 B each; now `0x2080..0x2F80`, 3,741 / 3,840 B, 300 entries (#451) |
| `0x3240..0x4000` | Data region 1 | now starts at `0x2F80` (#451) |
| `0x4000..0x5000` | **Heap reservation (4,096 B)** | finding 1 |
| `0x5000..0x5A00` | Resident run code (`code_limit`) | used to `0x5834`; 460 B slack |
| `0x5A00..0x93C0` | Data regions 2 and 3 | 240 B free at `0x92D0` (region 3 now ends at `0xA100`, #449) |
| `0x93C0..0xBFE0` | Load images + crt0 tables | used to `0xBA62` (now `0xA100..0xBA30`, #449) |

Data-byte split in the map: `.bss` 11,687 B; load images 6,346 B; string
literal run copies 3,886 B; `.rodata.s760_startup` 3,532 B; other `.data` run
copies 2,408 B.

## Findings (ranked by expected gain)

1. **Unused 4 KB heap (about 4,224 B).** `heap` reserves physical
   `0x4000..0x5000`, and `rt/heap` adds `.bss.blocks` (128 B). The only
   `malloc` call in the linked image is the startup self-test in the fixture
   `program.c` (`checks[6]=malloc(16)!=0`). No OS or BSP module calls
   `malloc`, `free`, or `operator new`. `mcs96_board.py` permits a size-0 heap.
   Action: build the OS profile with a 0-byte heap and no heap self-test, then
   make `0x4000..0x5000` a data region. Confidence: high.
   **Done (#448).** The heap was not fully unused: `s760_runtime_init()`
   called `s760_heap_init(0x4000, 0x1000)` at each boot, and that call wrote
   canaries at `0x4000` and `0x4FFE`. Now `s760_heap_init(NULL, 0)` selects a
   no-heap state. In this state the runtime writes no heap RAM, and `malloc`
   returns NULL. `s760_runtime_init_heap(base, bytes)` is the new seam, and
   `s760_runtime_init()` keeps the old default. `build_fixture(heap=None)`
   calls `s760_runtime_init_heap(0, 0)` and declares a 0-byte heap
   reservation. Its self-test requires `malloc(16) == NULL`. OS Next adds
   `(0x4000, 0x5000)` as a data region. Map result: 117 sections (4,094 B)
   moved into the range. The tail free space in the last region grew from
   240 B to 4,336 B. `.bss.blocks` (128 B) is still linked, because
   `lifecycle.c` and `abort()` pull in `heap.c`.
2. **crt0 copy and zero tables (est. 3.3 KB).** `.rodata.s760_startup` is
   3,532 B because `startup_source()` emits one 6-byte copy row per `.data`
   section and one 4-byte zero row per `.bss` section (about 1,100 sections).
   Combining contiguous runs into ranges should reduce it to under 200 B. The
   freed load-window space lets `load_start` move up, so data region 3 grows.
   Confidence: high.
   **Done (#449).** Exact merging alone gave only about 1,650 B, because
   `.data` destinations and `.bss` sections alternated in run space. OS Next
   now builds with `compact_startup=True`. First-fit places copy destinations
   together, then zero-filled sections, and load images follow the run-address
   order. The fixture links twice. The second link emits coalesced rows and
   fails if any non-crt0 symbol moves. Map result: `.rodata.s760_startup`
   went from 3,546 B (482 copy + 156 zero rows) to 100 B (3 + 13 rows, plus
   30 B of vectors). `load_start` moved from `0x93C0` to `0xA100`, so data
   region 3 grew by 3,392 B. The load window ends at `0xBA30`, which leaves
   1,456 B below `load_limit`. Tests: `tests/test_startup_table_coalesce.py`
   (unit and property tests) and `tests/test_os_next_startup_table.py` (it
   decodes the table from the image and checks that a crt0 model writes the
   same RAM, pass by pass). The S760FX build does not use the flag and is
   byte-identical.
3. **Read-only data is copied into RAM (est. 5.6 KB).** The backend emits
   `static const` tables and string literals as `.data.*`, so each one
   occupies both a load image and a run copy. Examples: string literals
   3,886 B, `font5x7` 665, `lcd_glyphs` 364, `k_ic30_vmap` 224,
   `lcd_draw_softkeys.sk_tbl` 126, `k_eq_*` 156, and several small label
   tables. All of this is RAM loaded from disk, so read-only data can be
   accessed at its load address with no copy. An overlay for the remaining
   `.data` load images would also need a source for startup re-entry.
   Confidence: medium-high. The backend must classify `.rodata` without
   breaking the `.data.funcptr.*` and ABI sections.
   **Done (#450).** The compiler bridge emits initialized const objects and
   literals as `.rodata.*`. OS Next keeps them in the loader window. Paired
   build maps show 6,198 B of `.rodata` in place and startup copy volume falling
   from 6,348 B to 150 B. The remaining load images stay available for re-entry.
   `tests/test_os_next_rodata.py` verifies the linked string pointers, startup
   write ranges, writable sections, and function-pointer relocation.
4. **Bank-veneer entries without cross-bank callers (est. 1.1 KB).** 99 of
   the 398 entries have no symbol-domain fixup caller. Examples: the
   `s760_midi_*` helpers, `os_engine_set_eq`, `os_gfx_*` in `gfx_hot`, and the
   `s760_scsi_collections_*` helpers. Callers that use section-relative
   fixups in the same module, or none at all, should not need a resident
   trampoline. The veneer pool ends at the start of near data (`0x3240`), so
   each pruned entry returns about 11 B. Confidence: plausible. Before
   pruning, confirm that no function-pointer uses or cross-bank
   section-relative calls exist.
   **Done (#451).** `compiler/s760_banking.py` now generates an entry only
   when a reference needs one. A banked function keeps its entry when a
   by-name fixup is anything other than a same-context branch (REL8, REL11 or
   REL16) or an EH16 landing. It also keeps it for a section-relative
   `FUNC16` or a cross-context `LCALL` (the fixups that the planner already
   reroutes), when another symbol's expression names it, and when it is a
   link root. A pruned function keeps its body address as its public symbol.
   The map lists pruned names in `banking.pruned`. OS Next result: 400 → 300
   entries, and the pool went from 4,541 B to 3,741 B. `bank_code_capacity` went
   from `0x11C0` to `0xF00` (99 B of headroom, about 9 entries), so data
   region 1 now starts at `0x2F80`, which is 704 B more near data. The fixture
   check that data regions start at `0x3000` or above now uses the declared
   pool end instead. Tests are in `tests/toolchain/test_banked_execution.py`:
   no caller, same-context call, unwind-only, and each keep-entry case. A
   mutation check disabled each rule in turn, and the tests caught all 8.
5. **Resident-code slack and startup-test fixture (est. 0.7-0.9 KB).**
   `code_limit` is `0x5A00`, but resident code ends at `0x5834` (460 B
   unused). The OS image also links probe-only items: `.text.startup_test`
   379 B, `__s760_probe_*` 138 B, `.bss.checks` 48, `.bss.s760_irq_witness`
   48, `.bss.zeroed` 34, `dividend`/`divisor` 16, and some counters. Action:
   an OS profile without the self-test, with `code_limit` and data region 2
   moved down to the real code end. Confidence: high for the slack; medium
   for removing the self-test (check IRQ 3/5 ownership first).
   **Resolved in #452:** the production image omits the startup diagnostic
   program, preconditioning code, probe hooks, IRQ 3/5 test handlers, and their
   data. The OS installs its own MIDI handler on vector 5; vector 3 retains the
   normal unhandled handler. Linked resident code ends at `0x54C2`, so both
   `code_limit` and the following near-data region start there, recovering
   `0x53E` (1,342) bytes of near-data capacity. The separate diagnostic
   startup/IRQ fixture remains covered by native tests.
6. **C++ lifetime tables in a C OS that never exits (576 B).**
   `rt/cxx_lifetime` contributes `.bss.normal` 256 B (atexit), `.bss.tls`
   256 B and `.bss.quick` 64 B. Action: an OS runtime profile with minimal or
   zero capacities, after confirming no static destructors are registered.
   Confidence: high.
7. **Low resident holes reachable as near data (about 1 KB).** Fixed-address
   resident code leaves free physical space at `0x08E0..0x0B00` (544 B),
   `0x0C9B..0x0D00` (101 B) and `0x0E82..0x1000` (382 B). Data window 0 maps
   these addresses 1:1. Action: pack `os_midi_isr`/`bsp_io` placements and
   expose the remaining space as a data region. Confidence: medium. Check
   that the IC15 loader and boot context do not use these addresses after
   the handoff.
8. **Stack size is unmeasured (unknown, possibly 1-2 KB).** 4,096 B is
   reserved. The IRQ guard checks for `0x1000 + frame`. Action: fill the
   stack with a known pattern and measure the high-water mark in MAME across
   the heaviest flows (disk load, CD import, DSP, nested IRQ) before any
   resize. `s760_bank_state` (386 B, depth 16) can be measured in the same
   run.
9. **Cold state in `g_storage` (est. 0.5-1.5 KB).** `loaded[32]` is 1,536 B
   (48 B each; `name[17]` alone is 544 B). `os_cd_scratch_words` is 2,048 B
   and is live only during CD/DSP/OTA operations. Candidates: keep names or
   cold metadata in Wave RAM, as waveform peaks already are, and pack the
   32-bit Wave RAM offsets. Confidence: medium. This changes ownership and
   needs lifetime proof.

   **Implemented for names (#456):** the 17-byte name leaves each 48-byte
   `os_loaded_sample` record; the record is now 32 bytes. A 32-byte slot map
   in `g_storage` lets delete/reappend change ownership without Wave RAM I/O.
   The final firmware map at
   `temp/work/task456/os-build-final2/fixture/build.map.json` places
   `.bss.g_storage` at 2,018 B. The previous 2,498 B follows from its
   48-byte records, the unchanged remainder of the structure, and the absence
   of the new 32-byte slot map:
   **480 B net near-RAM saved**. The new name storage uses 576 B of Wave RAM.
   The display and status paths use stack or existing status buffers; they add
   no persistent near-RAM name copy. The engine's note and voice path continues
   to read numeric fields directly from near RAM.

   The name slots occupy `0xB420..0xB540` in Wave RAM. Audition scratch ends
   at `0x9000`; waveform peaks occupy `0x9000..0xB420`; user PCM starts at
   `0x10000`. Thus audition, cache writes, sample append and defrag cannot
   address name slots. Loading and recording write the name before publishing
   the loaded count; failed name writes leave the slot unpublished. Deleting a
   sample shifts the slot map and record together, then returns the freed name
   slot to the end of the map. Reinitialization resets the map and loaded count;
   stale Wave RAM names are unreachable and the next load overwrites its slot.
   Save and rename fetch the current name from its mapped slot. The host TDD
   checks include rename, deletion while Wave RAM I/O is unavailable, and
   reuse without aliasing surviving names. The target image build passed.
   Wider 32-bit Wave RAM offsets remain hot inputs to the engine and editor;
   packing them was not included in this ownership change.
10. **Micro-packing (about 50 B).** Per-part `mute`/`solo` bytes as 16-bit
    masks (28 B) and `voice_sustained[16]` as a mask (14 B). Low priority.

Findings 1-7 add up to about 16 KB of near window, all without changing UI
behavior. They are mostly additive, but 2 and 3 both act on the load window,
so measure them together. Every change needs a fresh map check, because
first-fit placement shifts.
