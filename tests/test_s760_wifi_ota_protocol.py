"""Host-side checks for WiFi OTA and the rig's SysEx read-back.

rtmidi/sounddevice are hardware-only dependencies, so they are stubbed here.
The packet layout and CRC must match os/src/os_ota.c.
"""
from collections import deque
import struct
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for name in ("rtmidi", "sounddevice"):
    sys.modules.setdefault(name, types.ModuleType(name))
if "numpy" not in sys.modules:
    try:
        import numpy  # noqa: F401
    except ImportError:
        sys.modules["numpy"] = types.ModuleType("numpy")

from scripts import s760_wifi_ota as ota  # noqa: E402
from scripts.hw_os_next_test_suite import S760MidiRig, build_dt1  # noqa: E402


def test_rq1_reads_device_reply_and_captures_delayed_thru_echo():
    rig = S760MidiRig.__new__(S760MidiRig)
    rig.dev_id = 0x10
    wire = deque()
    rig.mi = types.SimpleNamespace(get_message=lambda: (wire.popleft(), 0.0) if wire else None)
    echo = build_dt1(0x10, 0x30, 0x00, [67, 21, 100, 3, 2, 1])
    reply = build_dt1(0x11, 0x30, 0x00, [60, 0, 127, 0, 0, 0])
    rig.send = lambda *args, **kwargs: wire.extend((echo, reply))
    captured = []

    frames = rig.rq1(0x30, 0, 6, captured=captured)

    assert [frame["data"] for frame in frames] == [[60, 0, 127, 0, 0, 0]]
    assert captured == [echo, reply]


def test_read_retry_keeps_late_reply_in_midi_queue(monkeypatch):
    drains = []
    sends = []
    midi = types.SimpleNamespace(drain=lambda: drains.append(True))
    sock = types.SimpleNamespace(sendto=lambda payload, dest: sends.append((payload, dest)))
    replies = iter((None, 0x1234))

    def wait_read_crc(rig, seq, timeout_s):
        assert (rig, seq, timeout_s) == (midi, 5, 2.5)
        assert drains == [True]
        return next(replies)

    monkeypatch.setattr(ota, "wait_read_crc", wait_read_crc)
    destination = ("192.0.2.1", 7600)
    assert ota.read_sector_crc(midi, sock, destination, 5, 0x15AC) == 0x1234
    assert sends == [(ota.build_ota_packet(4, 5, 0x15AC), destination)] * 2


def test_crc16_modbus_known_vector():
    assert ota.crc16_modbus(b"123456789") == 0x4B37


def test_packet_layout_matches_receiver():
    sec = bytes(range(256)) * 2
    pkt = ota.build_ota_packet(1, 5, 0x15AC, sec)
    assert pkt[:4] == b"S760"
    assert pkt[4] == 1 and pkt[5] == 5
    assert struct.unpack("<H", pkt[6:8])[0] == 0x15AC
    want = struct.unpack("<H", pkt[8:10])[0]
    assert want == ota.crc16_modbus(pkt[4:8] + pkt[10:])  # C: ota_crc16(pay+4, pay+10)
    assert pkt[10:] == sec and len(pkt) == 10 + 512


def test_short_sector_is_zero_padded():
    pkt = ota.build_ota_packet(2, 0, 0)
    assert len(pkt) == 522 and pkt[10:] == b"\x00" * 512


def test_sample_sector_reply_requires_exact_sequence_crc_and_512_bytes():
    sector = bytes(range(256)) * 2
    seq, lba = 9, 17
    crc = ota.crc16_modbus(struct.pack("<BBH", 5, seq, lba) + sector)
    payload = [seq, crc & 0x7F, (crc >> 7) & 0x7F, crc >> 14]
    for start in range(0, 512, 7):
        group = sector[start:start + 7]
        payload.append(sum(((b >> 7) & 1) << i for i, b in enumerate(group)))
        payload.extend(b & 0x7F for b in group)
        payload.extend([0] * (7 - len(group)))
    frame = build_dt1(0x11, 0, 0x1A, payload)
    assert ota.parse_sample_sector_frame(frame, seq, lba) == sector
    assert ota.parse_sample_sector_frame(frame, seq + 1, lba) is None
    assert ota.parse_sample_sector_frame(frame, seq, lba + 1) is None
    assert ota.parse_sample_sector_frame(frame[:-3] + frame[-2:], seq, lba) is None
