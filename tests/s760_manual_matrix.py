"""Canonical 24-point Roland S-760 Owner's Manual (S-760_OM.pdf) UI coverage matrix.
Shared 1:1 by test_original_os_manual_ui_coverage.py (S760224.IMG in MAME) and
test_os_next_manual_ui_coverage.py (S760NEXT.IMG in MAME), plus OS Next manual audit.
"""

MANUAL_COVERAGE_CASES = [
    ("OM-01", "Ch.1 (1-2) Boot, Controller Mode & CRT/LCD Output", "os-next/README.md"),
    ("OM-02", "Ch.3 (3-2) Performance Play: Parts 1-8, Level, Pan, Out", "os-next/02-performance-and-eq.md"),
    ("OM-03", "Ch.3 (3-4, 3-100) Performance 4-Bus Semi-Parametric EQ & MIDI EQ", "os-next/02-performance-and-eq.md"),
    ("OM-04", "Ch.3 (3-5) MIDI Filter Display (Prog/Bend/Mod/AT/Hold/Vol)", "os-next/02-performance-and-eq.md"),
    ("OM-05", "Ch.3 (3-7) Module Monitor & Live MIDI Monitor", "os-next/05-mixer-and-system-utilities.md"),
    ("OM-06", "Ch.3 (3-8..3-11, 6-2) Quick Load, Quick Edit & Setlists", "os-next/02-performance-and-eq.md"),
    ("OM-07", "Ch.3 (3-10, 3-21, 3-41) Performance/Patch/Partial Quick Sampling", "os-next/README.md"),
    ("OM-08", "Ch.3 (3-13, 3-18) Patch Common & Control (Key Assign, Tune, Bend)", "os-next/03-patch-and-partial-editing.md"),
    ("OM-09", "Ch.3 (3-16, 6-21, 6-24) Patch Key/Velocity Splits & Crossfade", "os-next/03-patch-and-partial-editing.md"),
    ("OM-10", "Ch.3 (3-24, 6-15) Partial 4-Layer SMT (Sample Mix Table)", "os-next/03-patch-and-partial-editing.md"),
    ("OM-11", "Ch.3 (3-28) Partial TVF (LPF/BPF/HPF/OFF, Cutoff, Reso, Env)", "os-next/03-patch-and-partial-editing.md"),
    ("OM-12", "Ch.3 (3-34) Partial TVA (ADSR Envelope & Velocity Sensitivity)", "os-next/03-patch-and-partial-editing.md"),
    ("OM-13", "Ch.3 (3-39) Partial LFO (Waveform, Rate, Pitch/TVF/TVA Depths)", "os-next/03-patch-and-partial-editing.md"),
    ("OM-14", "Ch.3 (3-42..3-47) Sample Mode: ADC Stereo Sampling Execute/Stop", "os-next/04-sample-recording-and-dsp.md"),
    ("OM-15", "Ch.3 (3-48..3-50, 3-68) Sample Loop, Smoothing & Crossfade", "os-next/04-sample-recording-and-dsp.md"),
    ("OM-16", "Ch.3 (3-50, 3-57, 3-66) Auto Truncate, Normalize & Wave Graph", "os-next/04-sample-recording-and-dsp.md"),
    ("OM-17", "Ch.3 (3-51..3-56) Time Stretch, Digital Filter, Compress/Expand, Rate & Bit Convert", "os-next/04-sample-recording-and-dsp.md"),
    ("OM-18", "Ch.3 (3-58..3-64) Cut/Splice, Area Erase, Insert, Combine, Reverse & Mixing", "os-next/04-sample-recording-and-dsp.md"),
    ("OM-19", "Ch.3 (3-70, 3-88) Disk Mode: Load & Convert Load (Roland/Akai/WAV)", "os-next/01-disk-browser-and-media.md"),
    ("OM-20", "Ch.3 (3-72..3-86, 3-104) Disk Save/Copy/Delete/Utility, Save System & Optimize/Defrag", "os-next/05-mixer-and-system-utilities.md"),
    ("OM-21", "Ch.3 (3-91..3-95, 3-103) System Parameter, SCSI Scan & Volume ID", "os-next/05-mixer-and-system-utilities.md"),
    ("OM-22", "Ch.3 (3-96..3-99, 6-6..6-13) MIDI Control, CC Learn & System/Volume/Sample Dump", "os-next/05-mixer-and-system-utilities.md"),
    ("OM-23", "Ch.5 (5-2..5-15, 6-26) Command/List Displays, Drive Scan, Stereo/Mono & Preview", "os-next/01-disk-browser-and-media.md"),
    ("OM-24", "Ch.1/Service: Mark/Jump Bookmarks, MIDI Panic & Service Self-Test", "os-next/05-mixer-and-system-utilities.md"),
    ("OM-25", "Ch.2 (2-2..2-5) Sound Data Compatibility (S-770/750/SP-700, 32MB RAM, Rates)", "os-next/01-disk-browser-and-media.md"),
    ("OM-26", "Ch.4 (4-2..4-10) Output Assignments (4 Stereo Buses), Pan, Level & Pitch", "os-next/02-performance-and-eq.md"),
    ("OM-27", "Ch.7 (7-2..7-26) Appendices: SCSI Chain, Troubleshooting, Error Codes & MIDI Chart", "os-next/06-original-manual-parity-matrix.md"),
]
