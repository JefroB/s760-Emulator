#!/usr/bin/env python3
"""Closed-Loop Round-Trip Audio Hardware Test for Roland S-760 OS Next.

Signal chain:
  MOTU 16A Out 5+6 (220 Hz band-limited sawtooth)
    -> S-760 Audio Inputs -> ADC -> Wave RAM (triggered via SysEx 0x40 07 0A)
    -> IC18 Pitch/Loop -> IC19/IC29 TVF -> IC30 Pan / 4-Bus EQ / Booster / Multi-Out
    -> MOTU 16A In 5+6 (Pair 1 = Mix 1/2) & In 7+8 (Pair 2 = Multi 3/4)

RAM-only: no EEPROM, floppy or SCSI writes. It is NOT stateless though:
  - it records one new sample into Wave RAM; that slot cannot be removed over SysEx and stays
    until the unit is rebooted (or you delete it on the unit);
  - System block, Parts 1/2/16 and the 4 EQ buses are snapshotted first and restored on exit
    WITH read-back verification (failures are printed and make the exit code 1).

Unlike a plain measurement script this one asserts: every RT-n prints PASS/FAIL checks with
explicit thresholds and the process exits 1 if any check or the restore fails.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import threading
import time
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

from scripts.hw_os_next_test_suite import (
    MotuAudioRig,
    RestoreGuard,
    S760MidiRig,
    list_rig,
    band_energy_db,
    dominant_freq_hz,
    rms_dbfs,
)


def make_sawtooth(sr: int, duration_s: float, freq_hz: float = 220.0, amp: float = 0.45) -> np.ndarray:
    """Band-limited stereo sawtooth (harmonics up to ~12 kHz) for rich filter/EQ testing."""
    n = int(round(sr * duration_s))
    t = np.arange(n, dtype=np.float64) / sr
    y = np.zeros(n, dtype=np.float64)
    max_k = int(12000.0 / freq_hz)
    for k in range(1, max_k + 1):
        y += ((-1.0) ** (k + 1)) * np.sin(2.0 * math.pi * freq_hz * k * t) / k
    y = y * (amp / max(float(np.max(np.abs(y))), 1e-6))
    # 5ms fade in/out to avoid clicks
    fade = min(int(0.005 * sr), n // 10)
    if fade > 0:
        ramp = np.linspace(0.0, 1.0, fade)
        y[:fade] *= ramp
        y[-fade:] *= ramp[::-1]
    return np.column_stack([y, y]).astype(np.float32)


def save_wav(path: Path, data: np.ndarray, sr: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(data * 32767.0, -32768.0, 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(pcm.shape[1] if pcm.ndim > 1 else 1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


class Checks:
    """Collects named PASS/FAIL checks with the measured value, prints as it goes."""

    def __init__(self) -> None:
        self.rows: list[dict] = []

    def add(self, group: str, name: str, ok: bool, detail: str) -> bool:
        self.rows.append({"group": group, "check": name, "pass": bool(ok), "detail": detail})
        print(f"  [{'PASS' if ok else 'FAIL'}] {group}/{name}: {detail}")
        return bool(ok)

    @property
    def failed(self) -> int:
        return sum(1 for r in self.rows if not r["pass"])


def run(args: argparse.Namespace) -> int:
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    midi = S760MidiRig(port_match=args.midi_port, dev_id=args.dev_id)
    try:
        audio = MotuAudioRig(device_name=args.audio_device, sr=args.sample_rate)
    except Exception:
        midi.close()
        raise
    report: dict = {"timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"), "tests": {}}
    chk = Checks()
    guard = RestoreGuard(midi)
    restore_bad: list[str] = []

    try:
        # 0. Snapshot everything we are about to modify (refuse to run if we cannot restore it).
        sync = midi.rq1(0x7F, 0x00, 1, dev=0x7F, timeout_s=1.2)
        by_ah = {f["ah"]: f for f in sync}
        if 0x00 not in by_ah or len(by_ah[0x00]["data"]) < 22 or not all((0x20 + b) in by_ah for b in range(4)):
            print("FAIL: no valid 7F 00 companion sync from the S-760 (check MIDI port / device id / OS Next running).")
            return 1
        missing = guard.snapshot(list(by_ah[0x00]["data"]), {b: list(by_ah[0x20 + b]["data"]) for b in range(4)})
        if missing:
            print(f"FAIL: could not snapshot part blocks {missing}; refusing to modify state.")
            guard.sys = None
            return 1

        # 1. Record 220 Hz sawtooth from MOTU Out 5+6 -> S-760 ADC -> Wave RAM
        before_loaded = midi.rq1_one(0x00, 0x0D)
        if before_loaded is None:
            print("FAIL: could not read loaded sample count.")
            return 1
        print(f"Before ADC record: loaded_samples = {before_loaded}")
        stim = make_sawtooth(audio.sr, duration_s=1.4, freq_hz=220.0, amp=0.45)

        def trigger_record():
            time.sleep(0.25)
            midi.dt1(0x40, 0x07, 10, settle_s=0.0)  # DT1 40 07 0A: Remote ADC Record (RAM-only)

        th = threading.Thread(target=trigger_record, daemon=True)
        th.start()
        audio.capture(duration_s=1.4, stimulus=stim)
        th.join(timeout=2.0)
        # Sample creation and waveform generation are synchronous on the sampler.
        # Keep one RQ1 outstanding at a time while the firmware returns to MIDI service.
        deadline = time.monotonic() + 12.0
        after_loaded = None
        while (remaining := deadline - time.monotonic()) > 0:
            poll_started = time.monotonic()
            frames = midi.rq1(0x00, 0x0D, 1, timeout_s=min(1.5, remaining), retries=1)
            if frames:
                after_loaded = frames[0]["data"][0]
                if after_loaded > before_loaded:
                    break
            next_poll = min(poll_started + 2.0, deadline)
            time.sleep(max(0.0, next_poll - time.monotonic()))
        print(f"After  ADC record: loaded_samples = {after_loaded}")
        if after_loaded is None or after_loaded <= before_loaded:
            chk.add("RT0", "adc_record_added_slot", False, f"{before_loaded} -> {after_loaded}")
            return 1
        chk.add("RT0", "adc_record_added_slot", True, f"{before_loaded} -> {after_loaded}")

        slot = after_loaded - 1
        sah = (0x30 + slot) if slot < 16 else (0x50 + (slot - 16))
        s_info = midi.rq1(sah, 0x00, 6)
        if not s_info:
            chk.add("RT0", "read_recorded_slot_info", False, f"no DT1 for ah=0x{sah:02X}")
            return 1
        root = s_info[0]["data"][0]
        print(f"Recorded slot {slot} (ah=0x{sah:02X}): {s_info[0]['data']}, root={root}")

        midi.dt1(sah, 0x01, [0, 127], settle_s=0.05)  # low_key=0, high_key=127
        midi.dt1(sah, 0x04, 1, settle_s=0.05)         # loop_mode=1 (FWD)

        # Part 1 on Bus 3/4 (Pair 2 = MOTU In 7+8)
        midi.dt1(0x01, 0x00, [127, 0, 3], settle_s=0.05)       # BYP
        midi.dt1(0x01, 0x06, [0, 64, 127, 10], settle_s=0.05)  # Fast attack, full sustain
        midi.dt1(0x01, 0x0A, [127, 64, 0, 0, 1, 0], settle_s=0.05)  # Lvl=127, Pan=64, Bus=1 (3/4), Ch=0
        midi.dt1(0x01, 0x10, [0, 127], settle_s=0.05)
        midi.dt1(0x01, 0x1F, slot, settle_s=0.05)
        midi.dt1(0x00, 0x01, 127, settle_s=0.05)
        midi.dt1(0x00, 0x07, 1, settle_s=0.05)  # 0 dB booster
        midi.dt1(0x21, 0x00, [12, 12, 0, 4], settle_s=0.05)  # Bus 3/4 flat EQ
        midi.dt1(0x01, 0x0E, 0, settle_s=0.05)
        midi.dt1(0x01, 0x0E, 1, settle_s=0.05)

        s_win = slice(int(0.70 * audio.sr), int(1.10 * audio.sr))

        def play(note: int) -> np.ndarray:
            midi.reset_test_voices()
            def trig():
                midi.note_on(0, note, 120)
                try:
                    time.sleep(1.2)
                finally:
                    midi.note_off(0, note)
            return audio.capture_with_midi(trig, duration_s=1.45, pre_s=0.05)

        # RT-1: Pitch accuracy
        print("\n--- RT-1: ADC -> Wave RAM -> DAC Pitch Accuracy (Pair 2 In 7+8) ---")
        pitch_res = {}
        for label, semi, expect_hz in [("root", 0, 220.0), ("fifth", 7, 329.63), ("octave", 12, 440.0)]:
            rec = play(root + semi)
            if label == "root":
                save_wav(out_dir / "rt1_root_220hz.wav", rec[:, 2:4], audio.sr)
            lvl = rms_dbfs(rec[s_win, 2])
            f0 = dominant_freq_hz(rec[s_win, 2], audio.sr, f_min=80.0, f_max=2000.0)
            cents = 1200.0 * math.log2(f0 / expect_hz) if f0 > 0 else 9999.0
            pitch_res[label] = {"note": root + semi, "rms_dbfs": round(lvl, 2), "dom_hz": round(f0, 1),
                                "expect_hz": expect_hz, "cents_err": round(cents, 1)}
            chk.add("RT1", f"{label}_audible", lvl > -60.0, f"RMS {lvl:.1f} dBFS (> -60)")
            chk.add("RT1", f"{label}_pitch", abs(cents) <= 50.0, f"{f0:.1f} Hz vs {expect_hz:.1f} Hz ({cents:+.0f} cents, limit +-50)")
        report["tests"]["RT1_pitch"] = pitch_res

        # RT-2: TVF sweep
        print("\n--- RT-2: IC29 TVF Filter Sweep on 220 Hz Sawtooth (Pair 2 In 7+8) ---")
        tvf_res = {}
        for label, mode, cut, reso in [
            ("BYP",      3, 127,  0),
            ("LPF_100",  0, 100,  0),
            ("LPF_60",   0,  60,  0),
            ("LPF_30",   0,  30,  0),
            ("LPF_15",   0,  15,  0),
            ("LPF_45_R", 0,  45, 96),
            ("HPF_90",   2,  90,  0),
            ("BPF_64",   1,  64, 64),
        ]:
            midi.dt1(0x01, 0x00, [cut, reso, mode], settle_s=0.05)
            rec = play(root)
            if label in ("BYP", "LPF_30", "HPF_90"):
                save_wav(out_dir / f"rt2_{label.lower()}.wav", rec[:, 2:4], audio.sr)
            x = rec[s_win, 2]
            lo = band_energy_db(x, audio.sr, 150.0, 600.0)
            mid = band_energy_db(x, audio.sr, 600.0, 2500.0)
            hi = band_energy_db(x, audio.sr, 2500.0, 10000.0)
            rms = rms_dbfs(x)
            tvf_res[label] = {"rms_dbfs": round(rms, 2), "lo_db": round(lo, 1), "mid_db": round(mid, 1), "hi_db": round(hi, 1)}
            print(f"  {label:8s}: RMS={rms:6.1f} dBFS | Lo={lo:6.1f} | Mid={mid:6.1f} | Hi={hi:6.1f} dB")
        report["tests"]["RT2_tvf"] = tvf_res
        byp = tvf_res["BYP"]
        chk.add("RT2", "byp_audible", byp["rms_dbfs"] > -60.0, f"BYP RMS {byp['rms_dbfs']} dBFS (> -60)")
        for lab, need in (("LPF_60", 3.0), ("LPF_30", 6.0), ("LPF_15", 10.0)):
            drop = byp["hi_db"] - tvf_res[lab]["hi_db"]
            chk.add("RT2", f"{lab}_hi_drop", drop >= need, f"2.5-10 kHz energy {drop:+.1f} dB below BYP (need >= {need})")
        # HPF/BPF semantics are not specified tightly enough to assert; reported above for the human.

        midi.dt1(0x01, 0x00, [127, 0, 3], settle_s=0.05)

        # RT-3: Multi-out routing
        print("\n--- RT-3: IC30 Multi-Out Routing ---")
        midi.dt1(0x01, 0x0E, 0, settle_s=0.05)
        r_b1 = play(root)
        midi.dt1(0x01, 0x0E, 1, settle_s=0.05)
        r_b2 = play(root)
        b1 = [round(rms_dbfs(r_b1[s_win, c]), 1) for c in range(4)]
        b2 = [round(rms_dbfs(r_b2[s_win, c]), 1) for c in range(4)]
        print(f"  Bus 1/2 -> Pair1={b1[0]}/{b1[1]} dBFS | Pair2={b1[2]}/{b1[3]} dBFS")
        print(f"  Bus 3/4 -> Pair1={b2[0]}/{b2[1]} dBFS | Pair2={b2[2]}/{b2[3]} dBFS")
        report["tests"]["RT3_multiout"] = {"bus12": b1, "bus34": b2}
        p1, p2 = max(b1[0], b1[1]), max(b1[2], b1[3])
        chk.add("RT3", "bus12_goes_to_pair1", p1 > -60.0 and p1 - p2 >= 12.0, f"Pair1 {p1} vs Pair2 {p2} dBFS (need Pair1 > -60 and +12 dB)")
        p1, p2 = max(b2[0], b2[1]), max(b2[2], b2[3])
        chk.add("RT3", "bus34_goes_to_pair2", p2 > -60.0 and p2 - p1 >= 12.0, f"Pair2 {p2} vs Pair1 {p1} dBFS (need Pair2 > -60 and +12 dB)")

        # RT-4: Pan
        print("\n--- RT-4: Stereo Pan on Pair 2 (In 7+8) ---")
        pan_res = {}
        for label, pan_val in [("Hard-L", 0), ("Center", 64), ("Hard-R", 127)]:
            midi.dt1(0x01, 0x0B, pan_val, settle_s=0.05)
            rec = play(root)
            l_db = round(rms_dbfs(rec[s_win, 2]), 1)
            r_db = round(rms_dbfs(rec[s_win, 3]), 1)
            pan_res[label] = {"L_in7": l_db, "R_in8": r_db}
            print(f"  {label:6s}: In7(L)={l_db:6.1f} dBFS | In8(R)={r_db:6.1f} dBFS (L-R={l_db-r_db:+.1f} dB)")
        report["tests"]["RT4_pan"] = pan_res
        hl, c, hr = pan_res["Hard-L"], pan_res["Center"], pan_res["Hard-R"]
        chk.add("RT4", "hard_left", max(hl["L_in7"], hl["R_in8"]) > -60.0 and hl["L_in7"] - hl["R_in8"] >= 6.0,
                f"L={hl['L_in7']} R={hl['R_in8']} dBFS (need audible and L-R >= 6 dB)")
        chk.add("RT4", "hard_right", max(hr["L_in7"], hr["R_in8"]) > -60.0 and hr["R_in8"] - hr["L_in7"] >= 6.0,
                f"L={hr['L_in7']} R={hr['R_in8']} dBFS (need audible and R-L >= 6 dB)")
        chk.add("RT4", "center_balanced", max(c["L_in7"], c["R_in8"]) > -60.0 and abs(c["L_in7"] - c["R_in8"]) <= 3.0,
                f"L={c['L_in7']} R={c['R_in8']} dBFS (need audible and |L-R| <= 3 dB)")

        # RT-5: EQ
        print("\n--- RT-5: IC30 Shelving EQ on Bus 3/4 (In 7+8) ---")
        midi.dt1(0x01, 0x0B, 64, settle_s=0.05)
        eq_res = {}
        for label, lo_g, hi_g in [("Flat", 12, 12), ("Lo-12", 0, 12), ("Lo+12", 24, 12), ("Hi-12", 12, 0), ("Hi+12", 12, 24)]:
            midi.dt1(0x21, 0x00, [lo_g, hi_g, 0, 4], settle_s=0.06)
            rec = play(root)
            x = rec[s_win, 2]
            lo = round(band_energy_db(x, audio.sr, 150.0, 500.0), 1)
            hi = round(band_energy_db(x, audio.sr, 3000.0, 10000.0), 1)
            eq_res[label] = {"lo_db": lo, "hi_db": hi}
            print(f"  {label:6s}: Lo(150-500Hz)={lo:6.1f} dB | Hi(3-10kHz)={hi:6.1f} dB")
        report["tests"]["RT5_eq"] = eq_res
        fl = eq_res["Flat"]
        chk.add("RT5", "low_cut", fl["lo_db"] - eq_res["Lo-12"]["lo_db"] >= 3.0, f"Lo-12 is {fl['lo_db'] - eq_res['Lo-12']['lo_db']:+.1f} dB below Flat (need >= 3)")
        chk.add("RT5", "low_boost", eq_res["Lo+12"]["lo_db"] - fl["lo_db"] >= 3.0, f"Lo+12 is {eq_res['Lo+12']['lo_db'] - fl['lo_db']:+.1f} dB above Flat (need >= 3)")
        chk.add("RT5", "high_cut", fl["hi_db"] - eq_res["Hi-12"]["hi_db"] >= 3.0, f"Hi-12 is {fl['hi_db'] - eq_res['Hi-12']['hi_db']:+.1f} dB below Flat (need >= 3)")
        chk.add("RT5", "high_boost", eq_res["Hi+12"]["hi_db"] - fl["hi_db"] >= 3.0, f"Hi+12 is {eq_res['Hi+12']['hi_db'] - fl['hi_db']:+.1f} dB above Flat (need >= 3)")

        # RT-6: Booster
        print("\n--- RT-6: IC30 Digital Booster on Bus 3/4 (In 7+8) ---")
        midi.dt1(0x21, 0x00, [12, 12, 0, 4], settle_s=0.05)
        boost_res = {}
        for label, b_idx in [("-6dB", 0), ("0dB", 1), ("+6dB", 2), ("+12dB", 3)]:
            midi.dt1(0x00, 0x07, b_idx, settle_s=0.06)
            rec = play(root)
            lvl = round(rms_dbfs(rec[s_win, 2]), 1)
            boost_res[label] = lvl
            print(f"  {label:5s}: RMS={lvl:6.1f} dBFS")
        report["tests"]["RT6_booster"] = boost_res
        lv = [boost_res[k] for k in ("-6dB", "0dB", "+6dB", "+12dB")]
        chk.add("RT6", "audible", min(lv) > -70.0, f"levels {lv} dBFS (all > -70)")
        steps = [round(lv[i + 1] - lv[i], 1) for i in range(3)]
        chk.add("RT6", "monotonic_steps", all(2.0 <= d <= 9.0 for d in steps), f"step deltas {steps} dB (each 2..9, nominal 6)")
        chk.add("RT6", "total_range", 12.0 <= lv[3] - lv[0] <= 24.0, f"-6 -> +12 span {lv[3] - lv[0]:.1f} dB (nominal 18, need 12..24)")

        report["checks"] = chk.rows
        return 0 if chk.failed == 0 else 1
    finally:
        try:
            restore_bad = guard.restore_all() if guard.sys is not None else []
        except Exception as exc:  # noqa: BLE001
            restore_bad = [f"restore_exception({exc!r})"]
        if restore_bad:
            print(f"RESTORE FAIL: did not verify: {restore_bad}")
        elif guard.sys is not None:
            print("Restore: all System/Part/EQ/screen values verified back to their original values.")
        report["restore_unverified"] = restore_bad
        report["checks"] = chk.rows
        report["failed_checks"] = chk.failed
        (out_dir / "roundtrip_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\n{len(chk.rows) - chk.failed}/{len(chk.rows)} checks passed. Report & WAVs: {out_dir.resolve()}")
        print("Note: the recorded sample stays in Wave RAM until the unit is rebooted.")
        midi.close()
        if restore_bad:
            sys.exit(1)


def main() -> int:
    ap = argparse.ArgumentParser(description="Closed-loop ADC->Wave RAM->DAC round-trip test (asserting)")
    ap.add_argument("--midi-port", default="Port 7 on MXPXT", help="MIDI port substring")
    ap.add_argument("--dev-id", type=lambda x: int(x, 0), default=0x10, help="Roland SysEx device id byte")
    ap.add_argument("--audio-device", default="MOTU Pro Audio v2", help="ASIO device name")
    ap.add_argument("--sample-rate", type=int, default=44100)
    ap.add_argument("--out-dir", default="temp/work/hw-suite/roundtrip")
    ap.add_argument("--list", action="store_true", help="List MIDI ports / ASIO devices and exit")
    args = ap.parse_args()
    if args.list:
        list_rig()
        return 0
    try:
        return run(args)
    except RuntimeError as exc:
        print(f"ERROR: rig not available: {exc}\nRun with --list to see ports/devices; override with "
              f"--midi-port / --audio-device.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
