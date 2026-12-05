#ifndef S760_OS_LCD_H
#define S760_OS_LCD_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define OS_LCD_W       160U
#define OS_LCD_H       64U
#define OS_LCD_STRIDE  20U
#define OS_LCD_FB_SIZE 1280U

/* Low-level 160x64 SED1335 LCD write callback (offset 0..1279, count <= 128). */
typedef int (*os_lcd_write_fn)(void *user, uint16_t offset, const uint8_t *data, uint16_t count);

typedef struct {
    os_lcd_write_fn write_fn;
    void *write_user;
    char lines[4][27];
    uint8_t *fb;
    uint16_t band_hash[8];
    uint8_t dirty_mask;
    uint8_t gfx_mode;
} os_lcd_ctx;

void os_lcd_init(os_lcd_ctx *lcd, os_lcd_write_fn write_fn, void *write_user);
void os_lcd_set_line(os_lcd_ctx *lcd, uint8_t row, const char *text);
int os_lcd_flush(os_lcd_ctx *lcd);

#ifdef __cplusplus
}
#endif

#endif /* S760_OS_LCD_H */
