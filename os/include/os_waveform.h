#ifndef S760_OS_WAVEFORM_H
#define S760_OS_WAVEFORM_H

#include <stdint.h>

#define OS_WAVE_COLS 288U
#define OS_WAVE_LCD_COLS 144U
#define OS_WAVE_CACHE_BASE 0x009000UL
#define OS_WAVE_CACHE_SLOTS 32U
#define OS_WAVE_CACHE_WORDS (OS_WAVE_COLS + 1U)
#define OS_WAVE_CACHE_END (OS_WAVE_CACHE_BASE + OS_WAVE_CACHE_SLOTS * OS_WAVE_CACHE_WORDS)
/* Cold loaded-sample names occupy indexed slots after the peak cache. */
#define OS_WAVE_NAME_BASE OS_WAVE_CACHE_END
#define OS_WAVE_NAME_WORDS 9U
#define OS_WAVE_NAME_END (OS_WAVE_NAME_BASE + 32U * OS_WAVE_NAME_WORDS)

/* One word per CRT column: signed minimum low byte, maximum high byte. */
typedef void (*os_waveform_emit)(void *context, uint16_t first_column,
                                 const uint16_t *pairs, uint8_t count);

typedef struct {
    uint32_t total;
    uint32_t position;
    uint32_t boundary;
    uint16_t column;
    uint16_t quotient;
    uint16_t remainder;
    uint16_t carry;
    uint16_t peak_abs;
    int8_t minimum;
    int8_t maximum;
    uint16_t batch[8];
    uint16_t batch_start;
    uint8_t batch_count;
    os_waveform_emit emit;
    void *context;
} os_waveform_builder;

static inline void os_waveform_next_boundary(os_waveform_builder *b) {
    /* boundary is ceil(column * total / OS_WAVE_COLS), so a source word
     * exactly below the next boundary stays in the preceding column. */
    uint8_t had_fraction = (b->carry != 0U);
    b->boundary += b->quotient;
    b->carry = (uint16_t)(b->carry + b->remainder);
    if (b->carry >= OS_WAVE_COLS) {
        b->boundary++;
        b->carry = (uint16_t)(b->carry - OS_WAVE_COLS);
    }
    if (b->carry) b->boundary++;
    if (had_fraction) b->boundary--;
}

static inline void os_waveform_flush_column(os_waveform_builder *b) {
    uint16_t pair = (b->minimum <= b->maximum)
        ? (uint16_t)((uint8_t)b->minimum | ((uint16_t)(uint8_t)b->maximum << 8))
        : 0U;
    if (!b->batch_count) b->batch_start = b->column;
    b->batch[b->batch_count++] = pair;
    if (b->batch_count == 8U) {
        if (b->emit) b->emit(b->context, b->batch_start, b->batch, b->batch_count);
        b->batch_count = 0U;
    }
    b->minimum = 127;
    b->maximum = -128;
}

static inline void os_waveform_begin(os_waveform_builder *b, uint32_t total,
                                      os_waveform_emit emit, void *context) {
    if (!b) return;
    b->total = total;
    b->position = 0U;
    b->boundary = 0U;
    b->column = 0U;
    b->quotient = (uint16_t)(total / OS_WAVE_COLS);
    b->remainder = (uint16_t)(total % OS_WAVE_COLS);
    b->carry = 0U;
    b->peak_abs = 0U;
    b->minimum = 127;
    b->maximum = -128;
    b->batch_count = 0U;
    b->emit = emit;
    b->context = context;
    os_waveform_next_boundary(b);
}

static inline void os_waveform_feed(os_waveform_builder *b, const int16_t *pcm,
                                    uint16_t count) {
    if (!b || !pcm) return;
    for (uint16_t i = 0U; i < count && b->position < b->total; ++i, ++b->position) {
        uint16_t target = b->column;
        if (b->total < OS_WAVE_COLS) {
            target = (uint16_t)((b->position * OS_WAVE_COLS) / b->total);
        } else {
            while (target + 1U < OS_WAVE_COLS && b->position >= b->boundary) {
                target++;
                os_waveform_next_boundary(b);
            }
        }
        while (b->column < target) {
            os_waveform_flush_column(b);
            b->column++;
        }
        int16_t value = pcm[i];
        uint16_t magnitude = (value < 0) ? (uint16_t)(-(int32_t)value) : (uint16_t)value;
        if (magnitude > b->peak_abs) b->peak_abs = magnitude;
        int8_t level = (int8_t)(value / 256);
        if (level < b->minimum) b->minimum = level;
        if (level > b->maximum) b->maximum = level;
    }
}

static inline void os_waveform_finish(os_waveform_builder *b) {
    if (!b) return;
    while (b->column < OS_WAVE_COLS) {
        os_waveform_flush_column(b);
        b->column++;
    }
    if (b->batch_count && b->emit) {
        b->emit(b->context, b->batch_start, b->batch, b->batch_count);
    }
    b->batch_count = 0U;
}

#endif
