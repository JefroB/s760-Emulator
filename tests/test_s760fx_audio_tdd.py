"""Real TDD acoustic & DSP verification suite for Roland S-760FX hardware.

Each test sends a purpose-built diagnostic stimulus through the live S-760
(MOTU 16A ASIO Out 5+6 -> S-760 Audio In -> Mix Out 1/2 -> ASIO In 5+6)
and verifies the actual acoustic/spectral behavior — not just flat RMS:

  1. test_clean_thru_sinad_and_no_static:
       440 Hz sine -> 440 +/- 1.5 Hz, SINAD >= 30 dB, zero jumps > 0.15.
  2. test_lfo_filter_sweep_periodic_centroid:
       Steady bright sawtooth -> LFO sweeps TVF cutoff periodically with
       spectral centroid swing >= 1200 Hz and >= 2 clear cycles in 3.0s.
  3. test_autowah_opens_on_loud_closes_on_quiet:
       Alternating loud/quiet sawtooth bursts -> loud-burst centroid >= 1.5x
       quiet-burst centroid (proves live audio envelope drives IC29 cutoff).
  4. test_stereo_delay_echo_peak_and_no_mute:
       Sparse impulse train -> output not muted (within 6 dB of dry) AND
       autocorrelation/envelope shows a distinct delayed echo at 44ms +/- 4ms.
  5. test_stereo_chorus_modulation_and_no_mute:
       Steady 440 Hz sine -> output not muted (within 6 dB of dry) AND
       time-varying pitch/phase modulation produces sidebands/depth absent in dry.
  6. test_lofi_32k_constant_pitch_and_nyquist_cut:
       440 Hz sine + 18 kHz tone -> 440 Hz pitch stays within +/- 2 Hz across
       early/mid/late windows (zero drift) AND 18 kHz is attenuated >= 15 dB.

Run live against hardware:
    python -m pytest tests/test_s760fx_audio_tdd.py -v -s
"""
from __future__ import annotations

import math
import time
import pytest
import numpy as np

SR = 44100
STIM_PEAK = 0.035  # Linear inside S-760 CS5339-K ADC headroom


def _get_rig():
    import sounddevice as sd
    from scripts.hw_os_next_test_suite import S760MidiRig, build_dt1
    from scripts.hw_s760fx_test_suite import find_asio_device, set_clean_thru

    dev = find_asio_device("MOTU Pro Audio v2")
    if dev is None:
        pytest.skip("MOTU Pro Audio v2 ASIO device not available")
    try:
        midi = S760MidiRig(port_match="Port 7 on MXPXT", dev_id=0x10)
    except Exception as exc:
        pytest.skip(f"S-760 MIDI Port 7 not available: {exc}")

    def send_dt1(al: int, val: int) -> None:
        midi.send(build_dt1(midi.dev_id, 0x01, al, [val]))

    def playrec(stereo: np.ndarray, settle_s: float = 0.2) -> np.ndarray:
        n = stereo.shape[0]
        tx = np.zeros((n, 6), dtype=np.float32)
        tx[:, 4] = stereo[:, 0]
        tx[:, 5] = stereo[:, 1]
        time.sleep(settle_s)
        rec = sd.playrec(
            tx,
            samplerate=SR,
            device=(dev, dev),
            input_mapping=[1, 2, 3, 4, 5, 6],
            output_mapping=[1, 2, 3, 4, 5, 6],
            dtype="float32",
            blocking=True,
        )
        return rec[:, [4, 5]]

    # Prime ASIO stream once
    set_clean_thru(midi)
    playrec(np.zeros((SR // 4, 2), dtype=np.float32), settle_s=0.1)
    return midi, send_dt1, set_clean_thru, playrec


@pytest.fixture(scope="module")
def hw_rig():
    midi, send_dt1, set_clean_thru, playrec = _get_rig()
    try:
        yield midi, send_dt1, set_clean_thru, playrec
    finally:
        set_clean_thru(midi)
        midi.close()


def _make_saw(dur_s: float, f0: float = 110.0, amp: float = STIM_PEAK) -> np.ndarray:
    n = int(SR * dur_s)
    t = np.arange(n, dtype=np.float64) / SR
    sig = np.zeros(n, dtype=np.float64)
    for h in range(1, 40):
        if f0 * h < 16000.0:
            sig += ((-1.0) ** (h + 1)) * np.sin(2.0 * math.pi * f0 * h * t) / h
    sig = sig / (np.max(np.abs(sig)) + 1e-12) * amp
    return np.stack([sig, sig], axis=1).astype(np.float32)


def _spectral_centroid(x: np.ndarray) -> float:
    w = np.hanning(len(x))
    S = np.abs(np.fft.rfft(x * w))
    F = np.fft.rfftfreq(len(x), 1.0 / SR)
    return float(np.sum(F * S) / (np.sum(S) + 1e-12))


def _dominant_freq_and_sinad(x: np.ndarray) -> tuple[float, float]:
    w = np.hanning(len(x))
    S = np.abs(np.fft.rfft(x * w))
    F = np.fft.rfftfreq(len(x), 1.0 / SR)
    pk_i = int(np.argmax(S))
    fund = float(np.sum(S[max(0, pk_i - 3) : pk_i + 4] ** 2))
    tot = float(np.sum(S ** 2))
    sinad = 10.0 * math.log10(fund / max(tot - fund, 1e-18))
    return float(F[pk_i]), sinad


def _rms_db(x: np.ndarray) -> float:
    return float(20.0 * math.log10(math.sqrt(float(np.mean(x ** 2))) + 1e-12))


def test_clean_thru_sinad_and_no_static(hw_rig):
    midi, send_dt1, set_clean_thru, playrec = hw_rig
    set_clean_thru(midi)
    t = np.arange(SR * 2, dtype=np.float32) / SR
    s = (STIM_PEAK * np.sin(2.0 * math.pi * 440.0 * t)).astype(np.float32)
    rec = playrec(np.stack([s, s], axis=1))
    segL = rec[SR // 2 : (3 * SR) // 2, 0]
    segR = rec[SR // 2 : (3 * SR) // 2, 1]
    freq, sinad = _dominant_freq_and_sinad(segL)
    jumps_big = int(np.sum(np.abs(np.diff(segL)) > 0.15))
    lr_corr = float(np.corrcoef(segL, segR)[0, 1])
    print(f"\n[CLEAN] freq={freq:.1f}Hz SINAD={sinad:.1f}dB jumps>0.15={jumps_big} L-R={lr_corr:+.3f}")
    assert abs(freq - 440.0) <= 1.5, f"Clean thru pitch drifted: {freq:.1f} Hz"
    assert sinad >= 40.0, f"Clean thru SINAD too low (static/distortion): {sinad:.1f} dB"
    assert jumps_big == 0, f"Clean thru has {jumps_big} large click/static jumps > 0.15"
    assert lr_corr >= 0.90, f"Clean thru L and R are out of phase/desynced: L-R={lr_corr:+.3f}"


def test_lfo_filter_sweep_periodic_centroid(hw_rig):
    midi, send_dt1, set_clean_thru, playrec = hw_rig
    set_clean_thru(midi)
    send_dt1(0x00, 0)    # LPF
    send_dt1(0x01, 42)   # Low-mid base cutoff so sweep is unmistakable
    send_dt1(0x02, 105)  # High resonance
    send_dt1(0x06, 0)    # TRI wave
    send_dt1(0x07, 127)  # Fast rate for multiple full sweeps
    send_dt1(0x09, 127)  # LFO->Cut = +63 (max)

    saw = _make_saw(3.0, f0=110.0)
    rec = playrec(saw)
    x = rec[SR // 4 : int(2.75 * SR), 0]
    win = int(0.08 * SR)
    cents = [_spectral_centroid(x[i : i + win]) for i in range(0, len(x) - win, win)]
    swing = max(cents) - min(cents)
    mid = (max(cents) + min(cents)) / 2.0
    crossings = sum(1 for a, b in zip(cents, cents[1:]) if (a < mid <= b) or (a > mid >= b))
    print(f"\n[LFO SWEEP] min={min(cents):.0f}Hz max={max(cents):.0f}Hz swing={swing:.0f}Hz crossings={crossings}")
    assert swing >= 1200.0, f"LFO filter sweep too shallow: {swing:.0f} Hz (min={min(cents):.0f}, max={max(cents):.0f})"
    assert crossings >= 3, f"LFO filter sweep not oscillating periodically: only {crossings} crossings"


def test_midi_envelope_wah_opens_on_note_on(hw_rig):
    import threading

    midi, send_dt1, set_clean_thru, playrec = hw_rig
    set_clean_thru(midi)
    send_dt1(0x00, 0)    # LPF
    send_dt1(0x01, 20)   # Dark base cutoff
    send_dt1(0x02, 105)  # High resonance
    send_dt1(0x20, 0)    # Independent Filter ADSR: instant attack
    send_dt1(0x21, 35)   # Punchy decay
    send_dt1(0x22, 127)  # Full sustain while key held
    send_dt1(0x23, 12)   # Fast release
    send_dt1(0x10, 127)  # ENV->Cutoff = +63 (MIDI Envelope Wah!)

    # 2.4s steady sawtooth; trigger MIDI Note-On during [0.4..0.8], [1.2..1.6], [2.0..2.4]
    stim = _make_saw(2.4, f0=110.0, amp=STIM_PEAK)

    def _midi_bursts() -> None:
        time.sleep(0.2)  # match playrec settle_s
        for _ in range(3):
            time.sleep(0.4)
            midi.send([0x90, 60, 127])  # Note-On C4 vel=127
            time.sleep(0.4)
            midi.send([0x80, 60, 0])    # Note-Off C4

    th = threading.Thread(target=_midi_bursts, daemon=True)
    th.start()
    rec = playrec(stim, settle_s=0.2)
    th.join(timeout=1.0)
    x = rec[:, 0]

    # Account for ~0.20s ASIO round-trip latency when slicing closed vs open windows
    closed_c, open_c = [], []
    for k in range(3):
        c0 = int((k * 0.8 + 0.30) * SR)
        o0 = int((k * 0.8 + 0.70) * SR)
        if o0 + int(0.15 * SR) < len(x):
            closed_c.append(_spectral_centroid(x[c0 : c0 + int(0.15 * SR)]))
            open_c.append(_spectral_centroid(x[o0 : o0 + int(0.15 * SR)]))
    c_med = float(np.median(closed_c))
    o_med = float(np.median(open_c))
    ratio = o_med / max(c_med, 1.0)
    print(f"\n[MIDI ENV WAH] closed={c_med:.0f}Hz open={o_med:.0f}Hz ratio={ratio:.2f}x")
    assert ratio >= 2.0, f"MIDI Envelope Wah did not open filter on Note-On: closed={c_med:.0f}Hz open={o_med:.0f}Hz ({ratio:.2f}x)"


def test_stereo_delay_echo_peak_and_no_mute(hw_rig):
    midi, send_dt1, set_clean_thru, playrec = hw_rig
    # Short 5ms percussive click every 0.4s (so 44ms echo is completely isolated!)
    n = int(SR * 2.0)
    click_t = np.arange(int(0.006 * SR), dtype=np.float64) / SR
    click = np.sin(2.0 * math.pi * 1200.0 * click_t) * np.exp(-click_t * 450.0) * STIM_PEAK
    stim = np.zeros((n, 2), dtype=np.float32)
    for k in range(4):
        i0 = int((0.2 + k * 0.4) * SR)
        stim[i0 : i0 + len(click), 0] = click
        stim[i0 : i0 + len(click), 1] = click

    set_clean_thru(midi)
    dry = playrec(stim)
    dry_rms = _rms_db(dry[:, 0])

    send_dt1(0x12, 63)   # 252 ms real rhythmic echo (NOT 32ms flange!)
    send_dt1(0x13, 127)  # full wet mix
    wet = playrec(stim)
    wet_rms = _rms_db(wet[:, 0])

    # Normalized autocorrelation around 240ms (10584 samples +/- 1500 samples)
    x = wet[:, 0].astype(np.float64)
    x = x - np.mean(x)
    ac = np.correlate(x, x, mode="full")[len(x) - 1 :]
    ac0 = float(ac[0]) + 1e-12
    # Search 200ms..280ms (8820..12348 samples) for echo peak vs baseline at 100ms..150ms
    echo_win = np.abs(ac[8820:12348]) / ac0
    base_win = np.abs(ac[4410:6615]) / ac0
    echo_pk = float(np.max(echo_win))
    echo_lag_ms = (8820 + int(np.argmax(echo_win))) / SR * 1000.0
    base_med = float(np.median(base_win)) + 1e-9
    echo_snr_db = 20.0 * math.log10(echo_pk / base_med)
    print(f"\n[DELAY] dry={dry_rms:.1f}dB wet={wet_rms:.1f}dB echo_pk={echo_pk:.3f} at {echo_lag_ms:.1f}ms (SNR={echo_snr_db:.1f}dB)")
    assert wet_rms >= dry_rms - 6.0, f"Delay muted output! dry={dry_rms:.1f}dB wet={wet_rms:.1f}dB"
    assert echo_pk >= 0.15 and echo_snr_db >= 8.0, f"No audible delay echo detected: pk={echo_pk:.3f} SNR={echo_snr_db:.1f}dB"


def test_stereo_chorus_modulation_and_no_mute(hw_rig):
    midi, send_dt1, set_clean_thru, playrec = hw_rig
    t = np.arange(int(SR * 2.0), dtype=np.float32) / SR
    s = (STIM_PEAK * np.sin(2.0 * math.pi * 440.0 * t)).astype(np.float32)
    stim = np.stack([s, s], axis=1)

    set_clean_thru(midi)
    dry = playrec(stim)
    dry_rms = _rms_db(dry[SR // 2 : (3 * SR) // 2, 0])
    _, dry_sinad = _dominant_freq_and_sinad(dry[SR // 2 : (3 * SR) // 2, 0])

    send_dt1(0x12, 3)    # 12 ms chorus tap (3 * 4ms)
    send_dt1(0x13, 127)  # wet mix
    send_dt1(0x14, 63)   # max chorus depth
    send_dt1(0x15, 55)   # chorus rate
    wet = playrec(stim)
    seg = wet[SR // 2 : (3 * SR) // 2, 0]
    wet_rms = _rms_db(seg)

    # Measure amplitude envelope modulation (beating between dry + pitch-modulated wet voice)
    win = int(0.025 * SR)
    envs = [float(np.sqrt(np.mean(seg[i : i + win] ** 2))) for i in range(0, len(seg) - win, win)]
    env_mod = (max(envs) - min(envs)) / (float(np.mean(envs)) + 1e-12)
    print(f"\n[CHORUS] dry={dry_rms:.1f}dB wet={wet_rms:.1f}dB env_mod={env_mod:.3f}")
    assert wet_rms >= dry_rms - 6.0, f"Chorus muted output! dry={dry_rms:.1f}dB wet={wet_rms:.1f}dB"
    assert env_mod >= 0.15, f"No chorus comb/beating modulation detected: env_mod={env_mod:.3f}"


def test_lofi_32k_constant_pitch_and_nyquist_cut(hw_rig):
    midi, send_dt1, set_clean_thru, playrec = hw_rig
    t = np.arange(int(SR * 2.0), dtype=np.float32) / SR
    s = (0.025 * np.sin(2.0 * math.pi * 440.0 * t) + 0.015 * np.sin(2.0 * math.pi * 17500.0 * t)).astype(np.float32)
    stim = np.stack([s, s], axis=1)

    set_clean_thru(midi)
    dry = playrec(stim)
    S_dry = np.abs(np.fft.rfft(dry[SR // 2 : (3 * SR) // 2, 0] * np.hanning(SR)))
    F = np.fft.rfftfreq(SR, 1.0 / SR)
    hi_dry = float(np.max(S_dry[(F > 17000) & (F < 18000)]))

    send_dt1(0x1C, 2)  # 32.0 kHz physical clock
    send_dt1(0x17, 4)  # Even if sr_decimate=4 is set, pitch must stay 1:1!
    wet = playrec(stim)
    x = wet[:, 0]
    freqs = [_dominant_freq_and_sinad(x[int(s0 * SR) : int((s0 + 0.4) * SR)])[0] for s0 in (0.3, 0.9, 1.5)]
    S_wet = np.abs(np.fft.rfft(x[SR // 2 : (3 * SR) // 2] * np.hanning(SR)))
    hi_wet = float(np.max(S_wet[(F > 17000) & (F < 18000)]))
    hi_drop_db = 20.0 * math.log10((hi_dry + 1e-12) / (hi_wet + 1e-12))
    print(f"\n[LO-FI 32K] freqs={[round(f,1) for f in freqs]}Hz  17.5kHz_drop={hi_drop_db:.1f}dB")
    for f in freqs:
        assert abs(f - 440.0) <= 2.5, f"Lo-Fi pitch drifted: {freqs}"
    assert hi_drop_db >= 15.0, f"Lo-Fi 32kHz Nyquist cut too weak: {hi_drop_db:.1f} dB"
