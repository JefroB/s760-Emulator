#ifndef S760_EEPROM_H
#define S760_EEPROM_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* 93C46 Microwire EEPROM driver (PORT1.0=CS, PORT1.1=CLK, PORT1.2=DI, PORT2.7=DO).
 * Lower words 0x00..0x1F are reserved for IC15 Boot ROM configuration and are
 * write-protected by s760_eeprom_write_word(). User OS / FX apps may safely
 * write upper words 0x20..0x3F (e.g. 0x28..0x2F S-760FX, 0x30..0x37 OS Next). */
#define S760_EEPROM_USER_MIN 0x20U
#define S760_EEPROM_USER_MAX 0x3FU

uint16_t s760_eeprom_read_word(uint8_t addr);
int s760_eeprom_write_word(uint8_t addr, uint16_t val);

#ifdef __cplusplus
}
#endif

#endif /* S760_EEPROM_H */
