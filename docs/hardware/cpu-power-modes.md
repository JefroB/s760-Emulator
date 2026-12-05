# CPU clock, configuration and low-power modes

The S-760 uses an Intel S80C196KB. The primary board wiring reference is
Roland's December 1993 service notes, schematic **page 18, IC1**. The CPU's
low-power behavior is described in Intel KB Guide **270651-003**, sections
13.4, 14.1/14.2 and 15.1/15.2.

## Documented wiring and CPU rules

- IC1 pin 56 **VPP is connected directly to VCC**. It is not a floating
  capacitor-controlled wake-timing node. Supply decoupling on that rail does
  not make it a separately dischargeable VPP capacitor.
- IC1 pins 9/8 connect to the **X1 16MHz crystal** circuit, with R14 and C9/C10.
  This is the CPU's crystal oscillator circuit.
- Intel specifies that `IDLPD #1` stops the CPU while peripherals keep running.
  Enabled interrupts or reset can end idle mode.
- `IDLPD #2` stops CPU/peripheral clocks and the oscillator. External wake starts
  discharging VPP; execution resumes only after VPP falls below approximately
  1V. Intel's example of a finite capacitor delay applies to a different wiring
  arrangement, not to a VPP node clamped to the supply.
- CCR bit 0 controls powerdown entry. Reset loads CCR once from the CCB at
  logical **2018H**. Intel explicitly specifies **INST low** for that read:
  this is an operand/data access, not an instruction-bank fetch. Changes to
  DATA[2018H] after the reset fetch do not change the cached CCR.

## Schematic-derived board consequence

**Inference, not a new physical-board measurement:** a VPP node held at VCC
cannot be discharged below the wake threshold by the CPU's weak internal sink.
The documented S-760 wiring therefore does not provide a finite EXTINT wake
path from powerdown. The native board profile holds the CPU/peripheral clocks
stopped despite external interrupts; ordinary machine reset exits the stopped
mode and resets the peripheral state. No guessed crystal-startup delay is used.

Software needing an interruptible sleep should use idle (`IDLPD #1`). In this
board profile, enabled powerdown (`IDLPD #2`) is a reset-recovery halt. The local
IC15 v1.11 image has CCB=FF at offset 2018H, so its PD-enable bit is set. This
byte observation does not grant rights to distribute the boot ROM.

For a disabled PD bit, the native legal-key path prevents entry and preserves
flags while continuing after the key. That fall-through model follows the
manual's combination of a legal key and disabled entry; a physical measurement
of that specific control-flow sequence is still part of later hardware
qualification. Other CCR bus/protection fields are outside this low-power
implementation claim.

## Native evidence and previous interpretation

Cold authored-ROM probes vary CCB, change the data mapping after reset, and use
CPU reset, normal machine reset, genuine FDC/MIDI input and checkpoint replay.
Lua observes registers without assigning CPU, RAM or IRQ state. Test-owned ROMs
are distinct from original Roland firmware.

Earlier native external-wake and serial-resumption results described a generic
instantaneous-wake implementation. They **do not establish S-760 board parity**.
Their raw records are retained as history; the VPP-aware implementation and
replacement board tests supersede that interpretation (BUG-179/BUG-201).

CPU-only software-reset probes test the existing native data-selector contract.
They do not establish the physical IC4 reset decode or pin-level reset timing;
those remain board-map/physical qualification concerns. Physical voltage,
crystal startup and UART baud tolerances are not measured by native tests.

## Primary source identities

- [Roland S-760 Service Notes, December 1993, p18](https://www.synthxl.com/wp-content/uploads/2019/10/Roland-S-760-Service-Notes.pdf)
  — 8,093,156 bytes; SHA-256
  `9657ce49efe297d04ffe0ab57ae47aab19cde3f72c7e38162c1208081b66a4a5`.
  This scan matches the local `Manuals/ROLAND_S-760_SERVICE_NOTES.pdf`.
- [Intel 80C196KB User's Guide, 270651-003](https://www.syndex.org/kernels/196/27065103.pdf)
  — 1,014,442 bytes; SHA-256
  `69c94c743502aba28e5a19f1f3468e15e1a46a09e848213927d55172c7e655ca`.
  Printed pp 65,69–70,72 (PDF pp 69,73–74,76).

See the compiler task 2 qualification record for exact current source/native
identities, reproduction commands and separate native/physical status.
