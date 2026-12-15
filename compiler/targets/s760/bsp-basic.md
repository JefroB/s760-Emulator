# Basic board support, API version1

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

`compiler/sysroot/include/s760/bsp.h` is the C API and C++17 header. The
implementation is authored C plus ABI-v1 assembly in `compiler/bsp/`; it calls
no Roland disk-OS routines. IC15 is used only as the identified disk loader.
The C++ declarations are `noexcept`. All storage is fixed and bounded; the BSP
does not allocate memory, create threads or replace the language runtime.

## Configuration and device ownership

Call `s760_bsp_configure` in foreground before opening devices. The API always
reports LCD, panel, MIDI and TIMER1/HSO support in the declared native profile.
OP-760 presence is read from F00A bits6/7: both grounded enables CRT support.
Pointer support additionally requires an explicit mouse or GB-6 selection.
Panel-only mode excludes the pointer. RC-100 is an optional, unsupported profile:
configuration returns `S760_UNSUPPORTED` without changing the current profile.
No RC-100 serial protocol or native acceptance is claimed. Media/DMA/audio APIs
have a [separate ownership and acceptance contract](bsp-media.md).

Configure refuses while any handle is open. `s760_bsp_open` provides a generation
token with exclusive ownership of one device; a duplicate open returns BUSY.
Close invalidates the token, and stale tokens return BAD_HANDLE. Tokens are never
recycled within a runtime initialization: after8191 opens, CAPACITY is returned.
Caller buffers remain caller-owned. Word/structure buffers require ABI alignment2;
all buffers must fit wholly in CPU-owned fixed-near RAM0200..BFFF. Null, wrapping,
misaligned and oversized requests return INVALID before device access.

An IRQ-excluded busy flag protects each operation. There is no spinlock.
Interrupted operations retain ownership; competing operations return BUSY.
Open, configure, close, display initialization/writes and pointer packets are
foreground-only. Panel reads, timer counter/arm, selector snapshots and a
zero-timeout MIDI operation may be used from a nonthrowing ISR. MIDI RX and TX
share an operation owner. A blocking MIDI request from an ISR returns CONTEXT.
The caller must not access the same registers outside this ownership scheme.

`s760_bsp_selectors` returns a consistent snapshot of all eight selector words.
The existing `s760/bank.h` API owns validated far-RAM access and banked calls.
Arbitrary remapping of stack/fixed-near data is not a supported BSP operation.
Each peripheral transaction preserves data selector3 and the complete incoming
IRQ state. Bounded multi-byte device operations release IRQ exclusion between
transactions while retaining the device's busy flag.

## Register and protocol provenance

| Interface | API behavior | Source and limits |
| --- | --- | --- |
| LCD | SED1335 graphics setup, clear, bounded byte writes to160x64 at20bytes/line; reinitialization clears contents | IC15 command/data observations and `banked_physical_r/w`; writes F802 command/F800 data, status read F800 bits90/10; no font assumption |
| CRT | RFSC16A setup, full VRAM clear, word-addressed bounded writes; hidden cursor, graphics base3000 | Existing authored-display gate and `native_vdp_r/w`; E804/E806 address, E808 command08/status bit1, E802 high then E800 low commits/increments |
| Panel | Active-high switch masks for four six-bit rows, signed Value detent | Service Notes switch wiring, identified firmware and `mmio_r/w`: write0 F00A then four reads, active-low inputs; F012 event bit1/direction bit0 and clear0 |
| Mouse | Signed X/Y and active-high two-button mask | Identified four-nibble F008 protocol and native MSX-compatible implementation; bit6 edges sample X high/low, Y high/low, active-low buttons4/5 |
| GB-6 | Signed offset-binary X/Y counters, same buttons | Native GB-6 bus model and existing patch evidence: read X with bit6=0, rising edge consumes X, read Y with bit6=1, falling edge consumes Y; each read is limited to-8..7 |
| MIDI | Byte RX/TX with independent ready bits and actual31250-baud8N1 serial frames | Identified OS serial loops and native IC4 UART:0114 bit0 RX-ready/bit1 TX-ready,0116 data; polling does not enable original-OS interrupt arbitration |
| Timer | Free-running16-bit TIMER1 read, one outstanding HSO command18 one-shot, IRQ5 service | Qualified CPU TIMER1/HSO implementation and startup IRQ5 wrappers; no original OS vector is used |

F800/F802 require operand-data selector0400 in window3 and correspond to physical
103800/103802. E000/E002 are the **FDC**, never LCD ports in this profile. The
audited `include/s760_registers.inc` and [board map](board-profiles.md) remain the
assembly reference. Legacy flat-map snippets are reconstruction fixtures only.
The native LCD status path is asymmetric; reversing command/data write labels
does not describe reads.

These are identified native/firmware contracts, not new physical measurements.
Mouse packet timeout, encoder detent pacing and analog display characteristics
remain as documented by their native models. The supported native invocation
enables `S760_IC4_MIDI_EXPERIMENT=1` and `S760_NATIVE_VALUE_ENCODER=1`; pointer
selection must agree with `S760_POINTING_DEVICE=mouse` or `gb6`. The F00A strap
override is used only to qualify absent-board behavior.

## Bounds, initialization and interrupts

Display initialization establishes all parameters used by these graphics paths.
LCD offsets are0..1279; each write has1..128bytes. CRT addresses are16-bit word
addresses, with1..128words per write and no wrap. CRT clear uses512 blocks of
128words, each with bounded IRQ exclusion and ready polling; IRQs may run between
blocks. A partial transfer error invalidates display readiness: initialize again
before writing. Invalid arguments do not alter an already initialized device.

Timeouts are TIMER1 ticks, not host milliseconds. Zero permits one ready check
and returns AGAIN when unavailable.1..32767 uses modular elapsed time; wait loops
also have a finite iteration ceiling. Bounds apply to each device-ready wait,
so a multi-byte operation's worst-case time includes every such wait. The native
16MHz profile derives TIMER1 from the qualified CPU peripheral clock; callers
must use the target clock contract rather than assume desktop wall time.

`s760_bsp_timer_arm` accepts32..32767ticks and rejects a second outstanding arm.
The application owns HSO software timer0 and must not enqueue competing commands.
Install the ABI IRQ5 wrapper, call `s760_timer_service` from that callback, and
preserve the established nonthrowing/stack-budget rules. Service from foreground
returns CONTEXT. An armed timer cannot be closed; wait for service before closing.
IRQ-mask enabling code must be resident: ordinary bank veneers preserve the
caller's IRQ state on return. This restriction is exercised by the assembly
control bridge in the example.

## Authored examples and acceptance

`compiler/examples/bsp_basic` combines a C++ application, the separately compiled
C BSP and assembly MMIO/control bridges. `compiler/s760_bsp_probe.py` stages the
source, links banked functions with resident IRQ control, and boots the exact
image through IC15. `compiler/examples/bsp_errors` exercises absent options,
invalid buffers/tokens/ranges and unsupported controller configuration.

```powershell
python -m pytest tests/toolchain/test_bsp_basic.py -q
```

Both mouse and GB-6 run at O0/O1/O2/Os. Guest instructions perform every device
operation and trigger real timer IRQs. The observer supplies only external panel,
pointer, encoder and MIDI input. It checks exact160x64/640x240 pixel patterns,
reinitialization clearing, exact input records, all three MIDI bytes at the
serial receiver and their frame spacing, timeout/error results, and foreground/
IRQ ownership. Display capture waits for two settled frames to exclude a raster
that began before the guest finished drawing. There are no forced guest register,
PC, RAM, interrupt or peripheral-read overrides.

Wrong LCD/CRT pixels, MIDI bytes, pointer values and a deliberately broken MMIO
restore must fail independent observers. The restore observer samples the named
post-store instruction, before IRQ state restoration, in addition to checking
the final selector. This prevents the outer bank-call return from concealing a
broken inner transaction (BUG-252). Full repository regression and current
identity-bound evidence are required before task20 is checked complete.
