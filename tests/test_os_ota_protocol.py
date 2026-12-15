"""Offline, byte-level checks for the WiFi OTA sender and receiver."""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import MagicMock, patch


ROOT = Path(__file__).resolve().parents[1]


def load_sender():
    # The protocol functions do not need the Windows MIDI/ASIO dependencies.
    stub = types.ModuleType("scripts.hw_os_next_test_suite")
    stub.S760MidiRig = object
    def parse_dt1(msg):
        if len(msg) < 10 or msg[:2] != [0xF0, 0x41] or msg[3:5] != [0x57, 0x12] or msg[-1] != 0xF7:
            return None
        body = msg[5:-2]
        return {"ah": body[0], "al": body[1], "data": body[2:],
                "checksum_ok": ((sum(body) + msg[-2]) & 0x7F) == 0}
    stub.parse_dt1 = parse_dt1
    spec = importlib.util.spec_from_file_location("s760_ota_protocol_under_test", ROOT / "scripts/s760_wifi_ota.py")
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"scripts.hw_os_next_test_suite": stub}):
        spec.loader.exec_module(module)
    return module


C_HARNESS = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
#include "os_ota.c"

uint16_t os_cd_scratch_words[1024];
static uint8_t packet[522], tx[700];
static unsigned tx_len, sent;
static int disk_error, short_udp, wrong_port_flood;

void __s760_soft_reboot(void) { puts("REBOOT"); }
int os_engine_emit_sysex_param(os_engine_ctx *eng, uint8_t ah, uint8_t al, uint8_t val) {
    (void)eng; (void)ah;
    printf("ACK %u %u\n", (unsigned)al, (unsigned)val);
    return S760_OK;
}
static int capture(void *user, uint8_t b) {
    (void)user;
    if (tx_len < sizeof(tx)) tx[tx_len++] = b;
    return S760_OK;
}
int s760_scsi_block(s760_media handle, unsigned write, unsigned target, uint32_t lba,
                    void *buffer, unsigned bytes, unsigned ticks) {
    (void)handle; (void)bytes; (void)ticks;
    printf("BLOCK %u %u %u\n", write, target, (unsigned)lba);
    if (disk_error) return 61; /* formerly collided with 0x7D */
    if (!write) memset(buffer, 0xA5, 512);
    return S760_OK;
}
int s760_scsi_raw(s760_media handle, unsigned write, unsigned target, const uint8_t *cdb,
                  unsigned cdb_size, void *buffer, unsigned bytes, unsigned ticks,
                  unsigned *actual_bytes) {
    (void)handle; (void)write; (void)target; (void)cdb_size; (void)bytes; (void)ticks;
    if (cdb[0] == 0x09) {
        if (actual_bytes) *actual_bytes = 18;
        return S760_OK;
    }
    if (cdb[0] == 0x0E) return S760_OK;
    if (cdb[0] != 0x08 || (sent++ && !wrong_port_flood)) return S760_IO;
    uint8_t *rx = buffer;
    const unsigned flen = 14 + 20 + 8 + 522;
    memset(rx, 0, 6 + flen);
    rx[0] = (uint8_t)(flen >> 8); rx[1] = (uint8_t)flen;
    uint8_t *eth = rx + 6, *ip = eth + 14, *udp = ip + 20;
    eth[12] = 0x08; eth[13] = 0x00;
    ip[0] = 0x45; ip[9] = 17;
    ip[2] = (uint8_t)((flen - 14) >> 8); ip[3] = (uint8_t)(flen - 14);
    udp[2] = 0x1D; udp[3] = wrong_port_flood ? 0xB1 : 0xB0; /* port 7600 */
    unsigned udp_len = short_udp ? 20 : 530;
    udp[4] = (uint8_t)(udp_len >> 8); udp[5] = (uint8_t)udp_len;
    memcpy(udp + 8, packet, 522);
    if (actual_bytes) *actual_bytes = 6 + flen;
    return S760_OK;
}
int main(int argc, char **argv) {
    if (argc < 2) return 2;
    if (!strcmp(argv[1], "crc")) {
        uint8_t hdr[4] = {1, 31, 0xAC, 0x15}, sec[512];
        for (unsigned i = 0; i < 512; ++i) sec[i] = (uint8_t)i;
        printf("CRC %04X\n", ota_crc16(hdr, sec));
        return 0;
    }
#ifdef _WIN32
    if (_setmode(_fileno(stdin), _O_BINARY) == -1) return 3;
#endif
    if (fread(packet, 1, 522, stdin) != 522) return 3;
    if (argc > 2 && !strcmp(argv[2], "disk_error")) disk_error = 1;
    if (argc > 2 && !strcmp(argv[2], "short_udp")) short_udp = 1;
    if (argc > 2 && !strcmp(argv[2], "wrong_port_flood")) wrong_port_flood = 1;
    os_storage_ctx st = {0};
    os_engine_ctx eng = {0};
    st.media_open = 1; st.media = 1;
    eng.midi_tx = capture; eng.sysex_device_id = 17;
    os_ota_run(&st, &eng);
    if (tx_len) {
        printf("TX ");
        for (unsigned i = 0; i < tx_len; ++i) printf("%02X", tx[i]);
        putchar('\n');
    }
    return 0;
}
'''


class OtaProtocolTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = None
        if os.name == "nt":
            from tests.c_line_coverage import get_msvc_env

            env = get_msvc_env()
            if env is None:
                raise unittest.SkipTest("MSVC cl.exe not found")
        cls.sender = load_sender()
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        work = Path(cls.temp.name)
        source = work / "ota_harness.c"
        cls.binary = work / ("ota_harness.exe" if env else "ota_harness")
        source.write_text(C_HARNESS)
        if env:
            sdk = work / "include"
            shutil.copytree(ROOT / "compiler/sysroot/include/s760", sdk / "s760")
            command = [
                "cl", "/nologo", "/std:c11", "/Od", f"/I{ROOT / 'os/src'}",
                f"/I{ROOT / 'os/include'}", f"/I{sdk}", str(source), f"/Fe:{cls.binary}",
            ]
        else:
            command = [
                "cc", "-std=c11", "-O0", "-I", str(ROOT / "os/src"),
                "-I", str(ROOT / "os/include"), "-idirafter", str(ROOT / "compiler/sysroot/include"),
                str(source), "-o", str(cls.binary),
            ]
        built = subprocess.run(command, cwd=work, env=env, capture_output=True, text=True)
        if built.returncode:
            raise RuntimeError(built.stdout + built.stderr)

    def run_c(self, packet=None, mode=None):
        args = [str(self.binary), "crc" if packet is None else "packet"]
        if mode:
            args.append(mode)
        return subprocess.run(args, input=packet, capture_output=True, check=True, timeout=3).stdout.decode()

    def test_crc_and_packet_bytes_match_c(self):
        sec = bytes(i & 0xFF for i in range(512))
        packet = self.sender.build_ota_packet(1, 31, 0x15AC, sec)
        self.assertEqual(len(packet), 522)
        self.assertEqual(packet[:8], b"S760" + struct.pack("<BBH", 1, 31, 0x15AC))
        self.assertEqual(packet[-512:], sec)
        crc = int(self.run_c().strip().split()[1], 16)
        self.assertEqual(crc, self.sender.crc16_modbus(packet[4:8] + sec))
        self.assertEqual(packet[8:10], struct.pack("<H", crc))

    def test_mapping_and_delta(self):
        raw = bytearray(self.sender.IMG_SIZE)
        raw[0x4800:0x4A00] = b"A" * 512
        raw[0x4800 + 1023 * 512:0x4800 + 1024 * 512] = b"B" * 512
        raw[0x4800 + 1024 * 512:0x4800 + 1025 * 512] = b"C" * 512
        image = self.sender.boot_sectors(bytes(raw))
        self.assertEqual(len(image), 2016)
        self.assertEqual([image[i][0] for i in (0, 1023, 1024, 2015)],
                         [4, 1027, 0x15AC, 0x198B])
        self.assertEqual([image[i][1][:1] for i in (0, 1023, 1024)], [b"A", b"B", b"C"])
        base = [(lba, b"\x00" * 512) for lba, _ in image]
        self.assertEqual([lba for lba, _ in self.sender.changed_sectors(image, base)],
                         [4, 1027, 0x15AC])

    def test_reply_codes_and_readback_crc(self):
        sender = self.sender
        blank = b"\x00" * 512
        cases = [
            (sender.build_ota_packet(1, 5, 20480, blank), None, "ACK 23 64"),
            (sender.build_ota_packet(1, 5, 4, blank)[:8] + b"\x00\x00" + blank, None, "ACK 23 65"),
            (sender.build_ota_packet(1, 5, 4, blank), "disk_error", "ACK 23 66"),
            (sender.build_ota_packet(4, 5, 4), "disk_error", "ACK 23 67"),
            (sender.build_ota_packet(2, 0, 0), None, "ACK 23 125"),
            (sender.build_ota_packet(3, 0, 0), None, "ACK 23 126"),
        ]
        for packet, mode, expected in cases:
            with self.subTest(expected=expected):
                self.assertIn(expected, self.run_c(packet, mode))
        short = self.run_c(sender.build_ota_packet(1, 5, 4, blank), "short_udp")
        self.assertNotIn("ACK 23", short)
        flood = self.run_c(sender.build_ota_packet(1, 5, 4, blank), "wrong_port_flood")
        self.assertNotIn("ACK 23", flood)

        seq, lba = 7, 0x15AC
        out = self.run_c(sender.build_ota_packet(4, seq, lba))
        frame_hex = out.split("TX ", 1)[1].splitlines()[0]
        frame = bytes.fromhex(frame_hex)
        expected = sender.crc16_modbus(struct.pack("<BBH", 4, seq, lba) + b"\xA5" * 512)
        self.assertEqual(frame[:8], bytes([0xF0, 0x41, 17, 0x57, 0x12, 0, 0x18, seq]))
        self.assertEqual(frame[8:11], bytes([expected & 0x7F, (expected >> 7) & 0x7F, expected >> 14]))
        self.assertEqual(frame[-2], (128 - (sum(frame[5:-2]) & 0x7F)) & 0x7F)
        self.assertEqual(frame[-1], 0xF7)

    def test_sample_target_read_backup_write_and_crc_are_bounded(self):
        sender = self.sender
        seq, lba = 9, 17
        out = self.run_c(sender.build_ota_packet(5, seq, lba))
        self.assertIn("BLOCK 0 1 17", out)
        frame = bytes.fromhex(out.split("TX ", 1)[1].splitlines()[0])
        self.assertEqual(frame[:8], bytes([0xF0, 0x41, 17, 0x57, 0x12, 0, 0x1A, seq]))
        self.assertEqual(frame[-1], 0xF7)
        self.assertEqual(frame[-2], (128 - (sum(frame[5:-2]) & 0x7F)) & 0x7F)
        decoded = bytearray()
        for off in range(11, len(frame) - 2, 8):
            group = frame[off:off + 8]
            decoded.extend((v | (((group[0] >> i) & 1) << 7)) for i, v in enumerate(group[1:]))
        self.assertEqual(bytes(decoded[:512]), b"\xA5" * 512)
        self.assertEqual(sender.parse_sample_sector_frame(list(frame), seq, lba), b"\xA5" * 512)
        expected = sender.crc16_modbus(struct.pack("<BBH", 5, seq, lba) + b"\xA5" * 512)
        self.assertEqual(frame[8:11], bytes([expected & 0x7F, (expected >> 7) & 0x7F, expected >> 14]))

        out = self.run_c(sender.build_ota_packet(6, seq, lba, b"Z" * 512))
        self.assertIn("BLOCK 1 1 17", out)
        self.assertIn("ACK 23 9", out)
        self.assertNotIn("BLOCK 1 0", out)
        out = self.run_c(sender.build_ota_packet(7, seq, lba))
        self.assertIn("BLOCK 0 1 17", out)
        self.assertIn("TX F041", out)
        for cmd in (5, 6, 7):
            out = self.run_c(sender.build_ota_packet(cmd, seq, 1440, b"Z" * 512))
            self.assertIn("ACK 23 64", out)
            self.assertNotIn("BLOCK", out)

    def test_baseline_mismatch_stops_before_write(self):
        sender = self.sender
        image = Path(self.temp.name) / "new.img"
        baseline = Path(self.temp.name) / "old.img"
        image.write_bytes(b"\x00" * sender.IMG_SIZE)
        baseline.write_bytes(b"\x00" * sender.IMG_SIZE)
        rig = MagicMock()
        sock = MagicMock()
        with (patch.object(sender, "S760MidiRig", return_value=rig),
              patch.object(sender.socket, "socket", return_value=sock),
              patch.object(sender, "wait_sysex_ack", return_value=6),
              patch.object(sender, "verify_sectors", return_value=False) as verify,
              patch.object(sys, "argv", ["s760_wifi_ota.py", str(image), "--baseline", str(baseline), "--bind", ""])):
            self.assertEqual(sender.main(), 1)
        self.assertEqual(verify.call_count, 1)
        self.assertEqual(verify.call_args.args[4], "Baseline")
        self.assertEqual(len(verify.call_args.args[3]), 2016)
        self.assertTrue(all(call.args[0][4] == 2 for call in sock.sendto.call_args_list))
        rig.close.assert_called_once()
        sock.close.assert_called_once()

    def test_missing_final_ack_is_failure(self):
        sender = self.sender
        image = Path(self.temp.name) / "new.img"
        image.write_bytes(b"\x00" * sender.IMG_SIZE)
        rig = MagicMock()
        sock = MagicMock()
        with (patch.object(sender, "S760MidiRig", return_value=rig),
              patch.object(sender.socket, "socket", return_value=sock),
              patch.object(sender, "wait_sysex_ack", side_effect=[6, None, None, None, None]),
              patch.object(sender, "verify_sectors", return_value=True) as verify,
              patch.object(sys, "argv", ["s760_wifi_ota.py", str(image), "--baseline", str(image), "--bind", ""])):
            self.assertEqual(sender.main(), 1)
        self.assertEqual(verify.call_count, 2)
        self.assertEqual([call.args[4] for call in verify.call_args_list], ["Baseline", "Final image"])
        self.assertEqual(len(sock.sendto.call_args_list), 4)
        self.assertTrue(all(call.args[0][4] == 2 for call in sock.sendto.call_args_list))

    def test_full_push_requires_working_readback_before_write(self):
        sender = self.sender
        image = Path(self.temp.name) / "new.img"
        image.write_bytes(b"\x00" * sender.IMG_SIZE)
        rig = MagicMock()
        sock = MagicMock()
        with (patch.object(sender, "S760MidiRig", return_value=rig),
              patch.object(sender.socket, "socket", return_value=sock),
              patch.object(sender, "wait_sysex_ack", return_value=6),
              patch.object(sender, "wait_read_crc", return_value=None),
              patch.object(sys, "argv", ["s760_wifi_ota.py", str(image), "--bind", ""])):
            self.assertEqual(sender.main(), 1)
        self.assertEqual([call.args[0][4] for call in sock.sendto.call_args_list], [4, 4, 4, 4, 2])

    def test_readback_checks_command_lba_and_disk_crc(self):
        sender = self.sender
        midi = MagicMock()
        sock = MagicMock()
        lba, sector = 0x15AC, b"\xA5" * 512
        expected = sender.crc16_modbus(struct.pack("<BBH", 4, 0, lba) + sector)
        with patch.object(sender, "wait_read_crc", return_value=expected):
            self.assertTrue(sender.verify_sectors(midi, sock, ("127.0.0.1", 7600),
                                                  [(lba, sector)], "Test"))
        packet = sock.sendto.call_args.args[0]
        self.assertEqual(packet[:8], b"S760" + struct.pack("<BBH", 4, 0, lba))
        self.assertEqual(packet[-512:], b"\x00" * 512)

    def test_confirmed_finish_succeeds(self):
        sender = self.sender
        image = Path(self.temp.name) / "new.img"
        image.write_bytes(b"\x00" * sender.IMG_SIZE)
        rig = MagicMock()
        sock = MagicMock()
        with (patch.object(sender, "S760MidiRig", return_value=rig),
              patch.object(sender.socket, "socket", return_value=sock),
              patch.object(sender, "wait_sysex_ack", side_effect=[6, 126]),
              patch.object(sender, "verify_sectors", return_value=True),
              patch.object(sys, "argv", ["s760_wifi_ota.py", str(image), "--baseline", str(image),
                                         "--bind", "", "--reboot"])):
            self.assertEqual(sender.main(), 0)
        self.assertEqual(sock.sendto.call_args.args[0][4], 3)

    def test_direct_script_invocation_reaches_help(self):
        # Keep this independent of the Windows-only MIDI and ASIO libraries.
        for module in ("numpy", "rtmidi", "sounddevice"):
            (Path(self.temp.name) / f"{module}.py").write_text("\n")
        env = os.environ.copy()
        env["PYTHONPATH"] = self.temp.name
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/s760_wifi_ota.py"), "--help"],
            capture_output=True, text=True, env=env, timeout=3,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--baseline", result.stdout)


if __name__ == "__main__":
    unittest.main()
