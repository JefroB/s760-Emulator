# S-760 Clean-Room Firmware & OS Images

These clean-room open-source firmware binaries are built from scratch in this repository (containing no proprietary Roland ROM or OS 2.24 code).

| Image | Size (bytes) | SHA-256 | Description |
| :--- | ---: | :--- | :--- |
| S760BOOT.BIN | 32,768 | 961cac1437f1ce69cf28f0e7740eb4429146d4611e900d71c05c82ffcff9866d | Clean-room IC15 32 KB EPROM Boot ROM (AM27C256, CRT + 160x64 LCD, FDD + SCSI boot, Setup Menu & 1008 KB RAM diag) |
| S760NEXT.IMG | 1,474,560 | a8bb4a8a7c644c35bf824935657424b00d77eaf3737957ecda3d93934b7d7a39 | S-760 OS Next (clean-room replacement OS with CRT + 160x64 graphical LCD) |
| S760FX.IMG | 1,474,560 | bd4e2f2af1cc7287fc09591647b4ddb766a1869e8a470d811e4e19cde63db561 | S-760FX Real-Time Effects OS (clean-room live FX processor with CRT + 160x64 graphical LCD) |

## Rebuilding from Source

- **IC15 Boot ROM**: `python bootrom/build_bootrom.py`
- **S-760 OS Next**: `python os/build_os.py`
- **S-760FX**: `python -m compiler.s760_fx_build`
