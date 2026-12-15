#!/usr/bin/env python3
"""Host-side before/after comparison of the OS Next sample waveform overview (#442).

Run:  python -I docs/investigations/waveform-442/render_comparison.py

Models, in pure numpy/PIL (no firmware code is touched):

  CURRENT   os_editor_build_waveform + draw_sample_body (CRT) / os_lcd (LCD)
            144 columns, only the FIRST 16 frames of each column, 6-bit (>>10) min/max,
            CRT: 1-px vline at x=16+2c (comb), amplitude +-32 px, no peak scaling
            LCD: 144 columns at x=8+i, y = 25 - v*11/32 (second reduction of the 6-bit value)
  PROPOSED  16 frames spread evenly over the whole column (same read budget),
            16-bit min/max, one conversion to pixels scaled to the sample's own peak,
            CRT: 288 filled columns (1 px each, joined to the previous column),
            LCD: 144 columns, single conversion (v*11/peak), joined.
  REFERENCE exact min/max over every frame of the column (what a perfect overview shows).

Output: PNGs in the same directory as this script, plus metrics.txt.
Colours are approximations (the CRT palette index values are not rendered here).
"""
import glob
import os
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
REC = os.path.join(ROOT, "tests", "hardware_recordings")

BG, CARD_BORDER, GRID, ACCENT = (16, 20, 28), (90, 100, 120), (60, 66, 80), (80, 200, 255)
LCD_BG, LCD_FG = (176, 196, 150), (30, 40, 26)
SCALE_CRT, SCALE_LCD = 3, 6


def load_wav(path):
    with wave.open(path) as w:
        n, sw, raw = w.getnframes(), w.getsampwidth(), None
        raw = w.readframes(n)
        rate = w.getframerate()
    if sw == 2:
        a = np.frombuffer(raw, "<i2").astype(np.int32)
    elif sw == 3:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
        a = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        a = np.where(a >= 1 << 23, a - (1 << 24), a) >> 8
    else:
        raise ValueError(sw)
    return a, rate


def quiet_window(a, rate, seconds=10):
    """Window of `seconds` centred on the loudest frame (a real, quiet hardware capture)."""
    n = int(rate * seconds)
    c = int(np.argmax(np.abs(a)))
    s = max(0, min(len(a) - n, c - n // 2))
    return a[s:s + n]


def cases():
    out = []
    a, r = load_wav(os.path.join(REC, "input_tones", "03_log_sweep_20hz_22khz.wav"))
    out.append(("loud_sweep", "LOUD: log sweep 20 Hz-22 kHz (peak 23197, 10 s)", a))
    a, r = load_wav(os.path.join(REC, "input_tones", "04_dirac_impulse.wav"))
    out.append(("transient_impulse", "TRANSIENT: single impulse (peak 31128, 1 s)", a))
    f = sorted(glob.glob(os.path.join(REC, "1-Audio 0001 [[]2026-10-16 060855].wav")))[0]
    a, r = load_wav(f)
    a = quiet_window(a, r, 10)
    out.append(("quiet_recording", "QUIET: hardware capture window (peak %d = %.0f dBFS, 10 s)"
                % (np.abs(a).max(), 20 * np.log10(max(1, np.abs(a).max()) / 32768)), a))
    return out


def columns(a, ncols, mode):
    """Return (mn, mx) int arrays (16-bit domain) per column. mode: first16|spread16|exact."""
    total = len(a)
    mn = np.zeros(ncols, np.int32)
    mx = np.zeros(ncols, np.int32)
    for c in range(ncols):
        f0 = c * total // ncols
        f1 = max((c + 1) * total // ncols, f0 + 1)
        span = f1 - f0
        if mode == "exact":
            seg = a[f0:f1]
        elif mode == "first16":
            seg = a[f0:f0 + min(span, 16)]
        else:  # spread16: same 16-read budget, evenly strided across the column
            k = min(span, 16)
            idx = f0 + (np.arange(k) * span) // k
            seg = a[idx]
        mn[c], mx[c] = seg.min(), seg.max()
    return mn, mx


def to_6bit(v):
    return (v >> 10)  # firmware: (int8_t)(mn >> 10), arithmetic shift


def join(y_hi, y_lo):
    """Extend each column so it touches the previous column's range (no vertical gaps)."""
    y_hi, y_lo = y_hi.copy(), y_lo.copy()
    for c in range(1, len(y_hi)):
        if y_lo[c - 1] < y_hi[c]:
            y_hi[c] = y_lo[c - 1]
        elif y_hi[c - 1] > y_lo[c]:
            y_lo[c] = y_hi[c - 1]
    return y_hi, y_lo


# ---------------------------------------------------------------- CRT (296x72 card)
def crt_card():
    img = Image.new("RGB", (296, 72), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 295, 71], outline=CARD_BORDER)
    d.line([4, 36, 291, 36], fill=GRID)  # os_gfx_hline(16,84,288) -> card y = 84-48
    return img, d


def crt_current(a):
    img, d = crt_card()
    mn, mx = columns(a, 144, "first16")
    for c in range(144):
        y_hi = 84 - int(to_6bit(mx[c]))
        y_lo = 84 - int(to_6bit(mn[c]))
        y_hi = max(y_hi, 52)
        y_lo = min(y_lo, 116)
        y_lo = max(y_lo, y_hi)
        x = 16 + c * 2 - 12
        d.line([x, y_hi - 48, x, y_lo - 48], fill=ACCENT)
    return img


def crt_proposed(a, mode="spread16"):
    img, d = crt_card()
    mn, mx = columns(a, 288, mode)
    peak = max(1, int(max(abs(mn).max(), abs(mx).max())))
    y_hi = 84 - np.round(mx.astype(np.float64) * 32 / peak).astype(int)
    y_lo = 84 - np.round(mn.astype(np.float64) * 32 / peak).astype(int)
    y_hi = np.maximum(y_hi, 52)
    y_lo = np.minimum(y_lo, 116)
    y_lo = np.maximum(y_lo, y_hi)
    y_hi, y_lo = join(y_hi, y_lo)
    for c in range(288):
        x = 16 + c - 12
        d.line([x, y_hi[c] - 48, x, y_lo[c] - 48], fill=ACCENT)
    return img


# ---------------------------------------------------------------- LCD (156x28 box)
def lcd_box():
    img = Image.new("RGB", (156, 28), LCD_BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 155, 27], outline=LCD_FG)          # os_lcd_rect(2,11,156,28)
    d.line([2, 14, 153, 14], fill=LCD_FG)                  # hline y=25 -> box y=14
    return img, d


def lcd_current(a):
    img, d = lcd_box()
    mn, mx = columns(a, 144, "first16")
    for i in range(144):
        # C integer division truncates toward zero
        y_hi = 25 - int(int(to_6bit(mx[i])) * 11 / 32)
        y_lo = 25 - int(int(to_6bit(mn[i])) * 11 / 32)
        y_hi = max(y_hi, 13)
        y_lo = min(y_lo, 37)
        y_lo = max(y_lo, y_hi)
        x = 8 + i - 2
        d.line([x, y_hi - 11, x, y_lo - 11], fill=LCD_FG)
    return img


def lcd_proposed(a, mode="spread16"):
    img, d = lcd_box()
    mn, mx = columns(a, 144, mode)
    peak = max(1, int(max(abs(mn).max(), abs(mx).max())))
    y_hi = 25 - np.round(mx.astype(np.float64) * 11 / peak).astype(int)
    y_lo = 25 - np.round(mn.astype(np.float64) * 11 / peak).astype(int)
    y_hi = np.maximum(y_hi, 13)
    y_lo = np.minimum(y_lo, 37)
    y_lo = np.maximum(y_lo, y_hi)
    y_hi, y_lo = join(y_hi, y_lo)
    for i in range(144):
        x = 8 + i - 2
        d.line([x, y_hi[i] - 11, x, y_lo[i] - 11], fill=LCD_FG)
    return img


# ---------------------------------------------------------------- metrics
def envelope_error(a, ncols, builder):
    """Mean |hi/lo error| (as % of peak) of an overview vs the exact envelope."""
    ex_mn, ex_mx = columns(a, ncols, "exact")
    mn, mx = builder
    peak = max(1, int(np.abs(a).max()))
    return float((np.abs(mx - ex_mx).mean() + np.abs(mn - ex_mn).mean()) / 2 * 100 / peak)


def up(img, k):
    return img.resize((img.width * k, img.height * k), Image.NEAREST)


def label(img, text):
    font = ImageFont.load_default()
    pad = 14
    out = Image.new("RGB", (img.width, img.height + pad), (0, 0, 0))
    out.paste(img, (0, pad))
    ImageDraw.Draw(out).text((3, 1), text, fill=(255, 255, 255), font=font)
    return out


def stack(items, gap=6):
    w = max(i.width for i in items)
    h = sum(i.height for i in items) + gap * (len(items) - 1)
    out = Image.new("RGB", (w, h), (0, 0, 0))
    y = 0
    for i in items:
        out.paste(i, (0, y))
        y += i.height + gap
    return out


def main():
    lines = ["Waveform overview comparison, task #442 (error = mean envelope error vs exact min/max, % of sample peak)"]
    for key, title, a in cases():
        crt_c, crt_p, crt_r = crt_current(a), crt_proposed(a), crt_proposed(a, "exact")
        lcd_c, lcd_p, lcd_r = lcd_current(a), lcd_proposed(a), lcd_proposed(a, "exact")
        # individual before/after PNGs
        up(crt_c, SCALE_CRT).save(os.path.join(HERE, f"{key}_crt_before.png"))
        up(crt_p, SCALE_CRT).save(os.path.join(HERE, f"{key}_crt_after.png"))
        up(lcd_c, SCALE_LCD).save(os.path.join(HERE, f"{key}_lcd_before.png"))
        up(lcd_p, SCALE_LCD).save(os.path.join(HERE, f"{key}_lcd_after.png"))
        # combined sheet: before / after / exact reference for both paths
        sheet = stack([
            label(up(crt_c, SCALE_CRT), f"{title} | CRT BEFORE (144 col, first 16 frames, 6-bit, comb)"),
            label(up(crt_p, SCALE_CRT), "CRT AFTER (288 col, 16 frames spread, peak-scaled, joined)"),
            label(up(crt_r, SCALE_CRT), "CRT REFERENCE (exact min/max of every frame)"),
            label(up(lcd_c, SCALE_LCD), "LCD BEFORE (144 col, 6-bit then *11/32)"),
            label(up(lcd_p, SCALE_LCD), "LCD AFTER (16 frames spread, single conversion to peak, joined)"),
            label(up(lcd_r, SCALE_LCD), "LCD REFERENCE (exact min/max)"),
        ])
        sheet.save(os.path.join(HERE, f"{key}_sheet.png"))
        e_before = envelope_error(a, 144, columns(a, 144, "first16"))
        e_after = envelope_error(a, 144, columns(a, 144, "spread16"))
        e_after288 = envelope_error(a, 288, columns(a, 288, "spread16"))
        lines.append(f"{key}: {title}")
        lines.append(f"  frames={len(a)} peak={int(np.abs(a).max())}"
                     f"  frames/col(144)={len(a) / 144:.0f}  fraction read now={min(1.0, 16 * 144 / len(a)) * 100:.2f}%")
        lines.append(f"  envelope error  before(first16,144)={e_before:.2f}%  after(spread16,144)={e_after:.2f}%"
                     f"  after(spread16,288 CRT)={e_after288:.2f}%")
        p6 = int(max(abs(to_6bit(columns(a, 144, 'first16')[0])).max(), abs(to_6bit(columns(a, 144, 'first16')[1])).max()))
        lines.append(f"  current max 6-bit magnitude={p6}/32 -> CRT drawn half-height {p6}px of 32 available")
    with open(os.path.join(HERE, "metrics.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
