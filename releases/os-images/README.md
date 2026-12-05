# S-760 Clean-Room OS Disk Images

These bootable 1.44 MB HD floppy / Gotek disk images are clean-room open-source firmware built from scratch in this repository (containing no proprietary Roland ROM or OS 2.24 code).

| Image | Size (bytes) | SHA-256 | Description |
| :--- | ---: | :--- | :--- |
| S760NEXT.IMG | 1,474,560 | 114a1406108134d70edd4b64f2de705fb18703e1bbe45abd807bdfdfaea44684 | S-760 OS Next (clean-room replacement OS with CRT + 160x64 graphical LCD) |
| S760FX.IMG | 1,474,560 | d9145ac67d41db85887d151443c9401eab9badd93afd7913204b6dd596089c71 | S-760FX Real-Time Effects OS (clean-room live FX processor with CRT + 156x64 graphical LCD) |

## Rebuilding from Source

- **S-760 OS Next**: python os/build_os.py
- **S-760FX**: python compiler/s760_fx_build.py
