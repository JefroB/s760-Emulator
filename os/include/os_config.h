#ifndef S760_OS_CONFIG_H
#define S760_OS_CONFIG_H

#include <stdint.h>

/* OS version identity */
#define OS_NAME_STR        "S-760 OS NEXT"
#define OS_VERSION_STR     "0.1.0"

/* RF5C16A graphics surface configuration.
 * Width is 320 pixels (40 cells x 8px, 80 words/scanline across 4 planes).
 * Logical height supports 400 (interlaced 320x400) or 200 (baseline 320x200).
 * Defaulting OS_GFX_HEIGHT to 200 renders 1:1 in both physical baseline mode
 * and S760Studio's native MAME RF5C16A renderer; define OS_GFX_INTERLACED=1
 * to target full 320x400 interlaced scanlines. */
#define OS_GFX_WIDTH       320U
#define OS_GFX_CELLS_X     40U
#define OS_GFX_WORDS_ROW   80U   /* 40 cells * 2 words/cell (R|G, B|LD) */
#define OS_GFX_BASE_WORD   0x0C00U

#ifdef OS_GFX_INTERLACED
#define OS_GFX_HEIGHT      400U
#else
#define OS_GFX_HEIGHT      200U
#endif

/* 4-bit RF5C16A plane color: bit0=R, bit1=G, bit2=B, bit3=Light(1)/Dark(0). */
#define OS_COL_BLACK       0x00U
#define OS_COL_RED         0x09U
#define OS_COL_GREEN       0x0AU
#define OS_COL_YELLOW      0x0BU
#define OS_COL_BLUE        0x0CU
#define OS_COL_MAGENTA     0x0DU
#define OS_COL_CYAN        0x0EU
#define OS_COL_WHITE       0x0FU

/* Dark-plane variants (bit3=0 on physical RF5C16A; base RGB on 3-bit paths). */
#define OS_COL_DARK_BLUE   0x04U
#define OS_COL_DARK_CYAN   0x06U
#define OS_COL_DARK_GRAY   0x07U
#define OS_COL_DARK_GREEN  0x02U
#define OS_COL_DARK_RED    0x01U

/* Top-level OS screens */
enum os_screen_id {
    OS_SCR_BROWSER = 0,
    OS_SCR_PERFORM = 1,
    OS_SCR_PATCH   = 2,
    OS_SCR_SAMPLE  = 3,
    OS_SCR_MIXER   = 4,
    OS_SCR_SYSTEM  = 5,
    OS_SCR_COUNT   = 6
};

/* UI themes */
enum os_theme_id {
    OS_THEME_DARK  = 0,
    OS_THEME_LIGHT = 1,
    OS_THEME_COUNT = 2
};

#endif /* S760_OS_CONFIG_H */
