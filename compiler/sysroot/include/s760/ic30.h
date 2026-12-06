#ifndef S760_IC30_H
#define S760_IC30_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Atomic IRQ-safe write to IC30 (TC24SC220AF-007) Program RAM (0..199) or
 * Coefficient RAM (0x200 | 0..199) via 0xDC00/0xDC02/0xDC06. */
void s760_ic30_write(unsigned slot, unsigned lo, unsigned hi);

/* Route hardware voice channel (0..15) in the authored IC30 mixer program to
 * stereo output bus 0=Mix 1/2, 1=Multi 3/4, 2=Multi 5/6, 3=Multi 7/8. */
void s760_ic30_set_voice_bus(unsigned ch, uint8_t bus);

/* Program physically-verified IC30 bilinear 2-band shelving EQ on stereo output
 * bus 0..3 (low_db/high_db in -12..+12 dB, bypass=1 writes neutral 0x1400/0/0). */
void s760_ic30_set_bus_eq(uint8_t bus, int8_t low_db, int8_t high_db, uint8_t bypass);

/* Observable count of IC30 register commits since boot. */
extern volatile uint16_t s760_ic30_commit_count;

#ifdef __cplusplus
}
#endif

#endif /* S760_IC30_H */
