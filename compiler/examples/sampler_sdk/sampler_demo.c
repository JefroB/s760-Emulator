#include <s760/app.h>
#include <s760/akai_fs.h>
#include <s760/midi.h>
#include <s760/roland_fs.h>
#include <s760/synth.h>

static s760_synth g_synth;
static s760_midi_parser g_parser;
static uint8_t g_sysex[32];
static s760_confirm_dialog g_confirm;
static s760_work_queue g_work;

uint16_t sampler_sdk_c_entry(uint8_t midi_byte, uint16_t buttons) {
 s760_midi_message msg;
 s760_work_item it;
 s760_midi_parser_init(&g_parser, g_sysex, sizeof(g_sysex));
 s760_synth_init(&g_synth, 0x10000UL, 4, S760_STEAL_OLDEST_RELEASING, 0, 0, 0);
 if (s760_midi_parser_feed(&g_parser, midi_byte, &msg) > 0) {
  s760_synth_process_midi(&g_synth, &msg);
 }
 s760_synth_tick(&g_synth);

 s760_confirm_init(&g_confirm, buttons, 1U, 2U);
 s760_confirm_step(&g_confirm, 0U);
 s760_work_queue_init(&g_work);
 s760_work_push_isr(&g_work, 1U, 2U, 3UL);
 s760_work_pop(&g_work, &it);

 return (uint16_t)(s760_synth_pitch_ratio_q12(700) ^ (uint16_t)s760_roland_rate_hz(0));
}
