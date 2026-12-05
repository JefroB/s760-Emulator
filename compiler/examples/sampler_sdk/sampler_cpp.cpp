#include <s760/app.h>
#include <s760/akai_fs.h>
#include <s760/midi.h>
#include <s760/roland_fs.h>
#include <s760/synth.h>

extern "C" uint32_t sampler_sdk_cpp_entry() noexcept {
 const uint16_t ratio = s760_synth_pitch_ratio_q12(1200);
 const uint32_t crc = s760_persist_crc32(reinterpret_cast<const uint8_t *>("S760"), 4U);
 const int16_t bend = s760_midi_pitch_bend_value(0x00U, 0x40U);
 return static_cast<uint32_t>(ratio) + crc + static_cast<uint32_t>(bend);
}
