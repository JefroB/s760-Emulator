# LCD startup comparison â€” 2026-10-24

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

Evidence: original IC15 v1.11 SHA-256
`ef3b095445bbc1213e1b7ab38dc32a12dc2a0cb6aee3a7b845ff648c1941efc6`
and OS2.24 SHA-256
`3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd`.
Decoded with the repository pypcode MCS96 language. Addresses below are hex.
The following is explanatory pseudocode derived from instructions, not original
C source or a claim of complete decompilation.

```c
// ROM29BF: LDBZE RW5A,[F800]; JBS R5A,6,29BF
// OS file14F57: LDBZE RWD4,[F800]; JBS RD4,6,<same load>
while (read8(0xF800) & 0x40) { }
write8(0xF802, command);  // The same wait precedes each F800 data write.
```

The existing BSP instead tests `(status & 0x90)==0x90` for commands and
`(status & 0x10)==0x10` for data. Those are different readiness predicates;
passing the native model does not establish their validity on the machine.
The boot ROM and OS both start SYSTEM SET with31 85 07 1A 40 3F 20 00. ROM
scroll parameters select text1800 and graphics0000/0800, stride32; it configures
HDOT0, overlay09, display54 and rightward writes, uploads glyphs atF000, fills
text with spaces and clears both graphics regions before enabling the display.
The existing BSP chooses a different graphics-only setup and stride20.
Different mode choices are not inherently invalid; the current hardware failure
has not yet been attributed to a specific difference.

`S760BOTH.IMG` retains the original CRT box operations and adds the observed LCD
setup, spaces/graphics clears and a new stripe pattern. It retains the already
uploaded glyph RAM. Its wait is bounded, unlike the ROM's unbounded loop.
No BSP source or native peripheral behavior has been changed in this experiment.
Physical follow-up on 2026-10-24 shows the expected alternating LCD bands
(IMG_0709.jpeg), demonstrating execution of this combined initialization and
drawing sequence on the machine. It does not isolate which setup change was
necessary. The CRT rectangle still differs from the native result
(IMG_0710.jpeg). This probe has no input polling, so its stationary crosshair
is expected. Raw photos and their hashes are preserved under
`temp/work/diag25-physical-lcd-success/`; full hardware qualification remains open.


## Interactive diagnostic follow-up

The diagnostic-local display adapter now reproduces the demonstrated setup,
retains the boot-uploaded character RAM, clears both graphics planes and the
text plane, and renders its authored five-pixel font in six-pixel cells with
32-byte rows. Each transaction has a finite 65535-poll readiness budget.
This deliberately does not relabel or change the general BSP LCD API, whose
previous graphics-only setup still requires separate hardware qualification.

Original OS file18D7B..18D8A writes X-high to E810, X-low to E80C, then Y to
E80E. The interactive diagnostic uses that order for bounded GB-6 cursor motion
while preserving the inherited CRT setup. Physical motion remains unverified.

For the CRT discrepancy, ROM370C..37D1 polls E808 bit1 before transfers and
uses the live E804/E806 pointer to bound initialization. The assembly rectangle
probe performs unpaced writes, changes the base registers, and clears the font
area with the rest of VRAM. These are concrete differences, not an established
root cause. The native model's RGB/plane assumptions remain provisional; the
LCD result does not qualify the rectangle or justify changing native behavior.
