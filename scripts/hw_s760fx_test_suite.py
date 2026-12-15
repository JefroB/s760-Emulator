#!/usr/bin/env python3
"""Automated Non-Destructive Hardware Test Suite for Roland S-760FX Realtime FX OS.

Hardware topology (default):
  - MIDI IN/OUT:  MOTU MIDI Express XT Port 7  <->  S-760 MIDI OUT/IN
  - Audio IN:     MOTU 16A ASIO In 5+6 (0-based 4,5)  <-  S-760 Output Pair 1 (Mix 1/2)
                  MOTU 16A ASIO In 7+8 (0-based 6,7)  <-  S-760 Output Pair 2 (Multi 3/4)
  - Audio OUT:    MOTU 16A ASIO Out 5+6 (0-based 4,5) ->  S-760 Audio Inputs
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
import sounddevice as sd

from scripts.hw_os_next_test_suite import (
    S760MidiRig,
    TestResult,
    build_dt1,
    build_rq1,
    parse_dt1,
)


def rms_dbfs(x: np.ndarray) -> float:
    r = float(np.sqrt(np.mean(np.square(x, dtype=np.float64))))
    return 20.0 * math.log10(max(r, 1e-12))


def band_dbfs(x: np.ndarray, sr: int, f_lo: float, f_hi: float) -> float:
    n = len(x)
    if n < 64:
        return -120.0
    win = np.hanning(n)
    spec = np.fft.rfft(x * win)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    mask = (freqs >= f_lo) & (freqs <= f_hi)
    if not np.any(mask):
        return -120.0
    power = float(np.sum(np.abs(spec[mask]) ** 2)) / (float(np.sum(win ** 2)) * n)
    return 10.0 * math.log10(max(power, 1e-18))


def play_and_capture(
    dev_idx: int,
    sr: int,
    stim_stereo: np.ndarray,
    out_pair: tuple[int, int] = (4, 5),
    in_chans: tuple[int, ...] = (4, 5, 6, 7),
    settle_s: float = 0.15,
) -> np.ndarray:
    """Play stereo stimulus on MOTU Out 5+6 and capture MOTU In 5..8 simultaneously."""
    n = stim_stereo.shape[0]
    n_out = max(out_pair) + 1
    n_in = max(in_chans) + 1
    tx = np.zeros((n, n_out), dtype=np.float32)
    tx[:, out_pair[0]] = stim_stereo[:, 0]
    tx[:, out_pair[1]] = stim_stereo[:, 1]
    time.sleep(settle_s)
    rec = sd.playrec(
        tx,
        samplerate=sr,
        device=(dev_idx, dev_idx),
        input_mapping=[c + 1 for c in range(n_in)],
        output_mapping=[c + 1 for c in range(n_out)],
        dtype="float32",
        blocking=True,
    )
    return rec[:, list(in_chans)]


def make_tone(sr: int, dur_s: float, freqs: list[float], amp: float = 0.25) -> np.ndarray:
    t = np.arange(int(sr * dur_s), dtype=np.float64) / sr
    sig = np.zeros_like(t)
    for f in freqs:
        sig += np.sin(2.0 * math.pi * f * t)
    sig = (sig / max(len(freqs), 1)) * amp
    st = np.stack([sig, sig], axis=1).astype(np.float32)
    return st


def find_asio_device(name: str) -> int | None:
    for idx, d in enumerate(sd.query_devices()):
        if d.get("name") == name and d.get("max_input_channels", 0) >= 8 and d.get("max_output_channels", 0) >= 6:
            return idx
    return None


def rq1_block(midi: S760MidiRig, ah: int, al: int, length: int, timeout_s: float = 1.5) -> list[int] | None:
    midi.drain()
    midi.send(build_rq1(midi.dev_id, ah, al, length))
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        for raw in midi.drain():
            p = parse_dt1(raw)
            if p and p["checksum_ok"] and p["ah"] == ah and p["al"] == al and len(p["data"]) == length:
                return p["data"]
        time.sleep(0.01)
    return None


def set_clean_thru(midi: S760MidiRig) -> None:
    """Configure S-760FX for clean stereo audio thru on Bus 0 (Mix 1/2)."""
    # Bulk 32-param DT1 (42 bytes total, fits well inside 128B MIDI RX ring even during redraw)
    clean_params = [
        3, 127, 0, 127, 0, 64,        # P1: BYPASS, cutoff=127, reso=0, level=127, gate=THRU, autowah=0
        0, 32, 0, 64, 64, 64,         # P2 LFO: depths=0 (64)
        0, 0, 127, 0, 64, 64,         # P2 ENV: depths=0 (64)
        0, 0, 0, 32, 0, 1, 16, 0,     # P3 FX/LoFi: dly_mix=0, chr=0, frz=0, sr=1, bit=16, drv=0
        16, 0, 0, 0, 12, 12,          # P4 SYS: midi_ch=OMNI, keytrk=0, clk=44.1k, bus=0, eq=0/0 dB
    ]
    midi.send(build_dt1(midi.dev_id, 0x01, 0x00, clean_params))
    midi.dt1(0x00, 0x03, 0)           # master_bypass = 0
    midi.dt1(0x00, 0x07, 64)          # pan = center
    # Barrier: wait until S-760FX has processed the bulk write and any pending redraw
    rq1_block(midi, 0x01, 0x1D, 1, timeout_s=3.0)
    time.sleep(0.10)


def run_suite(args: argparse.Namespace) -> int:
    results: list[TestResult] = []
    midi = S760MidiRig(port_match=args.midi_port, dev_id=args.dev_id)
    snap_sys: list[int] | None = None
    snap_par: list[int] | None = None

    try:
        # FX01: Full Companion Sync (RQ1 7F 00) & OS Identity
        midi.drain()
        midi.send(build_rq1(midi.dev_id, 0x7F, 0x00, 0x01))
        deadline = time.monotonic() + 1.2
        got_sys = None
        got_par = None
        while time.monotonic() < deadline and (got_sys is None or got_par is None):
            for raw in midi.drain():
                p = parse_dt1(raw)
                if p and p["checksum_ok"]:
                    if p["ah"] == 0x00 and p["al"] == 0x00 and len(p["data"]) == 24:
                        got_sys = p["data"]
                    elif p["ah"] == 0x01 and p["al"] == 0x00 and len(p["data"]) == 32:
                        got_par = p["data"]
            time.sleep(0.01)

        if got_sys is None or got_par is None or got_sys[0x16] != 0x01:
            results.append(TestResult(
                "FX01", "SysEx 7F 00 Full Sync & OS Identity", "FAIL",
                f"sys={got_sys is not None} par={got_par is not None} id={got_sys[0x16] if got_sys else None}",
            ))
            return _finish(results, args.report)

        snap_sys = list(got_sys)
        snap_par = list(got_par)
        results.append(TestResult(
            "FX01", "SysEx 7F 00 Full Sync & OS Identity", "PASS",
            f"OS_ID=0x{got_sys[0x16]:02X} (S-760FX), sys=24B, params=32B, preset={got_sys[0]}, page={got_sys[8]}",
        ))

        # FX02: SysEx Protocol Guards
        midi.drain()
        midi.send(build_dt1(midi.dev_id, 0x01, 0x01, [77]))
        time.sleep(0.08)
        echoes = [m for m in midi.drain() if parse_dt1(m) is not None]
        v_good = rq1_block(midi, 0x01, 0x01, 1)
        midi.send(build_dt1(midi.dev_id, 0x01, 0x01, [33], bad_csum=True))
        time.sleep(0.08)
        v_bad = rq1_block(midi, 0x01, 0x01, 1)
        pg_before = rq1_block(midi, 0x00, 0x08, 1)
        midi.send(build_dt1(0x7F, 0x40, 0x00, [2]))
        time.sleep(0.08)
        pg_after = rq1_block(midi, 0x00, 0x08, 1)
        ok_fx02 = (len(echoes) == 0 and v_good == [77] and v_bad == [77] and pg_before == pg_after)
        results.append(TestResult(
            "FX02", "SysEx Protocol Guards (No-Echo, Bad-CSUM, Broadcast-0x40)",
            "PASS" if ok_fx02 else "FAIL",
            f"echoes={len(echoes)}, good={v_good}, bad_csum={v_bad}, bcast40={pg_before}->{pg_after}",
        ))

        # FX03: All 32 SysEx Parameters Write & Readback
        test_vals = [
            2, 91, 63, 111, 1, 84,       # P1: mode..aw
            3, 45, 4, 44, 84, 74,        # P2 LFO
            12, 34, 88, 22, 94, 54,      # P2 ENV
            25, 66, 31, 48, 3, 6, 10, 55,# P3 FX/LoFi
            0, 72, 1, 2, 18, 6,          # P4 SYS/EQ
        ]
        midi.send(build_dt1(midi.dev_id, 0x01, 0x00, test_vals))
        time.sleep(0.12)
        rb_all = rq1_block(midi, 0x01, 0x00, 32)
        mismatches = []
        if rb_all is None:
            mismatches.append("timeout")
        else:
            for i, (w, r) in enumerate(zip(test_vals, rb_all)):
                if w != r:
                    mismatches.append(f"p{i}:{w}!={r}")
        results.append(TestResult(
            "FX03", "All 32 SysEx Parameters Bulk Write & Readback",
            "PASS" if not mismatches else "FAIL",
            "32/32 parameters matched" if not mismatches else f"mismatches={mismatches[:8]}",
        ))

        # FX04: Full MIDI CC Control & SysEx Readback
        midi.dt1(0x00, 0x04, 16)  # OMNI
        rq1_block(midi, 0x00, 0x04, 1, timeout_s=2.0)  # barrier after FX03 redraw
        cc_checks = [
            (70, 1, 0x01, 0x00, 1),   # BPF
            (74, 82, 0x01, 0x01, 82), # Cutoff
            (71, 49, 0x01, 0x02, 49), # Reso
            (7, 105, 0x01, 0x03, 105),# Level
            (10, 96, 0x00, 0x07, 96), # Pan = +32
            (65, 127, 0x01, 0x04, 1), # Gate = MIDI
            (20, 80, 0x01, 0x05, 80), # Auto-Wah
            (21, 2, 0x01, 0x06, 2),   # LFO Wave
            (76, 37, 0x01, 0x07, 37), # LFO Rate
            (22, 3, 0x01, 0x08, 3),   # LFO Sync
            (23, 50, 0x01, 0x09, 50), # LFO Cut
            (24, 78, 0x01, 0x0A, 78), # LFO Res
            (25, 70, 0x01, 0x0B, 70), # LFO Lvl
            (73, 11, 0x01, 0x0C, 11), # Env Atk
            (75, 29, 0x01, 0x0D, 29), # Env Dec
            (79, 95, 0x01, 0x0E, 95), # Env Sus
            (72, 19, 0x01, 0x0F, 19), # Env Rel
            (26, 88, 0x01, 0x10, 88), # Env Cut
            (27, 48, 0x01, 0x11, 48), # Env Res
            (28, 30, 0x01, 0x12, 30), # Delay ms
            (91, 58, 0x01, 0x13, 58), # Delay mix
            (93, 60, 0x01, 0x14, 30), # Chorus depth (v>>1)
            (29, 44, 0x01, 0x15, 44), # Chorus rate
            (30, 2, 0x01, 0x16, 2),   # Freeze
            (31, 4, 0x01, 0x17, 4),   # SR decimate
            (80, 12, 0x01, 0x18, 12), # Bit depth
            (81, 40, 0x01, 0x19, 40), # Drive
            (83, 64, 0x01, 0x1B, 64), # Keytrack
            (82, 0, 0x01, 0x1C, 0),   # HW clock 44.1k
            (18, 64, 0x01, 0x1D, 2),  # Out bus 2 (v>>5)
            (16, 127, 0x01, 0x1E, 24),# EQ low +12
            (17, 0, 0x01, 0x1F, 0),   # EQ high -12
            (84, 127, 0x00, 0x03, 1), # Master bypass ON
            (84, 0, 0x00, 0x03, 0),   # Master bypass OFF
        ]
        cc_fails = []
        for cc, val, ah, al, want in cc_checks:
            midi.send([0xB0, cc, val])
            time.sleep(0.025)
            got = rq1_block(midi, ah, al, 1)
            if got != [want]:
                cc_fails.append(f"CC{cc}={val}->got {got} want [{want}]")
        # Note-On / Note-Off telemetry check
        midi.send([0x90, 64, 110])
        time.sleep(0.04)
        tel_on = rq1_block(midi, 0x00, 0x12, 3)
        midi.send([0x80, 64, 0])
        time.sleep(0.04)
        tel_off = rq1_block(midi, 0x00, 0x12, 1)
        if tel_on != [1, 64, 110] or tel_off != [0]:
            cc_fails.append(f"note_tel on={tel_on} off={tel_off}")
        results.append(TestResult(
            "FX04", "Full MIDI CC Control (34 CCs) & Note Telemetry Readback",
            "PASS" if not cc_fails else "FAIL",
            f"34/34 CCs + Note-On/Off telemetry verified" if not cc_fails else f"fails={cc_fails[:6]}",
        ))

        # FX05: Remote UI Page Navigation (stresses MIDI RX ISR during CRT/LCD redraws)
        pg_rb = []
        for pg in (1, 2, 3, 0):
            midi.dt1(0x40, 0x00, pg, settle_s=0.10)
            rb = rq1_block(midi, 0x00, 0x08, 1, timeout_s=3.5)
            pg_rb.append((pg, rb[0] if rb else None))
        ok_pg = all(w == g for w, g in pg_rb)
        results.append(TestResult(
            "FX05", "Remote UI Page Navigation (0x40 00) Across Redraws",
            "PASS" if ok_pg else "FAIL",
            f"pages={pg_rb}",
        ))

        if args.no_audio:
            results.append(TestResult("FX06", "Audio Round-Trip Tests (FX06..FX12)", "SKIP", "--no-audio specified"))
        else:
            dev_idx = find_asio_device(args.audio_device)
            if dev_idx is None:
                results.append(TestResult("FX06", "Audio Round-Trip Tests", "FAIL", f"ASIO device {args.audio_device!r} not found"))
            else:
                sr = args.sample_rate
                set_clean_thru(midi)

                # FX06: Noise Floor & Live Audio Thru
                silence = np.zeros((int(sr * 0.4), 2), dtype=np.float32)
                cap_sil = play_and_capture(dev_idx, sr, silence)
                nf_l = rms_dbfs(cap_sil[int(sr * 0.1):, 0])
                nf_r = rms_dbfs(cap_sil[int(sr * 0.1):, 1])

                tone_440 = make_tone(sr, 0.5, [440.0], amp=0.30)
                cap_thru = play_and_capture(dev_idx, sr, tone_440)
                thru_l = rms_dbfs(cap_thru[int(sr * 0.15):, 0])
                thru_r = rms_dbfs(cap_thru[int(sr * 0.15):, 1])
                snr_l = thru_l - nf_l
                snr_r = thru_r - nf_r
                ok_fx06 = (thru_l > -45.0 and thru_r > -45.0 and snr_l > 20.0 and snr_r > 20.0)
                results.append(TestResult(
                    "FX06", "MOTU 16A Live Duplex Audio Thru & Noise Floor",
                    "PASS" if ok_fx06 else "FAIL",
                    f"noise=({nf_l:.1f},{nf_r:.1f}) dBFS, thru=({thru_l:.1f},{thru_r:.1f}) dBFS, SNR=({snr_l:.1f},{snr_r:.1f}) dB",
                ))

                # FX07: Output Level (CC 7) & Stereo Pan (CC 10)
                midi.send([0xB0, 7, 16])
                time.sleep(0.40)
                cap_low = play_and_capture(dev_idx, sr, tone_440)
                lvl_low = rms_dbfs(cap_low[int(sr * 0.15):, 0])
                lvl_drop = thru_l - lvl_low

                midi.send([0xB0, 7, 127])
                midi.send([0xB0, 10, 0])  # Hard Left
                cap_hl = play_and_capture(dev_idx, sr, tone_440)
                hl_l = rms_dbfs(cap_hl[int(sr * 0.15):, 0])
                hl_r = rms_dbfs(cap_hl[int(sr * 0.15):, 1])

                midi.send([0xB0, 10, 127])  # Hard Right
                cap_hr = play_and_capture(dev_idx, sr, tone_440)
                hr_l = rms_dbfs(cap_hr[int(sr * 0.15):, 0])
                hr_r = rms_dbfs(cap_hr[int(sr * 0.15):, 1])
                midi.send([0xB0, 10, 64])  # Center

                ok_fx07 = (lvl_drop > 10.0 and (hl_l - hl_r) > 6.0 and (hr_r - hr_l) > 6.0)
                results.append(TestResult(
                    "FX07", "Output Level (CC 7) & Stereo Pan (CC 10) Audio Round-Trip",
                    "PASS" if ok_fx07 else "FAIL",
                    f"lvl_drop={lvl_drop:.1f} dB, hardL=({hl_l:.1f}/{hl_r:.1f}), hardR=({hr_l:.1f}/{hr_r:.1f})",
                ))

                # FX08: TVF Filter (LPF & HPF) Audio Round-Trip
                dual = make_tone(sr, 0.5, [250.0, 5000.0], amp=0.30)
                set_clean_thru(midi)
                cap_byp = play_and_capture(dev_idx, sr, dual)
                byp_lo = band_dbfs(cap_byp[int(sr * 0.15):, 0], sr, 150.0, 400.0)
                byp_hi = band_dbfs(cap_byp[int(sr * 0.15):, 0], sr, 4000.0, 6000.0)

                midi.send([0xB0, 70, 0])   # LPF
                midi.send([0xB0, 74, 16])  # Low cutoff
                midi.send([0xB0, 71, 0])
                time.sleep(0.20)
                cap_lpf = play_and_capture(dev_idx, sr, dual)
                lpf_hi = band_dbfs(cap_lpf[int(sr * 0.15):, 0], sr, 4000.0, 6000.0)
                lpf_cut_db = byp_hi - lpf_hi

                midi.send([0xB0, 70, 2])   # HPF
                midi.send([0xB0, 74, 100]) # High cutoff
                cap_hpf = play_and_capture(dev_idx, sr, dual)
                hpf_lo = band_dbfs(cap_hpf[int(sr * 0.15):, 0], sr, 150.0, 400.0)
                hpf_cut_db = byp_lo - hpf_lo

                ok_fx08 = (lpf_cut_db > 6.0 and hpf_cut_db > 6.0)
                results.append(TestResult(
                    "FX08", "TVF LPF & HPF Audio Round-Trip (CC 70/74)",
                    "PASS" if ok_fx08 else "FAIL",
                    f"LPF_5kHz_cut={lpf_cut_db:.1f} dB, HPF_250Hz_cut={hpf_cut_db:.1f} dB",
                ))

                # FX09: MIDI Gate Mode Audio Round-Trip
                set_clean_thru(midi)
                midi.send([0xB0, 73, 0])   # Env Atk = 0
                midi.send([0xB0, 79, 127]) # Env Sus = 127
                midi.send([0xB0, 72, 0])   # Env Rel = 0
                midi.send([0xB0, 65, 127]) # Gate = MIDI
                midi.send([0xB0, 123, 0])  # All Notes Off
                cap_g_off = play_and_capture(dev_idx, sr, tone_440)
                g_off_db = rms_dbfs(cap_g_off[int(sr * 0.15):, 0])

                midi.send([0x90, 60, 127]) # Note On
                time.sleep(0.25)
                cap_g_on = play_and_capture(dev_idx, sr, tone_440)
                g_on_db = rms_dbfs(cap_g_on[int(sr * 0.15):, 0])

                midi.send([0x80, 60, 0])   # Note Off
                time.sleep(0.25)
                cap_g_rel = play_and_capture(dev_idx, sr, tone_440)
                g_rel_db = rms_dbfs(cap_g_rel[int(sr * 0.15):, 0])

                ok_fx09 = ((g_on_db - g_off_db) > 15.0 and (g_on_db - g_rel_db) > 15.0)
                results.append(TestResult(
                    "FX09", "MIDI Gate Mode (CC 65 + Note-On/Off) Audio Round-Trip",
                    "PASS" if ok_fx09 else "FAIL",
                    f"closed={g_off_db:.1f} dBFS, open={g_on_db:.1f} dBFS, released={g_rel_db:.1f} dBFS",
                ))

                # FX10: Multi-Out Bus Routing (Mix 1/2 vs Multi 3/4)
                set_clean_thru(midi)
                midi.dt1(0x01, 0x1D, 0)  # Bus 0 = Mix 1/2
                cap_b0 = play_and_capture(dev_idx, sr, tone_440)
                b0_12 = rms_dbfs(cap_b0[int(sr * 0.15):, 0])
                b0_34 = rms_dbfs(cap_b0[int(sr * 0.15):, 2])

                midi.dt1(0x01, 0x1D, 1)  # Bus 1 = Multi 3/4
                cap_b1 = play_and_capture(dev_idx, sr, tone_440)
                b1_12 = rms_dbfs(cap_b1[int(sr * 0.15):, 0])
                b1_34 = rms_dbfs(cap_b1[int(sr * 0.15):, 2])

                ok_fx10 = ((b0_12 - b0_34) > 12.0 and (b1_34 - b1_12) > 12.0 and b0_12 > -45.0 and b1_34 > -45.0)
                results.append(TestResult(
                    "FX10", "IC30 Multi-Out Bus Routing (Mix 1/2 vs Multi 3/4)",
                    "PASS" if ok_fx10 else "FAIL",
                    f"bus0=(1/2:{b0_12:.1f}, 3/4:{b0_34:.1f}), bus1=(1/2:{b1_12:.1f}, 3/4:{b1_34:.1f})",
                ))

                # FX11: IC30 2-Band Hardware Shelving EQ
                set_clean_thru(midi)
                eq_stim = make_tone(sr, 0.5, [120.0, 6000.0], amp=0.25)
                midi.dt1(0x01, 0x1E, 0)   # EQ Low -12 dB
                midi.dt1(0x01, 0x1F, 0)   # EQ High -12 dB
                cap_eq_cut = play_and_capture(dev_idx, sr, eq_stim)
                lo_cut = band_dbfs(cap_eq_cut[int(sr * 0.15):, 0], sr, 80.0, 180.0)
                hi_cut = band_dbfs(cap_eq_cut[int(sr * 0.15):, 0], sr, 5000.0, 7000.0)

                midi.dt1(0x01, 0x1E, 24)  # EQ Low +12 dB
                midi.dt1(0x01, 0x1F, 24)  # EQ High +12 dB
                cap_eq_bst = play_and_capture(dev_idx, sr, eq_stim)
                lo_bst = band_dbfs(cap_eq_bst[int(sr * 0.15):, 0], sr, 80.0, 180.0)
                hi_bst = band_dbfs(cap_eq_bst[int(sr * 0.15):, 0], sr, 5000.0, 7000.0)

                lo_delta = lo_bst - lo_cut
                hi_delta = hi_bst - hi_cut
                ok_fx11 = (lo_delta > 6.0 and hi_delta > 6.0)
                results.append(TestResult(
                    "FX11", "IC30 2-Band Hardware Shelving EQ (-12 vs +12 dB)",
                    "PASS" if ok_fx11 else "FAIL",
                    f"low_120Hz_delta={lo_delta:+.1f} dB, high_6kHz_delta={hi_delta:+.1f} dB",
                ))

                # FX12: Hardware Converter Clock Lo-Fi (CS5339-K ADC / AK4328 DAC 44.1 vs 32.0 kHz)
                set_clean_thru(midi)
                tone_17k = make_tone(sr, 0.4, [17000.0])
                midi.send([0xB0, 82, 0]) # HW CLK = 44.1 kHz (Nyquist 22.05 kHz)
                time.sleep(0.12)
                cap_44k = play_and_capture(dev_idx, sr, tone_17k)
                p_44k = band_dbfs(cap_44k[int(sr * 0.15):, 0], sr, 16500.0, 17500.0)

                midi.send([0xB0, 82, 2]) # HW CLK = 32.0 kHz (Nyquist 16.0 kHz)
                time.sleep(0.12)
                cap_32k = play_and_capture(dev_idx, sr, tone_17k)
                p_32k = band_dbfs(cap_32k[int(sr * 0.15):, 0], sr, 16500.0, 17500.0)

                midi.send([0xB0, 82, 0]) # Restore 44.1 kHz
                time.sleep(0.12)
                cap_rst = play_and_capture(dev_idx, sr, tone_17k)
                p_rst = band_dbfs(cap_rst[int(sr * 0.15):, 0], sr, 16500.0, 17500.0)

                nyq_cut = p_44k - p_32k
                rst_rec = p_rst - p_32k
                ok_fx12 = (nyq_cut > 20.0 and rst_rec > 20.0)
                results.append(TestResult(
                    "FX12", "Hardware Converter Clock Lo-Fi (44.1 vs 32.0 kHz ADC/DAC)",
                    "PASS" if ok_fx12 else "FAIL",
                    f"17kHz@44.1k={p_44k:.1f} dBFS, @32.0k={p_32k:.1f} dBFS (cut={nyq_cut:+.1f} dB), restored={p_rst:.1f} dBFS",
                ))

    finally:
        # Verified state restore
        if snap_sys is not None and snap_par is not None:
            midi.send(build_dt1(midi.dev_id, 0x00, 0x00, snap_sys[:8]))
            midi.send(build_dt1(midi.dev_id, 0x01, 0x00, snap_par))
            midi.dt1(0x40, 0x00, snap_sys[8], settle_s=0.08)
            rb_par = rq1_block(midi, 0x01, 0x00, 32)
            ok_r = (rb_par == snap_par)
            results.append(TestResult(
                "RESTORE", "Verified State Restore",
                "PASS" if ok_r else "FAIL",
                "all 32 params + sys restored" if ok_r else f"restore mismatch",
            ))
        midi.close()

    return _finish(results, args.report)


def _finish(results: list[TestResult], report_path: Path) -> int:
    print("\n=== S-760FX Automated Hardware Test Suite ===")
    for r in results:
        print(f"  [{r.status}] {r.test_id} {r.name}: {r.detail}")
    n_pass = sum(1 for r in results if r.status == "PASS")
    n_fail = sum(1 for r in results if r.status == "FAIL")
    n_skip = sum(1 for r in results if r.status == "SKIP")
    print(f"\nSummary: {n_pass} PASS, {n_fail} FAIL, {n_skip} SKIP")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps([asdict(r) for r in results], indent=2) + "\n", encoding="utf-8")
    print(f"Report:  {report_path.resolve()}")
    return 1 if n_fail > 0 else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--midi-port", default="Port 7 on MXPXT")
    ap.add_argument("--audio-device", default="MOTU Pro Audio v2")
    ap.add_argument("--dev-id", type=lambda s: int(s, 0), default=0x10)
    ap.add_argument("--sample-rate", type=int, default=44100)
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--report", type=Path, default=Path("temp/work/hw-suite/s760fx_hw_report.json"))
    args = ap.parse_args(argv)
    return run_suite(args)


if __name__ == "__main__":
    raise SystemExit(main())
