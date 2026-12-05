"""Experimental IC30 arithmetic candidate, NOT a qualified chip emulator.

Only bounded operand/ALU hypotheses; no SDK defaults, electrical serial timing,
rounding, saturation or external voice-latch semantics are claimed. Candidate
retains the historical hypothesis. PipelinedOperandCandidate interprets operand
selectors and requires explicit serial values. Bits 1,7 and 9..15 remain opaque.
The parallel multiplier operand is supplied explicitly by the caller per slot.
Never use this to qualify hardware by agreement with itself.
"""

class Candidate:
    def __init__(self, ram=None):
        self.ram = dict(ram or {})
        self.operand = 0
        self.a = 0
        self.b = 0
        self.pending = [0, 0]

    def step(self, instruction, coefficient, parallel=0):
        lo = instruction & 0xffff
        rd = (instruction >> 16) & 255
        wr = (instruction >> 24) & 255
        read = self.ram.get(rd, 0) if rd < 128 else 0
        old_a = self.a
        product = (parallel if lo & 1 else self.operand) * coefficient
        addend = (read, self.b, old_a, 0)[(lo >> 5) & 3]
        result = product + addend
        # Hypothesized read latch: ALU-read cycles retain it; bit 3 forwards A.
        if lo & 8:
            self.operand = old_a
        elif not lo & 1 and rd < 128:
            self.operand = read
        if lo & 0x100:
            self.b = old_a
        self.a = result
        delayed = self.pending.pop(0)
        self.pending.append(result)
        if wr < 128:
            self.ram[wr] = delayed
        return delayed


class PipelinedOperandCandidate(Candidate):
    """Alternative issue timing with separate multiply/add RAM read latches.

    The prior slot selects the next multiplier operand. This accounts for
    monitor operations without pretending their input is a parallel voice.
    Bit 4 requires explicit caller-supplied serial inputs, keyed by selector.
    This does not decode electrical serial input timing or numeric precision.
    The caller also supplies the parallel bus at issue time.
    """

    def __init__(self, ram=None):
        super().__init__(ram)
        self.read_latch = 0
        self.add_latch = 0

    def step(self, instruction, coefficient, parallel=0, serial_inputs=None):
        lo = instruction & 0xffff
        selector = (lo >> 2) & 3
        if lo & 0x10 and (serial_inputs is None or selector not in serial_inputs):
            raise ValueError('unresolved multiplier input selector')
        rd = (instruction >> 16) & 255
        wr = (instruction >> 24) & 255
        read = self.ram.get(rd, 0) if rd < 128 else 0
        old_a = self.a
        if lo & 1 and rd < 128:
            self.add_latch = read
        result = self.operand * coefficient + (self.add_latch, self.b, old_a, 0)[(lo >> 5) & 3]
        if not lo & 1 and rd < 128:
            self.read_latch = read
        self.operand = (parallel, self.read_latch, self.b, old_a)[selector]
        if lo & 0x10:
            self.operand = serial_inputs[selector]
        if lo & 0x100:
            self.b = old_a
        self.a = result
        delayed = self.pending.pop(0)
        self.pending.append(result)
        if wr < 128:
            self.ram[wr] = delayed
        return delayed
