#ifndef S760_BOOT_HW_H
#define S760_BOOT_HW_H

#include <stdint.h>

/* Work RAM 0x03F0 (logical 0x4000..0x7FFF, physical 0x0FC000..0x0FFFFF) fixed addresses */
#define BOOT_SECTOR_BUF_ADDR   0x4800U
#define BOOT_SECTOR_BUF_PHYS   0x0FC800UL
#define BOOT_CFG_BASE_ADDR     0x4CAAU
#define BOOT_VDP_FLAGS_ADDR    0x4D2BU

/* IC15 Configuration block offsets from 0x4CAA (128 bytes = 64 EEPROM words) */
#define CFG_OFF_FORMAT         0x00U /* 0x4CAA: format = 2 */
#define CFG_OFF_SELF_SCSI_ID   0x01U /* 0x4CAB: 0..7 (default 7) */
#define CFG_OFF_DISPLAY        0x04U /* 0x4CAE: 0=no CRT, 1=CRT present */
#define CFG_OFF_BOOT_DRIVE     0x05U /* 0x4CAF: 0=AUTO, 1=FDD, 2..8=SCSI 0..6 */
#define CFG_OFF_CONTRAST       0x07U /* 0x4CB1: signed -50..+50 */
#define CFG_OFF_CONTROLLER     0x08U /* 0x4CB2: 0=Panel, 1=Mouse, 2=RC-100, 3=GB-6 */
#define CFG_OFF_LAST_BOOT      0x09U /* 0x4CB3: 8=Floppy, 0..7=SCSI target */
#define CFG_OFF_FLAG4          0x0AU /* 0x4CB4: default 1 */
#define CFG_OFF_TV_SYS         0x0BU /* 0x4CB5: 0=NTSC, 1=PAL */
#define CFG_OFF_MAGIC          0x10U /* 0x4CBA..0x4CC9: 16-byte identity */

/* Panel button masks */
#define BTN_MODE   0x0001U
#define BTN_UP     0x0002U
#define BTN_DOWN   0x0004U
#define BTN_LEFT   0x0008U
#define BTN_RIGHT  0x0010U
#define BTN_F1     0x0100U
#define BTN_F2     0x0200U
#define BTN_F3     0x0400U

/* Assembly primitives in boot_crt0.asm */
extern uint16_t boot_read8(uint16_t port);
extern void     boot_write8(uint16_t port, uint16_t val);
extern uint16_t boot_read16(uint16_t port);
extern void     boot_write16(uint16_t port, uint16_t val);
extern uint16_t boot_timer_now(void);
extern void     boot_copy_phys(uint16_t dst_page_sel, uint16_t dst_off, const void *src, uint16_t len_bytes);
extern uint16_t boot_test_ram_page(uint16_t page_sel);
extern uint16_t boot_check_os_entry(void);
extern void     boot_handoff(void);

/* Delay / Timer */
void boot_delay_ticks(uint16_t ticks);

/* 93C46 Microwire EEPROM (lower 32 words 0x00..0x1F; upper 0x20..0x3F preserved for OSes) */
uint16_t boot_eep_read_word(uint8_t word_addr);
uint8_t  boot_eep_write_word(uint8_t word_addr, uint16_t val);
void     boot_cfg_defaults(uint8_t has_crt);
void     boot_cfg_load(uint8_t has_crt);
uint8_t  boot_cfg_save(void);
uint8_t  boot_eep_verify(void);
void     boot_apply_contrast(int8_t contrast);

/* Display detection, LCD (160x64 SED1335) & OP-760 CRT (RF5C16A) */
uint8_t  boot_detect_crt(void);
void     boot_lcd_init(void);
void     boot_lcd_clear(void);
void     boot_lcd_text(uint8_t row, uint8_t col, const char *s, uint8_t invert);
void     boot_lcd_progress(uint8_t row, uint8_t pct);
void     boot_lcd_logo(uint8_t col_byte, uint8_t y0);

uint8_t  boot_crt_init(uint8_t tv_pal);
void     boot_crt_clear(void);
void     boot_crt_text(uint8_t row, uint8_t col, const char *s, uint8_t attr);
void     boot_crt_progress(uint8_t row, uint8_t pct);
void     boot_crt_logo(uint8_t cell_x, uint8_t y0, uint8_t clear_only);

/* Panel & Value dial */
uint16_t boot_panel_poll(int8_t *val_delta);

/* Progress callback: pct = 0..100 */
typedef void (*boot_progress_fn)(uint8_t pct);

/* Media OS loaders (return 1 on success, 0 on no media / error) */
uint8_t  boot_load_floppy(char *banner_out, boot_progress_fn on_progress);
uint8_t  boot_load_scsi(uint8_t target, char *banner_out, boot_progress_fn on_progress);
uint8_t  boot_scsi_probe_mask(void);

#endif
