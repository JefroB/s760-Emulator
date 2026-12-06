#include <s760/ic30.h>
#include <s760/runtime.h>

extern void __s760_bsp_write16(unsigned port, unsigned value);

volatile uint16_t s760_ic30_commit_count = 0U;
static uint8_t s_voice_bus[16];

typedef struct {
    uint8_t  lr;
    uint16_t lo[4];
    uint8_t  keep[4];
} ic30_vmap_entry;

/* Authored IC30 (TC24SC220AF-007) per-voice program words from audio_default.inc */
static const ic30_vmap_entry k_vmap[16] = {
    {  36, {0x8081,0x8085,0x80e4,0x80e5}, {0x01,0x80,0x69,0x80} },
    {  46, {0x8081,0x8085,0x80e4,0x80e5}, {0x68,0x6a,0x6c,0x80} },
    {  56, {0x0081,0x0085,0x00e4,0x00e7}, {0x6b,0x6d,0x6f,0x80} },
    {  66, {0x0081,0x0085,0x00e4,0x00e7}, {0x6e,0x70,0x72,0x80} },
    {  76, {0x0081,0x0087,0x00e0,0x0081}, {0x71,0x73,0x80,0x00} },
    {  79, {0x0081,0x0085,0x00e4,0x00e5}, {0x01,0x80,0x75,0x80} },
    {  89, {0x0081,0x0085,0x00e4,0x00e6}, {0x74,0x76,0x80,0x67} },
    {  96, {0x0481,0x0685,0x00e4,0x40e5}, {0x80,0x80,0x78,0x80} },
    { 106, {0x4081,0x4087,0x40e0,0x4081}, {0x77,0x79,0x80,0x00} },
    { 109, {0x4081,0x4085,0x40e4,0x40e5}, {0x01,0x80,0x7b,0x80} },
    { 122, {0x8081,0x8087,0x80e4,0x80e4}, {0x01,0x80,0x80,0x73} },
    { 129, {0x8481,0x8087,0x80e0,0x8081}, {0x80,0x5b,0x80,0x00} },
    { 132, {0x8081,0x8085,0x80e4,0x80e5}, {0x01,0x80,0x7e,0x80} },
    { 144, {0x8081,0x8085,0x80e6,0x80e4}, {0x0b,0x03,0x04,0x80} },
    { 153, {0x0081,0x0085,0x00e6,0x00e4}, {0x0e,0x06,0x07,0x80} },
    { 162, {0x0081,0x0085,0x00e4,0x00e6}, {0x5e,0x5f,0x60,0x5b} }
};

/* Physically-verified IC30 bilinear shelving EQ coefficients (-12..+12 dB, 3 dB steps) */
static const uint16_t k_eq_low[9][3] = {
    {0x87cb,0x8858,0x8773}, {0x87da,0x8851,0x8789}, {0x87e7,0x884b,0x879b},
    {0x87f4,0x8849,0x87ab}, {0x1400,0x0000,0x0000}, {0x9406,0x8849,0x87c4},
    {0x940d,0x884c,0x87cd}, {0x9414,0x8852,0x87d5}, {0x941b,0x885a,0x87dc}
};
static const uint16_t k_eq_high[9][3] = {
    {0x82c7,0x8f46,0x85f4}, {0x839b,0x8ec6,0x859f}, {0x84b2,0x8e0e,0x8540},
    {0x8620,0x8d0a,0x84d6}, {0x1400,0x0000,0x0000}, {0x9539,0x89af,0x83de},
    {0x96d1,0x9b87,0x8351}, {0xa470,0x99c3,0x82ba}, {0xa5c3,0xabb6,0x8219}
};
static const uint8_t k_eq_slots[8][6] = {
    {  5,  3,  1,   7,  2,  4}, { 15, 13, 11,  17, 12, 14},
    { 43, 41, 39,  45, 40, 42}, { 53, 51, 49,  55, 50, 52},
    { 63, 61, 59,  65, 60, 62}, { 73, 71, 69,  75, 70, 72},
    { 86, 84, 82,  88, 83, 85}, {103,101, 99, 105,100,102}
};

void s760_ic30_write(unsigned slot, unsigned lo, unsigned hi) {
    uint32_t irq = __s760_irq_save();
    __s760_bsp_write16(0xDC00U, lo);
    __s760_bsp_write16(0xDC02U, hi);
    __s760_bsp_write16(0xDC06U, slot);
    __s760_irq_restore(irq);
    s760_ic30_commit_count++;
}

void s760_ic30_set_voice_bus(unsigned ch, uint8_t bus) {
    if (ch >= 16U) return;
    bus &= 3U;
    s_voice_bus[ch] = bus;
    const ic30_vmap_entry *m = &k_vmap[ch];
    uint8_t lb = (uint8_t)(bus * 2U);
    uint8_t rb = (uint8_t)(lb + 1U);
    uint8_t lr_hi = (ch == 5U || ch == 9U || ch == 12U) ? (uint8_t)(s_voice_bus[ch - 1U] * 2U + 1U) : m->keep[0];
    uint8_t rw_lo = (ch == 4U || ch == 8U || ch == 11U) ? (uint8_t)(s_voice_bus[ch + 1U] * 2U) : m->keep[3];
    s760_ic30_write(m->lr + 0U, m->lo[0], ((unsigned)lr_hi << 8) | lb);
    s760_ic30_write(m->lr + 1U, m->lo[1], ((unsigned)m->keep[1] << 8) | rb);
    s760_ic30_write(m->lr + 2U, m->lo[2], ((unsigned)lb << 8) | m->keep[2]);
    s760_ic30_write(m->lr + 3U, m->lo[3], ((unsigned)rb << 8) | rw_lo);
}

void s760_ic30_set_bus_eq(uint8_t bus, int8_t low_db, int8_t high_db, uint8_t bypass) {
    if (bus >= 4U) return;
    if (low_db < -12) low_db = -12;
    if (low_db > 12) low_db = 12;
    if (high_db < -12) high_db = -12;
    if (high_db > 12) high_db = 12;
    uint8_t li = bypass ? 4U : (uint8_t)((low_db + 13) / 3);
    uint8_t hi = bypass ? 4U : (uint8_t)((high_db + 13) / 3);
    if (li > 8U) li = 8U;
    if (hi > 8U) hi = 8U;
    for (uint8_t side = 0U; side < 2U; ++side) {
        const uint8_t *sl = k_eq_slots[bus * 2U + side];
        for (uint8_t k = 0U; k < 3U; ++k) {
            s760_ic30_write(0x200U | sl[k],      k_eq_high[hi][k], 0U);
            s760_ic30_write(0x200U | sl[3U + k], k_eq_low[li][k],  0U);
        }
    }
}
