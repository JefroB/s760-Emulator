# Chapter 3 — 16 MHz Hardware Optimization and Qualification

[Previous: Chapter 2 — Build Commands and BSP API](02-building-and-bsp-api.md) | [Index](README.md)

---

## 1. 16 MHz Performance Engineering Rules

The physical S80C196KB CPU runs at 16,000,000 Hz. Follow these rules to keep custom software fast on physical hardware:

1. **Avoid Runtime Division in Loops:** Replace `/ 6`, `% 6`, `/ 127`, and `/ 32767` with lookup tables or bit shifts (`>> 3`, `>> 7`, `>> 15`).
2. **Cache Dirty Bands:** Hash 8-scanline LCD bands and CRT rows so idle frames do zero bus writes.
3. **Inline Hot Pixel Helpers:** Mark per-cell packers `static inline` to eliminate thousands of banked calls per frame.
4. **Cull Off-Band Scanlines:** Skip drawing widgets whose vertical range falls outside the active scanline band.
5. **Pace UI Refreshes:** Run audio/MIDI ticks at 250 Hz. Pace CRT redraws to 30 Hz and LCD redraws to 15 Hz.

### Measured 16 MHz Speedups (Native MAME, `clock_hz = 16,000,000`)

| Target Image | Metric | Before Optimization | After Optimization |
| :--- | :--- | ---: | ---: |
| `S760FX.IMG` | Full 320x200 pixel chrome redraw | `2,502.66 ms` | `738.05 ms` (3.39x faster) |
| `S760FX.IMG` | Live meter/scope update | Continuous 125 Hz stall | `111.65 ms` (0 idle writes) |
| `S760NEXT.IMG` | Full-screen `MODE` switch redraw | `2,353.00 ms` | `886.70 ms` (2.65x faster) |

---

## 2. Qualification and Automated Test Suites

Run these verification commands from `D:\S-760`:

1. Check toolchain qualification readiness:

```powershell
python -m compiler.s760_qualify_toolchain --require cxx17
```

2. Run compiler and banking regression tests:

```powershell
python -m pytest tests/test_complete_mcs96_coverage.py tests/test_toolchain_layout.py tests/toolchain/test_qualification.py -q
```

3. Run 16 MHz emulated-hardware speed benchmarks and Panel-Only graphical LCD verification:

```powershell
pytest tests/test_os_hardware_speed.py tests/test_os_graphical_lcd.py -s -q
```
