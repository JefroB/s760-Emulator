# Chapter 1 — Installation and Persistent Configuration

[Back to VST3 Plugin Manual Index](README.md) | [Next: Chapter 2 — DAW Workflow and Diagnostics](02-daw-workflow-and-diagnostics.md)

---

## 1. Configure Persistent Runtime Paths

The Windows VST3 plugin reads firmware and runtime paths from `%LOCALAPPDATA%\S760\plugin-settings.json`. It never bundles or downloads Roland firmware files.

### Setup Procedure

1. Build the native MAME runtime, `Roland_S760.vst3`, and `google-ui/dist`.
2. Open PowerShell in `D:\S-760`.
3. Run `configure_vst3.py` with your absolute firmware paths:

```powershell
python scripts/configure_vst3.py --root D:/S-760 --state-root D:/S760-sessions --boot-rom D:/S-760/roms/BOOT/Roland_S-760_v1.11.BIN --system-disk D:/S-760/roms/OS/S760224.IMG
```

4. Validate the saved JSON file:

```powershell
python scripts/configure_vst3.py --check
```

5. Copy `build\Release\Roland_S760.vst3` into `C:\Program Files\Common Files\VST3\`.
6. Open your DAW and scan your VST3 plugin directory.

---

## 2. Settings File Format and Environment Overrides

The settings file `%LOCALAPPDATA%\S760\plugin-settings.json` uses this schema:

```json
{
  "version": 1,
  "root": "D:/S-760",
  "stateRoot": "D:/S760-sessions",
  "bootRom": "D:/S-760/roms/BOOT/Roland_S-760_v1.11.BIN",
  "systemDisk": "D:/S-760/roms/OS/S760224.IMG"
}
```

### Environment Variable Overrides

| Variable | Function |
| :--- | :--- |
| `S760_PLUGIN_CONFIG` | Absolute path to a custom JSON settings file. |
| `S760_NATIVE_ROOT` | Overrides the `root` installation path. |
| `S760_NATIVE_STATE_ROOT` | Overrides the `stateRoot` session folder. |
| `S760_BOOT_ROM` | Overrides the 32 KB IC15 boot ROM path. |
| `S760_SYSTEM_DISK` | Overrides the 1.44 MB OS disk path (`S760224.IMG`, `S760NEXT.IMG`, or `S760FX.IMG`). |

Each plugin instance allocates its own isolated folder under `stateRoot`. You can run multiple independent S-760 instances in the same DAW project.
