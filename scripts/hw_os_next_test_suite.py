#!/usr/bin/env python3
"""Automated Non-Destructive Hardware Test Suite for Roland S-760 OS Next.

Hardware topology (default):
  - MIDI IN/OUT:  MOTU MIDI Express XT Port 7  <->  S-760 MIDI OUT/IN
  - Audio IN:     MOTU 16A ASIO In 5+6 (0-based 4,5)  <-  S-760 Output Pair 1 (Mix 1/2)
                  MOTU 16A ASIO In 7+8 (0-based 6,7)  <-  S-760 Output Pair 2 (Multi 3/4)
  - Audio OUT:    MOTU 16A ASIO Out 5+6 (0-based 4,5) ->  S-760 Audio Inputs

Non-permanent by design:
  - Never writes EEPROM, never saves/formats/deletes on floppy or SCSI, never loads FDD.
  - Snapshots System block, all 16 Parts and the four EQ buses up front and restores them
    on exit (also after a failure) WITH read-back verification. A failed restore is
    reported as an extra "RESTORE" FAIL row, never swallowed.
  - T10..T13 need a sample in Wave RAM. The suite will not load one by itself unless you
    pass --allow-load-item (RAM-only, stays loaded until the unit is rebooted).
  - Needs the rig described above; if MIDI port / ASIO device are missing it stops with a
    clear message (use --list to see what is available, --no-audio for SysEx-only T01..T08).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

import numpy as np
import rtmidi
import sounddevice as sd


ROLAND_MFR = 0x41
S760_MODEL = 0x57
CMD_RQ1 = 0x11
CMD_DT1 = 0x12


def roland_checksum(data: list[int]) -> int:
    return (128 - (sum(data) & 0x7F)) & 0x7F


def build_dt1(dev_id: int, ah: int, al: int, vals: list[int], bad_csum: bool = False) -> list[int]:
    body = [ah & 0x7F, al & 0x7F] + [v & 0x7F for v in vals]
    cs = roland_checksum(body)
    if bad_csum:
        cs = (cs ^ 0x01) & 0x7F
    return [0xF0, ROLAND_MFR, dev_id & 0x7F, S760_MODEL, CMD_DT1] + body + [cs, 0xF7]


def build_rq1(dev_id: int, ah: int, al: int, length: int = 1) -> list[int]:
    body = [ah & 0x7F, al & 0x7F, length & 0x7F]
    cs = roland_checksum(body)
    return [0xF0, ROLAND_MFR, dev_id & 0x7F, S760_MODEL, CMD_RQ1] + body + [cs, 0xF7]


def parse_dt1(msg: list[int]) -> dict[str, Any] | None:
    if len(msg) < 10 or msg[0] != 0xF0 or msg[-1] != 0xF7:
        return None
    if msg[1] != ROLAND_MFR or msg[3] != S760_MODEL or msg[4] != CMD_DT1:
        return None
    body = msg[5:-2]
    cs = msg[-2]
    ok = (roland_checksum(body) == cs)
    return {
        "dev": msg[2],
        "ah": body[0],
        "al": body[1],
        "data": body[2:],
        "checksum": cs,
        "checksum_ok": ok,
    }


@dataclass
class TestResult:
    test_id: str
    name: str
    status: str  # PASS, FAIL, SKIP
    detail: str
    metrics: dict[str, Any] = field(default_factory=dict)


class S760MidiRig:
    def __init__(self, port_match: str = "Port 7 on MXPXT", dev_id: int = 0x10):
        self.port_match = port_match
        self.dev_id = dev_id
        self.mi = rtmidi.MidiIn()
        self.mo = rtmidi.MidiOut()
        self.mi.ignore_types(sysex=False, timing=True, active_sense=True)
        in_ports = self.mi.get_ports()
        out_ports = self.mo.get_ports()
        in_hits = [i for i, n in enumerate(in_ports) if port_match in n]
        out_hits = [i for i, n in enumerate(out_ports) if port_match in n]
        if not in_hits or not out_hits:
            raise RuntimeError(
                f"MIDI port matching {port_match!r} not found. IN={in_ports}, OUT={out_ports}"
            )
        self.in_name = in_ports[in_hits[0]]
        self.out_name = out_ports[out_hits[0]]
        self.mi.open_port(in_hits[0])
        self.mo.open_port(out_hits[0])
        time.sleep(0.15)
        self.drain()

    def close(self) -> None:
        try:
            self.mi.close_port()
        finally:
            self.mo.close_port()

    def drain(self) -> list[list[int]]:
        out = []
        while True:
            r = self.mi.get_message()
            if not r:
                break
            out.append(list(r[0]))
        return out

    def send(self, raw: list[int], settle_s: float = 0.015) -> None:
        self.mo.send_message(raw)
        if settle_s > 0:
            time.sleep(settle_s)

    def collect(self, timeout_s: float = 0.25, idle_s: float = 0.05) -> list[list[int]]:
        msgs: list[list[int]] = []
        t0 = time.perf_counter()
        last_rx = t0
        while True:
            now = time.perf_counter()
            if now - t0 >= timeout_s:
                break
            if msgs and (now - last_rx >= idle_s):
                break
            r = self.mi.get_message()
            if r:
                msgs.append(list(r[0]))
                last_rx = time.perf_counter()
            else:
                time.sleep(0.002)
        return msgs

    def dt1(self, ah: int, al: int, vals: list[int] | int, *, dev: int | None = None,
            bad_csum: bool = False, settle_s: float = 0.025) -> None:
        vlist = [vals] if isinstance(vals, int) else list(vals)
        self.send(build_dt1(self.dev_id if dev is None else dev, ah, al, vlist, bad_csum=bad_csum), settle_s=settle_s)

    def rq1(self, ah: int, al: int, length: int = 1, *, dev: int | None = None,
            timeout_s: float = 0.6, retries: int = 3,
            captured: list[list[int]] | None = None) -> list[dict[str, Any]]:
        # OS Next replies with its one-based device ID. Thru forwards the
        # original request ID, including late DT1 writes to this same address.
        reply_dev = (self.dev_id + 1) & 0x7F
        for attempt in range(retries):
            drained = self.drain()
            if captured is not None:
                captured.extend(drained)
            self.send(build_rq1(self.dev_id if dev is None else dev, ah, al, length), settle_s=0.0)
            t0 = time.perf_counter()
            parsed: list[dict[str, Any]] = []
            last_rx = t0
            while True:
                now = time.perf_counter()
                if now - t0 >= timeout_s:
                    break
                if parsed:
                    if ah != 0x7F and any(f["ah"] == ah and f["al"] == al for f in parsed):
                        if now - last_rx >= 0.04:
                            break
                    elif ah == 0x7F and (now - last_rx >= 0.18):
                        break
                r = self.mi.get_message()
                if r:
                    raw = list(r[0])
                    if captured is not None:
                        captured.append(raw)
                    p = parse_dt1(raw)
                    if p is not None and p["checksum_ok"] and p["dev"] == reply_dev:
                        parsed.append(p)
                        last_rx = time.perf_counter()
                else:
                    time.sleep(0.002)
            if ah == 0x7F:
                if any(f["ah"] == 0x00 for f in parsed):
                    return parsed
            else:
                matched = [f for f in parsed if f["ah"] == ah and f["al"] == al and len(f["data"]) >= length]
                if matched:
                    return matched
            time.sleep(0.15)
        return []

    def rq1_one(self, ah: int, al: int) -> int | None:
        frames = self.rq1(ah, al, 1)
        for f in frames:
            if f["ah"] == ah and f["al"] == al and f["checksum_ok"] and f["data"]:
                return f["data"][0]
        return None

    def cc(self, ch: int, cc_num: int, val: int, settle_s: float = 0.015) -> None:
        self.send([0xB0 | (ch & 0x0F), cc_num & 0x7F, val & 0x7F], settle_s=settle_s)

    def note_on(self, ch: int, note: int, vel: int = 100) -> None:
        self.send([0x90 | (ch & 0x0F), note & 0x7F, vel & 0x7F], settle_s=0.0)

    def note_off(self, ch: int, note: int) -> None:
        self.send([0x80 | (ch & 0x0F), note & 0x7F, 0], settle_s=0.0)

    def reset_test_voices(self) -> None:
        """Start a measurement with no held or releasing voices from prior takes."""
        self.dt1(0x40, 0x07, 8, settle_s=0.10)
        active = self.rq1_one(0x00, 0x0C)
        if active != 0:
            raise RuntimeError(f"Could not verify a quiet synth before the audio take (active voices: {active})")


class MotuAudioRig:
    def __init__(self, device_name: str = "MOTU Pro Audio v2", sr: int = 44100,
                 in_channels: list[int] | None = None, out_channels: list[int] | None = None):
        self.sr = sr
        self.in_channels = in_channels if in_channels is not None else [4, 5, 6, 7]
        self.out_channels = out_channels if out_channels is not None else [4, 5]
        matches = [
            i for i, d in enumerate(sd.query_devices())
            if d["name"] == device_name and sd.query_hostapis(d["hostapi"])["name"] == "ASIO"
        ]
        if not matches:
            raise RuntimeError(f"ASIO device {device_name!r} not found.")
        self.dev_idx = matches[0]
        self.device_name = device_name

    def capture(self, duration_s: float = 0.35, stimulus: np.ndarray | None = None) -> np.ndarray:
        n = int(round(self.sr * duration_s))
        if stimulus is None:
            stimulus = np.zeros((n, len(self.out_channels)), dtype=np.float32)
        else:
            n = stimulus.shape[0]
        in_sel = sd.AsioSettings(channel_selectors=self.in_channels)
        out_sel = sd.AsioSettings(channel_selectors=self.out_channels)
        rec = sd.playrec(
            stimulus.astype(np.float32),
            samplerate=self.sr,
            channels=len(self.in_channels),
            device=(self.dev_idx, self.dev_idx),
            dtype="float32",
            extra_settings=(in_sel, out_sel),
        )
        sd.wait()
        return rec

    def capture_with_midi(self, midi_fn, duration_s: float = 0.5, pre_s: float = 0.05) -> np.ndarray:
        n = int(round(self.sr * duration_s))
        in_sel = sd.AsioSettings(channel_selectors=self.in_channels)
        rec = sd.rec(
            n,
            samplerate=self.sr,
            channels=len(self.in_channels),
            device=self.dev_idx,
            dtype="float32",
            extra_settings=in_sel,
        )
        if pre_s > 0:
            time.sleep(pre_s)
        midi_fn()
        sd.wait()
        return rec


def rms_dbfs(x: np.ndarray) -> float:
    r = float(np.sqrt(np.mean(np.square(x, dtype=np.float64))))
    return 20.0 * math.log10(max(r, 1e-12))


def band_energy_db(x: np.ndarray, sr: int, f_lo: float, f_hi: float) -> float:
    w = np.hanning(len(x))
    spec = np.abs(np.fft.rfft(x * w)) ** 2
    freqs = np.fft.rfftfreq(len(x), 1.0 / sr)
    mask = (freqs >= f_lo) & (freqs <= f_hi)
    if not np.any(mask):
        return -180.0
    e = float(np.mean(spec[mask]))
    return 10.0 * math.log10(max(e, 1e-24))


def dominant_freq_hz(x: np.ndarray, sr: int, f_min: float = 40.0, f_max: float = 8000.0) -> float:
    w = np.hanning(len(x))
    spec = np.abs(np.fft.rfft(x * w))
    freqs = np.fft.rfftfreq(len(x), 1.0 / sr)
    mask = (freqs >= f_min) & (freqs <= f_max)
    idx = int(np.argmax(spec[mask]))
    return float(freqs[mask][idx])


class RestoreGuard:
    """Snapshot + verified restore of every parameter the suite may touch."""

    SYS_AL = (0x00, 0x01, 0x04, 0x05, 0x06, 0x07, 0x08)

    def __init__(self, midi: "S760MidiRig", part_ahs: tuple[int, ...] = tuple(range(0x01, 0x11))):
        self.midi = midi
        self.part_ahs = part_ahs
        self.sys: list[int] | None = None
        self.parts: dict[int, list[int]] = {}
        self.eq: dict[int, list[int]] = {}

    def snapshot(self, sys_block: list[int], eq: dict[int, list[int]]) -> list[int]:
        """Record System + EQ (from the 7F 00 sync) and read the part blocks. Returns missing part AHs."""
        self.sys = list(sys_block)
        self.eq = {b: list(v) for b, v in eq.items()}
        missing = []
        for ah in self.part_ahs:
            fr = self.midi.rq1(ah, 0x00, 40)
            if fr and len(fr[0]["data"]) == 40:
                self.parts[ah] = list(fr[0]["data"])
            else:
                missing.append(ah)
        return missing

    def _verify_write(self, ah: int, al: int, vals: list[int], tries: int = 4) -> bool:
        for _ in range(tries):
            self.midi.dt1(ah, al, vals, settle_s=0.04)
            rb = self.midi.rq1(ah, al, len(vals))
            if rb and list(rb[0]["data"][:len(vals)]) == list(vals):
                return True
            time.sleep(0.1)
        return False

    def restore_parts(self) -> list[str]:
        bad = []
        for ah, d in self.parts.items():
            ok = self._verify_write(ah, 0x00, d[:20]) and self._verify_write(ah, 0x14, d[20:40])
            if not ok:
                bad.append(f"part_ah_0x{ah:02X}")
        return bad

    def restore_all(self) -> list[str]:
        """Panic, then restore System/Parts/EQ/screen. Returns names of items that did NOT verify."""
        bad: list[str] = []
        try:
            self.midi.dt1(0x40, 0x07, 8, settle_s=0.04)  # Panic
        except Exception as exc:  # noqa: BLE001 - reported below
            bad.append(f"panic({exc})")
        if self.sys is not None:
            for al in self.SYS_AL:
                if not self._verify_write(0x00, al, [self.sys[al]]):
                    bad.append(f"sys_0x{al:02X}")
            if not self._verify_write(0x00, 0x02, [self.sys[0x02], self.sys[0x03]]):
                bad.append("sys_master_tune")
        bad += self.restore_parts()
        for b, v in self.eq.items():
            if not self._verify_write(0x20 + b, 0x00, v):
                bad.append(f"eq_bus{b + 1}")
        if self.sys is not None:
            for al, ah_cmd in ((0x0A, 0x00), (0x0B, 0x01)):
                ok = False
                for _ in range(4):
                    self.midi.dt1(0x40, ah_cmd, self.sys[al], settle_s=0.08)
                    if self.midi.rq1_one(0x00, al) == self.sys[al]:
                        ok = True
                        break
                if not ok:
                    bad.append("ui_screen" if al == 0x0A else "ui_subpage")
        return bad


# ----------------------------------------------------------------------------
# T14..T17: SMT velocity layers, full MIDI CC map, two-way SysEx bulk
# ----------------------------------------------------------------------------
PART_BLOCK_LEN = 40          # Part block al 0x00..0x27
SYS_BLOCK_LEN = 22           # System block al 0x00..0x15
SYS_VOLATILE = (0x0C,)       # active voice count changes by itself
SYS_BULK_WRITE_LEN = 9       # al 0x00..0x08 are the writable settings written back by T16
FALLBACK_EMPTY_SLOT = 31


def write_part_block(midi: "S760MidiRig", ah: int, data: list[int]) -> None:
    """Write a 40-byte Part block in two 20-byte DT1 frames (sysex_buf is 48 bytes)."""
    midi.dt1(ah, 0x00, data[:20], settle_s=0.04)
    midi.dt1(ah, 0x14, data[20:40], settle_s=0.04)


def read_part_block(midi: "S760MidiRig", ah: int) -> list[int] | None:
    fr = midi.rq1(ah, 0x00, PART_BLOCK_LEN)
    if fr and len(fr[0]["data"]) >= PART_BLOCK_LEN:
        return list(fr[0]["data"][:PART_BLOCK_LEN])
    return None


def prepare_part1(midi: "S760MidiRig", guard: "RestoreGuard", sample_slot: int | None = None) -> int:
    """Make Part 1 the only audible part on its MIDI channel. Returns that channel.

    Every change is to a part that RestoreGuard snapshotted, so restore_parts() undoes it.
    """
    p1 = guard.parts[0x01]
    ch = p1[0x0F] & 0x0F
    for ah, d in guard.parts.items():
        if ah == 0x01:
            continue
        if d[0x0D]:                                  # solo on another part would silence Part 1
            midi.dt1(ah, 0x0D, 0, settle_s=0.03)
        if (d[0x0F] & 0x0F) == ch and not d[0x0C]:   # same channel: mute so voice counts are Part 1's
            midi.dt1(ah, 0x0C, 1, settle_s=0.03)
    midi.dt1(0x01, 0x0C, [0, 0], settle_s=0.03)      # mute=0 solo=0
    midi.dt1(0x01, 0x10, [0, 127], settle_s=0.03)    # full key range
    midi.dt1(0x01, 0x1E, 0, settle_s=0.03)           # linear velocity curve
    midi.dt1(0x01, 0x12, [0, 24, 50, 2], settle_s=0.03)  # poly, coarse/fine/octave 0
    midi.dt1(0x01, 0x16, 0, settle_s=0.03)           # no choke group
    if sample_slot is not None:                      # plain sample slot, SMT layers unused
        midi.dt1(0x01, 0x1F, sample_slot, settle_s=0.03)
        midi.dt1(0x01, 0x24, [0, 0, 0, 0], settle_s=0.03)
    midi.dt1(0x01, 0x06, [0, 64, 127, 10], settle_s=0.03)  # fast attack, full sustain, short release
    midi.dt1(0x01, 0x0A, [127, 64], settle_s=0.03)   # level 127, pan center
    midi.dt1(0x01, 0x0E, 0, settle_s=0.03)           # bus 1/2
    midi.dt1(0x01, 0x00, [127, 0, 3], settle_s=0.03)  # TVF bypass
    midi.dt1(0x00, 0x07, 1, settle_s=0.04)           # booster 0 dB (System block is restored by the guard)
    return ch


def voices_after_note(midi: "S760MidiRig", ch: int, note: int, vel: int, wait_s: float = 0.05) -> int | None:
    midi.reset_test_voices()
    midi.note_on(ch, note, vel)
    time.sleep(wait_s)
    n = midi.rq1_one(0x00, 0x0C)
    midi.note_off(ch, note)
    return n


def test_t14_smt_layers(midi: "S760MidiRig", guard: "RestoreGuard", sample_slot: int,
                        loaded_samples: int) -> TestResult:
    name = "SMT 4-Layer Velocity Select (voice per layer, empty-slot probe)"
    empty = FALLBACK_EMPTY_SLOT
    if sample_slot >= loaded_samples or loaded_samples > empty:
        return TestResult("T14", name, "SKIP",
                          f"needs a loaded slot {sample_slot} and an empty slot {empty} (loaded={loaded_samples})", {})
    ch = prepare_part1(midi, guard)
    S, E = sample_slot, empty
    rows: list[tuple[str, bool, str]] = []

    def setup(slots: list[int], his: list[int], base: int) -> None:
        midi.dt1(0x01, 0x1F, base, settle_s=0.03)
        midi.dt1(0x01, 0x20, slots + his, settle_s=0.05)   # 4 slots then 4 velocity highs (0x20..0x27)
        rb = midi.rq1(0x01, 0x20, 8)
        got = list(rb[0]["data"][:8]) if rb else []
        if got != slots + his:
            rows.append(("setup_readback", False, f"wrote {slots + his} got {got}"))

    def probe(label: str, vel: int, expect_voice: bool) -> None:
        n = voices_after_note(midi, ch, 60, vel)
        ok = n is not None and ((n >= 1) == expect_voice)
        rows.append((f"{label}_v{vel}", ok, f"voices={n} expect={'>=1' if expect_voice else '0'}"))

    try:
        # Layers 1-4 split at 31/63/95/127. Alternate loaded / empty so a wrong layer is audible as a wrong voice count.
        setup([S, E, S, E], [31, 63, 95, 127], S)
        for vel, exp in ((16, True), (48, False), (80, True), (112, False)):
            probe("alt_SESE", vel, exp)
        setup([E, S, E, S], [31, 63, 95, 127], S)
        for vel, exp in ((16, False), (48, True), (80, False), (112, True)):
            probe("alt_ESES", vel, exp)
        # Exact boundary: layer 1 hi=63 -> velocity 63 is layer 1, 64 is layer 2 (lo = prev hi + 1)
        setup([S, E, S, S], [63, 127, 0, 0], S)
        probe("boundary", 63, True)
        probe("boundary", 64, False)
        probe("boundary", 1, True)
        probe("boundary", 127, False)
        # Velocity above the last used layer falls back to the Part's own sample slot
        setup([S, S, S, S], [31, 63, 0, 0], E)
        probe("fallback_empty", 20, True)
        probe("fallback_empty", 100, False)
        setup([S, S, S, S], [31, 63, 0, 0], S)
        probe("fallback_loaded", 100, True)
        # All layers unused (hi == 0) -> Part sample slot only
        setup([E, E, E, E], [0, 0, 0, 0], S)
        probe("unused_layers", 100, True)
    finally:
        midi.dt1(0x40, 0x07, 8, settle_s=0.05)
    bad = [f"{n}: {d}" for n, ok, d in rows if not ok]
    return TestResult("T14", name, "FAIL" if bad else "PASS",
                      ("; ".join(bad)) if bad else f"{len(rows)} velocity probes selected the expected layer",
                      {"probes": [{"name": n, "ok": ok, "detail": d} for n, ok, d in rows]})


def _clamp(x: int, lo: int, hi: int) -> int:
    return lo if x < lo else hi if x > hi else x


def _depth63(cv: int) -> int:
    return 1 if cv - 64 < -63 else cv   # signed_depth63() then +64 in the getter: only cv=0 is clamped (0 -> 1)


# (cc, part-block al, expected readback fn, values to send). Two sweeps so a stale value cannot pass.
CC_MAP: list[tuple[int, int, Any, tuple[int, int]]] = [
    (7,   0x0A, lambda v: v, (33, 120)),
    (10,  0x0B, lambda v: v, (20, 96)),
    (70,  0x02, lambda v: 0 if v < 32 else 1 if v < 64 else 2 if v < 96 else 3, (10, 100)),
    (72,  0x09, lambda v: v, (41, 99)),
    (73,  0x06, lambda v: v, (13, 77)),
    (75,  0x07, lambda v: v, (22, 88)),
    (76,  0x08, lambda v: v, (55, 110)),
    (77,  0x19, lambda v: v if v else 1, (45, 0)),
    (78,  0x18, lambda v: v & 7, (3, 14)),
    (79,  0x03, _depth63, (100, 0)),
    (80,  0x04, lambda v: v, (19, 91)),
    (81,  0x05, lambda v: (_clamp(v * 2 - 128, -100, 100) + 100) >> 1, (100, 10)),
    (82,  0x1A, _depth63, (30, 0)),
    (83,  0x1B, _depth63, (90, 70)),
    (84,  0x1C, lambda v: v, (17, 101)),
    (85,  0x1D, lambda v: min(v, 64), (40, 120)),
    (86,  0x13, lambda v: _clamp(v - 64, -24, 24) + 24, (70, 0)),
    (87,  0x14, lambda v: _clamp(v - 64, -50, 50) + 50, (70, 127)),
    (88,  0x16, lambda v: min(v, 16), (7, 100)),
    (89,  0x12, lambda v: v % 3, (1, 2)),
    (90,  0x1F, lambda v: v & 31, (9, 36)),
    (91,  0x0E, lambda v: v & 3, (2, 5)),
    (92,  0x0C, lambda v: 1 if v >= 64 else 0, (100, 10)),
    (93,  0x0D, lambda v: 1 if v >= 64 else 0, (100, 10)),
    (102, 0x24, lambda v: v, (31, 90)),
    (103, 0x25, lambda v: v, (63, 100)),
    (104, 0x26, lambda v: v, (95, 111)),
    (105, 0x27, lambda v: v, (127, 64)),
    (106, 0x20, lambda v: v & 31, (3, 38)),
    (107, 0x21, lambda v: v & 31, (4, 39)),
    (108, 0x22, lambda v: v & 31, (5, 40)),
    (109, 0x23, lambda v: v & 31, (6, 41)),
]


def test_t15_cc_map(midi: "S760MidiRig", guard: "RestoreGuard", sample_slot: int,
                    loaded_samples: int) -> TestResult:
    name = "Full MIDI CC Map (per-part CCs, bindings, EQ, sustain, all-notes-off)"
    ch = prepare_part1(midi, guard)
    p1_bus = guard.parts[0x01][0x0E] & 3
    fails: list[str] = []
    notes: list[str] = []
    checked = 0
    try:
        # (a) Per-part CCs: send the whole map, read the Part block once, compare every mapped byte.
        for sweep in (0, 1):
            for cc, _al, _fn, vals in CC_MAP:
                midi.cc(ch, cc, vals[sweep], settle_s=0.012)
            time.sleep(0.12)
            blk = read_part_block(midi, 0x01)
            if blk is None:
                fails.append(f"sweep{sweep}: no Part 1 block")
                continue
            for cc, al, fn, vals in CC_MAP:
                checked += 1
                exp = fn(vals[sweep])
                if blk[al] != exp:
                    fails.append(f"CC{cc}={vals[sweep]} -> al0x{al:02X} got {blk[al]} expect {exp}")

        # (b) A channel no part listens on must not change Part 1.
        used = {d[0x0F] & 0x0F for d in guard.parts.values()}
        free = [c for c in range(16) if c not in used]
        if free:
            before = read_part_block(midi, 0x01)
            midi.cc(free[0], 7, 5, settle_s=0.03)
            midi.cc(free[0], 10, 3, settle_s=0.03)
            midi.cc(free[0], 72, 1, settle_s=0.03)
            after = read_part_block(midi, 0x01)
            checked += 1
            if before is None or after is None or before != after:
                fails.append("CC on an unused MIDI channel changed Part 1")

        # (c) Smoothed bindings: CC74 cutoff, CC71 resonance, CC16/CC17 EQ low/high gain on Part 1's bus.
        cur = read_part_block(midi, 0x01)
        p1_bus = (cur[0x0E] & 3) if cur else p1_bus   # CC91 above moved Part 1's bus; the bindings follow the live bus
        for cut, res, lo, hi in ((91, 47, 120, 5), (23, 99, 10, 127)):
            midi.cc(ch, 74, cut, settle_s=0.02)
            midi.cc(ch, 71, res, settle_s=0.02)
            midi.cc(ch, 16, lo, settle_s=0.02)
            midi.cc(ch, 17, hi, settle_s=0.02)
            exp_lo, exp_hi = (lo * 24) // 127, (hi * 24) // 127   # gain_db + 12 as read back
            blk, eq = None, []
            for _ in range(12):   # os_engine_tick steps the smoothed values; poll up to ~4 s for them to settle
                time.sleep(0.35)
                blk = read_part_block(midi, 0x01)
                eq = midi.rq1(0x20 + p1_bus, 0x00, 4)
                got_eq = list(eq[0]["data"]) if eq else []
                if (blk is not None and blk[0] == cut and blk[1] == res
                        and len(got_eq) >= 2 and got_eq[0] == exp_lo and got_eq[1] == exp_hi):
                    break
            checked += 4
            if blk is None or blk[0] != cut:
                fails.append(f"CC74={cut} -> cutoff {None if blk is None else blk[0]}")
            if blk is None or blk[1] != res:
                fails.append(f"CC71={res} -> reso {None if blk is None else blk[1]}")
            got = list(eq[0]["data"]) if eq else []
            if len(got) < 2 or got[0] != exp_lo:
                fails.append(f"CC16={lo} -> EQ{p1_bus + 1} low {got[:1]} expect {exp_lo}")
            if len(got) < 2 or got[1] != exp_hi:
                fails.append(f"CC17={hi} -> EQ{p1_bus + 1} high {got[1:2]} expect {exp_hi}")

        # (d) CC19 sets EQ bus 1 bypass, CC18 toggles the bus selected by the value.
        midi.cc(ch, 19, 127, settle_s=0.05)
        a = midi.rq1_one(0x20, 0x02)
        midi.cc(ch, 19, 0, settle_s=0.05)
        b = midi.rq1_one(0x20, 0x02)
        checked += 2
        if (a, b) != (1, 0):
            fails.append(f"CC19 127/0 -> EQ1 bypass {a}/{b} expect 1/0")
        before = midi.rq1_one(0x22, 0x02)
        midi.cc(ch, 18, 2, settle_s=0.05)
        mid = midi.rq1_one(0x22, 0x02)
        midi.cc(ch, 18, 2, settle_s=0.05)
        after = midi.rq1_one(0x22, 0x02)
        checked += 1
        if before is None or mid is None or after is None or mid == before or after != before:
            fails.append(f"CC18=2 toggle EQ3 bypass {before}->{mid}->{after} expect flip then flip back")

        # (e) Voice-affecting CCs need a playing note: CC123 / CC120 all-notes-off, CC64 sustain pedal.
        playable = sample_slot < loaded_samples
        notes.append("voice CCs (64/120/123) run" if playable else
                     "voice CCs (64/120/123) NOT run: no playable sample slot")
        prepare_part1(midi, guard, sample_slot if playable else None)
        for cc_num in ((123, 120) if playable else ()):
            midi.reset_test_voices()
            midi.note_on(ch, 60, 100)
            time.sleep(0.05)
            up = midi.rq1_one(0x00, 0x0C)
            midi.cc(ch, cc_num, 0, settle_s=0.08)
            down = midi.rq1_one(0x00, 0x0C)
            checked += 1
            if not up:
                fails.append(f"CC{cc_num}: note produced no voice (sample slot not playable), inconclusive")
            elif down != 0:
                fails.append(f"CC{cc_num}: voices {up} -> {down}, expected 0")
        midi.reset_test_voices()
        if playable:
            midi.note_on(ch, 60, 100)
        time.sleep(0.05)
        playing = midi.rq1_one(0x00, 0x0C) if playable else None
        if playable and playing:
            midi.cc(ch, 64, 127, settle_s=0.03)
            midi.note_off(ch, 60)
            time.sleep(0.5)                               # far longer than the 10-step release
            held = midi.rq1_one(0x00, 0x0C)
            midi.cc(ch, 64, 0, settle_s=0.03)
            released = None
            for _ in range(10):
                time.sleep(0.25)
                released = midi.rq1_one(0x00, 0x0C)
                if released == 0:
                    break
            checked += 1
            if not held:
                fails.append(f"CC64 down: voice not held after note-off (voices={held})")
            if released != 0:
                fails.append(f"CC64 up: voice not released (voices={released})")
        elif playable:
            fails.append("CC64: note produced no voice, inconclusive")
        midi.cc(ch, 64, 0, settle_s=0.03)
    finally:
        midi.dt1(0x40, 0x07, 8, settle_s=0.05)
        bad = guard.restore_parts()
        if bad:
            fails.append("restore_after_T15:" + "+".join(bad))
    return TestResult("T15", name, "FAIL" if fails else "PASS",
                      ("; ".join(fails[:12]) + (f" (+{len(fails) - 12} more)" if len(fails) > 12 else ""))
                      if fails else f"{checked} CC checks read back as mapped; " + "; ".join(notes) + " (CC1 mod depth has no SysEx readback)",
                      {"checked": checked, "failures": fails})


def _diff_bytes(a: list[int], b: list[int], skip: tuple[int, ...] = ()) -> list[str]:
    out = []
    for i in range(max(len(a), len(b))):
        if i in skip:
            continue
        x = a[i] if i < len(a) else None
        y = b[i] if i < len(b) else None
        if x != y:
            out.append(f"+0x{i:02X}:{x}!={y}")
    return out


def dump_unit(midi: "S760MidiRig", loaded_samples: int) -> dict[str, list[int]] | None:
    """Bulk dump over SysEx: System 22B, Parts 1..16 (40B), EQ 1..4 (4B), loaded sample blocks (6B)."""
    d: dict[str, list[int]] = {}
    fr = midi.rq1(0x00, 0x00, SYS_BLOCK_LEN)
    if not fr or len(fr[0]["data"]) < SYS_BLOCK_LEN:
        return None
    d["sys"] = list(fr[0]["data"][:SYS_BLOCK_LEN])
    for ah in range(0x01, 0x11):
        blk = read_part_block(midi, ah)
        if blk is None:
            return None
        d[f"part{ah:02X}"] = blk
    for b in range(4):
        fr = midi.rq1(0x20 + b, 0x00, 4)
        if not fr or len(fr[0]["data"]) < 4:
            return None
        d[f"eq{b}"] = list(fr[0]["data"][:4])
    for si in range(min(loaded_samples, 32)):
        sah = 0x30 + si if si < 16 else 0x50 + si - 16
        fr = midi.rq1(sah, 0x00, 6)
        if fr and len(fr[0]["data"]) >= 6:
            d[f"smp{si:02d}"] = list(fr[0]["data"][:6])
    return d


def diff_dumps(a: dict[str, list[int]], b: dict[str, list[int]]) -> list[str]:
    out = []
    for k in sorted(set(a) | set(b)):
        if k not in a or k not in b:
            out.append(f"{k}:missing")
            continue
        skip = SYS_VOLATILE if k == "sys" else ()
        dd = _diff_bytes(a[k], b[k], skip)
        if dd:
            out.append(f"{k}[{' '.join(dd[:4])}]")
    return out


def write_dump(midi: "S760MidiRig", d: dict[str, list[int]]) -> None:
    midi.dt1(0x00, 0x00, d["sys"][:SYS_BULK_WRITE_LEN], settle_s=0.08)
    for ah in range(0x01, 0x11):
        write_part_block(midi, ah, d[f"part{ah:02X}"])
    for b in range(4):
        midi.dt1(0x20 + b, 0x00, d[f"eq{b}"], settle_s=0.04)
    for k, v in d.items():
        if k.startswith("smp"):
            si = int(k[3:])
            sah = 0x30 + si if si < 16 else 0x50 + si - 16
            midi.dt1(sah, 0x00, v, settle_s=0.04)


def test_t16_bulk_sysex(midi: "S760MidiRig", loaded_samples: int) -> TestResult:
    name = "Two-Way SysEx Bulk (7F 00 sync consistency, dump, perturb, write-back, identical)"
    fails: list[str] = []
    metrics: dict[str, Any] = {}
    base = dump_unit(midi, loaded_samples)
    if base is None:
        return TestResult("T16", name, "FAIL", "could not read the bulk dump (System/Parts/EQ)", {})
    try:
        # (a) The 7F 00 companion sync must agree with the individual block reads.
        sync = midi.rq1(0x7F, 0x00, 1, dev=0x7F, timeout_s=1.5)
        sync_by = {f["ah"]: list(f["data"]) for f in sync}
        sel = base["sys"][0x00] & 0x0F
        if sync_by.get(0x00, [])[:SYS_BLOCK_LEN] and _diff_bytes(sync_by[0x00][:SYS_BLOCK_LEN], base["sys"], SYS_VOLATILE):
            fails.append("sync System block differs from RQ1 00 00")
        pk = f"part{sel + 1:02X}"
        if sync_by.get(sel + 1) != base[pk]:
            fails.append(f"sync Part {sel + 1} block differs from RQ1")
        for b in range(4):
            if sync_by.get(0x20 + b) != base[f"eq{b}"]:
                fails.append(f"sync EQ{b + 1} differs from RQ1")
        for k, v in base.items():
            if k.startswith("smp"):
                si = int(k[3:])
                sah = 0x30 + si if si < 16 else 0x50 + si - 16
                if sync_by.get(sah) != v:
                    fails.append(f"sync sample {si} block differs from RQ1")
        metrics["sync_frames"] = len(sync)

        # (b) Perturb every Part and the EQ/System so a no-op write path cannot pass the identity check.
        # Only bytes with no side effects: cutoff, reso, sustain, level, pan, coarse, fine, lfo rate, analog feel.
        pattern = {0x00: 11, 0x01: 22, 0x08: 33, 0x0A: 44, 0x0B: 55, 0x13: 26, 0x14: 47, 0x19: 66, 0x1C: 77}
        for ah in range(0x01, 0x11):
            for al, v in pattern.items():
                midi.dt1(ah, al, (v + ah) & 0x7F, settle_s=0.02)
        for b in range(4):
            midi.dt1(0x20 + b, 0x00, [5 + b, 20 - b, 0, 3], settle_s=0.03)
        midi.dt1(0x00, 0x01, 77, settle_s=0.04)
        midi.dt1(0x00, 0x04, 99, settle_s=0.04)
        pert = dump_unit(midi, loaded_samples)
        if pert is None:
            fails.append("could not read back the perturbed state")
        else:
            wrong = []
            for ah in range(0x01, 0x11):
                for al, v in pattern.items():
                    if pert[f"part{ah:02X}"][al] != ((v + ah) & 0x7F):
                        wrong.append(f"P{ah}+0x{al:02X}")
            if pert["sys"][0x01] != 77 or pert["sys"][0x04] != 99:
                wrong.append("sys")
            if any(pert[f"eq{b}"] != [5 + b, 20 - b, 0, 3] for b in range(4)):
                wrong.append("eq")
            if wrong:
                fails.append("perturb did not read back: " + ",".join(wrong[:8]))
            if not _diff_bytes(pert["part01"], base["part01"]):
                fails.append("perturb left Part 1 unchanged (write path no-op)")

        # (c) Write the original dump back and require a byte-identical second dump.
        write_dump(midi, base)
        time.sleep(0.2)
        back = dump_unit(midi, loaded_samples)
        if back is None:
            fails.append("could not read the dump after write-back")
        else:
            d = diff_dumps(base, back)
            metrics["writeback_diffs"] = d
            if d:
                fails.append("write-back not identical: " + "; ".join(d[:6]))
        metrics["blocks"] = len(base)
    finally:
        try:
            write_dump(midi, base)   # best effort; the RestoreGuard still verifies Parts/System/EQ at the end
        except Exception as exc:  # noqa: BLE001
            fails.append(f"final write-back raised {exc!r}")
    return TestResult("T16", name, "FAIL" if fails else "PASS",
                      "; ".join(fails[:6]) if fails else
                      f"{len(base)} blocks dumped, perturbed, written back and read back identical",
                      metrics)


def test_t17_smt_audio(midi: "S760MidiRig", guard: "RestoreGuard", audio: "MotuAudioRig",
                       sample_slot: int, loaded_samples: int) -> TestResult:
    name = "SMT Layers Audible (soft note plays loaded layer, hard note empty layer, then swapped)"
    empty = FALLBACK_EMPTY_SLOT
    if sample_slot >= loaded_samples or loaded_samples > empty:
        return TestResult("T17", name, "SKIP", f"needs loaded slot {sample_slot} and empty slot {empty}", {})
    ch = prepare_part1(midi, guard)
    sample_ah = 0x30 + sample_slot if sample_slot < 16 else 0x50 + sample_slot - 16
    root = midi.rq1_one(sample_ah, 0x00) or 60
    S, E = sample_slot, empty
    levels: dict[str, float] = {}

    def take(tag: str, vel: int) -> float:
        midi.reset_test_voices()

        def trig() -> None:
            midi.note_on(ch, root, vel)
            try:
                time.sleep(0.9)
            finally:
                midi.note_off(ch, root)
        rec = audio.capture_with_midi(trig, duration_s=1.1, pre_s=0.05)
        win = slice(int(0.35 * audio.sr), int(0.85 * audio.sr))
        lvl = max(rms_dbfs(rec[win, i]) for i in range(4))   # any output pair: the Volume knob is not under test
        levels[tag] = round(lvl, 2)
        return lvl

    try:
        midi.dt1(0x01, 0x1F, S, settle_s=0.03)
        midi.dt1(0x01, 0x20, [S, E, S, S, 63, 127, 0, 0], settle_s=0.05)
        soft_a, hard_a = take("SE_soft", 40), take("SE_hard", 100)
        midi.dt1(0x01, 0x20, [E, S, S, S, 63, 127, 0, 0], settle_s=0.05)
        soft_b, hard_b = take("ES_soft", 40), take("ES_hard", 100)
    finally:
        midi.dt1(0x40, 0x07, 8, settle_s=0.05)
    # An empty layer plays nothing; the residual is the analog floor / crosstalk, so judge by the gap.
    audible, gap = -90.0, 30.0
    ok = (soft_a > audible and soft_a - hard_a > gap
          and hard_b > audible and hard_b - soft_b > gap)
    return TestResult("T17", name, "PASS" if ok else "FAIL",
                      f"[loaded,empty] soft={soft_a:.1f} hard={hard_a:.1f} dBFS | [empty,loaded] soft={soft_b:.1f} hard={hard_b:.1f} dBFS "
                      f"(audible > {audible} dBFS, loaded-vs-empty gap > {gap} dB)",
                      levels)


def _sample_ah(slot: int) -> int:
    return 0x30 + slot if slot < 16 else 0x50 + slot - 16


T18_DELAYS_S = (0.0, 0.03, 0.08, 0.15, 0.25, 0.40) * 4   # write sent this long after the screen change


def test_t18_sample_write_during_redraw(midi: "S760MidiRig", sample_slot: int, loaded_samples: int) -> TestResult:
    """BUG-321: a 6-value sample-slot DT1 sent while the unit redraws must apply all six values.

    A remote screen change (DT1 40 00) starts a full redraw that blocks the main loop for hundreds of
    ms; the 6-value write is sent T18_DELAYS_S after it so some trials land inside the redraw.
    """
    name = "6-Value Sample-Slot SysEx Write During a Redraw (BUG-321)"
    if sample_slot >= loaded_samples:
        return TestResult("T18", name, "SKIP", f"needs loaded sample slot {sample_slot} (loaded={loaded_samples})", {})
    sah = _sample_ah(sample_slot)
    fr = midi.rq1(sah, 0x00, 6)
    if not fr or len(fr[0]["data"]) < 6:
        return TestResult("T18", name, "FAIL", f"could not read sample block ah=0x{sah:02X}", {})
    orig = list(fr[0]["data"][:6])
    fails: list[str] = []
    trials: list[dict[str, Any]] = []
    start_screen = midi.rq1_one(0x00, 0x0A)
    start_sub = midi.rq1_one(0x00, 0x0B)
    start_thru = midi.rq1_one(0x00, 0x08)
    midi.dt1(0x00, 0x08, 1, settle_s=0.05)   # Check the Thru output alongside parameter read-back
    lost = 0
    try:
        for trial, delay_s in enumerate(T18_DELAYS_S):
            cur = midi.rq1_one(0x00, 0x0A)
            if cur is None:
                fails.append(f"trial{trial}: could not read the current screen")
                continue
            scr = (cur + 1 + trial) % 6
            if scr == cur:
                scr = (scr + 1) % 6
            lo = 5 + trial % 4
            if lo == orig[1]:
                lo += 1
            lo = min(lo, orig[2])   # the firmware clamps low key to the high key that is current when it is written
            target = [21 + (orig[0] + 13 + trial) % 80, lo, 100 + trial,
                      (orig[3] + 1 + trial) % 4, (orig[4] + 1 + trial) % 7, 1 - orig[5]]
            frame = build_dt1(midi.dev_id, sah, 0x00, target)
            midi.drain()
            midi.dt1(0x40, 0x00, scr, settle_s=0.0)       # starts the redraw
            time.sleep(delay_s)
            midi.send(frame, settle_s=0.0)                # all six values land inside it
            time.sleep(1.6)                               # redraw + replay finish
            captured = midi.drain()
            got = []
            for _ in range(5):   # the readback request itself can be hit by BUG-323; retry before judging
                rb = midi.rq1(sah, 0x00, 6, captured=captured)
                if rb:
                    got = list(rb[0]["data"][:6])
                    break
                time.sleep(1.0)
            intact = frame in captured
            trials.append({"screen": scr, "delay_s": delay_s, "target": target, "got": got,
                           "frame_intact": intact, "sent": frame, "captured": captured})
            if not intact:
                lost += 1
            if not got:
                fails.append(f"trial{trial}: unit did not answer the sample readback for ~10 s")
                break
            if got != target:
                fails.append(f"trial{trial}: wrote {target} got {got}")
            # put the sample block back and wait for it to apply before the next trial
            for _ in range(4):
                midi.dt1(sah, 0x00, orig, settle_s=0.3)
                rb = midi.rq1(sah, 0x00, 6)
                if rb and list(rb[0]["data"][:6]) == orig:
                    break
            else:
                fails.append(f"trial{trial}: sample block was not restored to {orig}")
                break
    finally:
        for _ in range(4):
            midi.dt1(sah, 0x00, orig, settle_s=0.3)
            rb = midi.rq1(sah, 0x00, 6)
            if rb and list(rb[0]["data"][:6]) == orig:
                break
        else:
            fails.append(f"final sample block restore did NOT verify (orig={orig})")
        if start_thru is not None:
            midi.dt1(0x00, 0x08, start_thru, settle_s=0.05)
        if start_screen is not None:
            midi.dt1(0x40, 0x00, start_screen, settle_s=0.5)
        if start_sub is not None:
            midi.dt1(0x40, 0x01, start_sub, settle_s=0.5)
    applied_n = sum(1 for tr in trials if tr["got"] == tr["target"])
    return TestResult("T18", name, "FAIL" if fails else "PASS",
                      "; ".join(fails[:4]) if fails else
                      f"{applied_n}/{len(trials)} six-value writes sent {T18_DELAYS_S[0]}..{T18_DELAYS_S[-1]} s into a redraw "
                      "applied all six values",
                      {"trials": trials, "original": orig, "thru_echo_incomplete": lost})


def test_t21_thru_during_redraw(sample_writes: TestResult) -> TestResult:
    """Check Thru only for frames confirmed by device-side parameter read-back."""
    name = "MIDI Thru During a Redraw (BUG-324)"
    applied = [trial for trial in sample_writes.metrics.get("trials", []) if trial["got"] == trial["target"]]
    if not applied:
        return TestResult("T21", name, "SKIP", "T18 verified no applied writes to compare against", {})
    intact = sum(trial["frame_intact"] for trial in applied)
    return TestResult("T21", name, "PASS" if intact == len(applied) else "FAIL",
                      f"{intact}/{len(applied)} applied writes echoed bit-exact (see T18 for captured frames)",
                      {"echoed_intact": intact, "applied_writes": len(applied)})


def _sawtooth(sr: int, duration_s: float, freq_hz: float = 220.0, amp: float = 0.45) -> np.ndarray:
    n = int(round(sr * duration_s))
    t = np.arange(n, dtype=np.float64) / sr
    y = np.zeros(n, dtype=np.float64)
    for k in range(1, int(12000.0 / freq_hz) + 1):
        y += ((-1.0) ** (k + 1)) * np.sin(2.0 * math.pi * freq_hz * k * t) / k
    y *= amp / max(float(np.max(np.abs(y))), 1e-6)
    return np.column_stack([y, y]).astype(np.float32)


def test_t19_eq_booster_after_recording(midi: "S760MidiRig", guard: "RestoreGuard", audio: "MotuAudioRig",
                                        sample_slot: int, loaded_samples: int, allow_record: bool) -> TestResult:
    """BUG-322: the user's EQ and booster must still be audible after a recording restarts the audio chip."""
    import threading
    name = "EQ + Booster Still Applied After a Recording Restart (BUG-322)"
    if not allow_record:
        return TestResult("T19", name, "SKIP",
                          "pass --allow-record: records one new Wave RAM sample (stays until the unit is rebooted)", {})
    if sample_slot >= loaded_samples or loaded_samples >= 31:
        return TestResult("T19", name, "SKIP", f"needs loaded slot {sample_slot} and a free slot (loaded={loaded_samples})", {})
    ch = prepare_part1(midi, guard, sample_slot)
    midi.dt1(0x01, 0x0E, 1, settle_s=0.04)             # Bus 3/4 -> Pair 2 (In 7+8): not behind the Volume knob
    sample_ah = _sample_ah(sample_slot)
    root = midi.rq1_one(sample_ah, 0x00) or 60
    win = slice(int(0.70 * audio.sr), int(1.10 * audio.sr))

    def take() -> tuple[float, float]:
        midi.reset_test_voices()

        def trig() -> None:
            midi.note_on(ch, root, 115)
            try:
                time.sleep(1.2)
            finally:
                midi.note_off(ch, root)
        rec = audio.capture_with_midi(trig, duration_s=1.45, pre_s=0.05)
        lvl = rms_dbfs(rec[win, 2])
        return lvl, band_energy_db(rec[win, 2], audio.sr, 3000.0, 10000.0) - lvl   # level, hi-band share

    def take_checked() -> tuple[float, float]:
        """A silent take can mean the note-on bytes were lost (BUG-323); retry once and say so."""
        for attempt in range(2):
            lvl, hi = take()
            if lvl > -90.0:
                return lvl, hi
        raise RuntimeError(f"silent after 2 takes ({lvl:.1f} dBFS): note lost or sample not playing")

    def settings(flat: bool) -> None:
        midi.dt1(0x21, 0x00, [12, 12, 0, 4] if flat else [12, 0, 0, 4], settle_s=0.05)   # EQ bus 2: hi -12 dB
        midi.dt1(0x00, 0x07, 1 if flat else 3, settle_s=0.05)                           # booster 0 dB / +12 dB

    fails: list[str] = []
    m: dict[str, float] = {}
    try:
        settings(True)
        l0, h0 = take_checked()
        settings(False)
        la, ha = take_checked()
        m.update(flat_db=round(l0, 2), flat_hi=round(h0, 2), set_db=round(la, 2), set_hi=round(ha, 2))
        if not (la - l0 >= 6.0 and h0 - ha >= 3.0 and l0 > -90.0):
            return TestResult("T19", name, "FAIL",
                              f"pre-record settings were not audible: boost {la - l0:+.1f} dB (need >= 6), "
                              f"hi share drop {h0 - ha:.1f} dB (need >= 3), flat level {l0:.1f} dBFS", m)
        before = midi.rq1_one(0x00, 0x0D)
        stim = _sawtooth(audio.sr, 1.4)

        def trigger_record() -> None:
            time.sleep(0.25)
            midi.dt1(0x40, 0x07, 10, settle_s=0.0)   # remote ADC record (RAM-only)
        th = threading.Thread(target=trigger_record, daemon=True)
        th.start()
        audio.capture(duration_s=1.4, stimulus=stim)
        th.join(timeout=2.0)
        after = None
        deadline = time.monotonic() + 12.0
        while time.monotonic() < deadline:
            fr = midi.rq1(0x00, 0x0D, 1, timeout_s=1.5, retries=1)
            if fr:
                after = fr[0]["data"][0]
                if before is not None and after > before:
                    break
            time.sleep(1.0)
        if before is None or after is None or after <= before:
            return TestResult("T19", name, "FAIL", f"recording did not add a sample ({before} -> {after})", m)
        # Same sample, same EQ/booster as before the recording: only the audio restart differs.
        midi.dt1(0x01, 0x1F, sample_slot, settle_s=0.05)
        lb, hb = take_checked()
        m.update(after_db=round(lb, 2), after_hi=round(hb, 2))
        if lb - l0 < 6.0:
            fails.append(f"booster lost: {lb - l0:+.1f} dB vs flat (need >= 6; was {la - l0:+.1f} before recording)")
        if h0 - hb < 3.0:
            fails.append(f"EQ lost: hi share drop {h0 - hb:.1f} dB (need >= 3; was {h0 - ha:.1f} before recording)")
        if abs(lb - la) > 3.0:
            fails.append(f"level moved {lb - la:+.1f} dB across the recording (limit 3)")
    except RuntimeError as exc:
        return TestResult("T19", name, "FAIL", str(exc), m)
    finally:
        midi.dt1(0x40, 0x07, 8, settle_s=0.05)
    return TestResult("T19", name, "FAIL" if fails else "PASS",
                      "; ".join(fails) if fails else
                      f"before {la - l0:+.1f} dB boost / {h0 - ha:.1f} dB hi cut, after recording {lb - l0:+.1f} / {h0 - hb:.1f}",
                      m)



def test_t20_isr_health(midi: "S760MidiRig") -> TestResult:
    """BUG-323: after a whole suite of redraws, the MIDI RX poll ISR must never have run a byte time late.

    Counters live in the firmware (RQ1 00 16..19): entries >= 320 ticks after the previous one, the longest gap
    in 16-tick units, bytes dropped because the ring was full, and the OR of every UART status byte seen.
    """
    name = "MIDI RX ISR Health Over the Run (late entries, ring drops, UART error bit) (BUG-323)"
    fr = midi.rq1(0x00, 0x16, 4)
    if not fr or len(fr[0]["data"]) < 4:
        return TestResult("T20", name, "FAIL", "no answer to RQ1 00 16", {})
    late, gap16, drops, stat = list(fr[0]["data"][:4])
    if gap16 == 0:
        return TestResult("T20", name, "SKIP", "firmware has no ISR statistics (max gap reads 0)", {})
    ok = late == 0 and drops == 0 and not (stat & 0x08)
    return TestResult("T20", name, "PASS" if ok else "FAIL",
                      f"late_entries={late} (127 = saturated), max_gap={gap16 * 16} us (byte time 320 us), "
                      f"ring_drops={drops}, uart_status_or=0x{stat:02X} (bit 3 = error flag)",
                      {"late": late, "max_gap_us": gap16 * 16, "drops": drops, "status_or": stat})


def list_rig() -> None:
    print("MIDI IN :", rtmidi.MidiIn().get_ports())
    print("MIDI OUT:", rtmidi.MidiOut().get_ports())
    asio = [d["name"] for d in sd.query_devices() if sd.query_hostapis(d["hostapi"])["name"] == "ASIO"]
    print("ASIO    :", asio)


def run_suite(args: argparse.Namespace) -> list[TestResult]:
    results: list[TestResult] = []
    midi = S760MidiRig(port_match=args.midi_port, dev_id=args.dev_id)
    try:
        audio = None if args.no_audio else MotuAudioRig(device_name=args.audio_device, sr=args.sample_rate)
    except Exception:
        midi.close()
        raise

    orig_sys: list[int] | None = None
    orig_eq: dict[int, list[int]] = {}
    guard = RestoreGuard(midi)

    try:
        # ------------------------------------------------------------------
        # T01: 2-Way SysEx Handshake, Full Companion Sync & Protocol Guards
        # ------------------------------------------------------------------
        sync_frames = midi.rq1(0x7F, 0x00, 1, dev=0x7F, timeout_s=1.2)
        by_ah = {f["ah"]: f for f in sync_frames}
        all_cs_ok = bool(sync_frames) and all(f["checksum_ok"] for f in sync_frames)
        has_sys = 0x00 in by_ah and len(by_ah[0x00]["data"]) >= 22
        has_eq = all((0x20 + b) in by_ah and len(by_ah[0x20 + b]["data"]) == 4 for b in range(4))

        if not (all_cs_ok and has_sys and has_eq):
            results.append(TestResult(
                "T01", "SysEx 7F 00 Full Companion Sync", "FAIL",
                f"Expected valid System(22B) + Part + 4xEQ; got {len(sync_frames)} frames, ahs={[hex(f['ah']) for f in sync_frames]}",
                {"frame_count": len(sync_frames), "checksums_ok": all_cs_ok},
            ))
            return results

        orig_sys = list(by_ah[0x00]["data"])
        for b in range(4):
            orig_eq[b] = list(by_ah[0x20 + b]["data"])
        missing_parts = guard.snapshot(orig_sys, orig_eq)
        if missing_parts:
            # Without a snapshot we could not restore: refuse to run tests that modify those parts.
            results.append(TestResult(
                "T01", "SysEx 7F 00 Full Companion Sync", "FAIL",
                f"Could not snapshot Part blocks ah={[hex(a) for a in missing_parts]}; refusing to modify state.",
                {"missing_parts": missing_parts},
            ))
            guard.sys = None  # nothing was modified yet
            return results

        midi.dt1(0x40, 0x07, 12, settle_s=0.1)   # clear MIDI RX ISR statistics (read by T20 at the end)
        loaded_samples = orig_sys[0x0D]
        results.append(TestResult(
            "T01", "SysEx 7F 00 Full Companion Sync", "PASS",
            f"Received {len(sync_frames)} valid DT1 frames; loaded_samples={loaded_samples}, screen={orig_sys[0x0A]}/{orig_sys[0x0B]}",
            {
                "frame_count": len(sync_frames),
                "selected_part": orig_sys[0x00],
                "master_out": orig_sys[0x01],
                "master_tune_hz": ((orig_sys[0x02] << 7) | orig_sys[0x03]) / 10.0,
                "hw_clock_idx": orig_sys[0x06],
                "digital_boost": orig_sys[0x07],
                "loaded_samples": loaded_samples,
                "active_dev": orig_sys[0x12],
                "mounted_fs": orig_sys[0x13],
                "item_count": orig_sys[0x14],
            },
        ))

        # Protocol guards: (a) anti-echo on DT1 write, (b) bad checksum rejection, (c) broadcast 0x7F rejected on 0x40
        midi.drain()
        cur_cut = midi.rq1_one(0x01, 0x00)
        test_cut = 77 if cur_cut != 77 else 66
        midi.drain()
        midi.dt1(0x01, 0x00, test_cut)
        echo_msgs = midi.collect(timeout_s=0.12, idle_s=0.04)
        after_good = midi.rq1_one(0x01, 0x00)
        # Bad checksum must be rejected
        bad_val = 33 if test_cut != 33 else 44
        midi.dt1(0x01, 0x00, bad_val, bad_csum=True)
        after_bad = midi.rq1_one(0x01, 0x00)
        # Broadcast 0x7F on 0x40 remote screen switch must be rejected
        cur_scr = midi.rq1_one(0x00, 0x0A)
        other_scr = 2 if cur_scr != 2 else 3
        midi.dt1(0x40, 0x00, other_scr, dev=0x7F)
        after_bcast = midi.rq1_one(0x00, 0x0A)
        # Restore cutoff (the full Part 1 block is also restored verified at the end)
        if cur_cut is not None:
            midi.dt1(0x01, 0x00, cur_cut)

        guard_ok = (
            len(echo_msgs) == 0
            and after_good == test_cut
            and after_bad == test_cut
            and cur_scr is not None  # a timed-out read must not satisfy None == None
            and after_bcast is not None
            and after_bcast == cur_scr
        )
        results.append(TestResult(
            "T02", "SysEx Protocol Guards (No-Echo, Bad-CSUM, Broadcast-0x40)",
            "PASS" if guard_ok else "FAIL",
            f"echo={len(echo_msgs)}, good_write={after_good}=={test_cut}, bad_csum_kept={after_bad}, bcast40_kept={after_bcast}=={cur_scr}",
            {"echo_count": len(echo_msgs), "after_good": after_good, "after_bad": after_bad, "after_bcast": after_bcast},
        ))

        # ------------------------------------------------------------------
        # T03: Onboard Hardware Service Self-Test (0x40 07 06 -> 0x00 15)
        # ------------------------------------------------------------------
        midi.dt1(0x40, 0x07, 6, settle_s=0.25)
        diag_mask = midi.rq1_one(0x00, 0x15)
        # bit0 CPU/RAM is set unconditionally by firmware, so "mask != 0" proves nothing.
        # Required: bit2 synth voices, bit3 tuning valid, bit4 editor ready (+bit0).
        # bit1 (media bus ready) is reported but optional (no storage mounted is legal).
        need = 0x1D
        diag_ok = diag_mask is not None and (diag_mask & need) == need
        results.append(TestResult(
            "T03", "Onboard Hardware Service Self-Test (CPU/WaveRAM/SCSI/Synth)",
            "PASS" if diag_ok else "FAIL",
            (f"service_diag_mask=0x{diag_mask:02X} (required 0x{need:02X}, media_bit={diag_mask & 2 and 1 or 0})"
             if diag_mask is not None else "RQ1 timeout"),
            {"service_diag_mask": diag_mask, "required_mask": need},
        ))

        # ------------------------------------------------------------------
        # T04: MIDI Thru Full-Speed Back-to-Back Integrity (Zero Byte Loss)
        # ------------------------------------------------------------------
        midi.dt1(0x00, 0x08, 1, settle_s=0.04)  # MIDI Thru ON
        midi.drain()
        thru_ok = 0
        thru_total = 10
        thru_samples = []
        for i in range(thru_total):
            midi.drain()
            tx = [0x90, 0x30 + i, 0x20 + i]
            midi.send(tx, settle_s=0.0)
            got = midi.collect(timeout_s=0.12, idle_s=0.03)
            matched = any(m == tx for m in got)
            if matched:
                thru_ok += 1
            thru_samples.append({"tx": tx, "rx": got, "ok": matched})
            midi.send([0x80, 0x30 + i, 0x00], settle_s=0.03)
            midi.drain()
        midi.dt1(0x00, 0x08, 0, settle_s=0.04)  # MIDI Thru OFF
        midi.dt1(0x40, 0x07, 8, settle_s=0.04)  # Panic
        midi.drain()
        results.append(TestResult(
            "T04", "MIDI RX IRQ Ring Buffer (10x 3-Byte Thru Loopback)",
            "PASS" if thru_ok == thru_total else "FAIL",
            f"{thru_ok}/{thru_total} distinct-channel 3-byte messages echoed bit-exact",
            {"matched": thru_ok, "total": thru_total},
        ))

        # ------------------------------------------------------------------
        # T05: System Parameters, 14-Bit Master Tune, HW Clock & Digital Boost
        # ------------------------------------------------------------------
        sys_checks = []
        # 14-bit Master Tune: 442.0 Hz (4420 = 0x22 << 7 | 0x44)
        midi.dt1(0x00, 0x02, [4420 >> 7, 4420 & 0x7F], settle_s=0.08)
        t_hi = midi.rq1_one(0x00, 0x02)
        t_lo = midi.rq1_one(0x00, 0x03)
        tune_rb = ((t_hi << 7) | t_lo) if (t_hi is not None and t_lo is not None) else -1
        sys_checks.append(("master_tune_4420", tune_rb == 4420, tune_rb))
        midi.dt1(0x00, 0x02, [orig_sys[0x02], orig_sys[0x03]], settle_s=0.08)

        # Master Out Level, Preamp, LCD Contrast, Digital Boost, HW Clock
        for name, al, test_val in [
            ("master_out", 0x01, 100),
            ("preamp_gain", 0x04, 80),
            ("lcd_contrast", 0x05, 9),
            ("digital_boost", 0x07, 2),
            ("hw_clock_48k", 0x06, 1),
            ("hw_clock_32k", 0x06, 2),
            ("hw_clock_44k", 0x06, 0),
        ]:
            midi.dt1(0x00, al, test_val, settle_s=0.04)
            rb = midi.rq1_one(0x00, al)
            sys_checks.append((name, rb == test_val, rb))
        # Restore system values
        for al in (0x01, 0x04, 0x05, 0x06, 0x07):
            midi.dt1(0x00, al, orig_sys[al], settle_s=0.04)
        time.sleep(0.08)

        sys_pass = all(ok for _, ok, _ in sys_checks)
        results.append(TestResult(
            "T05", "System Parameters, 14-Bit Tune, HW Clock & Digital Boost",
            "PASS" if sys_pass else "FAIL",
            ", ".join(f"{n}={'OK' if ok else f'GOT({v})'}" for n, ok, v in sys_checks),
            {"checks": {n: v for n, _, v in sys_checks}},
        ))

        # ------------------------------------------------------------------
        # T06: 16-Part Patch, TVF, TVA, LFO, SMT & MIDI CC Verification
        # ------------------------------------------------------------------
        part_checks = []
        # Verify bulk DT1/RQ1 on Part 2 (ah=0x02) and Part 16 (ah=0x10)
        for p_idx in (1, 15):
            ah = 0x01 + p_idx
            midi.dt1(ah, 0x00, [84, 38, 1])  # Cutoff=84, Reso=38, TVF=BPF
            midi.dt1(ah, 0x24, [40, 80, 110, 127])  # SMT VelHi 1..4
            rb = midi.rq1(ah, 0x00, 40)
            ok = (
                bool(rb) and len(rb[0]["data"]) == 40
                and rb[0]["data"][0:3] == [84, 38, 1]
                and rb[0]["data"][0x24:0x28] == [40, 80, 110, 127]
            )
            part_checks.append((f"part{p_idx+1}_dt1_smt", ok))

        # Verify MIDI CC writes on Part 1 (Ch 1 = 0)
        midi.cc(0, 74, 91, settle_s=0.03)  # Cutoff (smoothed in os_engine_tick)
        midi.cc(0, 71, 47, settle_s=0.03)  # Reso
        midi.cc(0, 70, 64, settle_s=0.03)  # HPF (64..95 -> mode 2)
        midi.cc(0, 7, 105, settle_s=0.03)  # Level
        midi.cc(0, 10, 96, settle_s=0.03)  # Pan (+32)
        time.sleep(0.25)  # Allow smoothed CC 74 to converge to 91
        p1_rb = midi.rq1(0x01, 0x00, 16)
        cc_ok = (
            bool(p1_rb) and len(p1_rb[0]["data"]) == 16
            and p1_rb[0]["data"][0x00] == 91
            and p1_rb[0]["data"][0x01] == 47
            and p1_rb[0]["data"][0x02] == 2
            and p1_rb[0]["data"][0x0A] == 105
            and p1_rb[0]["data"][0x0B] == 96
        )
        part_checks.append(("part1_midi_cc", cc_ok))
        part_restore_bad = guard.restore_parts()
        if part_restore_bad:
            part_checks.append(("restore_after_T06:" + "+".join(part_restore_bad), False))

        results.append(TestResult(
            "T06", "16-Part Patch, TVF, SMT & MIDI CC Control",
            "PASS" if all(ok for _, ok in part_checks) else "FAIL",
            ", ".join(f"{n}={'OK' if ok else 'FAIL'}" for n, ok in part_checks),
            {"checks": dict(part_checks)},
        ))

        # ------------------------------------------------------------------
        # T07: IC30 4-Bus Hardware EQ (0x20..0x23)
        # ------------------------------------------------------------------
        eq_ok = True
        eq_metrics = {}
        for b in range(4):
            test_eq = [18, 6, 0, 2]  # Low=+6dB, High=-6dB, Bypass=0, Q=2
            midi.dt1(0x20 + b, 0x00, test_eq, settle_s=0.03)
            rb = midi.rq1(0x20 + b, 0x00, 4)
            got = rb[0]["data"] if rb else []
            eq_metrics[f"bus{b+1}"] = got
            if got != test_eq:
                eq_ok = False
            midi.dt1(0x20 + b, 0x00, orig_eq[b], settle_s=0.02)
        results.append(TestResult(
            "T07", "IC30 4-Bus Shelving EQ Control (SysEx 0x20..0x23)",
            "PASS" if eq_ok else "FAIL",
            f"4 buses verified: {eq_metrics}",
            eq_metrics,
        ))

        # ------------------------------------------------------------------
        # T08: Remote UI Navigation (0x40 00/01/07)
        # ------------------------------------------------------------------
        nav_ok = True
        visited = []
        for scr in range(6):
            midi.dt1(0x40, 0x00, scr, settle_s=0.06)
            rb_scr = midi.rq1_one(0x00, 0x0A)
            visited.append((scr, rb_scr))
            if rb_scr != scr:
                nav_ok = False
        # Restore original screen/subpage
        midi.dt1(0x40, 0x00, orig_sys[0x0A], settle_s=0.06)
        midi.dt1(0x40, 0x01, orig_sys[0x0B], settle_s=0.06)
        results.append(TestResult(
            "T08", "Remote UI Screen Navigation (0x40 00/01)",
            "PASS" if nav_ok else "FAIL",
            f"Screens 0..5 readback: {visited}",
            {"visited": visited},
        ))

        # ------------------------------------------------------------------
        # T14..T16: SMT velocity layers, full CC map, two-way SysEx bulk (SysEx only)
        # ------------------------------------------------------------------
        skipped = {s.strip().upper() for s in args.skip.split(',') if s.strip()}
        if 'T14' not in skipped:
            results.append(test_t14_smt_layers(midi, guard, args.sample_slot, loaded_samples))
        if 'T15' not in skipped:
            results.append(test_t15_cc_map(midi, guard, args.sample_slot, loaded_samples))
        if 'T16' not in skipped:
            results.append(test_t16_bulk_sysex(midi, loaded_samples))
        if 'T18' not in skipped:
            sample_writes = test_t18_sample_write_during_redraw(midi, args.sample_slot, loaded_samples)
            results.append(sample_writes)
            results.append(test_t21_thru_during_redraw(sample_writes))
        bad_parts = guard.restore_parts()
        if bad_parts:
            results.append(TestResult("T16R", "Part restore after T14..T16", "FAIL",
                                      "did NOT verify: " + ", ".join(bad_parts), {"unverified": bad_parts}))

        # ------------------------------------------------------------------
        # T09: MOTU 16A Analog Output Baseline (Pair 1 = In5+6, Pair 2 = In7+8)
        # ------------------------------------------------------------------
        if audio is None:
            for tid, nm in (("T09", "MOTU 16A Analog Baseline"), ("T10", "Live Audio Playback / DSP (T10..T13)")):
                results.append(TestResult(tid, nm, "SKIP", "--no-audio given; audio tests not run.", {}))
            return results
        midi.dt1(0x40, 0x07, 8, settle_s=0.05)  # Panic -> ensure quiet
        quiet = audio.capture(duration_s=0.35)
        ch_names = ["pair1_L_in5", "pair1_R_in6", "pair2_L_in7", "pair2_R_in8"]
        floors = {ch_names[i]: round(rms_dbfs(quiet[:, i]), 2) for i in range(4)}
        dcs = {ch_names[i]: round(float(np.mean(quiet[:, i])), 6) for i in range(4)}
        # Exactly-zero capture (-240 dBFS) means a dead/muted interface path, not a quiet unit.
        quiet_ok = (all(-135.0 < v < -70.0 for v in floors.values())
                    and all(abs(d) < 0.01 for d in dcs.values()))
        results.append(TestResult(
            "T09", "MOTU 16A Analog Baseline (Noise Floor & DC Offset)",
            "PASS" if quiet_ok else "FAIL",
            f"Noise floors (dBFS): {floors}",
            {"noise_floor_dbfs": floors, "dc_offset": dcs},
        ))

        # ------------------------------------------------------------------
        # T10..T13: Live Audio DSP & Multi-Out Verification (when sample loaded)
        # ------------------------------------------------------------------
        if (args.allow_load_item and loaded_samples == 0 and orig_sys[0x13] > 0 and orig_sys[0x14] > 0):
            # Opt-in: load item 0 read-only into Wave RAM (RAM-only; remains loaded until reboot)
            midi.dt1(0x40, 0x09, 0, settle_s=2.0)
            rb_loaded = midi.rq1_one(0x00, 0x0D)
            if rb_loaded:
                loaded_samples = rb_loaded

        sample_slot = args.sample_slot
        if sample_slot >= loaded_samples:
            results.append(TestResult(
                "T10", "Live Audio Playback, IC30 Multi-Out, TVF & EQ", "SKIP",
                f"Sample slot {sample_slot} is unavailable ({loaded_samples} samples loaded in Wave RAM).",
                {"loaded_samples": loaded_samples},
            ))
        else:
            # Configure Part 1 for clean playback on Ch 1, Bus 1/2 (0), TVF Bypass (3), Level=127, Pan=Center(64)
            midi.dt1(0x01, 0x00, [127, 0, 3])     # Cutoff=127, Reso=0, TVF=BYP
            midi.dt1(0x01, 0x06, [0, 64, 127, 10])  # Fast attack, full sustain, fast release
            midi.dt1(0x01, 0x0A, [127, 64, 0, 0, 0, 0])  # Lvl=127, Pan=64, Mute=0, Solo=0, Bus=0 (1/2), Ch=0
            midi.dt1(0x01, 0x1F, sample_slot)
            midi.dt1(0x00, 0x07, 1)               # Digital Booster = 0 dB
            time.sleep(0.05)

            def play_note(note: int) -> np.ndarray:
                midi.reset_test_voices()
                def trigger():
                    midi.note_on(0, note, 115)
                    try:
                        time.sleep(1.2)
                    finally:
                        midi.note_off(0, note)
                return audio.capture_with_midi(trigger, duration_s=1.45, pre_s=0.05)

            sample_ah = 0x30 + sample_slot if sample_slot < 16 else 0x50 + sample_slot - 16
            root_note = midi.rq1_one(sample_ah, 0x00) or 60

            # T10: Bus 1/2 (Pair 1 = In 5+6) vs Bus 3/4 (Pair 2 = In 7+8) Multi-Out Routing
            rec_b1 = play_note(root_note)
            s_win = slice(int(0.70 * audio.sr), int(1.10 * audio.sr))
            b1_p1 = max(rms_dbfs(rec_b1[s_win, 0]), rms_dbfs(rec_b1[s_win, 1]))
            b1_p2 = max(rms_dbfs(rec_b1[s_win, 2]), rms_dbfs(rec_b1[s_win, 3]))

            midi.dt1(0x01, 0x0E, 1, settle_s=0.04)  # Bus = 1 (Multi 3/4 -> Pair 2)
            rec_b2 = play_note(root_note)
            b2_p1 = max(rms_dbfs(rec_b2[s_win, 0]), rms_dbfs(rec_b2[s_win, 1]))
            b2_p2 = max(rms_dbfs(rec_b2[s_win, 2]), rms_dbfs(rec_b2[s_win, 3]))
            midi.dt1(0x01, 0x0E, 0, settle_s=0.04)  # Back to Bus 1/2

            routing_ok = (b1_p1 > -50.0) and (b1_p1 - b1_p2 > 12.0) and (b2_p2 > -50.0) and (b2_p2 - b2_p1 > 12.0)
            results.append(TestResult(
                "T10", "IC30 4-Bus Multi-Out Routing (Pair 1 In5+6 vs Pair 2 In7+8)",
                "PASS" if routing_ok else "FAIL",
                f"Bus1/2 -> P1={b1_p1:.1f} dBFS, P2={b1_p2:.1f} dBFS | Bus3/4 -> P1={b2_p1:.1f} dBFS, P2={b2_p2:.1f} dBFS",
                {"bus12_p1_db": round(b1_p1, 2), "bus12_p2_db": round(b1_p2, 2),
                 "bus34_p1_db": round(b2_p1, 2), "bus34_p2_db": round(b2_p2, 2)},
            ))

            # T11: Stereo Pan Balance (Hard-L vs Hard-R on Pair 1)
            midi.dt1(0x01, 0x0B, 0, settle_s=0.03)  # Hard Left
            rec_l = play_note(root_note)
            pan_l_L, pan_l_R = rms_dbfs(rec_l[s_win, 0]), rms_dbfs(rec_l[s_win, 1])
            midi.dt1(0x01, 0x0B, 127, settle_s=0.03)  # Hard Right
            rec_r = play_note(root_note)
            pan_r_L, pan_r_R = rms_dbfs(rec_r[s_win, 0]), rms_dbfs(rec_r[s_win, 1])
            midi.dt1(0x01, 0x0B, 64, settle_s=0.03)  # Center
            pan_ok = (max(pan_l_L, pan_l_R) > -60.0 and max(pan_r_L, pan_r_R) > -60.0  # not silence
                      and (pan_l_L - pan_l_R > 6.0) and (pan_r_R - pan_r_L > 6.0))
            results.append(TestResult(
                "T11", "IC30 Stereo Pan Isolation (Hard-L vs Hard-R)",
                "PASS" if pan_ok else "FAIL",
                f"Hard-L: L={pan_l_L:.1f}/R={pan_l_R:.1f} dBFS | Hard-R: L={pan_r_L:.1f}/R={pan_r_R:.1f} dBFS",
                {"hard_l": [round(pan_l_L, 2), round(pan_l_R, 2)], "hard_r": [round(pan_r_L, 2), round(pan_r_R, 2)]},
            ))

            # T12: IC29 TVF Filter Response (LPF low cutoff vs BYP)
            midi.dt1(0x01, 0x00, [127, 0, 3], settle_s=0.03)  # BYP
            rec_byp = play_note(root_note)
            byp_hi = band_energy_db(rec_byp[s_win, 0], audio.sr, 2000.0, 10000.0)
            midi.dt1(0x01, 0x00, [25, 16, 0], settle_s=0.03)  # LPF cutoff=25
            rec_lpf = play_note(root_note)
            lpf_hi = band_energy_db(rec_lpf[s_win, 0], audio.sr, 2000.0, 10000.0)
            tvf_drop = byp_hi - lpf_hi
            byp_rms = rms_dbfs(rec_byp[s_win, 0])
            lpf_rms = rms_dbfs(rec_lpf[s_win, 0])
            results.append(TestResult(
                "T12", "IC29 TVF Low-Pass Attenuation (BYP vs LPF Cutoff=25)",
                "PASS" if (tvf_drop > 3.0 and byp_rms > -60.0 and lpf_rms > -80.0) else "FAIL",
                f"2-10 kHz energy: BYP={byp_hi:.1f} dB, LPF(25)={lpf_hi:.1f} dB (drop={tvf_drop:.1f} dB)",
                {"byp_hi_db": round(byp_hi, 2), "lpf_hi_db": round(lpf_hi, 2), "drop_db": round(tvf_drop, 2)},
            ))

            # T13: IC30 Digital Booster (-6 dB vs +6 dB)
            midi.dt1(0x01, 0x00, [127, 0, 3], settle_s=0.03)  # BYP
            midi.dt1(0x00, 0x07, 0, settle_s=0.04)  # -6 dB
            rec_m6 = play_note(root_note)
            lvl_m6 = rms_dbfs(rec_m6[s_win, 0])
            midi.dt1(0x00, 0x07, 2, settle_s=0.04)  # +6 dB
            rec_p6 = play_note(root_note)
            lvl_p6 = rms_dbfs(rec_p6[s_win, 0])
            boost_delta = lvl_p6 - lvl_m6
            boost_audible = lvl_m6 > -70.0 and lvl_p6 > -70.0  # a silent path gives a meaningless delta
            results.append(TestResult(
                "T13", "IC30 Digital Booster (-6 dB vs +6 dB Step)",
                "PASS" if (boost_audible and 8.0 <= boost_delta <= 15.0) else "FAIL",
                f"-6dB={lvl_m6:.1f} dBFS, +6dB={lvl_p6:.1f} dBFS (delta={boost_delta:+.1f} dB, expect ~+12 dB)",
                {"minus6_db": round(lvl_m6, 2), "plus6_db": round(lvl_p6, 2), "delta_db": round(boost_delta, 2)},
            ))

            # T17: SMT layers audible on the analog outputs (soft/hard note picks a different layer)
            midi.dt1(0x00, 0x07, 1, settle_s=0.04)  # booster back to 0 dB
            results.append(test_t17_smt_audio(midi, guard, audio, sample_slot, loaded_samples))
            midi.dt1(0x40, 0x07, 8, settle_s=0.05)
            results.append(test_t19_eq_booster_after_recording(midi, guard, audio, sample_slot, loaded_samples,
                                                              args.allow_record))

    finally:
        # Always restore initial state, with read-back verification. Failures are reported, not swallowed.
        if guard.sys is not None and not any(r.test_id == "T20" for r in results):
            try:
                results.append(test_t20_isr_health(midi))
            except Exception as exc:  # noqa: BLE001
                results.append(TestResult("T20", "MIDI RX ISR Health", "FAIL", f"raised {exc!r}", {}))
        try:
            bad = guard.restore_all()
        except Exception as exc:  # noqa: BLE001
            bad = [f"restore_exception({exc!r})"]
        if guard.sys is not None:
            results.append(TestResult(
                "RESTORE", "Verified state restore (System, Parts 1/2/16, EQ 1-4, screen)",
                "FAIL" if bad else "PASS",
                ("did NOT verify: " + ", ".join(bad)) if bad else "all snapshot parameters read back equal",
                {"unverified": bad},
            ))
        midi.close()

    return results


def main() -> int:
    ap = argparse.ArgumentParser(description="Automated non-destructive S-760 OS Next hardware test suite")
    ap.add_argument("--midi-port", default="Port 7 on MXPXT", help="MIDI port substring")
    ap.add_argument("--dev-id", type=lambda x: int(x, 0), default=0x10, help="Roland SysEx Device ID byte (default 0x10 = ID 17)")
    ap.add_argument("--audio-device", default="MOTU Pro Audio v2", help="ASIO device name")
    ap.add_argument("--sample-rate", type=int, default=44100, help="Audio sample rate (Hz)")
    ap.add_argument("--no-audio", action="store_true", help="SysEx-only run (T01..T08, T14..T16, T18, T20, T21); audio tests are reported SKIP")
    ap.add_argument("--allow-load-item", action="store_true",
                    help="Allow T10 to load disk item 0 into Wave RAM if no sample is loaded (RAM-only, persists until reboot)")
    ap.add_argument("--skip", default="", help="Comma-separated test ids to skip among T14,T15,T16,T18 (skipping T18 also skips T21)")
    ap.add_argument("--allow-record", action="store_true",
                    help="Allow T19 to record one new sample into Wave RAM (stays until the unit is rebooted)")
    ap.add_argument("--sample-slot", type=int, choices=range(32), default=0,
                    help="Wave RAM sample slot for T10 through T13 (default 0)")
    ap.add_argument("--list", action="store_true", help="List MIDI ports / ASIO devices and exit")
    ap.add_argument("--report", default="temp/work/hw-suite/os_next_hw_report.json", help="Output JSON report path")
    args = ap.parse_args()

    if args.list:
        list_rig()
        return 0
    try:
        results = run_suite(args)
    except RuntimeError as exc:
        print(f"ERROR: rig not available: {exc}\n"
              f"Run with --list to see ports/devices; override with "
              f"--midi-port / --audio-device, or use --no-audio.", file=sys.stderr)
        return 2
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "passed": sum(1 for r in results if r.status == "PASS"),
        "failed": sum(1 for r in results if r.status == "FAIL"),
        "skipped": sum(1 for r in results if r.status == "SKIP"),
        "results": [asdict(r) for r in results],
    }
    report_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n=== S-760 OS Next Automated Hardware Test Suite ===")
    for r in results:
        print(f"  [{r.status:4s}] {r.test_id} {r.name}: {r.detail}")
    print(f"\nSummary: {summary['passed']} PASS, {summary['failed']} FAIL, {summary['skipped']} SKIP")
    print(f"Report:  {report_path.resolve()}")
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
