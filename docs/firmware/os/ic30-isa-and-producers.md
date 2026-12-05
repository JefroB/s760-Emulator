# IC30 (`TC24SC220AF-007`) producer inventory and candidate execution map

This document records Gemini's expanded producer and program analysis, independently
reviewed on2026-10-29. The original CPU instructions, table indices, ten repeated
EQ structures and byte-domain relationships are reproducible static findings.
The internal address roles, instruction operations and pipeline timing remain
candidate interpretations, not a complete IC30 ISA or silicon qualification.
See [independent review](ic30-gemini-review-2026-10-29.md).

## 1. Candidate cross-device leads

The S-760's IC30 (`TC24SC220AF-007`, gate-array MEQ DSP) is shared identically with the **Roland SP-700** (IC13 `TC24SC220AF-007`) and is a direct revision sibling of the **Roland JD-800**'s mixer/EQ DSP (IC22 `TC24SC220AF-001`). Architecturally, it follows the same fixed-schedule microcoded MAC/ALU + internal scratchpad RAM design as the Roland `RA01-005` / `MBCS30109` (`mame-source/src/devices/sound/roland_xp.cpp`) and `MB87837` (`roland_lsp.cpp`) DSPs.

The cross-device identifications above are retained as research leads pending
primary-source verification in this review. A shared family or similar MAME
implementation does not establish compatible instruction encodings or timing.

## 2. Bounded indexed `0xDC00..0xDC0A` producer inventory

Scanning the specified 512 KB file interval (`0x004800..0x0847FF`) for indexed MMIO instructions targeting `0xDC00..0xDC0A` (`01 xx DC`, where `ZR` is the base register) yields **exactly 89 instructions**, confined exclusively to two firmware modules:
- **`002D:AF69..B4EB`** (`file = 0x012B69..0x0130EB`)
- **`0166:9C1E..A3A0`** (`file = 0x05FC1E..0x0603A0`)

| Port | Instruction Count | Role |
|---|---:|---|
| `0xDC00` | 21 | Low 16-bit staging register (PRAM instruction bits `0..15` or CRAM 16-bit coefficient) |
| `0xDC02` | 24 | High 16-bit staging register (PRAM instruction bits `16..31`: `wr:rd` IRAM cell bytes; `0` for CRAM/IRAM/control commits) |
| `0xDC04` | 10 | PRAM read-latch selector (`0x00..0xC7`): loads `PRAM[slot]` into `{DC02, DC00}` |
| `0xDC06` | 28 | Commit selector (`0x000..0x0C7` PRAM, `0x200..0x2C7` CRAM, `0x400..0x47F` IRAM state); a `0x600` control selector is not established by this inventory |
| `0xDC08` | 3 | Serial I/O / clock configuration word 0 (`0x0000` reset, `0x58BD` analog input, `0x5ABD` digital input) |
| `0xDC0A` | 3 | Serial I/O / clock configuration word 1 (`0x0000` reset, `0x009F` active) |

### Located IC30 routines in the scanned modules

| Routine | File Offset | Parameter Source | Data Tables (`02A6` / `02BE`) | Target Slots / Selectors | Function |
|---|---|---|---|---|---|
| `0166:9C1E..9D83` | `05FC1E..05FD83` | `R30` (`0` = cold, `1` = warm) | `02A6:8000..84B7` | `0x400..0x47F`, `0x000..0x0C7`, `0x200..0x2C7` | Clears program selector0 with zero low/high words, zeroes128 IRAM cells, uploads200 PRAM and200 CRAM words, sets DC08/DC0A from data8000 (`58BD/009F` cold baseline), and calls9E71,9D84,A216. Helper9D78 is RET; earlier halt/start selector0600 claims were incorrect. |
| `0166:9D84..9E70` | `05FD84..05FE70` | `1BA4` (`0299:8FB6` latch), `0299:8FB8` | `02A6:84E0..855E` | PRAM: `151, 152, 153, 157, 161, 165, 169, 174, 178`; CRAM: `157, 161, 166, 170, 175, 179` | Selects Output Assignment template `RW36 = 0` (`C/D`), `1` (`A/B`), or `2` (`MIX`): writes 9 PRAM words from `84EA + 36*RW36` and 6 CRAM words (`1400`/`0000`) from mask `855C[RW36]` (`FF, FF, 33`). |
| `0166:9E71..9EE7` & `002D:B247..B298` | `05FE71..05FEE7`, `012E47..012E98` | `0299:8FB9` (`0..3`) | `02A6:84B8..84C7` | CRAM: `188, 93, 189, 94, 29, 126, 30, 127` | **Digital Booster**: writes `1400` ($1\times$), `2400` ($2\times$), `3200` ($4\times$), or `3400` ($8\times$) to all 8 final output multiplier slots. |
| `0166:9EE8..9F4B` | `05FEE8..05FF4B` | `R4A` (`0..10`) | `02A6:84C8..84DF` | CRAM: `116, 117` (`0x74, 0x75`) | **Sampling Input Gain**: writes one of 11 gain words (`0200, 0300, 0400, 0600, 13FF, 1600, 2400, 2600, 3200, 3400, 37FF`, spanning $0.25\times$ to $15.99\times$) to the L/R post-input-EQ gain slots. |
| `0166:9F4C..A10C` | `05FF4C..06010C` | `0299:8F98` (`0..2`), `2DFC..2E04` | `02A6:85D6..85DB`, `02A6:85F4..85F9` | CRAM: High `14, 12, 10` & `23, 21, 19`; Low `16, 11, 13` & `25, 20, 22` | **Sampling Input 2-Band Shelving EQ (Sections 8 & 9)**: adds `+8` at `0166:A05F`/`A0D4` to index the last 6 bytes of `85DC` and `85BE`, updating the 2 input EQ sections (starts `10` and `19`). |
| `0166:A10D..A215` | `06010D..060215` | `2E06` (`0` = normal, `!=0` = preview) | `02A6:855F..856B` | PRAM (`DC02` only): `149, 152`; CRAM: `152, 153` | **Sampling Preview Switch**: when `2E06 != 0`, switches `rd` at slots `149, 152` from `0x21, 0x22` (Main Out1 L/R) to `0x1F, 0x20` (Sampling Record L/R) with CRAM `0400` ($0.5\times$); restores from `8008`/`8328` when `0`. |
| `0166:A216..A28A` & `002D:B489..B4EB` | `060216..06028A`, `013089..0130EB` | `0299:8FC7` (`0..127`) | `02A6:856C..856D`, `02BE:B23C..B33B` | CRAM: `118, 122` (`0x76, 0x7A`) | **Analog Input Monitor Level**: writes 128-step level word from `02BE:B23C` to the L/R monitor mix slots feeding `0x21, 0x22`. |
| `0166:A28B..A3A0` | `06028B..0603A0` | `R4A` (`0` = analog, `!=0` = digital) | `02A6:856E..857D`, `02A6:8000..8007` | PRAM (`DC00` only): `31, 127`; PRAM (`DC02` only): `34, 130, 181`; `DC08/DC0A` | **Analog vs. Digital Input Interface Switch**: updates `lo` at slots `31, 127` (`82F4, 80F4` vs `82F8, 80F8`), `hi` at slots `34, 130, 181` (`1A01, 1B02, 191A` vs `1B01, 1A02, 191E`), and `DC08/DC0A` (`58BD/009F` vs `5ABD/009F`). |
| `002D:AF69..B488` | `012B69..013088` | Voice routing, Pan, Output EQ `0..7` | `02BE:B33C..B4EC`, `02A6:85BE..85F3` | PRAM: 96 voice tags (`02BE:B45C`); CRAM: 48 pan tags & 48 output EQ tags | Live 3-step voice routing RMW (`AF69..B013`), 65-step stereo pan (`B1EF..B246`), and Output EQ sections `0..7` (`B299..B488`, starts `39, 48, 57, 66, 75, 84, 98, 107`). |

## 3. CPU evidence for partial-word updates

Two routines in `0166` establish how the CPU uses `0xDC00`, `0xDC02`, `0xDC04`, and `0xDC06` interact inside the IC30 host interface:
1. **Partial High-Word Commit (`DC04 -> DC02 -> DC06` without touching `DC00`)**:
   - In `0166:A145..A165` (and `A199..A1C1`, `A2EE..A316`, `A34E..A36E`), the CPU writes `ST RW30, 0xdc04` (`DC04 = slot`), then writes **only `ST RW32, 0xdc02`** (`DC02 = new_hi`), and immediately commits `ST RW30, 0xdc06` (`DC06 = slot`) without ever writing `0xDC00`.
2. **Partial Low-Word Commit (`DC04 -> DC00 -> DC06` without touching `DC02`)**:
   - In `0166:A2C1..A2E5` (and `A325..A345`), for slots `31` (`0x1F`) and `127` (`0x7F`), the CPU writes `ST RW30, 0xdc04` (`DC04 = slot`), then writes **only `ST RW32, 0xdc00`** (`DC00 = new_lo`), and immediately commits `ST RW30, 0xdc06` (`DC06 = slot`) without ever writing `0xDC02`.

The CPU therefore relies on changing one half of a selected program word while
preserving the other. Loading both halves into staging registers is a plausible
implementation, but these sequences alone cannot distinguish that from selective
write enables or an internal merge at commit. Physical settled **high-word**
readback is established separately; low-word readback and the full staging-latch
mechanism have not been independently demonstrated.

## 4. Candidate 128-cell IRAM roles and slot relationships

**Evidence boundary:** the role names and +2/+3 timing descriptions below are
candidate dataflow interpretations of matching fields and slot offsets. They
are not measured silicon latencies. A96-slot separation does not itself prove
LRCK timing, and97 is not an exact96-slot separation. The observed byte domain
and128 initialization writes do not by themselves prove every address-space
or disable-bit meaning. Unreferenced cells are unreferenced by these fields,
not established free scratch storage for authored code.


Across all 200 instructions (`02A6:8008..8327`), every byte in `bits 16..23` (`rd`, IRAM read address) and `bits 24..31` (`wr`, IRAM write address) belongs to `{0x00..0x7F, 0x80}`:
- `0x00..0x7F` addresses the **128-word internal IRAM** (cleared at startup via selectors `0x400..0x47F` at `0166:9CF3`).
- `0x80` (`bit 7 = 1`) disables IRAM read (`rd = 0x80`) or IRAM write (`wr = 0x80`), matching IC15's `0x8080` initialization fill.

| IRAM Range | Cell Count | Functional Role in the 192-Slot Active Schedule |
|---|---:|---|
| `0x00..0x07` | 8 | **Voice Accumulation Buses (`Out1L..Out4R`)**: Each of the 24 voices (`48` L/R pairs in `02BE:B45C`) reads `IRAM[bus]` and multiplies `voice * pan` at slot `t0`, then writes the accumulated sum back to `IRAM[bus]` at `t1 = (t0 + 2) % 192` (`dt = +2` ALU writeback). |
| `0x08..0x0F` | 8 | **Output EQ Input Latches (`EQ0..EQ7` inputs)**: Slots `128..135` (`0x80..0x87`) read `0x00..0x07` with `c = 0x1400` ($1.0$) and write `0x08..0x0F` at slots `131..138` (`dt = +3` multiplier writeback). Immediately after, slots `137..144` (`0x89..0x90`) read `0x00..0x07` with `c = 0x0000` (`lo = 0x8064`) and write `0` into `0x00..0x07` at slots `140..147` (`dt = +3`) to clear the voice buses for the next sample frame. |
| `0x10..0x11` | 2 | Unused in `02A6:8008`. |
| `0x12..0x19` | 8 | **Final Pre-Booster Output Buffers (`Out1L..Out4R` DAC/Digital feeds)**: Written at slots `154, 155, 159, 163, 168, 172, 177, 181` by the Output Assignment matrix (`slots 151..181`), and read by the 8 Digital Booster slots (`188, 93, 189, 94, 29, 126, 30, 127`). Each L/R booster pair (`188/93`, `189/94`, `29/126`, `30/127`) is separated by `97` slots ($\approx 96 = 192/2$ half-frame `LRCK` period). |
| `0x1A..0x1E` | 5 | **Serial Input Capture & Routing Scratch**: Serial input L/R samples are captured at slots `31` (`0x1F`) and `127` (`0x7F`, separated by `96` slots = half-frame `LRCK`) and written at slots `34` (`0x22`, `wr = 0x1A`) and `130` (`0x82`, `wr = 0x1B`). `0x1C` (`wr` slot `139`, `rd` slot `162`) and `0x1D` (`wr` slot `148`, `rd` slot `171`) are better explained by the later deferred-voice candidate as storing two parallel input samples for operations163/164 and172/173; see [execution constraints](ic30-execution-model-constraints.md). |
| `0x1F..0x20` | 2 | **Sampling Record L/R Signals**: Post-Input-EQ (`0x7C, 0x7F`) signals scaled by Sampling Input Gain (`slots 116, 117`, `02A6:84C8`) and written to `0x1F` (slot `118`) and `0x20` (slot `119`). Read at slots `30` (`0x1E`) and `94` (`0x5E`) for recording, and optionally routed to Main Out by `0166:A10D`. |
| `0x21..0x22` | 2 | **Main Stereo Out1 L/R Post-Monitor Buses**: Sum of Output EQ0/EQ1 (`0x64, 0x67`) and Analog Input Monitor (`slots 118, 122`, `02A6:856C`), written to `0x21` (slot `120`) and `0x22` (slot `124`). |
| `0x23..0x5D` | 59 | Unused in `02A6:8008`. |
| `0x5E..0x61` | 4 | **Input L/R 1st-Order DC-Blocking High-Pass Filter State**: Slots `180..186` filter `0x1A` using state `0x5E, 0x5F` (feeding Input EQ 8 at `0x5F`); slots `3..9` filter `0x1B` using state `0x60, 0x61` (feeding Input EQ 9 at `0x61`), with coefficients `0x0801` ($-2047/2048$), `0x07FF` ($+2047/2048$), `0x07FE` ($+2046/2048$). |
| `0x62..0x7F` | 30 | **10 × 3 Two-Band Shelving EQ State Triples `(s0, s1, s2)`**: Disjoint state triples `(0x62 + 3*k, 0x63 + 3*k, 0x64 + 3*k)` for sections `k = 0..7` (Output EQs at starts `39, 48, 57, 66, 75, 84, 98, 107`, inputs `0x08..0x0F`) and `k = 8..9` (Input EQs at starts `10, 19`, inputs `0x5F, 0x61`). In all 10 sections, `s1` is read at `start - 3` and written at `start + 6`, `s0` is read at `start + 1` and written at `start + 7`, `s2` is read at `start + 2` and written at `start + 8`, and `s2` (`0x64 + 3*k`) is the section output read by downstream mixer stages. |

## 5. Low-word patterns: independently checked, operation meanings unresolved

Bits 14..15 have minimal circular period **96** within slots 0..191.
Their phase runs, starting at slot 3, are 16 slots of 1, 2 of 0,
34 of 2, and 44 of 0, repeated twice. This proves a stored bit-pattern
period, not the hardware execution period or an electrical LRCK signal.

Bit 1 is set at exactly 24 positions in all 200 words:
`4,11,19,27,34,42,50,59,69,77,84,92` and each position plus 96.
A voice-sample latch is a candidate interpretation, not established semantics.
The single-held-sample/fixed-delay interpretation fails the independent
[schedule constraint check](ic30-execution-model-constraints.md). IC29 feeds
IC30 through a parallel bus in service-notes page 19, not a serial voice link.
Bits 9..10 are nonzero at slots 31,32,33; 95,96,97; 128,129;
and 190,191, with respective values 1,2,3; 1,2,3; 1,2; 1,2.

The proposed low-word operation decoding is not yet supported:

- Bit 7 is **clear in 49 active slots**, and **set in all eight tail
  words** (`0x00E4`). It cannot be the proposed active/tail discriminator.
- Bits 2..4 at the 48 routing primary slots take both 0 and 1, contradicting
  the claim that all these slots use selector 1.
- The ten EQ sections share low-nine-bit values
  `E4,164,124,124,124,EC,A0,81,85` after masking bit 1. Their raw
  values differ where the periodic bit-1 pattern overlaps. They do not
  contain the previously claimed common `E1,E1,81,80,E0,80` sequence.
- Output-assignment XOR masks establish which stored bits change. They do
  not establish overwrite versus accumulation, multiplier input selection,
  signed arithmetic, or accumulator pipeline behavior by themselves.

These corrections are supported by the independent low-word audit and its
JSON evidence, linked in the review. An authored instruction generator must
wait for a dataflow model that explains these actual patterns and independent
observations; matching the original image alone cannot qualify that model.
