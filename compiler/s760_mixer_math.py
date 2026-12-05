"""Experimental authored IC30 coefficient math; not a DSP instruction emulator.

The numeric interpretation is supported by original table relationships and
MIX1's physical tones. Bit 15 is retained as metadata, not assigned an opcode
meaning. Bit 14, DSP rounding/saturation remain unqualified. NUM2 physically supports the
four tested generated shelves; general settings remain unqualified. Nothing here uploads a program or changes SDK defaults.
"""
import cmath
import math

SHIFTS = (0, 1, 2, 4)


def pan(position):
    """Generate the observed 65-position stereo law without firmware tables.

    Integer positions clamp to -32..32 as in the CPU consumer. The cosine
    grid has 65 intervals, followed by six-bit and eleven-bit quantization.
    This reproduces both original tables; it does not claim the original
    author's algorithm or a perfectly constant-power law after quantization.
    """
    if type(position) is not int:
        raise ValueError('pan position must be an integer')
    position = max(-32, min(32, position))

    def coefficient(index):
        level = round(63 * math.cos((index + 1) * math.pi / 130))
        return round(level * 2047 / 63)

    return coefficient(position + 32), coefficient(32 - position)


def decode(word):
    if not isinstance(word, int) or not 0 <= word <= 0xffff or word & 0x4000:
        raise ValueError('unsupported coefficient word')
    mantissa = word & 0xfff
    if mantissa & 0x800:
        mantissa -= 0x1000
    return math.ldexp(mantissa / 2048, SHIFTS[(word >> 12) & 3])


def encode(value, *, marked=False):
    """Nearest representable value; prefer the finest scale for ties.

    Host nearest-even quantization is our design choice, not a claim about
    Roland's generator or the chip's internal arithmetic.
    """
    if not math.isfinite(value) or not -16 <= value <= 2047 / 128:
        raise ValueError('coefficient outside representable range')
    candidates = []
    for exponent, shift in enumerate(SHIFTS):
        mantissa = max(-2048, min(2047, round(value * 2048 / (1 << shift))))
        word = (exponent << 12) | (mantissa & 0xfff)
        candidates.append((abs(decode(word) - value), exponent, word))
    return min(candidates)[2] | (0x8000 if marked else 0)


def response(words, cycles_per_sample):
    """Steady-state H(z)=(b0+b1*z^-1)/(1-feedback*z^-1)."""
    if len(words) != 3 or not 0 <= cycles_per_sample <= .5:
        raise ValueError('expected three coefficients and a Nyquist-bounded frequency')
    b0, b1, feedback = map(decode, words)
    if abs(feedback) >= 1:
        raise ValueError('unstable first-order section')
    z = cmath.exp(-2j * math.pi * cycles_per_sample)
    return (b0 + b1 * z) / (1 - feedback * z)


def shelf(band, frequency_hz, gain_db, sample_rate):
    """Authored bilinear first-order shelf, midpoint gain at frequency_hz.

    This defines our own frequency semantics; it does not reproduce Roland's
    25 UI frequency labels or copy its coefficient arrays. Four +/-6 dB, 1 kHz settings have NUM2 hardware evidence;
    other settings remain unqualified.
    """
    if (band not in ('low', 'high') or
        not all(math.isfinite(x) for x in (frequency_hz, gain_db, sample_rate)) or
        sample_rate <= 0 or not 0 < frequency_hz < sample_rate / 2 or
        not -12 <= gain_db <= 12):
        raise ValueError('unsupported shelf parameters')
    gain = 10 ** (gain_db / 20)
    root = math.sqrt(gain)
    k = math.tan(math.pi * frequency_hz / sample_rate)
    if band == 'low':
        denominator = 1 + k / root
        coefficients = ((1 + k * root) / denominator,
                        (-1 + k * root) / denominator,
                        (1 - k / root) / denominator)
    else:
        denominator = 1 + k * root
        coefficients = ((gain + k * root) / denominator,
                        (-gain + k * root) / denominator,
                        (1 - k * root) / denominator)
    words = tuple(encode(x, marked=True) for x in coefficients)
    if abs(decode(words[2])) >= 1:
        raise ValueError('quantized pole is not stable')
    return words
