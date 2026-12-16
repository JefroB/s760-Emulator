#!/usr/bin/env python3
"""Record live Roland S-760FX hardware audio demos for GitHub documentation.

Plays a rich, full-spectrum 4-second stereo musical phrase through the live
S-760 hardware (MOTU 16A ASIO Out 5+6 -> S-760 Audio In -> S-760 Mix Out 1/2
-> MOTU 16A ASIO In 5+6) and captures:
  00_dry_unaffected.wav          - Clean stereo thru (unaffected)
  01_tvf_lpf_resonant.wav        - TVF Low-Pass Filter with resonance
  02_tvf_bpf.wav                 - TVF Band-Pass Filter
  03_tvf_hpf.wav                 - TVF High-Pass Filter
  04_lfo_filter_sweep.wav        - LFO Triangle sweeping TVF Cutoff
  05_autowah_env_follower.wav    - Auto-Wah audio envelope follower
  06_stereo_delay.wav            - Hardware Wave-RAM Stereo Delay
  07_stereo_chorus.wav           - Hardware Stereo Chorus
  08_granular_freeze.wav         - Hardware Granular Micro-Loop Freeze
  09_lofi_hw_clock_32k_ic20.wav  - Physical 32.0 kHz A/D+D/A Clock + IC20 4x Decimation
  10_ic30_shelving_eq.wav        - IC30 Hardware 2-Band Shelving EQ
"""
from __future__ import annotations

import math
import time
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

from scripts.hw_os_next_test_suite import S760MidiRig, build_dt1
from scripts.hw_s760fx_test_suite import find_asio_device, rms_dbfs, set_clean_thru

OUT_DIR = Path(__file__).resolve().parent.parent / "docs" / "manuals" / "s760fx" / "audio"
SR = 44100


def make_musical_phrase(sr: int = SR, dur_s: float = 4.0) -> np.ndarray:
    """Synthesize a rich 4-second 120 BPM stereo phrase (bass + chords + percussion)."""
    n = int(sr * dur_s)
    t = np.arange(n, dtype=np.float64) / sr
    rng = np.random.default_rng(760)

    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    # 8 eighth-note steps (0.25s each = 120 BPM, 2 bars = 4.0s)
    bass_notes = [55.0, 55.0, 65.41, 73.42, 82.41, 73.42, 65.41, 61.74]  # A1..B1
    chord_freqs = [
        [220.0, 261.63, 329.63, 392.00],  # Am7
        [174.61, 220.0, 261.63, 329.63],  # Fmaj7
    ]

    # Harmonic-rich sawtooth bass
    step_s = 0.5
    for idx, f0 in enumerate(bass_notes):
        i0 = int(idx * step_s * sr)
        i1 = min(n, int((idx + 0.9) * step_s * sr))
        tt = np.arange(i1 - i0, dtype=np.float64) / sr
        env = np.exp(-tt * 6.5) * np.minimum(1.0, tt / 0.005)
        sig = np.zeros_like(tt)
        for h in range(1, 10):
            if f0 * h < 8000.0:
                sig += ((-1.0) ** (h + 1)) * np.sin(2.0 * math.pi * f0 * h * tt) / h
        sig = sig * env * 0.22
        left[i0:i1] += sig
        right[i0:i1] += sig

    # Stereo bright saw/pad chords (rich upper harmonics for filter/Lo-Fi/EQ)
    for bar, freqs in enumerate(chord_freqs):
        i0 = int(bar * 2.0 * sr)
        i1 = min(n, int((bar + 1) * 2.0 * sr))
        tt = np.arange(i1 - i0, dtype=np.float64) / sr
        env = np.minimum(1.0, tt / 0.03) * np.exp(-tt * 0.9)
        for k, f0 in enumerate(freqs):
            for h in range(1, 7):
                if f0 * h < 14000.0:
                    w_l = np.sin(2.0 * math.pi * (f0 * 0.998) * h * tt) / h
                    w_r = np.sin(2.0 * math.pi * (f0 * 1.002) * h * tt) / h
                    pan = 0.35 + 0.3 * (k / max(len(freqs) - 1, 1))
                    left[i0:i1] += w_l * env * 0.055 * (1.0 - pan * 0.4)
                    right[i0:i1] += w_r * env * 0.055 * (0.6 + pan * 0.4)

    # Crisp percussion (kick + snare + hi-hats) for delay/freeze/autowah transients
    for sixteenth in range(32):
        i0 = int(sixteenth * 0.125 * sr)
        if i0 >= n:
            break
        # Kick on beats 0, 4, 8, ...
        if sixteenth % 4 == 0:
            dur = min(int(0.14 * sr), n - i0)
            tt = np.arange(dur, dtype=np.float64) / sr
            freq = 48.0 + 110.0 * np.exp(-tt * 35.0)
            phase = 2.0 * math.pi * np.cumsum(freq) / sr
            kick = np.sin(phase) * np.exp(-tt * 16.0) * 0.25
            left[i0:i0 + dur] += kick
            right[i0:i0 + dur] += kick
        # Snare on 4, 12, 20, 28
        if sixteenth % 8 == 4:
            dur = min(int(0.11 * sr), n - i0)
            tt = np.arange(dur, dtype=np.float64) / sr
            noise = rng.standard_normal(dur) * np.exp(-tt * 24.0) * 0.16
            body = np.sin(2.0 * math.pi * 195.0 * tt) * np.exp(-tt * 22.0) * 0.12
            left[i0:i0 + dur] += noise + body
            right[i0:i0 + dur] += noise + body
        # Crisp hi-hat on every eighth note
        if sixteenth % 2 == 0:
            dur = min(int(0.045 * sr), n - i0)
            tt = np.arange(dur, dtype=np.float64) / sr
            raw = rng.standard_normal(dur)
            hp = np.diff(raw, prepend=0.0)
            hat = hp * np.exp(-tt * 65.0) * 0.09
            left[i0:i0 + dur] += hat * 0.85
            right[i0:i0 + dur] += hat * 1.15

    st = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(st)))
    if peak > 0:
        # Keep MOTU Out 5+6 conservative (~-29 dBFS peak) so S-760's analog
        # input gain stage stays completely linear inside CS5339-K ADC headroom.
        st = st * (0.035 / peak)
    return st.astype(np.float32)


def write_wav_16bit(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(stereo, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def record_one(
    dev_idx: int,
    stim: np.ndarray,
    tail_s: float = 0.5,
    out_pair: tuple[int, int] = (4, 5),
    in_pair: tuple[int, int] = (4, 5),
    settle_s: float = 0.25,
) -> np.ndarray:
    """Play stereo stimulus into S-760 and record stereo Mix 1/2 output."""
    tail = np.zeros((int(SR * tail_s), 2), dtype=np.float32)
    full_stim = np.concatenate([stim, tail], axis=0)
    n = full_stim.shape[0]
    n_out = max(out_pair) + 1
    n_in = max(in_pair) + 1
    tx = np.zeros((n, n_out), dtype=np.float32)
    tx[:, out_pair[0]] = full_stim[:, 0]
    tx[:, out_pair[1]] = full_stim[:, 1]
    time.sleep(settle_s)
    rec = sd.playrec(
        tx,
        samplerate=SR,
        device=(dev_idx, dev_idx),
        input_mapping=[c + 1 for c in range(n_in)],
        output_mapping=[c + 1 for c in range(n_out)],
        dtype="float32",
        blocking=True,
    )
    return rec[:, [in_pair[0], in_pair[1]]]


def main() -> int:
    dev_idx = find_asio_device("MOTU Pro Audio v2")
    if dev_idx is None:
        raise RuntimeError("MOTU Pro Audio v2 ASIO device not found")

    midi = S760MidiRig(port_match="Port 7 on MXPXT", dev_id=0x10)
    stim = make_musical_phrase(SR, 4.0)

    def send_dt1(al: int, val: int) -> None:
        midi.send(build_dt1(midi.dev_id, 0x01, al, [val]))

    demos: list[tuple[str, str, list[tuple[int, int]]]] = [
        ("00_dry_unaffected.wav", "Clean Stereo Thru (Unaffected)", []),
        ("01_tvf_lpf_resonant.wav", "TVF Low-Pass Filter (Cutoff=42, Reso=95)", [
            (0x00, 0),   # LPF
            (0x01, 42),  # Cutoff
            (0x02, 95),  # Resonance
        ]),
        ("02_tvf_bpf.wav", "TVF Band-Pass Filter (Cutoff=58, Reso=85)", [
            (0x00, 1),   # BPF
            (0x01, 58),  # Cutoff
            (0x02, 85),  # Resonance
        ]),
        ("03_tvf_hpf.wav", "TVF High-Pass Filter (Cutoff=68, Reso=65)", [
            (0x00, 2),   # HPF
            (0x01, 68),  # Cutoff
            (0x02, 65),  # Resonance
        ]),
        ("04_lfo_filter_sweep.wav", "LFO Triangle Filter Sweep (LPF, Cutoff=18, Reso=115, Rate=127, LFO->Cut=+63)", [
            (0x00, 0),    # LPF
            (0x01, 18),   # Deep low base cutoff so sweep dives into sub-bass and screams open
            (0x02, 115),  # High resonance for unmistakable squelchy sweep
            (0x06, 0),    # LFO Wave = TRI
            (0x07, 127),  # Fast rhythmic sweep
            (0x09, 127),  # LFO->Cutoff = +63 (max)
        ]),
        ("05_midi_env_wah.wav", "MIDI Envelope Wah (LPF, Cutoff=12, Reso=118, ADSR->Cut=+63, 8th-note triggers)", [
            (0x00, 0),    # LPF
            (0x01, 12),   # Very dark base cutoff so each MIDI Note-On snaps wide open
            (0x02, 118),  # High resonance for unmistakable WAH punch
            (0x0C, 0),    # Instant attack
            (0x0D, 40),   # Punchy decay
            (0x0E, 0),    # Zero sustain so each trigger decays back down into dark wah
            (0x0F, 10),   # Fast release
            (0x20, 0),    # Independent Filter ADSR: instant attack
            (0x21, 40),   # Punchy decay
            (0x22, 0),    # Zero sustain -> classic percussive wah-bwow
            (0x23, 10),   # Fast release
            (0x10, 127),  # ENV->Cutoff = +63 (MIDI Envelope Wah!)
        ]),
        ("06_stereo_delay.wav", "Hardware Wave-RAM Stereo Delay (250ms rhythmic 1/8th echo, Mix=127)", [
            (0x12, 63),   # Delay = 63 * 4ms = 252ms (exact 1/8th note at 120 BPM!)
            (0x13, 127),  # Delay Mix = 127 (full wet+dry)
        ]),
        ("07_stereo_chorus.wav", "Hardware Stereo Chorus (Depth=63, Rate=55, Mix=127)", [
            (0x12, 3),    # Short chorus base delay (3 * 4ms = 12ms)
            (0x13, 127),  # Wet mix = 127
            (0x14, 63),   # Chorus Depth (max)
            (0x15, 55),   # Chorus Rate
        ]),
        ("08_granular_freeze.wav", "Hardware Granular Micro-Loop Freeze (engaged mid-phrase, 128 frames)", [
            (0x16, 0),    # Start OFF; engaged at t=1.1s during playback
        ]),
        ("09_lofi_hw_clock_32k_ic20.wav", "Lo-Fi Physical 32.0 kHz A/D+D/A Clock (1:1 pitch, zero drift)", [
            (0x1C, 2),    # HW Clock = 32.0 kHz
            (0x17, 1),    # 1:1 pitch (clean 32.0 kHz physical converter Nyquist cut)
        ]),
        ("10_ic30_shelving_eq.wav", "IC30 Hardware 2-Band Shelving EQ (Low=+9dB, High=-10dB)", [
            (0x1E, 21),   # EQ Low = +9 dB (12 + 9)
            (0x1F, 2),    # EQ High = -10 dB (12 - 10)
        ]),
    ]

    try:
        import threading
        for filename, desc, params in demos:
            set_clean_thru(midi)
            time.sleep(0.12)
            for al, val in params:
                send_dt1(al, val)
                time.sleep(0.02)
            if filename == "05_midi_env_wah.wav":
                def _midi_wah_triggers() -> None:
                    time.sleep(0.25)
                    for _ in range(8):
                        midi.send([0x90, 60, 127])
                        time.sleep(0.22)
                        midi.send([0x80, 60, 0])
                        time.sleep(0.28)
                threading.Thread(target=_midi_wah_triggers, daemon=True).start()
            elif filename == "08_granular_freeze.wav":
                def _engage_freeze() -> None:
                    time.sleep(1.35)
                    send_dt1(0x16, 4)
                threading.Thread(target=_engage_freeze, daemon=True).start()
            rec = record_one(dev_idx, stim, tail_s=0.5)
            out_path = OUT_DIR / filename
            write_wav_16bit(out_path, rec, SR)
            rms = rms_dbfs(rec)
            peak = 20.0 * math.log10(max(float(np.max(np.abs(rec))), 1e-12))
            print(f"[REC] {filename:32s}  RMS={rms:6.1f} dBFS  Peak={peak:6.1f} dBFS  ({desc})")
    finally:
        set_clean_thru(midi)
        midi.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
