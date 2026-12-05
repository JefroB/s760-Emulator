# NUM2: corrected bounded mixer numeric experiments

NUM1 is superseded by BUG-301: unsigned stimulus division corrupted negative
half-cycles. Use NUM2, whose actual uploaded sample RAM is checked independently
for all25 cases. The old NUM1 waveform fails that check as a negative control.


Task 25.3.5.6.3, step 1. This is a characterization disk, not final task25
acceptance. It uses the existing private mixer profile and changes coefficients
only. No unknown instruction bits, serial clocks or routing fields are changed.

Connect output 1 to input 1 and output 2 to input 2. Leave input level fixed for
the entire run. Boot S760NUM2.IMG, press/release F1 once, and let all 25 cases
finish. Each case has a three-second settling interval followed by capture and
disk logging; there is no multi-minute preparation stage. At CAMPAIGN LOG SAVED,
wait for Gotek activity to stop, power off, and return the used image.

Cases 2–9 compare unity voice gain/output gain with 8x voice gain and 1/8 output
gain at four source amplitudes. Their nominal final linear gain is equal;
differences can expose internal headroom limits. Clipped ADC results cannot
identify an internal overflow rule. A lack of difference does not establish
unbounded arithmetic. Source peaks are 256, 512, 1024 and 4096 sample units.

Cases 10–17 pair identical authored neutral/+6 dB shelf coefficients with bit15
clear/set. Cases 18–21 exercise authored low/high shelves at -6/+6 dB. These
use a 1 kHz design corner at an assumed 44.1 kHz sample rate. The pairs vary only
bit15; they may establish whether it changes these outputs, not its universal
meaning. Cases 22–25 repeat the original baseline after resetting the profile.

The input monitor remains zero to prevent loopback feedback. Sample RAM guards,
restoration, program high-word preservation and raw PCM journaling are checked
for every case. Recoverable case failures are retained; failed restoration or
logging stops execution. The build identity binds the case meanings to the
image, despite reuse of the proven 25-case journal layout.

Native checks validate transactions and lifecycle using synthetic ADC ingress.
They cannot validate the IC30 coefficient response. Host extraction must verify
the frozen package, unchanged nonjournal sectors and complete ordered records
before comparing paired PCM. This disk cannot by itself close task25 or resolve
instruction bit7, exact accumulator width, rounding location or electrical timing.
