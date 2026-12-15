# OS Next hardware runbook: WiFi OTA push and SysEx test suite

Run every command from the repository root (`D:\S-760`) in a terminal on the PC that
has the MIDI and audio interfaces.

Only one program may use MIDI port 7 at a time. Close other tools, and other AI
sessions that drive the rig, before you start.

## 1. What must be set up first

| Item | Required state |
|---|---|
| S-760 | Running OS Next. The OTA trigger and every test depend on it. |
| MIDI | S-760 MIDI IN/OUT connected to MOTU MIDI Express XT **Port 7**. Windows shows it as `Port 7 on MXPXT`. |
| Device ID | The S-760 SysEx device ID is **17**. The scripts send requests to `0x10`, and OS Next replies with `0x11`. Thru keeps the original request byte. |
| Boot disk | A 10 MB Roland SCSI boot image on **SCSI ID 0**. OTA writes only LBA 4..1027 and 0x15AC..0x198B of it. |
| WiFi bridge | BlueSCSI `NE6.hda` (DaynaPORT) on **SCSI ID 6**. The PC and the BlueSCSI must be on the same LAN. |
| PC network | The PC has IPv4 `192.168.1.5` and the LAN is `192.168.1.0/24`. Change `--bind` and `--broadcast` if yours differs. |
| Audio | MOTU 16A ASIO device `MOTU Pro Audio v2`. Cabling: S-760 Output Pair 1 (Mix 1/2) to MOTU In 5+6. Pair 2 (Multi 3/4) to MOTU In 7+8. MOTU Out 5+6 to the S-760 audio inputs. |
| Python | `pip install numpy python-rtmidi sounddevice` |

BlueSCSI WiFi settings:

- Put the same WiFi SSID and password in the BlueSCSI configuration that already
  works on your card. I could not verify the exact `bluescsi.ini` key names from
  inside the repo.
- Gemini's working setup is the reference. If the OTA trigger returns an error
  of `0x70` or higher, the S-760 did not find a working DaynaPORT on SCSI ID 6.
  Check `NE6.hda` and the WiFi lines first.

Check the rig first. This lists ports and ASIO devices and does not touch the S-760:

```
python -m scripts.hw_os_next_test_suite --list
```

If your port or device names differ, pass `--midi-port "<substring>"` and
`--audio-device "<exact ASIO name>"` to every command below. A missing port or
device stops the script with exit code 2 and a message. It does not run partially.

## 2. Build the image

```
python os/build_os.py --output temp/work/os-next-new
```

The build writes a 1,474,560-byte floppy-layout image. The OTA script maps its
payload to the SCSI boot layout.

If the build stops with `startup near-data capacity exceeded`, the OS has run out
of near-data RAM. Reduce static data in the OS sources. No script option fixes it.

## 3. Push the image over WiFi

Normal full push, then reboot into the new image:

```
python scripts/s760_wifi_ota.py temp/work/os-next-new/S760NEXT.IMG --reboot
```

Delta push. Only sectors that differ from the previous image are written:

```
python scripts/s760_wifi_ota.py new.IMG --baseline previous.IMG --reboot
```

What the script does, in order:

1. It sends SysEx `DT1 40 07 0B`. The S-760 finds the DaynaPORT and answers `DT1 00 16 <id>`.
   An id of 1..6 means ready. An id of `0x70` or higher is an error.
2. **Baseline check** (only with `--baseline`). It reads back all 2016 boot sectors and compares
   a CRC. If the disk does not match the baseline, it stops **before writing anything**.
   Without `--baseline`, it makes one read-back probe first.
3. It sends each changed sector over UDP port 7600. The S-760 confirms each one with a SysEx ACK.
4. **Read-back check.** It reads back every one of the 2016 sectors and compares the CRC with
   the image. Any mismatch is a failure.
5. It sends the exit command (`--reboot` sends the soft-reboot command instead) and requires the
   S-760 to confirm it (`0x7D` for exit, `0x7E` for reboot).

Only `SUCCESS:` on the last line means the disk now matches the image and the S-760 confirmed the
exit or reboot. These lines mean the push failed:

- `FAIL: S-760 did not respond to OTA trigger`
- `FAIL: boot disk differs from --baseline`
- `FAIL: LBA ... timed out after 8 retries`
- `FAIL: ... did not confirm OTA exit/reboot`

The last one means the disk passed its CRC check but the device state is unknown.

Expect the read-back steps to be slow. Each sector read-back is one UDP packet plus one SysEx
reply, and a delta push reads all 2016 sectors twice. The sender waits up to 2.5 seconds per
read-back attempt and keeps delayed replies queued when it retries the same sector.

**One-time bootstrap.** The read-back needs OTA command 4 in the receiver that is running on the
S-760. A unit that still runs an older OS Next receiver does not answer it. That first push must
use a sender that matches the old receiver. After one successful push with the new receiver, use
the command above.

After the soft reboot the S-760 starts from SCSI ID 0. Wait for the OS Next screen before you run
the suite.

## 4. Run the hardware suite

```
python -m scripts.hw_os_next_test_suite
```

Useful options:

| Option | Effect |
|---|---|
| `--no-audio` | Runs T01..T08, T14..T16, T18, T20 and T21 over SysEx. Use it when the MOTU is not connected. |
| `--allow-load-item` | Lets T10 load disk item 0 into Wave RAM if no sample is loaded. This is RAM only. The sample stays loaded until the next reboot. |
| `--allow-record` | Lets T19 record one sample into Wave RAM. The recording stays loaded until the next reboot. |
| `--sample-slot N` | Uses a specific loaded Wave RAM slot for T10 through T13. The default is slot 0. |
| `--report path.json` | Where the JSON report goes. Default: `temp/work/hw-suite/os_next_hw_report.json`. |
| `--midi-port`, `--audio-device`, `--dev-id`, `--sample-rate` | Override rig defaults. |

Exit code 0 means no test failed. A SKIP does not fail the run. Exit code 1 means at least one
test failed. Exit code 2 means the rig was not available.

**Nothing permanent is written.** The suite never saves to EEPROM, floppy or SCSI, and never formats
or deletes. At the start it records the System block, Parts 1, 2 and 16, and the four EQ buses.
At the end, and after a failure, it restores them and reads each one back to check. It reports the
result as a final `RESTORE` row. If `RESTORE` is FAIL, the row lists what did not verify. Reboot the
S-760 to get back to a known state.

If the suite cannot read Part blocks 1, 2 and 16 at the start, T01 fails and no test changes
anything.

### What each test means

| Test | What it proves | Passes when |
|---|---|---|
| T01 | SysEx `RQ1 7F 00` full sync works. | Valid System block (22 bytes), parts and four EQ blocks arrive with good checksums. |
| T02 | SysEx guards. | A write is applied and not echoed back. A bad-checksum write is ignored. A broadcast-ID (`0x7F`) `0x40` command is ignored. A timed-out read counts as a failure. |
| T03 | The onboard service self-test (`40 07 06`, result at `00 15`). | The mask has bits 0, 2, 3 and 4. Bit 1 is the media bus. It is shown but not required, because no storage is legal. Bit 0 is always set by the firmware, so a mask of 1 alone fails. |
| T04 | MIDI receive and Thru work for short note messages. | Ten 3-byte note messages sent with Thru on are all echoed bit-exact. |
| T05 | System parameters write and read back. | Master tune (14-bit), master out, preamp, LCD contrast, digital booster and the three clock settings all read back what was written. |
| T06 | Part parameter blocks and MIDI CC. | Parts 2 and 16: TVF and the four SMT velocity values read back. Part 1: CC 74, 71, 70, 7 and 10 change the right parameters. |
| T07 | The four EQ buses. | Each bus reads back what was written. |
| T08 | Remote screen navigation (`40 00`). | Screens 0..5 each read back as written. |
| T09 | The analog path is alive and quiet. | All four inputs have a noise floor between -135 and -70 dBFS and a DC offset under 0.01. A floor of exactly zero fails, because it means a dead interface path. |
| T10 | Multi-out routing. | Bus 1/2 is heard on MOTU In 5+6 and at least 12 dB lower on In 7+8. Bus 3/4 is the reverse. The wanted pair must be above -50 dBFS. |
| T11 | Pan. | Hard-left and hard-right are both above -60 dBFS and at least 6 dB apart in the right direction. |
| T12 | TVF low-pass. | The 2-10 kHz energy drops by more than 3 dB with the filter on, and both takes are audible. |
| T13 | Digital booster. | The +6 dB step is 8 to 15 dB above the -6 dB step, and both are above -70 dBFS. |
| T14 | SMT selection. | Sixteen velocity probes select the expected sample layers. |
| T15 | MIDI CC mapping. | Controller writes read back as the documented parameters. |
| T16 | Two-way SysEx bulk transfer. | The original dump reads back byte-for-byte after changing parameters and writing it back. |
| T17 | SMT layers are audible as configured. | Swapping a loaded and an empty layer swaps the velocities that produce sound. |
| T18 | Six-value sample writes during redraw. | Every write reads back all six values. |
| T19 | EQ and booster persist across recording. | Both still change the analog output by the required amounts after recording. |
| T20 | MIDI receive service during the run. | The ISR reports zero gaps of a byte time or more, zero full-ring drops, and no UART error bit. |
| T21 | MIDI Thru during redraw. | Every write whose values read back correctly in T18 also echoes bit-exact. The T18 report preserves the sent and captured bytes. |
| RESTORE | The suite put everything back. | Every snapshot value reads back unchanged. |

T10..T13 need a Wave RAM sample that plays a sustained signal at its root note. Use a known
looped source and select its slot with `--sample-slot`. Loading item 0 is a quick check when a
disk is mounted, but its sound and duration depend on that disk. Each take stops any prior
voices and verifies the active voice count is zero before playing.

For the absolute dBFS checks, record the S-760 front-panel Volume setting and the MOTU input
gains. The Roland Volume knob controls Stereo Out 1 only, so samples can route and pan
correctly while that pair measures below the test floor. [Roland S-760 Owner's Manual, Level/Pitch](https://static.roland.com/assets/media/pdf/S-760_OM.pdf#page=137)

### Reading the report

`os_next_hw_report.json` holds `passed`, `failed` and `skipped` counts and a `results` list. Each
result has `test_id`, `name`, `status`, a one-line `detail` with the measured values, and `metrics`.
Start with the first FAIL.

If **T02, T04, T05, T06 and T07 fail in different ways on each run**, suspect MIDI input loss in the
firmware, not the individual features. Fix that first, then re-run.

## 5. Run the audio round-trip test

```
python -m scripts.hw_audio_roundtrip_test
```

It plays a 220 Hz sawtooth out of the MOTU, records it into Wave RAM on the S-760 (`DT1 40 07 0A`),
then plays it back and measures it. The script polls for the new slot while recording and
waveform processing finish, and isolates each note from the previous take's release.

Side effects: the recording stays in Wave RAM as a new sample slot until you reboot. It cannot be
removed over SysEx. The System block, Parts 1, 2 and 16 and the EQ are restored and checked as in
the suite. Exit code 1 means a check failed or the restore did not verify.

Every check prints PASS or FAIL with the measured value. The report is
`temp/work/hw-suite/roundtrip/roundtrip_report.json`, plus WAV captures in the same folder.

| Group | Checks |
|---|---|
| RT0 | The recording added a sample slot and its info could be read. |
| RT1 | Pitch. The root, fifth and octave are audible and within 50 cents of 220, 329.6 and 440 Hz. |
| RT2 | TVF sweep. The low-pass settings 60, 30 and 15 cut the 2.5-10 kHz energy by at least 3, 6 and 10 dB below bypass. The high-pass and band-pass takes are printed but not judged. |
| RT3 | Routing. Bus 1/2 goes to In 5+6 and Bus 3/4 to In 7+8, with at least 12 dB separation. |
| RT4 | Pan. Hard-left, center and hard-right are balanced as expected. |
| RT5 | EQ on bus 3/4. Low and high shelf cut and boost each move the band by at least 3 dB. |
| RT6 | Booster. The steps -6, 0, +6 and +12 dB rise by 2 to 9 dB each, and the total span is 12 to 24 dB. |

## 6. The fix loop

1. Run the suite. Note the first FAIL.
2. Fix the OS source and build (section 2).
3. Push with `--baseline <last pushed image> --reboot` (section 3).
4. Wait for the S-760 to boot, then run the suite again.

Do not skip the read-back check. A push that fails part way would otherwise leave an unbootable disk.
If a push fails after writing started, the boot disk may be half-written. Run the push again with the
full image and no `--baseline`. If the S-760 no longer boots, copy the image to the BlueSCSI card
by hand.

## Verified rig run

On 2026-12-10, the rig above booted OS Next image
`c90bb258dd59471fc8eee25fcbc4fca4a3d80dc57b820e41edd2010481ff7795` after an
OTA delta write of 236 sectors, CRC read-back of all 2016 boot sectors, and
the soft-reboot acknowledgement. The audio round-trip passed 23 of 23 checks.
The full suite with `--sample-slot 0 --allow-record` passed all 22 checks,
including settings restore. T20 measured no late entries or ring drops and a
maximum reported gap of 288 µs. All 24 writes verified by T18 echoed bit-exact.

An additional MIDI probe switched from Browser to Patch, requested Mixer
220 ms later, and sent bursts of 20, 30 or 50 note-offs 16 ms after that. Each
burst ran with Thru off and on. The unit selected Mixer and reported zero late
entries and ring drops in all six cases. The three Thru runs returned every
note-off in order. A final read-only OTA probe verified four sectors with the
maintained sender and confirmed a clean exit.
