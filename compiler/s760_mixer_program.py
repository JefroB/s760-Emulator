"""Authored IC30 kernel construction, experimental and not upload-qualified.

Encodes the bounded dataflow candidate, not an exhaustive ISA. Opaque control
bits must be supplied explicitly; no guessed defaults for clocks or serial IO.
This module has no firmware-resource dependency. The shared audio profile uses
it to generate the bounded, physically exercised BSP default; general modes
outside that profile remain experimental.
"""
from dataclasses import dataclass
from enum import IntEnum


class Operand(IntEnum):
    PARALLEL = 0
    RAM = 1
    B = 2
    A = 3


class Addend(IntEnum):
    RAM = 0
    B = 1
    A = 2
    ZERO = 3


def assignment_rows(mode, sources):
    """Candidate template matrices, not all original OS output-mode behavior.

    Each row lists unity-weight sources for one of eight output destinations.
    Empty rows mean an explicit zero; no private program words are embedded.
    """
    sources = tuple(sources)
    if len(sources) != 8 or len(set(sources)) != 8:
        raise ValueError('assignment requires eight distinct sources')
    for cell in sources:
        if cell is None:
            raise ValueError('assignment source cannot be disabled')
        _cell(cell)
    if mode == 'identity':
        return tuple((s,) for s in sources)
    if mode == 'ab':
        return tuple((sources[i%4], sources[i%4+4]) for i in range(8))
    if mode == 'mix':
        return (sources[::2], sources[1::2], (sources[2],), (sources[3],),
                (), (), (sources[6],), (sources[7],))
    raise ValueError('unknown assignment template')


def monitor_sums(rows, inputs, gain, destinations):
    """Explicit first-pair monitor plan; caller selects/qualifies the tap.

    Rows are unity source lists. Returned sums must be scheduled after any
    producers of their sources, with actual read epochs checked separately.
    The numeric coefficient is not an assumed0..127 control conversion.
    """
    from compiler.s760_mixer_math import decode
    rows = tuple(tuple(row) for row in rows)
    inputs, destinations = tuple(inputs), tuple(destinations)
    if len(rows) != 8 or len(inputs) != 2 or len(destinations) != 2:
        raise ValueError('monitor requires eight rows and stereo inputs/destinations')
    if type(gain) is not int:
        raise ValueError('monitor gain must be encoded coefficient')
    decode(gain)
    sources = {source for row in rows for source in row} | set(inputs)
    if len(set(destinations)) != 2 or sources & set(destinations):
        raise ValueError('monitor scratch cells must be distinct from sources')
    for cell in sources | set(destinations):
        if cell is None:
            raise ValueError('monitor cells cannot be disabled')
        _cell(cell)
    sums = tuple((tuple((source,0x1400) for source in rows[i])+((inputs[i],gain),),
                  destinations[i]) for i in range(2))
    return sums, ((destinations[0],),(destinations[1],))+rows[2:]


def pre_assignment_monitor_plan(mode, eq_outputs, dc_outputs, gain, scratch):
    """Original-program candidate topology: DC monitor precedes assignment.

    Caller supplies cell placement, not private firmware words. This binding
    is supported by original-program candidate slices, not physical isolation
    measurements. Schedule monitor producers before assignment consumers and
    verify their actual cyclic read epochs.
    """
    eq_outputs = tuple(eq_outputs)
    monitor, inputs = monitor_sums(tuple((cell,) for cell in eq_outputs),
                                   dc_outputs,gain,scratch)
    rows = assignment_rows(mode,tuple(row[0] for row in inputs))
    return monitor, rows


def weighted_sum_requirements(start, terms, destination, *, period=192):
    """Sparse sum of (source, coefficient) terms, retiring at start+N+2.

    Sources must remain stable through their individual read epochs. This is
    usable for explicit monitor mixing as well as assignment, but establishes
    neither the original monitor tap point nor a MIDI-to-gain mapping.
    """
    from compiler.s760_mixer_math import decode
    terms = tuple(terms)
    if not 0 <= len(terms) <= 10:
        raise ValueError('at most ten terms supported')
    if destination is None:
        raise ValueError('sum destination cannot be disabled')
    _cell(destination)
    if type(period) is not int or period < len(terms)+3:
        raise ValueError('sum does not fit period')
    if type(start) is not int or not 0 <= start < period:
        raise ValueError('sum start outside frame')
    fields = {}
    for i, (source, coefficient) in enumerate(terms):
        if source is None or source == destination:
            raise ValueError('sum sources must not alias destination')
        _cell(source)
        decode(coefficient)
        fields.setdefault(i, {}).update(read=source, read_addend=False, operand=Operand.RAM)
        fields.setdefault(i+1, {}).update(addend=Addend.ZERO if i == 0 else Addend.A,
                                         coefficient=coefficient)
    if not terms:
        fields[0] = dict(addend=Addend.ZERO, coefficient=0)
    fields[len(terms)+2] = dict(write=destination)
    return {(start+i)%period: field for i,field in fields.items()}


def routed_output_requirements(events, *, period=192):
    """Direct weighted sums at explicit output retirement deadlines.

    events contains (deadline, terms). No IRAM destination is written. Closely
    spaced multi-term outputs can conflict and must then be precomputed in
    RAM; never silently drop terms to make a serial deadline fit.
    """
    groups, seen = [], set()
    for deadline, terms in events:
        terms = tuple(terms)
        if type(deadline) is not int or not 0 <= deadline < period or deadline in seen:
            raise ValueError('invalid or duplicate output deadline')
        seen.add(deadline)
        unused = next(c for c in range(128) if c not in {s for s,_ in terms})
        fields = weighted_sum_requirements((deadline-len(terms)-2)%period,
                                           terms, unused, period=period)
        fields[deadline].pop('write')
        groups.append(fields)
    return merge_requirements(*groups, period=period)


def serial_input_requirements(issue, destination, selector, *, controls, period=192):
    """Capture an explicitly supplied serial sample under the operand candidate.

    Caller owns electrical control bits and channel timing. Selectors1/2
    match observed input-switch variants; this does not decode wire protocols.
    Sample is selected at issue, multiplied by unity at+1, stored at+3.
    """
    if type(selector) is not int or selector not in (1,2):
        raise ValueError('serial selector must be1 or2')
    if destination is None:
        raise ValueError('serial destination cannot be disabled')
    _cell(destination)
    if type(period) is not int or period < 4:
        raise ValueError('serial schedule requires at least four slots')
    if type(issue) is not int or not 0 <= issue < period:
        raise ValueError('serial issue outside frame')
    Instruction(Operand(selector),Addend.ZERO,controls).encode()
    if not controls & 0x10:
        raise ValueError('serial input bit must be explicitly enabled')
    return {issue: dict(operand=Operand(selector),controls=controls),
            (issue+1)%period: dict(addend=Addend.ZERO,coefficient=0x1400),
            (issue+3)%period: dict(write=destination)}


def place_sums_with_live_voices(sums, windows, reserved, *, snapshots=(),
                               period=192, voice_search_limit=100000):
    """First-fit independent sums into scratch RAM while re-solving voices.

    sums contains (terms, destination). Cross-sum dependencies are rejected;
    downstream read epochs remain an integration-observer responsibility.
    """
    sums = tuple((tuple(terms), destination) for terms,destination in sums)
    windows, snapshots = tuple(windows), tuple(snapshots)
    destinations = [destination for _,destination in sums]
    if len(set(destinations)) != len(destinations):
        raise ValueError('sum destinations must be distinct')
    if set(destinations) & {source for terms,_ in sums for source,_ in terms}:
        raise ValueError('cross-sum dependencies require explicit scheduling')
    for terms,destination in sums:
        weighted_sum_requirements(0,terms,destination,period=period)
    current = merge_requirements(reserved,period=period)
    starts = []
    for index,(terms,destination) in enumerate(sums):
        for start in range(period):
            try:
                proposed = merge_requirements(current,weighted_sum_requirements(
                    start,terms,destination,period=period),period=period)
                schedule_parallel_voices(windows,proposed,snapshots=snapshots,
                    period=period,search_limit=voice_search_limit)
            except ScheduleConflict:
                continue
            current = proposed
            starts.append(start)
            break
        else:
            raise ScheduleConflict(f'first-fit sum placement failed at sum {index}')
    combined,issues = schedule_parallel_voices(windows,current,snapshots=snapshots,
        period=period,search_limit=voice_search_limit)
    return combined,tuple(starts),issues


def _cell(value):
    if value is None:
        return 0x80
    if type(value) is not int or not 0 <= value < 128:
        raise ValueError('IRAM cell must be an integer in 0..127 or None')
    return value


@dataclass(frozen=True)
class Instruction:
    operand: Operand
    addend: Addend
    # Bits outside the recovered operand/addend/read/B-latch fields.
    # Includes bit7, serial controls and frame clock: caller owns their meaning.
    controls: int
    read: int | None = None
    write: int | None = None
    read_addend: bool = False
    latch_b: bool = False

    def encode(self):
        if not isinstance(self.operand, Operand) or not isinstance(self.addend, Addend):
            raise ValueError('operand and addend require explicit selectors')
        if (type(self.controls) is not int or not 0 <= self.controls <= 0xffff
                or self.controls & 0x016d):
            raise ValueError('opaque controls overlap recovered fields')
        if type(self.read_addend) is not bool or type(self.latch_b) is not bool:
            raise ValueError('latch controls must be boolean')
        return (_cell(self.write) << 24 | _cell(self.read) << 16 |
                self.controls | int(self.operand) << 2 | int(self.addend) << 5 |
                int(self.read_addend) | int(self.latch_b) << 8)


@dataclass(frozen=True)
class Kernel:
    instructions: tuple[Instruction, ...]
    coefficients: tuple[int, ...]

    def words(self):
        return tuple(item.encode() for item in self.instructions)


def voice_accumulation_kernel(voices):
    """Mix stored voice samples into arbitrary stereo bus pairs.

    Each entry is (sample_cell, left_bus, right_bus, left_gain, right_gain).
    Samples must already be in IRAM; this does not assume upstream voice timing.
    Three issue slots per voice overlap two-slot retired stores with the next
    voice's reads. Two drain slots finish all writes. Bus cells cannot alias
    samples, and the stereo destinations must differ. Existing bus sums remain.
    """
    from dataclasses import replace
    from compiler.s760_mixer_math import decode

    voices = tuple(tuple(v) for v in voices)
    if not voices or len(voices) > 24 or any(len(v) != 5 for v in voices):
        raise ValueError('expected one to 24 five-field voices')
    samples, buses = set(), set()
    for source, left, right, lg, rg in voices:
        for cell in (source, left, right):
            if cell is None:
                raise ValueError('voice cells cannot be disabled')
            _cell(cell)
        if left == right:
            raise ValueError('stereo buses must differ')
        samples.add(source)
        buses.update((left, right))
        for gain in (lg, rg):
            if type(gain) is not int:
                raise ValueError('gain must be an integer coefficient')
            decode(gain)
    if samples & buses:
        raise ValueError('sample cells must not alias accumulation buses')
    instructions, coefficients, stores = [], [], []
    for source, left, right, lg, rg in voices:
        start = len(instructions)
        instructions.extend((
            Instruction(Operand.RAM, Addend.ZERO, 0x80, read=source),
            Instruction(Operand.RAM, Addend.RAM, 0x80, read=left, read_addend=True),
            Instruction(Operand.RAM, Addend.RAM, 0x80, read=right, read_addend=True),
        ))
        coefficients.extend((0, lg, rg))
        stores.extend(((start+3, left), (start+4, right)))
    instructions.extend((Instruction(Operand.RAM, Addend.ZERO, 0x80),)*2)
    coefficients.extend((0, 0))
    for slot, destination in stores:
        instructions[slot] = replace(instructions[slot], write=destination)
    return Kernel(tuple(instructions), tuple(coefficients))


def shelving_kernel(source, states, high, low):
    """Standalone ten-slot two-shelf kernel with explicit operand priming.

    states = (previous input, previous high result, previous low result).
    Each shelf triple is (b0, b1, feedback). Two-slot retirement is accounted
    for in the three stores. This does not schedule a complete hardware frame.
    Bit7 follows the observed EQ operation classes, without assigning it an
    arithmetic meaning. No frame-clock or serial bits are invented here.
    """
    from compiler.s760_mixer_math import decode

    cells = (source, *states)
    if len(cells) != 4 or any(c is None for c in cells):
        raise ValueError('source and three distinct state cells required')
    for cell in cells:
        _cell(cell)
    if len(set(cells)) != 4:
        raise ValueError('source and states must not alias')
    if len(high) != 3 or len(low) != 3:
        raise ValueError('each shelf requires three coefficients')
    for word in (*high, *low):
        if type(word) is not int:
            raise ValueError('coefficient must be an integer')
        decode(word)
    if abs(decode(high[2])) >= 1 or abs(decode(low[2])) >= 1:
        raise ValueError('unstable shelf feedback')
    xp, hp, yp = states
    R, A = Operand.RAM, Operand.A
    Z, B = Addend.ZERO, Addend.B
    def op(operand, addend, controls, **kw):
        return Instruction(operand, addend, controls, **kw)
    instructions = (
        op(R, Z, 0x80, read=hp),  # prime independent of inherited latches
        op(R, Z, 0x80),
        op(R, Z, 0, read=xp, latch_b=True),
        op(R, B, 0, read=yp, latch_b=True),
        op(R, B, 0, read=source, latch_b=True),
        op(R, B, 0, latch_b=True),
        op(A, Z, 0x80),
        op(Operand.PARALLEL, B, 0x80, write=hp),
        op(R, Z, 0x80, write=xp),
        op(R, Z, 0x80, write=yp),
    )
    coefficients = (0, high[2], low[1], high[1], low[2], high[0],
                    0x1400, low[0], 0, 0)
    return Kernel(instructions, coefficients)


def shelving_bank(sections):
    """Fuse independent shelves by priming the next section during drain.

    Each section is (source, states, high, low). The final store of one
    section and the initial RAM read of the next occupy independent fields.
    All sources and state triples must be disjoint. This saves one slot per
    additional section without dropping a delayed store: 9*N+1 slots.
    """
    from dataclasses import replace

    sections = tuple(sections)
    if not sections or len(sections) > 10:
        raise ValueError('expected one to ten independent shelving sections')
    kernels = []
    owned = set()
    for source, states, high, low in sections:
        states = tuple(states)
        kernel = shelving_kernel(source, states, high, low)
        cells = {source, *states}
        if owned & cells:
            raise ValueError('shelving sections must not alias')
        owned.update(cells)
        kernels.append(kernel)
    instructions = list(kernels[0].instructions)
    coefficients = list(kernels[0].coefficients)
    for kernel in kernels[1:]:
        # Previous final multiply is discarded; its store retires an older
        # result. Adopt the next prime's read, retaining this pending store.
        instructions[-1] = replace(kernel.instructions[0], write=instructions[-1].write)
        coefficients[-1] = kernel.coefficients[0]
        instructions.extend(kernel.instructions[1:])
        coefficients.extend(kernel.coefficients[1:])
    return Kernel(tuple(instructions), tuple(coefficients))


def copy_clear_kernel(sources, destinations):
    """Snapshot independent accumulation buses, then clear each source.

    RAM operands issue one slot before the multiply and retire two slots
    later. All copies retire before any source clear. 2*N+3 slots include
    both pipeline drains; no frame-clock/serial-control assumptions are made.
    """
    from dataclasses import replace

    sources, destinations = tuple(sources), tuple(destinations)
    count = len(sources)
    if not 1 <= count <= 8 or len(destinations) != count:
        raise ValueError('expected one to eight paired buses')
    cells = sources+destinations
    for cell in cells:
        if cell is None:
            raise ValueError('bus cells cannot be disabled')
        _cell(cell)
    if len(set(cells)) != 2*count:
        raise ValueError('source and destination buses must be disjoint')
    instructions = [Instruction(Operand.RAM, Addend.ZERO, 0x80)
                    for _ in range(2*count+3)]
    coefficients = [0]*(2*count+3)
    for i, (source, destination) in enumerate(zip(sources, destinations)):
        instructions[i] = replace(instructions[i], read=source)
        coefficients[i+1] = 0x1400
        instructions[i+3] = replace(instructions[i+3], write=destination)
        instructions[count+3+i] = replace(instructions[count+3+i], write=source)
    return Kernel(tuple(instructions), tuple(coefficients))


def shelving_voice_bank(sections, voices):
    """Co-issue one stored stereo voice in each shelf's two drain slots.

    Shelf result computation ends at local slot7. Its three retired state
    writes occupy7..9; voice multiplies use8..9 and retire at10..11. The next
    section's prime/first calculation share these writes. No latency changes:
    N sections plus N voices cost10*N+2 slots, including final voice drains.
    This is an arithmetic schedule, not a hardware input/serial timetable.
    """
    from dataclasses import replace

    sections, voices = tuple(sections), tuple(tuple(v) for v in voices)
    if len(sections) != len(voices):
        raise ValueError('one stored voice is required per shelving section')
    # Reuse independently tested validation, but do not concatenate kernels.
    shelving_bank(sections)
    voice_accumulation_kernel(voices)
    eq_cells = {c for source, states, _, _ in sections for c in (source, *states)}
    voice_cells = {c for v in voices for c in v[:3]}
    if eq_cells & voice_cells:
        raise ValueError('EQ cells and voice cells must be disjoint')
    instructions, coefficients, stores = [], [], []
    for section, voice in zip(sections, voices):
        source, left, right, lg, rg = voice
        kernel = shelving_kernel(*section)
        block = list(kernel.instructions)
        coeff = list(kernel.coefficients)
        # At7 the low shelf result uses the previously forwarded high result.
        # The independent read/next-operand fields prime the stored voice.
        block[7] = replace(block[7], operand=Operand.RAM, read=source)
        for slot, bus, gain in ((8, left, lg), (9, right, rg)):
            block[slot] = replace(block[slot], operand=Operand.RAM,
                                  addend=Addend.RAM, read=bus, read_addend=True)
            coeff[slot] = gain
        start = len(instructions)
        stores.extend(((start+10, left), (start+11, right)))
        instructions.extend(block)
        coefficients.extend(coeff)
    instructions.extend((Instruction(Operand.RAM, Addend.ZERO, 0x80),)*2)
    coefficients.extend((0, 0))
    for slot, cell in stores:
        if instructions[slot].write is not None:
            raise ValueError('retired voice store collides with EQ state')
        instructions[slot] = replace(instructions[slot], write=cell)
    return Kernel(tuple(instructions), tuple(coefficients))


def dc_block_bank(channels):
    """Two-pole-state DC blockers: y=k*(x-xprev)+feedback*yprev.

    channels contains (source, previous_input, previous_output). Coefficients
    are k=2047/2048, feedback=2046/2048. Adjacent channels share final-store
    slots with the next prime/multiply; 5*N+2 slots retain all retirements.
    """
    from dataclasses import replace

    channels = tuple(tuple(c) for c in channels)
    if not 1 <= len(channels) <= 2 or any(len(c) != 3 for c in channels):
        raise ValueError('expected one or two DC-block channels')
    cells = [c for channel in channels for c in channel]
    for cell in cells:
        if cell is None:
            raise ValueError('DC-block cells cannot be disabled')
        _cell(cell)
    if len(set(cells)) != len(cells):
        raise ValueError('DC-block cells must be disjoint')
    instructions = [Instruction(Operand.RAM, Addend.ZERO, 0x80)
                    for _ in range(5*len(channels)+2)]
    coefficients = [0]*len(instructions)
    for n, (source, xp, yp) in enumerate(channels):
        at = 5*n
        block = (
            Instruction(Operand.RAM, Addend.ZERO, 0x80, read=xp),
            Instruction(Operand.RAM, Addend.ZERO, 0x80, read=source),
            Instruction(Operand.RAM, Addend.A, 0x80),
            Instruction(Operand.RAM, Addend.ZERO, 0x80, read=yp, latch_b=True),
            Instruction(Operand.RAM, Addend.B, 0x80),
        )
        for i, instruction in enumerate(block):
            instructions[at+i] = replace(instruction, write=instructions[at+i].write)
        coefficients[at:at+5] = (0, 0x0801, 0x07ff, 0x1400, 0x07fe)
        instructions[at+5] = replace(instructions[at+5], write=xp)
        instructions[at+6] = replace(instructions[at+6], write=yp)
    return Kernel(tuple(instructions), tuple(coefficients))


def gain_bank(channels):
    """Independent (source, destination, coefficient) transfers in N+3 slots.

    The result for channel i retires at local slot i+3. A caller targeting a
    serial output must align that retirement with its qualified port event;
    merely storing the value in IRAM does not constitute serial output.
    """
    from dataclasses import replace
    from compiler.s760_mixer_math import decode

    channels = tuple(tuple(c) for c in channels)
    if not 1 <= len(channels) <= 10 or any(len(c) != 3 for c in channels):
        raise ValueError('expected one to ten gain channels')
    sources, destinations = set(), set()
    for source, destination, gain in channels:
        for cell in (source, destination):
            if cell is None:
                raise ValueError('gain cells cannot be disabled')
            _cell(cell)
        if destination in destinations:
            raise ValueError('gain destinations must be unique')
        sources.add(source)
        destinations.add(destination)
        if type(gain) is not int:
            raise ValueError('gain must be an integer coefficient')
        decode(gain)
    if sources & destinations:
        raise ValueError('gain sources and destinations must not alias')
    instructions = [Instruction(Operand.RAM, Addend.ZERO, 0x80)
                    for _ in range(len(channels)+3)]
    coefficients = [0]*len(instructions)
    for i, (source, destination, gain) in enumerate(channels):
        instructions[i] = replace(instructions[i], read=source)
        instructions[i+3] = replace(instructions[i+3], write=destination)
        coefficients[i+1] = gain
    return Kernel(tuple(instructions), tuple(coefficients))


def dc_block_requirements(start, source, xp, yp, *, period=192):
    """Sparse candidate y=k*(x-xprev)+feedback*yprev, with stores at+5/+6."""
    dc_block_bank([(source, xp, yp)])
    if type(period) is not int or period < 7:
        raise ValueError('DC schedule requires at least seven slots')
    if type(start) is not int or not 0 <= start < period:
        raise ValueError('DC start outside frame')
    fields = [
        dict(read=xp, read_addend=False, operand=Operand.RAM),
        dict(read=source, read_addend=False, operand=Operand.RAM,
             addend=Addend.ZERO, coefficient=0x0801),
        dict(read_addend=True, operand=Operand.RAM,
             addend=Addend.A, coefficient=0x07ff),
        dict(read=yp, read_addend=False, operand=Operand.RAM,
             addend=Addend.ZERO, coefficient=0x1400, latch_b=True),
        dict(addend=Addend.B, coefficient=0x07fe),
        dict(write=xp), dict(write=yp),
    ]
    return {(start+i)%period: field for i, field in enumerate(fields)}


def place_dc_with_live_voices(channels, windows, reserved, *, snapshots=(),
                              period=192, voice_search_limit=100000):
    """First-fit DC blocks against explicit reservations and bus fences."""
    channels, windows, snapshots = tuple(channels), tuple(windows), tuple(snapshots)
    dc_block_bank(channels)
    current = merge_requirements(reserved, period=period)
    starts = []
    for index, channel in enumerate(channels):
        for start in range(period):
            try:
                proposed = merge_requirements(current, dc_block_requirements(
                    start, *channel, period=period), period=period)
                schedule_parallel_voices(windows, proposed, snapshots=snapshots,
                    period=period, search_limit=voice_search_limit)
            except ScheduleConflict:
                continue
            current = proposed
            starts.append(start)
            break
        else:
            raise ScheduleConflict(f'first-fit DC placement failed at channel {index}')
    combined, issues = schedule_parallel_voices(windows, current, snapshots=snapshots,
        period=period, search_limit=voice_search_limit)
    return combined, tuple(starts), issues


def gain_event_requirements(events, *, period=192):
    """Return partial slot requirements for (retirement_slot, source, gain).

    This describes dataflow deadlines, not electrical port/clock controls.
    Unspecified fields remain available for other operations. It deliberately
    emits no padded program: completing all fields and qualifying the port
    event remain the frame scheduler's responsibility.
    """
    from compiler.s760_mixer_math import decode

    if type(period) is not int or period < 4:
        raise ValueError('period must be an integer of at least four slots')
    requirements = {}
    retirements = set()
    for retirement, source, gain in events:
        if type(retirement) is not int or not 0 <= retirement < period:
            raise ValueError('retirement outside frame')
        if retirement in retirements:
            raise ValueError('two independent results cannot retire in one slot')
        retirements.add(retirement)
        if source is None:
            raise ValueError('output source cannot be disabled')
        _cell(source)
        if type(gain) is not int:
            raise ValueError('gain must be an integer coefficient')
        decode(gain)
        for slot, fields in (
            ((retirement-3)%period, dict(read=source, read_addend=False, operand=Operand.RAM)),
            ((retirement-2)%period, dict(addend=Addend.ZERO, coefficient=gain)),
        ):
            target = requirements.setdefault(slot, {})
            for field, value in fields.items():
                if field in target and target[field] != value:
                    raise ValueError(f'conflicting {field} at slot {slot}')
                target[field] = value
    return requirements


class ScheduleConflict(ValueError):
    """Two operations require incompatible values of one instruction field."""


def merge_requirements(*groups, period=192):
    """Atomically combine partial instruction requirements; never last-wins."""
    allowed = {'operand', 'addend', 'controls', 'read', 'write', 'read_addend',
               'latch_b', 'coefficient'}
    result = {}
    if type(period) is not int or period < 4:
        raise ValueError('period must be an integer of at least four slots')
    for group in groups:
        for slot, fields in group.items():
            if type(slot) is not int or not 0 <= slot < period:
                raise ValueError('requirement outside frame')
            if not fields.keys() <= allowed:
                raise ValueError('unknown instruction field')
            target = result.setdefault(slot, {})
            for field, value in fields.items():
                if field in target and target[field] != value:
                    raise ScheduleConflict(f'slot {slot} {field}: {target[field]!r} versus {value!r}')
                target[field] = value
    return result


def acquisition_requirements(issue, destination, *, period=192):
    """Hold parallel input at issue; unity multiply at+1; RAM store at+3.

    Requires the caller's input-valid window. It does not interpret bit1 or
    prove the absolute phase of upstream IC29 data.
    """
    if type(period) is not int or period < 4:
        raise ValueError('period must be an integer of at least four slots')
    if type(issue) is not int or not 0 <= issue < period:
        raise ValueError('issue outside frame')
    if destination is None:
        raise ValueError('acquisition requires a destination')
    _cell(destination)
    return {
        issue: dict(operand=Operand.PARALLEL),
        (issue+1)%period: dict(addend=Addend.ZERO, coefficient=0x1400),
        (issue+3)%period: dict(write=destination),
    }


def schedule_acquisitions(windows, reserved, *, period=192, search_limit=100000):
    """Place captures in explicit cyclic valid windows around reserved work.

    windows contains (start, duration, destination). Returns partial schedule
    and selected issues in original window order. Bounded backtracking rejects
    unsatisfiable or exhausted searches rather than emitting a partial frame.
    This solves field occupancy only: sample epochs/read-after-write readiness
    for downstream arithmetic must be checked separately.
    """
    windows = tuple(tuple(w) for w in windows)
    base = merge_requirements(reserved, period=period)
    if type(search_limit) is not int or search_limit <= 0:
        raise ValueError('positive search limit required')
    if not 1 <= len(windows) <= 24 or any(len(w) != 3 for w in windows):
        raise ValueError('expected one to24 acquisition windows')
    destinations = set()
    options = []
    for start, duration, destination in windows:
        acquisition_requirements(start, destination, period=period)
        if type(duration) is not int or not 1 <= duration <= period:
            raise ValueError('invalid acquisition window duration')
        if destination in destinations:
            raise ValueError('acquisition destinations must be distinct')
        destinations.add(destination)
        candidates = []
        for delta in range(duration):
            issue = (start+delta)%period
            requirements = acquisition_requirements(issue, destination, period=period)
            try:
                merge_requirements(base, requirements, period=period)
            except ScheduleConflict:
                continue
            candidates.append((issue, requirements))
        if not candidates:
            raise ScheduleConflict(f'no capture slot in window starting {start}')
        options.append(candidates)
    order = sorted(range(len(windows)), key=lambda i: len(options[i]))
    issues = [None]*len(windows)
    attempts = 0
    def visit(depth, current):
        nonlocal attempts
        if depth == len(order):
            return current
        index = order[depth]
        for issue, requirements in options[index]:
            attempts += 1
            if attempts > search_limit:
                raise ScheduleConflict('acquisition search limit exhausted')
            try:
                combined = merge_requirements(current, requirements, period=period)
            except ScheduleConflict:
                continue
            issues[index] = issue
            result = visit(depth+1, combined)
            if result is not None:
                return result
        return None
    result = visit(0, base)
    if result is None:
        raise ScheduleConflict('acquisition windows cannot coexist')
    return result, tuple(issues)


def parallel_voice_requirements(issue, left, right, left_gain, right_gain, *, period=192):
    """Two stereo MACs from a held parallel sample, without a RAM copy.

    The sample must be valid at issue and issue+1. Bus reads occur at+1/+2,
    writes at+3/+4. Downstream checks must reject read-before-retirement hazards
    between voices using the same bus; field compatibility alone is insufficient.
    """
    # Validate buses and gains with the existing voice kernel, using a source
    # outside the two destinations. No sample is stored at this validation cell.
    for cell in (left, right):
        if cell is None:
            raise ValueError('voice buses cannot be disabled')
        _cell(cell)
    dummy = next(c for c in range(128) if c not in (left, right))
    voice_accumulation_kernel([(dummy, left, right, left_gain, right_gain)])
    acquisition_requirements(issue, dummy, period=period)
    return {
        issue: dict(operand=Operand.PARALLEL),
        (issue+1)%period: dict(operand=Operand.PARALLEL, read=left, read_addend=True,
                              addend=Addend.RAM, coefficient=left_gain),
        (issue+2)%period: dict(read=right, read_addend=True,
                              addend=Addend.RAM, coefficient=right_gain),
        (issue+3)%period: dict(write=left),
        (issue+4)%period: dict(write=right),
    }


def check_bus_dependencies(operations, *, period=192):
    """Reject cyclic accumulation reads before a prior update has retired.

    operations is (read_slot, write_slot, bus) per MAC. Under this candidate,
    RAM reads occur before writes in the same slot, so equality is a hazard.
    Result latency must remain exactly two slots. An operation can wrap frames.
    """
    groups = {}
    if type(period) is not int or period < 4:
        raise ValueError('period must be an integer of at least four slots')
    for read, write, bus in operations:
        if any(type(t) is not int or not 0 <= t < period for t in (read, write)):
            raise ValueError('bus operation outside frame')
        if bus is None:
            raise ValueError('bus operation needs a cell')
        _cell(bus)
        if (write-read)%period != 2:
            raise ScheduleConflict('bus update must retire two slots after read')
        groups.setdefault(bus, []).append(read)
    for bus, reads in groups.items():
        if len(set(reads)) != len(reads):
            raise ScheduleConflict(f'duplicate accumulation read on bus {bus}')
        reads.sort()
        if len(reads) > 1:
            for i, read in enumerate(reads):
                gap = (reads[(i+1)%len(reads)]-read)%period
                if gap <= 2:
                    raise ScheduleConflict(f'bus {bus} read before previous write retires')


def snapshot_clear_requirements(start, bus, destination, *, period=192):
    """Snapshot a bus at start, retire its copy at+3 and clear it at+4.

    Pair this footprint with a bus fence; field compatibility alone cannot
    prevent clearing an update that arrived after the snapshot.
    """
    copy_clear_kernel([bus], [destination])
    if type(period) is not int or period < 8:
        raise ValueError('snapshot requires at least eight slots')
    if type(start) is not int or not 0 <= start < period:
        raise ValueError('snapshot outside frame')
    return {start: dict(read=bus, read_addend=False, operand=Operand.RAM),
            (start+1)%period: dict(addend=Addend.ZERO, coefficient=0x1400),
            (start+2)%period: dict(addend=Addend.ZERO, coefficient=0),
            (start+3)%period: dict(write=destination),
            (start+4)%period: dict(write=bus)}


def check_snapshot_fences(operations, snapshots, *, period=192):
    """snapshots contains (start, bus); reads precede writes in each slot."""
    check_bus_dependencies(operations, period=period)
    for start, bus in snapshots:
        snapshot_clear_requirements(start, bus, (bus+1)%128, period=period)
        for read, _, target in operations:
            # A read at start-2 retires too late for the snapshot; a read
            # at start+4 sees the old bus immediately before the clear.
            if target == bus and (read-(start-2))%period <= 6:
                raise ScheduleConflict(f'bus {bus} update crosses snapshot/clear')


def schedule_parallel_voices(windows, reserved, *, period=192, search_limit=100000,
                             snapshots=()):
    """Admit live stereo MACs with valid-input and bus-retirement constraints.

    windows: (start, duration, left_bus, right_bus, left_gain, right_gain).
    The two issue samples must lie in the same explicitly supplied window.
    Returns partial requirements and selected first-issue slots, not a program.
    """
    windows = tuple(tuple(w) for w in windows)
    snapshots = tuple(snapshots)
    check_snapshot_fences([], snapshots, period=period)
    base = merge_requirements(reserved, period=period)
    if not 1 <= len(windows) <= 24 or any(len(w) != 6 for w in windows):
        raise ValueError('expected one to24 six-field voice windows')
    if type(search_limit) is not int or search_limit <= 0:
        raise ValueError('positive search limit required')
    options = []
    for start, duration, left, right, lg, rg in windows:
        parallel_voice_requirements(start, left, right, lg, rg, period=period)
        if type(duration) is not int or not 2 <= duration <= period:
            raise ValueError('voice window must contain both issue samples')
        choices = []
        for delta in range(duration-1):
            issue = (start+delta)%period
            demand = parallel_voice_requirements(issue, left, right, lg, rg, period=period)
            try:
                merge_requirements(base, demand, period=period)
            except ScheduleConflict:
                continue
            ops = [((issue+1)%period, (issue+3)%period, left),
                   ((issue+2)%period, (issue+4)%period, right)]
            try:
                check_snapshot_fences(ops, snapshots, period=period)
            except ScheduleConflict:
                continue
            choices.append((issue, demand, ops))
        if not choices:
            raise ScheduleConflict(f'no stereo issue pair in window starting {start}')
        options.append(choices)
    order = sorted(range(len(windows)), key=lambda i: len(options[i]))
    issues = [None]*len(windows)
    attempts = 0
    def visit(depth, current, operations):
        nonlocal attempts
        if depth == len(order):
            return current
        index = order[depth]
        for issue, demand, ops in options[index]:
            attempts += 1
            if attempts > search_limit:
                raise ScheduleConflict('voice schedule search limit exhausted')
            try:
                combined = merge_requirements(current, demand, period=period)
                check_bus_dependencies(operations+ops, period=period)
            except ScheduleConflict:
                continue
            issues[index] = issue
            result = visit(depth+1, combined, operations+ops)
            if result is not None:
                return result
        return None
    result = visit(0, base, [])
    if result is None:
        raise ScheduleConflict('voice windows cannot coexist with bus dependencies')
    return result, tuple(issues)


def shelving_requirements(start, source, states, high, low, *, period=192):
    """Sparse shelf constraints; release fields irrelevant to the recurrence.

    The prime is at start, result calculation at+7, state retirement at+7..9.
    In particular+6's B latch must remain disabled until+7 consumes it. The
    two final-store slots can carry independent arithmetic. No opaque control
    bits or electrically qualified clock behavior are inferred here.
    """
    shelving_kernel(source, states, high, low)  # bounds/ownership validation
    if type(period) is not int or period < 10:
        raise ValueError('shelf schedule requires at least ten slots')
    if type(start) is not int or not 0 <= start < period:
        raise ValueError('shelf start outside frame')
    xp, hp, yp = states
    fields = [
        dict(read=hp, read_addend=False, operand=Operand.RAM),
        dict(addend=Addend.ZERO, coefficient=high[2], operand=Operand.RAM, read_addend=True),
        dict(addend=Addend.ZERO, coefficient=low[1], read=xp, read_addend=False,
             operand=Operand.RAM, latch_b=True),
        dict(addend=Addend.B, coefficient=high[1], read=yp, read_addend=False,
             operand=Operand.RAM, latch_b=True),
        dict(addend=Addend.B, coefficient=low[2], read=source, read_addend=False,
             operand=Operand.RAM, latch_b=True),
        dict(addend=Addend.B, coefficient=high[0], read_addend=True,
             operand=Operand.RAM, latch_b=True),
        dict(addend=Addend.ZERO, coefficient=0x1400, operand=Operand.A, latch_b=False),
        dict(addend=Addend.B, coefficient=low[0], write=hp),
        dict(write=xp),
        dict(write=yp),
    ]
    return {(start+i)%period: field for i, field in enumerate(fields)}


def place_shelves_with_live_voices(sections, windows, reserved, *, period=192,
                                  voice_search_limit=100000, snapshots=()):
    """Deterministic first-fit shelves, re-solving voice placements each time.

    Failure reports this heuristic's limit, not a proof of unsatisfiability.
    Output read/state-update epochs are deliberately verified by integration
    observers, rather than inferred from successful field placement.
    """
    sections = tuple(sections)
    snapshots = tuple(snapshots)
    shelving_bank(sections)  # independent section ownership validation
    current = merge_requirements(reserved, period=period)
    starts = []
    for index, section in enumerate(sections):
        for start in range(period):
            try:
                proposed = merge_requirements(current,
                    shelving_requirements(start, *section, period=period), period=period)
                _, issues = schedule_parallel_voices(windows, proposed, period=period,
                                                      search_limit=voice_search_limit,
                                                      snapshots=snapshots)
            except ScheduleConflict:
                continue
            starts.append(start)
            current = proposed
            break
        else:
            raise ScheduleConflict(f'first-fit shelf placement failed at section {index}')
    combined, issues = schedule_parallel_voices(windows, current, period=period,
                                               search_limit=voice_search_limit,
                                               snapshots=snapshots)
    return combined, tuple(starts), issues


def place_bus_transfers_with_shelves(sections, windows, reserved, transfers, *,
                                    period=192, voice_search_limit=100000):
    """Fit snapshots into a shelf/output timetable, re-solving live voices.

    transfers contains (bus, destination). Each bus has its own snapshot epoch;
    this does not promise that all buses represent one simultaneous frame.
    Deterministic first-fit failure is not a proof of insufficient hardware.
    """
    sections, windows, transfers = tuple(sections), tuple(windows), tuple(transfers)
    copy_clear_kernel([b for b, _ in transfers], [d for _, d in transfers])
    _, starts, _ = place_shelves_with_live_voices(
        sections, windows, reserved, period=period, voice_search_limit=voice_search_limit)
    current = merge_requirements(reserved, *(shelving_requirements(s, *section, period=period)
                                 for s, section in zip(starts, sections)), period=period)
    snapshots = []
    for bus, destination in transfers:
        for start in range(period):
            try:
                proposed = merge_requirements(current, snapshot_clear_requirements(
                    start, bus, destination, period=period), period=period)
                schedule_parallel_voices(windows, proposed, period=period,
                    snapshots=snapshots+[(start, bus)], search_limit=voice_search_limit)
            except ScheduleConflict:
                continue
            current = proposed
            snapshots.append((start, bus))
            break
        else:
            raise ScheduleConflict(f'first-fit snapshot placement failed on bus {bus}')
    combined, issues = schedule_parallel_voices(windows, current, period=period,
        snapshots=snapshots, search_limit=voice_search_limit)
    return combined, starts, issues, tuple(snapshots)
