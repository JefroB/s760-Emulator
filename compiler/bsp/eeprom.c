#include <s760/bsp.h>
#include <s760/eeprom.h>
#include <s760/runtime.h>

extern unsigned __s760_bsp_read(unsigned port);
extern void __s760_bsp_write(unsigned port, unsigned value);

static void eep_delay(void) {
    for (volatile unsigned d = 0U; d < 8U; ++d) {}
}

static void eep_send_bits(unsigned base_p1, uint16_t val, uint8_t nbits) {
    for (int8_t b = (int8_t)(nbits - 1); b >= 0; --b) {
        unsigned di = ((val >> (uint8_t)b) & 1U) ? 0x04U : 0x00U;
        __s760_bsp_write(15U, base_p1 | 0x01U | di);
        eep_delay();
        __s760_bsp_write(15U, base_p1 | 0x01U | 0x02U | di);
        eep_delay();
        __s760_bsp_write(15U, base_p1 | 0x01U | di);
    }
}

uint16_t s760_eeprom_read_word(uint8_t addr) {
    uint32_t irq = __s760_irq_save();
    unsigned base = __s760_bsp_read(15U) & ~0x07U;
    __s760_bsp_write(15U, base);
    eep_delay();
    eep_send_bits(base, (uint16_t)(0x180U | (addr & 0x3FU)), 9U);
    uint16_t out = 0U;
    for (uint8_t i = 0U; i < 16U; ++i) {
        __s760_bsp_write(15U, base | 0x01U | 0x02U);
        eep_delay();
        out = (uint16_t)((out << 1) | ((__s760_bsp_read(16U) & 0x80U) ? 1U : 0U));
        __s760_bsp_write(15U, base | 0x01U);
        eep_delay();
    }
    __s760_bsp_write(15U, base);
    __s760_irq_restore(irq);
    return out;
}

int s760_eeprom_write_word(uint8_t addr, uint16_t val) {
    if (addr < S760_EEPROM_USER_MIN || addr > S760_EEPROM_USER_MAX) {
        return S760_INVALID;
    }
    uint32_t irq = __s760_irq_save();
    unsigned base = __s760_bsp_read(15U) & ~0x07U;
    /* EWEN: 1 00 11xxxx (0x130) */
    __s760_bsp_write(15U, base);
    eep_delay();
    eep_send_bits(base, 0x130U, 9U);
    __s760_bsp_write(15U, base);
    eep_delay();
    /* WRITE: 1 01 a5..a0 + 16 data bits */
    eep_send_bits(base, (uint16_t)(0x140U | (addr & 0x3FU)), 9U);
    eep_send_bits(base, val, 16U);
    __s760_bsp_write(15U, base);
    eep_delay();
    /* Wait for write completion (DO high) with t_SV settle delay; release IRQs during 3-10ms poll */
    __s760_bsp_write(15U, base | 0x01U);
    eep_delay(); /* t_SV: allow real 93C46 DO to transition from Hi-Z to driving LOW (busy) */
    __s760_irq_restore(irq);
    int ok = S760_TIMEOUT;
    for (unsigned t = 0U; t < 15000U; ++t) {
        if (__s760_bsp_read(16U) & 0x80U) { ok = S760_OK; break; }
    }
    irq = __s760_irq_save();
    base = __s760_bsp_read(15U) & ~0x07U;
    __s760_bsp_write(15U, base);
    eep_delay();
    /* EWDS: 1 00 00xxxx (0x100) -- always re-enable write protection */
    eep_send_bits(base, 0x100U, 9U);
    __s760_bsp_write(15U, base);
    __s760_irq_restore(irq);
    if (ok != S760_OK) return ok;
    return (s760_eeprom_read_word(addr) == val) ? S760_OK : S760_NOT_READY;
}
