#!/usr/bin/env python3
"""Push an S-760 OS image (.IMG) over WiFi to BlueSCSI DaynaPORT (SCSI ID 6 -> HD0).

Protocol:
  1. Triggers OS Next DaynaPORT OTA mode via SysEx DT1 40 07 0B on MIDI Port 7.
  2. Waits for S-760 SysEx Ready ACK (DT1 00 16 <net_scsi_id>).
  3. Checks that the running OS supports sector CRC readback, then streams
     512-byte sectors via UDP broadcast port 7600 with CRC16 + per-sector
     SysEx ACK (DT1 00 17 <seq>) and automatic retry on drop.
  4. Verifies every boot sector with Cmd 4 read-back CRC; a delta baseline is
     checked against the disk before any write.
  5. Optionally sends Cmd 3 (soft-reboot) so IC15 boots the updated SCSI ID 0 image.
"""
from __future__ import annotations

import argparse
import socket
import struct
import sys
import time
from pathlib import Path

# Also support the documented direct invocation: python scripts/s760_wifi_ota.py ...
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.hw_os_next_test_suite import S760MidiRig, parse_dt1


OTA_UDP_PORT = 7600
SECTOR_SIZE = 512
IMG_SIZE = 1474560
MAX_SECTORS = IMG_SIZE // SECTOR_SIZE


def crc16_modbus(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc >> 1) ^ 0xA001) if (crc & 1) else (crc >> 1)
    return crc


def build_ota_packet(cmd: int, seq: int, lba: int, sector512: bytes = b"") -> bytes:
    if len(sector512) > SECTOR_SIZE:
        raise ValueError("OTA sector exceeds 512 bytes")
    sec = sector512.ljust(SECTOR_SIZE, b"\x00")
    hdr4 = struct.pack("<BBH", cmd & 0xFF, seq & 0xFF, lba & 0xFFFF)
    crc = crc16_modbus(hdr4 + sec)
    return b"S760" + hdr4 + struct.pack("<H", crc) + sec


def boot_sectors(raw: bytes) -> list[tuple[int, bytes]]:
    """Map the 1.44 MB floppy payload to the IC15 SCSI boot layout."""
    if len(raw) != IMG_SIZE:
        raise ValueError(f"OS image must be {IMG_SIZE} bytes")
    payload = raw[0x4800:0x100800]
    return (
        [(4 + i, payload[i * SECTOR_SIZE:(i + 1) * SECTOR_SIZE]) for i in range(1024)]
        + [(0x15AC + i, payload[0x80000 + i * SECTOR_SIZE:0x80000 + (i + 1) * SECTOR_SIZE])
           for i in range(992)]
    )


def changed_sectors(image: list[tuple[int, bytes]], baseline: list[tuple[int, bytes]] | None,
                    skip_fill: bool = False) -> list[tuple[int, bytes]]:
    old = dict(baseline) if baseline is not None else None
    fill = b"\x0f" * SECTOR_SIZE
    return [(lba, sec) for lba, sec in image
            if (old is None or old[lba] != sec) and not (old is None and skip_fill and sec == fill)]


def wait_sysex_ack(midi: S760MidiRig, expect_al: int, timeout_s: float = 1.0) -> int | None:
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout_s:
        r = midi.mi.get_message()
        if r:
            p = parse_dt1(list(r[0]))
            if p and p["checksum_ok"] and p["ah"] == 0x00 and p["al"] == expect_al and p["data"]:
                return p["data"][0]
        else:
            time.sleep(0.001)
    return None


def wait_read_crc(midi: S760MidiRig, seq: int, timeout_s: float = 0.8) -> int | None:
    """Read DT1 00 18 <seq> <CRC bits 0..6> <7..13> <14..15>."""
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout_s:
        r = midi.mi.get_message()
        if r:
            p = parse_dt1(list(r[0]))
            if (p and p["checksum_ok"] and p["ah"] == 0x00 and p["al"] == 0x18
                    and len(p["data"]) == 4 and p["data"][0] == seq):
                d = p["data"]
                if d[3] <= 3:
                    return d[1] | (d[2] << 7) | (d[3] << 14)
        else:
            time.sleep(0.001)
    return None


def parse_sample_sector_frame(msg: list[int], seq: int, lba: int) -> bytes | None:
    """Decode DT1 00 1A and verify the complete target-1 sector response."""
    frame = parse_dt1(msg)
    if not frame or not frame["checksum_ok"] or frame["ah"] != 0 or frame["al"] != 0x1A:
        return None
    data = frame["data"]
    if len(data) != 4 + 74 * 8 or data[0] != seq or data[3] > 3:
        return None
    decoded = bytearray()
    for off in range(4, len(data), 8):
        group = data[off:off + 8]
        decoded.extend(low | (((group[0] >> i) & 1) << 7)
                       for i, low in enumerate(group[1:]))
    if any(decoded[512:]):
        return None
    sector = bytes(decoded[:512])
    observed = data[1] | (data[2] << 7) | (data[3] << 14)
    expected = crc16_modbus(struct.pack("<BBH", 5, seq, lba) + sector)
    return sector if observed == expected else None


def read_sector_crc(midi: S760MidiRig, sock: socket.socket, dest: tuple[str, int],
                    seq: int, lba: int) -> int | None:
    packet = build_ota_packet(4, seq, lba)
    midi.drain()
    # All retries request the same sector with the same sequence number.
    # Keep delayed replies queued across retries. The physical DaynaPORT path
    # can take several seconds to return a sector CRC.
    for _ in range(4):
        sock.sendto(packet, dest)
        observed = wait_read_crc(midi, seq, timeout_s=2.5)
        if observed is not None:
            return observed
    return None


def verify_sectors(midi: S760MidiRig, sock: socket.socket, dest: tuple[str, int],
                   sectors: list[tuple[int, bytes]], label: str) -> bool:
    """Read each target sector and compare a CRC covering command, LBA and disk data."""
    for idx, (lba, sec) in enumerate(sectors):
        seq = idx & 0x3F
        hdr = struct.pack("<BBH", 4, seq, lba)
        expected = crc16_modbus(hdr + sec)
        observed = read_sector_crc(midi, sock, dest, seq, lba)
        if observed is None:
            print(f"FAIL: {label} LBA {lba} read-back timed out.")
            return False
        if observed != expected:
            print(f"FAIL: {label} LBA {lba} CRC mismatch (disk=0x{observed:04X}, expected=0x{expected:04X}).")
            return False
        if (idx + 1) % 200 == 0 or idx + 1 == len(sectors):
            print(f"  {label}: {idx + 1}/{len(sectors)} sectors verified")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description="Push S-760 OS .IMG over BlueSCSI DaynaPORT WiFi OTA")
    ap.add_argument("image", type=Path, help="Path to 1,474,560-byte .IMG file")
    ap.add_argument("--baseline", type=Path, default=None, help="Previous .IMG for delta push (all sectors verified first)")
    ap.add_argument("--broadcast", default="192.168.1.255", help="UDP destination/broadcast IP")
    ap.add_argument("--bind", default="192.168.1.5", help="Local interface IPv4 to bind UDP socket")
    ap.add_argument("--midi-port", default="Port 7 on MXPXT", help="MIDI port substring")
    ap.add_argument("--reboot", action="store_true", help="Soft-reboot S-760 into IC15 Boot ROM after flash")
    ap.add_argument("--skip-fill", action="store_true", help="Skip sectors solidly filled with 0x0F (faster initial flash)")
    args = ap.parse_args()

    raw = args.image.read_bytes()
    if len(raw) != IMG_SIZE:
        print(f"ERROR: {args.image} is {len(raw)} bytes (expected {IMG_SIZE}).")
        return 1

    base = None
    if args.baseline:
        if not args.baseline.is_file():
            print(f"ERROR: baseline image does not exist: {args.baseline}")
            return 1
        base = args.baseline.read_bytes()
        if len(base) != IMG_SIZE:
            print(f"ERROR: baseline is {len(base)} bytes (expected {IMG_SIZE}).")
            return 1

    image = boot_sectors(raw)
    baseline = boot_sectors(base) if base is not None else None
    sectors = changed_sectors(image, baseline, skip_fill=args.skip_fill)

    print(f"OTA Image: {args.image} ({len(sectors)} / 2016 SCSI boot sectors to transfer)")
    if not sectors:
        print("No sectors selected for writing; checking the boot disk before reporting success.")

    midi = S760MidiRig(port_match=args.midi_port)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    if args.bind:
        sock.bind((args.bind, 0))

    try:
        # 1. Enter DaynaPORT OTA mode via SysEx DT1 40 07 0B (OS Next) or 40 08 0B (S-760FX)
        ready = None
        for attempt in range(3):
            for al in (0x07, 0x08):
                midi.drain()
                midi.dt1(0x40, al, 11, settle_s=0.0)
                ready = wait_sysex_ack(midi, 0x16, timeout_s=1.8)
                if ready is not None:
                    break
            if ready is not None:
                break
        if ready is None:
            print("FAIL: S-760 did not respond to OTA trigger (DT1 40 07 0B / 40 08 0B).")
            return 1
        if ready >= 0x70:
            print(f"FAIL: S-760 reported DaynaPORT error 0x{ready:02X} (check NE6.hda & bluescsi.ini WiFi).")
            return 1
        print(f"S-760 OTA READY (DaynaPORT detected on SCSI ID {ready})!")

        dest = (args.broadcast, OTA_UDP_PORT)

        # A local baseline is only an optimization if the current boot disk
        # actually contains those bytes. Verify all 2016 sectors first.
        if baseline is not None and not verify_sectors(midi, sock, dest, baseline, "Baseline"):
            sock.sendto(build_ota_packet(2, 0, 0), dest)
            print("FAIL: boot disk differs from --baseline; no sectors were written.")
            return 1
        if baseline is None and read_sector_crc(midi, sock, dest, 0x3F, image[0][0]) is None:
            sock.sendto(build_ota_packet(2, 0, 0), dest)
            print("FAIL: boot disk read-back probe timed out; no sectors were written.")
            return 1

        # 2. Stream sectors with CRC16 + SysEx ACK
        t_start = time.perf_counter()
        for idx, (lba, sec) in enumerate(sectors):
            seq = idx & 0x3F
            pkt = build_ota_packet(1, seq, lba, sec)
            acked = False
            for retry in range(8):
                midi.drain()
                sock.sendto(pkt, dest)
                ack = wait_sysex_ack(midi, 0x17, timeout_s=0.35)
                if ack == seq:
                    acked = True
                    break
                if ack is not None and (ack & 0x40):
                    print(f"  LBA {lba} target error 0x{ack:02X}, retry {retry + 1}...")
            if not acked:
                print(f"FAIL: LBA {lba} timed out after 8 retries.")
                sock.sendto(build_ota_packet(2, 0, 0), dest)
                return 1
            if (idx + 1) % 50 == 0 or idx + 1 == len(sectors):
                dt = max(time.perf_counter() - t_start, 0.001)
                rate = (idx + 1) * SECTOR_SIZE / 1024.0 / dt
                print(f"  Progress: {idx + 1}/{len(sectors)} sectors ({rate:.1f} KB/s)")

        # 3. Verify every target sector, including skipped fill and delta sectors.
        if not verify_sectors(midi, sock, dest, image, "Final image"):
            sock.sendto(build_ota_packet(2, 0, 0), dest)
            return 1

        # 4. Finish: Soft-Reboot (cmd=3) or Clean Exit (cmd=2)
        end_cmd = 3 if args.reboot else 2
        want_ack = 0x7E if args.reboot else 0x7D
        confirmed = False
        for _ in range(4):
            midi.drain()
            sock.sendto(build_ota_packet(end_cmd, 0, 0), dest)
            if wait_sysex_ack(midi, 0x17, timeout_s=0.4) == want_ack:
                confirmed = True
                break

        if not confirmed:
            print("FAIL: S-760 did not confirm OTA exit/reboot; disk CRC passed, device state is unconfirmed.")
            return 1

        dt_total = time.perf_counter() - t_start
        print(f"SUCCESS: Flashed {len(sectors)} sectors and verified all {len(image)} in {dt_total:.2f}s"
              + (" and triggered soft-reboot!" if args.reboot else " and exited OTA cleanly!"))
        return 0
    finally:
        sock.close()
        midi.close()


if __name__ == "__main__":
    sys.exit(main())
