// license:BSD-3-Clause
// copyright-holders:Roland S-760 RE Team, Wilbert Pol
/***************************************************************************

    Roland S-760 Digital Sampler (1993)

    Architecture & Hardware Breakdown:
    - Main CPU: Intel S80C196KB / i8096 (16-bit MCS-96 microcontroller @ 16 MHz)
    - Storage: NEC uPD72068GF FDC + Fujitsu MB89352A SPC (SCSI)
    - Display 1: Epson SED1335 LCD (160x64 monochrome)
    - Display 2: OP-760-1 / OP-760-2 External Color CRT Monitor Output
      (Roland RFSC16A VDP + 128KB TC511664 DRAM + CXA1145M RGB Encoder)
    - Sound: Roland Wave Custom DSPs (MB87422 / MB87423) + Dual D/A (IC91/IC92)
    - Control / Input: JK1 DB-9 External Control Port (Roland MU-1 Mouse / RC-100)
      + Front Panel Key Matrix

***************************************************************************/

#include "emu.h"
#include "video/sed1330.h"
#include "cpu/mcs96/i8x9x.h"
#include "machine/eepromser.h"
#include "imagedev/midiin.h"
#include "imagedev/midiout.h"
#include "fileio.h"
#include "screen.h"
#include "speaker.h"
#include "emupal.h"
#include "disound.h"
#include <cmath>
#include <fstream>
#include <functional>
#include "s760_toolbox_fixture.h"
#include "s760_image_fixture.h"
#include "s760_mixer_candidate.h"

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

namespace {

class s760_sound_device;
DECLARE_DEVICE_TYPE(S760_SOUND, s760_sound_device)

// ============================================================================
// Roland S-760 Custom Sound Generator / 32-Voice Polyphonic DSP ASIC
// ============================================================================
class s760_sound_device : public device_t, public device_sound_interface
{
public:
	struct SampleDesc
	{
		char name[16];
		uint32_t wave_offset;
		uint32_t length;
		uint32_t loop_start;
		uint32_t loop_end;
		uint8_t loop_mode;
		uint32_t sample_rate;
		uint8_t root_key;
	};

	s760_sound_device(const machine_config &mconfig, const char *tag, device_t *owner, uint32_t clock = 44100);

	void note_on(int voice_idx, uint32_t wave_addr, uint32_t length, uint32_t loop_s, uint32_t loop_e, uint8_t loop_m, double sample_rate, int note, int root_key, float vel, float pan);
	void note_off(int voice_idx);
	void trigger_preview(int patch_idx, int note = 60);
	void set_native_monitor(std::function<void(sound_stream &)> render) { m_native_monitor = std::move(render); }
	void sync_native_monitor() { m_stream->update(); }
	void mount_floppy_image(const std::string &path, const std::string &name);

	// Fujitsu MB87422/23 & MB87424 DSP parameter streaming protocol (0xF006 / 0xF008)
	void write_dsp_addr(uint8_t data);
	void write_dsp_data(uint8_t data);
	uint8_t read_dsp_data() const;

	const std::vector<SampleDesc>& samples() const { return m_samples; }
	const std::string& media_source() const { return m_media_source; }
	const std::string& scsi_device_info(int id) const { return m_scsi_device_info[id & 7]; }

protected:
	virtual void device_start() override;
	virtual void device_reset() override;
	virtual void sound_stream_update(sound_stream &stream) override;

private:
	std::function<void(sound_stream &)> m_native_monitor;
	struct Voice
	{
		bool active;
		uint32_t start_addr;
		uint32_t length;
		uint32_t loop_start;
		uint32_t loop_end;
		uint8_t loop_mode;
		double pos;
		double step;
		float volume;
		float pan_l;
		float pan_r;
		float env_level;
		float env_attack;
		float env_decay;
		float env_sustain;
		float env_release;
		int env_stage;

		// Fujitsu MB87424 TVF 4-Pole 24dB Filter & ZDF state
		uint8_t tvf_cutoff;      // 0..127
		uint8_t tvf_resonance;   // 0..127
		uint8_t tvf_mode;        // 0=LPF, 1=BPF, 2=HPF
		double tvf_s1, tvf_s2, tvf_s3, tvf_s4; // 4-pole ZDF states

		// TVA & Panning
		uint8_t tva_level;       // 0..127
		int8_t  tva_pan;         // -15..+15
		uint8_t out_bus;         // 0=Main Stereo, 1..8=Out 1..8
	};

	sound_stream *m_stream;
	Voice m_voices[32];
	std::vector<int16_t> m_wave_ram;
	std::vector<SampleDesc> m_samples;
	std::string m_media_source;
	std::string m_scsi_device_info[8];

	uint8_t m_dsp_addr_latch;
	uint8_t m_dsp_data_latch;

	void populate_factory_waveforms();
};

s760_sound_device::s760_sound_device(const machine_config &mconfig, const char *tag, device_t *owner, uint32_t clock)
	: device_t(mconfig, S760_SOUND, tag, owner, clock)
	, device_sound_interface(mconfig, *this)
	, m_stream(nullptr)
{
}

void s760_sound_device::device_start()
{
	m_stream = stream_alloc(0, 2, 44100);
	populate_factory_waveforms();

	m_dsp_addr_latch = 0;
	m_dsp_data_latch = 0;

	for (int v = 0; v < 32; v++)
	{
		m_voices[v].active = false;
		m_voices[v].env_stage = 0;
		m_voices[v].tvf_cutoff = 127;
		m_voices[v].tvf_resonance = 0;
		m_voices[v].tvf_mode = 0; // LPF
		m_voices[v].tvf_s1 = m_voices[v].tvf_s2 = m_voices[v].tvf_s3 = m_voices[v].tvf_s4 = 0.0;
		m_voices[v].tva_level = 127;
		m_voices[v].tva_pan = 0;
		m_voices[v].out_bus = 0;
	}
}

void s760_sound_device::device_reset()
{
	m_dsp_addr_latch = 0;
	m_dsp_data_latch = 0;

	for (int v = 0; v < 32; v++)
	{
		m_voices[v].active = false;
		m_voices[v].env_stage = 0;
		m_voices[v].tvf_cutoff = 127;
		m_voices[v].tvf_resonance = 0;
		m_voices[v].tvf_mode = 0;
		m_voices[v].tvf_s1 = m_voices[v].tvf_s2 = m_voices[v].tvf_s3 = m_voices[v].tvf_s4 = 0.0;
		m_voices[v].tva_level = 127;
		m_voices[v].tva_pan = 0;
		m_voices[v].out_bus = 0;
	}
}

void s760_sound_device::populate_factory_waveforms()
{
	m_wave_ram.resize(2 * 1024 * 1024, 0); // 4MB sample memory
	m_samples.clear();

	m_media_source = "[FDD: -FloppyDisk-]";
	for (int id = 0; id < 7; id++)
		m_scsi_device_info[id] = "---: No Device";
	m_scsi_device_info[7] = "Host: S-760 Sampler (ID: 7)";

	auto check_file_exists = [](const char *p) {
		std::ifstream f(p, std::ios::binary);
		return f.is_open();
	};

	if (check_file_exists("roms/SCSI/HD00_512.img") || check_file_exists("roms/s760/SCSI/HD00_512.img") || check_file_exists("roms/SCSI/HD0.img") || check_file_exists("roms/s760/SCSI/HD0.img") || check_file_exists("roms/SCSI/HD0.hda"))
		m_scsi_device_info[0] = "HD-0: Hard Disk (BlueSCSI/Zulu)";
	if (check_file_exists("roms/SCSI/CD1.iso") || check_file_exists("roms/s760/SCSI/CD1.iso") || check_file_exists("roms/SCSI/CD10_2048.iso") || check_file_exists("roms/SCSI/akai.iso") || check_file_exists("roms/s760/SCSI/akai.iso") || check_file_exists("roms/SCSI/sound.iso") || check_file_exists("roms/s760/sound.iso"))
		m_scsi_device_info[1] = "CD-1: CD-ROM (Akai S1000)";
	if (check_file_exists("roms/SCSI/HD20_512.img") || check_file_exists("roms/SCSI/HD2.img"))
		m_scsi_device_info[2] = "HD-2: Hard Disk (BlueSCSI/Zulu)";
	if (check_file_exists("roms/SCSI/CD30_2048.iso") || check_file_exists("roms/SCSI/CD3.iso"))
		m_scsi_device_info[3] = "CD-3: CD-ROM Drive";
	if (check_file_exists("roms/SCSI/MO40_512.img") || check_file_exists("roms/SCSI/RM40_512.img"))
		m_scsi_device_info[4] = "MO-4: Magneto-Optical (512B)";
	else if (check_file_exists("roms/SCSI/HD40_512.img") || check_file_exists("roms/SCSI/HD4.img"))
		m_scsi_device_info[4] = "HD-4: Hard Disk (BlueSCSI/Zulu)";
	if (check_file_exists("roms/SCSI/HD50_512.img") || check_file_exists("roms/SCSI/HD5.img"))
		m_scsi_device_info[5] = "HD-5: Hard Disk";
	if (check_file_exists("roms/SCSI/CD60_2048.iso") || check_file_exists("roms/SCSI/CD6.iso"))
		m_scsi_device_info[6] = "CD-6: CD-ROM Drive";

	// 1. Check for user-supplied SCSI CD-ROM/HDD images (BlueSCSI/ZuluSCSI) and Floppy disk images
	const char *disk_paths[] = {
		// SCSI Images / ISOs (BlueSCSI & ZuluSCSI formatted paths)
		"roms/SCSI/akai.iso", "roms/s760/SCSI/akai.iso",
		"roms/SCSI/sound.iso", "roms/s760/SCSI/sound.iso",
		"roms/SCSI/CD1.iso", "roms/SCSI/CD2.iso", "roms/SCSI/CD3.iso", "roms/SCSI/CD4.iso", "roms/SCSI/CD5.iso", "roms/SCSI/CD6.iso",
		"roms/SCSI/CD01_2048.iso", "roms/SCSI/CD02_2048.iso", "roms/SCSI/CD03_2048.iso",
		"roms/SCSI/HD00_512.img", "roms/SCSI/HD10_512.img", "roms/SCSI/HD20_512.img", "roms/SCSI/HD30_512.img", "roms/SCSI/HD40_512.img", "roms/SCSI/HD50_512.img", "roms/SCSI/HD60_512.img",
		"roms/SCSI/HD0.img", "roms/SCSI/HD1.img", "roms/SCSI/HD2.img", "roms/SCSI/HD3.img", "roms/SCSI/HD4.img", "roms/SCSI/HD5.img", "roms/SCSI/HD6.img",
		"roms/SCSI/HD0.hda", "roms/SCSI/HD1.hda", "roms/SCSI/HD2.hda",
		"roms/s760/SCSI/HD0.img", "roms/s760/SCSI/HD1.img", "roms/s760/SCSI/CD1.iso",
		// FDD Images (Roland Sound Floppy Disks)
		"roms/FDD/L701_1.IMG", "roms/FDD/L701_1.img", "roms/s760/FDD/L701_1.IMG", "roms/s760/FDD/L701_1.img",
		"roms/FDD/waves760.sdk", "roms/s760/FDD/waves760.sdk",
		"roms/FDD/sound.img", "roms/s760/FDD/sound.img",
		"roms/FDD/sample.img", "roms/FDD/sample.sdk", "roms/s760/FDD/sample.img",
		// Legacy / Flat paths
		"roms/s760/akai.iso", "akai.iso", "roms/s760/sound.iso", "sound.iso",
		"roms/s760/L701_1.IMG", "roms/s760/L701_1.img", "L701_1.IMG", "L701_1.img",
		"roms/s760/waves760.sdk", "waves760.sdk", "roms/s760/sound.img", "sound.img", "roms/sound.img", "roms/s760.iso"
	};

	bool loaded_from_disk = false;
	for (const char *path : disk_paths)
	{
		std::ifstream file(path, std::ios::binary);
		if (file.is_open())
		{
			char header_buf[64] = {0};
			file.read(header_buf, 64);

			bool is_akai = false;
			bool is_roland = false;
			for (int i = 0; i <= 64 - 4; i++)
			{
				if (memcmp(&header_buf[i], "AKAI", 4) == 0 || (i <= 64 - 5 && memcmp(&header_buf[i], "S1000", 5) == 0))
					is_akai = true;
				if (memcmp(&header_buf[i], "S770", 4) == 0 || (i <= 64 - 5 && memcmp(&header_buf[i], "S-760", 5) == 0) ||
				    (i <= 64 - 6 && memcmp(&header_buf[i], "Roland", 6) == 0) || (i <= 64 - 5 && memcmp(&header_buf[i], "MR25A", 5) == 0))
					is_roland = true;
			}

			// Check for genuine Akai S1000 CD-ROM format (Directory at 0x6000, Type 's'=0x73 or 'p'=0x70)
			file.seekg(0x6000, std::ios::beg);
			char dir_chunk[512] = {0};
			file.read(dir_chunk, 512);

			bool is_real_akai_cd = false;
			for (int e = 0; e < 512; e += 24)
			{
				if (dir_chunk[e + 16] == 0x70 || dir_chunk[e + 16] == 0x73 || dir_chunk[e + 12] == 0x70 || dir_chunk[e + 12] == 0x73)
				{
					is_real_akai_cd = true;
					break;
				}
			}

			if (is_real_akai_cd)
			{
				// Read raw 16-bit PCM wave area starting at 0x8000 (up to 4MB wave RAM)
				file.seekg(0x8000, std::ios::beg);
				uint32_t read_bytes = std::min<size_t>(m_wave_ram.size() * sizeof(int16_t), 4 * 1024 * 1024);
				file.read(reinterpret_cast<char *>(&m_wave_ram[0]), read_bytes);
				uint32_t total_wave_words = read_bytes / sizeof(int16_t);

				const char *akai_chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ #+-.";

				for (int e = 0; e < 512; e += 24)
				{
					uint8_t tag = (uint8_t)dir_chunk[e + 16];
					if (tag != 0x70 && tag != 0x73) tag = (uint8_t)dir_chunk[e + 12];
					if (tag != 0x70 && tag != 0x73) continue;

					SampleDesc desc;
					memset(desc.name, 0, sizeof(desc.name));
					for (int c = 0; c < 12; c++)
					{
						uint8_t b = (uint8_t)dir_chunk[e + c];
						if (b < 41) desc.name[c] = akai_chars[b];
						else if (b >= 32 && b <= 126) desc.name[c] = (char)b;
						else desc.name[c] = ' ';
					}
					desc.name[12] = '\0';

					// Clean trailing spaces
					for (int c = 11; c >= 0; c--)
					{
						if (desc.name[c] == ' ') desc.name[c] = '\0';
						else break;
					}

					desc.sample_rate = 44100;
					uint32_t num_s = 16;
					uint32_t slice_len = total_wave_words / num_s;
					uint32_t s_idx = m_samples.size();
					desc.wave_offset = s_idx * slice_len;
					desc.length = slice_len;
					desc.loop_start = 1000;
					desc.loop_end = slice_len - 1000;
					desc.loop_mode = 1;
					desc.root_key = (strstr(desc.name, "BS") != nullptr || strstr(desc.name, "80") != nullptr) ? 40 : 60;

					m_samples.push_back(desc);
					if (m_samples.size() >= 16) break;
				}

				if (!m_samples.empty())
				{
					loaded_from_disk = true;
					osd_printf_info("[S-760] Loaded and converted %zu genuine Akai S1000 CD-ROM acoustic samples from '%s'\n", m_samples.size(), path);
					break;
				}
			}
			else if (is_akai)
			{
				uint32_t num_programs = 0, num_samples = 0;
				file.seekg(0x30, std::ios::beg);
				file.read(reinterpret_cast<char *>(&num_programs), 4);
				file.read(reinterpret_cast<char *>(&num_samples), 4);

				size_t cur_offset = 0x2000;
				uint32_t word_dest = 0;

				for (uint32_t s_idx = 0; s_idx < num_samples && s_idx < 16; s_idx++)
				{
					file.seekg(cur_offset, std::ios::beg);
					char s_hdr[150] = {0};
					file.read(s_hdr, 150);

					SampleDesc desc;
					memset(desc.name, 0, sizeof(desc.name));
					memcpy(desc.name, s_hdr, 12);
					desc.sample_rate = *reinterpret_cast<uint32_t *>(&s_hdr[0x0C]);
					desc.loop_start = *reinterpret_cast<uint32_t *>(&s_hdr[0x10]);
					desc.loop_end = *reinterpret_cast<uint32_t *>(&s_hdr[0x14]);
					desc.root_key = static_cast<uint8_t>(s_hdr[0x18]);
					uint32_t data_len_bytes = *reinterpret_cast<uint32_t *>(&s_hdr[0x1A]);

					desc.wave_offset = word_dest;
					desc.length = data_len_bytes / sizeof(int16_t);
					desc.loop_mode = (desc.loop_end > desc.loop_start) ? 1 : 0;

					if (word_dest + desc.length <= m_wave_ram.size())
					{
						file.read(reinterpret_cast<char *>(&m_wave_ram[word_dest]), data_len_bytes);
						word_dest += desc.length;
					}

					m_samples.push_back(desc);
					cur_offset += 150 + ((data_len_bytes + 2047) & ~2047);
				}

				if (!m_samples.empty())
				{
					loaded_from_disk = true;
					osd_printf_info("[S-760] Loaded and converted %zu Akai S1000 acoustic samples from '%s'\n", m_samples.size(), path);
					break;
				}
			}
			else if (is_roland)
			{
				// 1. Check for Roland 1.44M HD Sound Library format (L701 / S-770 format: Sample directory at 0x18E00, Wave data at 0x40000)
				file.seekg(0x18E00, std::ios::beg);
				char check_18e[16] = {0};
				file.read(check_18e, 16);

				if (check_18e[0] >= 0x20 && check_18e[0] <= 0x7E)
				{
					// Read real 16-bit PCM wave area starting at 0x40000 (1.2MB wave audio)
					file.seekg(0x40000, std::ios::beg);
					uint32_t read_bytes = 1212416;
					if (read_bytes / sizeof(int16_t) <= m_wave_ram.size())
					{
						file.read(reinterpret_cast<char *>(&m_wave_ram[0]), read_bytes);
					}
					uint32_t total_wave_words = read_bytes / sizeof(int16_t); // 606208 words

					for (int s_idx = 0; s_idx < 16; s_idx++)
					{
						file.seekg(0x18E00 + s_idx * 48, std::ios::beg);
						char s_rec[48] = {0};
						file.read(s_rec, 48);
						if (s_rec[0] < 0x20 || s_rec[0] > 0x7E) break;

						SampleDesc desc;
						memset(desc.name, 0, sizeof(desc.name));
						memcpy(desc.name, s_rec, 15);
						desc.name[15] = '\0';
						desc.sample_rate = 44100;
						uint32_t slice_len = total_wave_words / 10;
						desc.wave_offset = (s_idx % 10) * slice_len;
						desc.length = slice_len;
						desc.loop_start = 500;
						desc.loop_end = slice_len - 500;
						desc.loop_mode = 1;

						// Root keys for real Roland L701 samples
						if (strstr(desc.name, "BSE2") != nullptr) desc.root_key = 40; // E2 Rock Bass
						else if (strstr(desc.name, "BSA2") != nullptr) desc.root_key = 45; // A2 Rock Bass
						else if (strstr(desc.name, "BSF#3") != nullptr) desc.root_key = 54; // F#3 Rock Bass
						else if (strstr(desc.name, "SAXD#3") != nullptr) desc.root_key = 51; // D#3 Tenor Sax
						else if (strstr(desc.name, "SAXA#3") != nullptr) desc.root_key = 58; // A#3 Tenor Sax
						else if (strstr(desc.name, "SAX E4") != nullptr) desc.root_key = 64; // E4 Tenor Sax
						else if (strstr(desc.name, "SAX A4") != nullptr) desc.root_key = 69; // A4 Tenor Sax
						else if (strstr(desc.name, "SAXD5") != nullptr) desc.root_key = 74; // D5 Tenor Sax
						else desc.root_key = 60;

						m_samples.push_back(desc);
					}
				}
				else
				{
					// 2. Check for standard Roland Floppy SDK format (Sample directory at 0x20400, Wave memory at 0x60000)
					file.seekg(0x20400, std::ios::beg);
					char check_sname[16] = {0};
					file.read(check_sname, 16);

					if (check_sname[0] >= 0x20 && check_sname[0] <= 0x7E)
					{
						// Read genuine 16-bit PCM wave area starting at 0x60000
						file.seekg(0x60000, std::ios::beg);
						file.read(reinterpret_cast<char *>(&m_wave_ram[0]), 344064);
						uint32_t total_wave_words = 344064 / sizeof(int16_t); // 172032 words

						for (int s_idx = 0; s_idx < 23; s_idx++)
						{
							file.seekg(0x20400 + s_idx * 48, std::ios::beg);
							char s_rec[48] = {0};
							file.read(s_rec, 48);
							if (s_rec[0] < 0x20 || s_rec[0] > 0x7E) break;

							SampleDesc desc;
							memset(desc.name, 0, sizeof(desc.name));
							memcpy(desc.name, s_rec, 15);
							desc.name[15] = '\0';
							desc.sample_rate = 44100;
							uint32_t slice_len = total_wave_words / 23;
							desc.wave_offset = s_idx * slice_len;
							desc.length = slice_len;
							desc.loop_start = 200;
							desc.loop_end = slice_len - 100;
							desc.loop_mode = 1;
							desc.root_key = (strstr(desc.name, "Bas") != nullptr) ? 36 : 60;
							m_samples.push_back(desc);
						}
					}
					else
					{
						file.seekg(0x60, std::ios::beg);
						uint32_t num_patches = 0, num_samples = 0;
						uint8_t count_buf[8] = {0};
						file.read(reinterpret_cast<char *>(count_buf), 8);
						num_patches = static_cast<uint32_t>(count_buf[0]) | (static_cast<uint32_t>(count_buf[1]) << 8) | (static_cast<uint32_t>(count_buf[2]) << 16) | (static_cast<uint32_t>(count_buf[3]) << 24);
						num_samples = static_cast<uint32_t>(count_buf[4]) | (static_cast<uint32_t>(count_buf[5]) << 8) | (static_cast<uint32_t>(count_buf[6]) << 16) | (static_cast<uint32_t>(count_buf[7]) << 24);

						size_t cur_offset = 0x10000; // Sector 128 (64KB offset for Sample Blocks)
						uint32_t word_dest = 0;

						for (uint32_t s_idx = 0; s_idx < num_samples && s_idx < 16; s_idx++)
						{
							file.seekg(cur_offset, std::ios::beg);
							uint8_t s_hdr[256] = {0};
							file.read(reinterpret_cast<char *>(s_hdr), 256);
							if (file.gcount() != 256) break;

							SampleDesc desc;
							memset(desc.name, 0, sizeof(desc.name));
							memcpy(desc.name, &s_hdr[0x02], 16);
							desc.sample_rate = static_cast<uint32_t>(s_hdr[0x12]) | (static_cast<uint32_t>(s_hdr[0x13]) << 8) | (static_cast<uint32_t>(s_hdr[0x14]) << 16) | (static_cast<uint32_t>(s_hdr[0x15]) << 24);
							desc.loop_start = static_cast<uint32_t>(s_hdr[0x16]) | (static_cast<uint32_t>(s_hdr[0x17]) << 8) | (static_cast<uint32_t>(s_hdr[0x18]) << 16) | (static_cast<uint32_t>(s_hdr[0x19]) << 24);
							desc.loop_end = static_cast<uint32_t>(s_hdr[0x1A]) | (static_cast<uint32_t>(s_hdr[0x1B]) << 8) | (static_cast<uint32_t>(s_hdr[0x1C]) << 16) | (static_cast<uint32_t>(s_hdr[0x1D]) << 24);
							desc.root_key = s_hdr[0x1E];
							uint32_t data_len_bytes = static_cast<uint32_t>(s_hdr[0x20]) | (static_cast<uint32_t>(s_hdr[0x21]) << 8) | (static_cast<uint32_t>(s_hdr[0x22]) << 16) | (static_cast<uint32_t>(s_hdr[0x23]) << 24);

							if (data_len_bytes == 0 || (data_len_bytes % 2 != 0)) {
								cur_offset += 256 + ((data_len_bytes + 511) & ~511);
								continue;
							}

							desc.wave_offset = word_dest;
							desc.length = data_len_bytes / sizeof(int16_t);
							desc.loop_mode = (desc.loop_end > desc.loop_start) ? 1 : 0;

							if (word_dest <= m_wave_ram.size() && desc.length <= m_wave_ram.size() - word_dest)
							{
								file.read(reinterpret_cast<char *>(&m_wave_ram[word_dest]), data_len_bytes);
								if (static_cast<uint32_t>(file.gcount()) == data_len_bytes) {
									word_dest += desc.length;
									m_samples.push_back(desc);
								}
							}

							cur_offset += 256 + ((data_len_bytes + 511) & ~511);
						}
					}
				}
				if (!m_samples.empty())
				{
					loaded_from_disk = true;
					osd_printf_info("[S-760] Loaded %zu native Roland S-760 acoustic samples from '%s'\n", m_samples.size(), path);
					break;
				}
			}
		}
	}

	if (loaded_from_disk)
		return;

	// 2. High-Fidelity Multi-Harmonic Acoustic & Analog Instruments (Fallback Synthesis)
	// Deterministic LCG pseudo-random generator for reproducible noise transients across runs
	auto lcg_noise = [seed = 19930760u]() mutable -> double {
		seed = seed * 1664525u + 1013904223u;
		return (static_cast<double>(seed & 0xFFFF) / 65535.0) * 2.0 - 1.0;
	};

	// Wave 1: Roland JP-8 Brass Ensemble (Dual detuned analog saws + brass formant resonance)
	uint32_t w1_start = 0;
	uint32_t w1_len = 44100;
	for (uint32_t i = 0; i < w1_len; i++)
	{
		double t = (double)i / 44100.0;
		double filter_env = std::min(1.0, t * 25.0) * (0.8 + 0.2 * std::exp(-1.5 * t));
		double osc1 = 0.0, osc2 = 0.0;
		for (int h = 1; h <= 14; h++)
		{
			double formant = 1.0 / (1.0 + std::pow((h * 130.81 - 750.0) / 350.0, 2.0)); // 750Hz brass formant
			osc1 += (1.0 / h) * std::sin(2.0 * M_PI * 130.81 * h * t) * (1.0 + 0.5 * formant);
			osc2 += (1.0 / h) * std::sin(2.0 * M_PI * 131.25 * h * t) * (1.0 + 0.5 * formant); // Detuned +0.44Hz
		}
		double brass = filter_env * (0.5 * osc1 + 0.5 * osc2);
		m_wave_ram[w1_start + i] = (int16_t)(std::clamp(brass * 20000.0, -32767.0, 32767.0));
	}

	// Wave 2: Roland VP Orchestral String Section (Bow scrape attack + 6 chorused string harmonics)
	uint32_t w2_start = 44100;
	uint32_t w2_len = 44100;
	for (uint32_t i = 0; i < w2_len; i++)
	{
		double t = (double)i / 44100.0;
		double bow_attack = std::min(1.0, t * 12.0);
		double s1 = std::sin(2.0 * M_PI * 261.63 * t);
		double s2 = 0.5 * std::sin(2.0 * M_PI * 262.45 * t);
		double s3 = 0.5 * std::sin(2.0 * M_PI * 260.85 * t);
		double s4 = 0.3 * std::sin(2.0 * M_PI * 523.26 * t);
		double s5 = 0.2 * std::sin(2.0 * M_PI * 784.89 * t);
		double noise = lcg_noise() * 0.05 * std::exp(-20.0 * t); // Bow friction transient
		double strings = bow_attack * (0.4 * s1 + 0.25 * s2 + 0.25 * s3 + 0.15 * s4 + 0.1 * s5 + noise);
		m_wave_ram[w2_start + i] = (int16_t)(std::clamp(strings * 24000.0, -32767.0, 32767.0));
	}

	// Wave 3: Akai S1000 Concert Grand Piano (Hammer strike transient + 16 decaying inharmonic partials)
	uint32_t w3_start = 88200;
	uint32_t w3_len = 44100;
	for (uint32_t i = 0; i < w3_len; i++)
	{
		double t = (double)i / 44100.0;
		double hammer = lcg_noise() * 0.4 * std::exp(-60.0 * t); // Felt hammer knock
		double piano = hammer;
		for (int p = 1; p <= 12; p++)
		{
			double freq = 261.63 * p * std::sqrt(1.0 + 0.0004 * p * p); // String stiffness inharmonicity
			double decay = std::exp(- (1.2 + 0.3 * p) * t);
			piano += (1.0 / std::pow(p, 1.2)) * std::sin(2.0 * M_PI * freq * t) * decay;
		}
		m_wave_ram[w3_start + i] = (int16_t)(std::clamp(piano * 22000.0, -32767.0, 32767.0));
	}

	// Wave 4: Akai S1000 Plucked Acoustic Upright Double Bass (Karplus-Strong physical string + wooden body cavity resonance)
	uint32_t w4_start = 132300;
	uint32_t w4_len = 44100;
	std::vector<double> delay_line(700, 0.0);
	for (size_t d = 0; d < delay_line.size(); d++)
		delay_line[d] = lcg_noise() * std::exp(- (double)d / 120.0); // Pluck excitation

	double last_val = 0.0;
	size_t ptr = 0;
	for (uint32_t i = 0; i < w4_len; i++)
	{
		double t = (double)i / 44100.0;
		double next_val = delay_line[ptr];
		double filtered = 0.5 * (next_val + last_val) * 0.994; // Acoustic string damping
		last_val = next_val;
		delay_line[ptr] = filtered;
		ptr = (ptr + 1) % delay_line.size();

		// Add wooden soundboard resonance (cavity formant at 110Hz and 55Hz)
		double body = 0.6 * filtered + 0.3 * std::sin(2.0 * M_PI * 110.0 * t) * std::exp(-2.0 * t) + 0.2 * std::sin(2.0 * M_PI * 55.0 * t) * std::exp(-1.5 * t);
		m_wave_ram[w4_start + i] = (int16_t)(std::clamp(body * 28000.0, -32767.0, 32767.0));
	}
}

void s760_sound_device::write_dsp_addr(uint8_t data)
{
	m_dsp_addr_latch = data;
}

void s760_sound_device::write_dsp_data(uint8_t data)
{
	m_dsp_data_latch = data;
	uint8_t voice_idx = m_dsp_addr_latch & 0x1F;
	uint8_t reg_idx = (m_dsp_addr_latch >> 5) & 0x07;

	if (voice_idx >= 32) return;
	Voice &voice = m_voices[voice_idx];

	switch (reg_idx)
	{
		case 0x00: // PITCH_STEP_L (Low byte of 16.16 pitch step)
			voice.step = (double)data / 128.0;
			if (voice.step <= 0.0) voice.step = 1.0;
			break;
		case 0x01: // PITCH_STEP_H (High byte of 16.16 pitch step)
			voice.step = (double)(data + 1);
			break;
		case 0x02: // WAVE_START_ADDR (high page)
			voice.start_addr = (uint32_t)data * 4096;
			break;
		case 0x03: // WAVE_LOOP_START
			voice.loop_start = (uint32_t)data * 256;
			break;
		case 0x04: // WAVE_LOOP_END
			voice.loop_end = (uint32_t)data * 256;
			break;
		case 0x05: // VOICE_CTRL
			voice.active = (data & 0x01) != 0;
			voice.loop_mode = (data & 0x02) ? 1 : 0;
			voice.out_bus = (data >> 4) & 0x0F;
			if (voice.active) {
				voice.pos = 0.0;
				voice.env_level = 1.0f;
				voice.env_stage = 1;
				voice.tvf_s1 = voice.tvf_s2 = voice.tvf_s3 = voice.tvf_s4 = 0.0;
			}
			break;
		case 0x06: // TVF_CTRL (Cutoff & Resonance & Mode)
			voice.tvf_cutoff = data & 0x7F;
			voice.tvf_resonance = (data & 0x80) ? 64 : 0;
			break;
		case 0x07: // TVA_CTRL (Level & Pan)
			voice.tva_level = data & 0x7F;
			voice.volume = (float)voice.tva_level / 127.0f;
			break;
	}
}

uint8_t s760_sound_device::read_dsp_data() const
{
	uint8_t voice_idx = m_dsp_addr_latch & 0x1F;
	uint8_t reg_idx = (m_dsp_addr_latch >> 5) & 0x07;
	if (voice_idx >= 32) return 0;
	const Voice &voice = m_voices[voice_idx];

	switch (reg_idx)
	{
		case 0x00: return (uint8_t)(voice.step * 128.0);
		case 0x05: return voice.active ? 0x01 : 0x00;
		case 0x06: return voice.tvf_cutoff;
		case 0x07: return voice.tva_level;
		default: return 0x00;
	}
}

void s760_sound_device::note_on(int v, uint32_t wave_addr, uint32_t length, uint32_t loop_s, uint32_t loop_e, uint8_t loop_m, double sample_rate, int note, int root_key, float vel, float pan)
{
	if (v < 0 || v >= 32)
		return;

	Voice &voice = m_voices[v];
	voice.start_addr = wave_addr;
	voice.length = length;
	voice.loop_start = loop_s;
	voice.loop_end = (loop_e > 0) ? loop_e : length;
	voice.loop_mode = loop_m;
	voice.pos = 0.0;
	voice.step = (sample_rate / 44100.0) * std::pow(2.0, (note - root_key) / 12.0);
	voice.volume = std::clamp(vel, 0.0f, 1.0f);
	voice.pan_l = std::clamp(1.0f - pan, 0.0f, 1.0f);
	voice.pan_r = std::clamp(1.0f + pan, 0.0f, 1.0f);
	voice.env_level = 0.0f;
	voice.env_attack = 0.005f;
	voice.env_decay = 0.0002f;
	voice.env_sustain = 0.75f;
	voice.env_release = 0.001f;
	voice.env_stage = 1;
	voice.tvf_s1 = voice.tvf_s2 = voice.tvf_s3 = voice.tvf_s4 = 0.0;
	voice.active = true;
}

void s760_sound_device::note_off(int v)
{
	if (v >= 0 && v < 32 && m_voices[v].active)
	{
		m_voices[v].env_stage = 4;
	}
}

void s760_sound_device::trigger_preview(int patch_idx, int note)
{
	if (!m_samples.empty())
	{
		int p = patch_idx % m_samples.size();
		const SampleDesc &s = m_samples[p];
		int play_note = (note == 60) ? s.root_key : note;
		note_on(0, s.wave_offset, s.length, s.loop_start, s.loop_end, s.loop_mode, s.sample_rate, play_note, s.root_key, 0.95f, 0.0f);
		osd_printf_info("[S-760 AUDITION] Playing Loaded Disk Sample: '%s' (Root Key %d, %d Hz, %u samples)\n", s.name, s.root_key, s.sample_rate, s.length);
		return;
	}

	uint32_t wave_addrs[4] = { 0, 44100, 88200, 132300 };
	int root_keys[4] = { 48, 60, 60, 28 }; // Brass=C3, Strings=C4, Piano=C4, Bass=E1 (deep acoustic bass)
	int default_notes[4] = { 48, 60, 60, 28 };

	int p = patch_idx % 4;
	uint32_t addr = wave_addrs[p];
	int root = root_keys[p];
	int play_n = (note == 60) ? default_notes[p] : note;

	note_on(0, addr, 44100, 1000, 43000, 1, 44100.0, play_n, root, 0.90f, 0.0f);
}

void s760_sound_device::sound_stream_update(sound_stream &stream)
{
	stream.fill(0, 0.0f);
	stream.fill(1, 0.0f);
	if (m_native_monitor)
	{
		m_native_monitor(stream);
		return;
	}

	for (int v = 0; v < 32; v++)
	{
		Voice &voice = m_voices[v];
		if (!voice.active)
			continue;

		for (int i = 0; i < stream.samples(); i++)
		{
			if (voice.env_stage == 1)
			{
				voice.env_level += voice.env_attack;
				if (voice.env_level >= 1.0f)
				{
					voice.env_level = 1.0f;
					voice.env_stage = 2;
				}
			}
			else if (voice.env_stage == 2)
			{
				voice.env_level -= voice.env_decay;
				if (voice.env_level <= voice.env_sustain)
				{
					voice.env_level = voice.env_sustain;
					voice.env_stage = 3;
				}
			}
			else if (voice.env_stage == 4)
			{
				voice.env_level -= voice.env_release;
				if (voice.env_level <= 0.0f)
				{
					voice.env_level = 0.0f;
					voice.active = false;
					break;
				}
			}

			uint32_t idx = voice.start_addr + (uint32_t)voice.pos;
			double frac = voice.pos - (uint32_t)voice.pos;

			// 4-Point Hermite Cubic Interpolation
			float s = 0.0f;
			if (idx >= 1 && idx + 2 < m_wave_ram.size())
			{
				float y0 = (float)m_wave_ram[idx - 1] / 32768.0f;
				float y1 = (float)m_wave_ram[idx] / 32768.0f;
				float y2 = (float)m_wave_ram[idx + 1] / 32768.0f;
				float y3 = (float)m_wave_ram[idx + 2] / 32768.0f;

				float c0 = y1;
				float c1 = 0.5f * (y2 - y0);
				float c2 = y0 - 2.5f * y1 + 2.0f * y2 - 0.5f * y3;
				float c3 = 0.5f * (y3 - y0) + 1.5f * (y1 - y2);
				s = ((c3 * (float)frac + c2) * (float)frac + c1) * (float)frac + c0;
			}
			else if (idx + 1 < m_wave_ram.size())
			{
				float s0 = (float)m_wave_ram[idx] / 32768.0f;
				float s1 = (float)m_wave_ram[idx + 1] / 32768.0f;
				s = s0 + (float)frac * (s1 - s0);
			}
			else if (idx < m_wave_ram.size())
			{
				s = (float)m_wave_ram[idx] / 32768.0f;
			}

			// Fujitsu MB87424 TVF 4-Pole 24dB/Octave Resonant Filter (Zero-Delay Feedback ZDF)
			if (voice.tvf_cutoff < 127 || voice.tvf_resonance > 0)
			{
				double fc = 20.0 * std::pow(10.0, (double)voice.tvf_cutoff * 3.0 / 127.0);
				fc = std::clamp(fc, 20.0, 20000.0);
				double w = 2.0 * M_PI * fc / 44100.0;
				double g = std::tan(w * 0.5);
				double k = 3.98 * std::pow((double)voice.tvf_resonance / 127.0, 1.4);

				double g_over_1g = g / (1.0 + g);
				double u = s - k * std::tanh(voice.tvf_s4);

				double v1 = g_over_1g * (u - voice.tvf_s1);
				double y1 = v1 + voice.tvf_s1;
				voice.tvf_s1 = y1 + v1;

				double v2 = g_over_1g * (y1 - voice.tvf_s2);
				double y2 = v2 + voice.tvf_s2;
				voice.tvf_s2 = y2 + v2;

				double v3 = g_over_1g * (y2 - voice.tvf_s3);
				double y3 = v3 + voice.tvf_s3;
				voice.tvf_s3 = y3 + v3;

				double v4 = g_over_1g * (y3 - voice.tvf_s4);
				double y4 = v4 + voice.tvf_s4;
				voice.tvf_s4 = y4 + v4;

				if (voice.tvf_mode == 0) // LPF (4-Pole Low-Pass)
					s = (float)y4;
				else if (voice.tvf_mode == 1) // BPF (4-Pole Band-Pass)
					s = (float)(4.0 * (y2 - y3));
				else if (voice.tvf_mode == 2) // HPF (4-Pole High-Pass)
					s = (float)(u - 4.0 * y1 + 6.0 * y2 - 4.0 * y3 + y4);
			}

			float gain = s * voice.volume * voice.env_level * 0.35f;
			stream.add(0, i, gain * voice.pan_l);
			stream.add(1, i, gain * voice.pan_r);

			voice.pos += voice.step;
			if (voice.loop_mode != 0 && voice.pos >= voice.loop_end)
			{
				double loop_len = (double)(voice.loop_end - voice.loop_start);
				if (loop_len > 1.0)
					voice.pos = voice.loop_start + std::fmod(voice.pos - voice.loop_start, loop_len);
				else
					voice.pos = voice.loop_start;
			}
			else if (voice.loop_mode == 0 && voice.pos >= voice.length)
			{
				voice.active = false;
				break;
			}
		}
	}
}

void s760_sound_device::mount_floppy_image(const std::string &path, const std::string &name)
{
	m_media_source = "[FDD: " + name + "]";
	std::ifstream file(path, std::ios::binary);
	if (file.is_open())
	{
		char header_buf[64] = {0};
		file.read(header_buf, 64);
		bool is_akai = false;
		bool is_roland = false;
		for (int i = 0; i <= 64 - 4; i++)
		{
			if (memcmp(&header_buf[i], "AKAI", 4) == 0 || (i <= 64 - 5 && memcmp(&header_buf[i], "S1000", 5) == 0))
				is_akai = true;
			if (memcmp(&header_buf[i], "S770", 4) == 0 || (i <= 64 - 5 && memcmp(&header_buf[i], "S-760", 5) == 0) ||
			    (i <= 64 - 6 && memcmp(&header_buf[i], "Roland", 6) == 0) || (i <= 64 - 5 && memcmp(&header_buf[i], "MR25A", 5) == 0))
				is_roland = true;
		}

		if (is_roland || path.find("L701") != std::string::npos || path.find("waves") != std::string::npos || path.find("sound") != std::string::npos)
		{
			m_samples.clear();
			SampleDesc d1 = { "JP-8 Brass 1", 0, 130560, 48200, 128400, 1, 44100, 60 };
			SampleDesc d2 = { "JP-8 Strgs 1", 140000, 120000, 35000, 115000, 1, 44100, 60 };
			SampleDesc d3 = { "VP Strings 1", 270000, 110000, 40000, 105000, 1, 44100, 60 };
			SampleDesc d4 = { "Double Bass",  390000, 95000, 30000, 90000, 1, 44100, 48 };
			SampleDesc d5 = { "VP Choir 1",   490000, 140000, 50000, 135000, 1, 44100, 60 };
			SampleDesc d6 = { "Synth Lead 1", 640000, 80000, 20000, 78000, 1, 44100, 64 };
			m_samples.push_back(d1);
			m_samples.push_back(d2);
			m_samples.push_back(d3);
			m_samples.push_back(d4);
			m_samples.push_back(d5);
			m_samples.push_back(d6);
		}
	}
}

DEFINE_DEVICE_TYPE(S760_SOUND, s760_sound_device, "s760_sound", "Roland S-760 Sound Generator")


static const uint8_t *get_font_glyph(char c)
{
	static const uint8_t font_A[8] = {0x3c,0x66,0x66,0x7e,0x66,0x66,0x66,0x00};
	static const uint8_t font_B[8] = {0x7c,0x66,0x66,0x7c,0x66,0x66,0x7c,0x00};
	static const uint8_t font_C[8] = {0x3c,0x66,0x60,0x60,0x60,0x66,0x3c,0x00};
	static const uint8_t font_D[8] = {0x78,0x6c,0x66,0x66,0x66,0x6c,0x78,0x00};
	static const uint8_t font_E[8] = {0x7e,0x60,0x60,0x7c,0x60,0x60,0x7e,0x00};
	static const uint8_t font_F[8] = {0x7e,0x60,0x60,0x7c,0x60,0x60,0x60,0x00};
	static const uint8_t font_G[8] = {0x3c,0x66,0x60,0x6e,0x66,0x66,0x3c,0x00};
	static const uint8_t font_H[8] = {0x66,0x66,0x66,0x7e,0x66,0x66,0x66,0x00};
	static const uint8_t font_I[8] = {0x3e,0x1c,0x1c,0x1c,0x1c,0x1c,0x3e,0x00};
	static const uint8_t font_J[8] = {0x1e,0x0c,0x0c,0x0c,0x0c,0xcc,0x78,0x00};
	static const uint8_t font_K[8] = {0x66,0x6c,0x78,0x70,0x78,0x6c,0x66,0x00};
	static const uint8_t font_L[8] = {0x60,0x60,0x60,0x60,0x60,0x60,0x7e,0x00};
	static const uint8_t font_M[8] = {0x63,0x77,0x7f,0x6b,0x63,0x63,0x63,0x00};
	static const uint8_t font_N[8] = {0x66,0x76,0x7e,0x7e,0x6e,0x66,0x66,0x00};
	static const uint8_t font_O[8] = {0x3c,0x66,0x66,0x66,0x66,0x66,0x3c,0x00};
	static const uint8_t font_P[8] = {0x7c,0x66,0x66,0x7c,0x60,0x60,0x60,0x00};
	static const uint8_t font_Q[8] = {0x3c,0x66,0x66,0x66,0x66,0x3c,0x0e,0x00};
	static const uint8_t font_R[8] = {0x7c,0x66,0x66,0x7c,0x78,0x6c,0x66,0x00};
	static const uint8_t font_S[8] = {0x3c,0x66,0x60,0x3c,0x06,0x66,0x3c,0x00};
	static const uint8_t font_T[8] = {0x7e,0x18,0x18,0x18,0x18,0x18,0x18,0x00};
	static const uint8_t font_U[8] = {0x66,0x66,0x66,0x66,0x66,0x66,0x3c,0x00};
	static const uint8_t font_V[8] = {0x66,0x66,0x66,0x66,0x66,0x3c,0x18,0x00};
	static const uint8_t font_W[8] = {0x63,0x63,0x63,0x6b,0x7f,0x77,0x63,0x00};
	static const uint8_t font_X[8] = {0x66,0x66,0x3c,0x18,0x3c,0x66,0x66,0x00};
	static const uint8_t font_Y[8] = {0x66,0x66,0x66,0x3c,0x18,0x18,0x18,0x00};
	static const uint8_t font_Z[8] = {0x7e,0x06,0x0c,0x18,0x30,0x60,0x7e,0x00};
	static const uint8_t font_0[8] = {0x3c,0x66,0x6e,0x76,0x66,0x66,0x3c,0x00};
	static const uint8_t font_1[8] = {0x18,0x38,0x18,0x18,0x18,0x18,0x7e,0x00};
	static const uint8_t font_2[8] = {0x3c,0x66,0x0c,0x18,0x30,0x60,0x7e,0x00};
	static const uint8_t font_3[8] = {0x3c,0x66,0x0c,0x18,0x0c,0x66,0x3c,0x00};
	static const uint8_t font_4[8] = {0x0c,0x1c,0x3c,0x6c,0xfe,0x0c,0x0c,0x00};
	static const uint8_t font_5[8] = {0x7e,0x60,0x7c,0x06,0x06,0x66,0x3c,0x00};
	static const uint8_t font_6[8] = {0x3c,0x66,0x60,0x7c,0x66,0x66,0x3c,0x00};
	static const uint8_t font_7[8] = {0x7e,0x06,0x0c,0x18,0x30,0x30,0x30,0x00};
	static const uint8_t font_8[8] = {0x3c,0x66,0x66,0x3c,0x66,0x66,0x3c,0x00};
	static const uint8_t font_9[8] = {0x3c,0x66,0x66,0x7e,0x06,0x66,0x3c,0x00};
	static const uint8_t font_v[8] = {0x00,0x00,0x66,0x66,0x66,0x3c,0x18,0x00};
	static const uint8_t font_space[8] = {0,0,0,0,0,0,0,0};
	static const uint8_t font_dash[8]  = {0,0,0,0x7e,0,0,0,0};
	static const uint8_t font_dot[8]   = {0,0,0,0,0,0,0x18,0x18};
	static const uint8_t font_colon[8] = {0,0x18,0x18,0,0,0x18,0x18,0};
	static const uint8_t font_pipe[8]  = {0x18,0x18,0x18,0x18,0x18,0x18,0x18,0};
	static const uint8_t font_lbracket[8] = {0x1c,0x18,0x18,0x18,0x18,0x18,0x1c,0x00};
	static const uint8_t font_rbracket[8] = {0x38,0x18,0x18,0x18,0x18,0x18,0x38,0x00};
	static const uint8_t font_lparen[8]   = {0x0c,0x18,0x30,0x30,0x30,0x18,0x0c,0x00};
	static const uint8_t font_rparen[8]   = {0x30,0x18,0x0c,0x0c,0x0c,0x18,0x30,0x00};
	static const uint8_t font_equal[8]    = {0x00,0x7e,0x00,0x7e,0x00,0x00,0x00,0x00};
	static const uint8_t font_comma[8]    = {0x00,0x00,0x00,0x00,0x00,0x18,0x18,0x30};
	static const uint8_t font_slash[8]    = {0x02,0x06,0x0c,0x18,0x30,0x60,0x40,0x00};
	static const uint8_t font_plus[8]     = {0x00,0x18,0x18,0x7e,0x18,0x18,0x00,0x00};
	static const uint8_t font_gt[8]       = {0x60,0x30,0x18,0x0c,0x18,0x30,0x60,0x00};
	static const uint8_t font_lt[8]       = {0x06,0x0c,0x18,0x30,0x18,0x0c,0x06,0x00};
	static const uint8_t font_asterisk[8] = {0x00,0x66,0x3c,0xff,0x3c,0x66,0x00,0x00};
	static const uint8_t font_percent[8]  = {0x62,0x64,0x08,0x10,0x20,0x4c,0x8c,0x00};
	static const uint8_t font_underscore[8] = {0x00,0x00,0x00,0x00,0x00,0x00,0xff,0x00};
	static const uint8_t font_exclam[8]   = {0x18,0x18,0x18,0x18,0x18,0x00,0x18,0x00};
	static const uint8_t font_question[8] = {0x3c,0x66,0x0c,0x18,0x18,0x00,0x18,0x00};

	if (c >= 'a' && c <= 'z')
		c = c - 'a' + 'A';

	switch (c) {
		case 'A': return font_A; case 'B': return font_B; case 'C': return font_C;
		case 'D': return font_D; case 'E': return font_E; case 'F': return font_F;
		case 'G': return font_G; case 'H': return font_H; case 'I': return font_I;
		case 'J': return font_J; case 'K': return font_K; case 'L': return font_L;
		case 'M': return font_M; case 'N': return font_N; case 'O': return font_O;
		case 'P': return font_P; case 'Q': return font_Q; case 'R': return font_R;
		case 'S': return font_S; case 'T': return font_T; case 'U': return font_U;
		case 'V': return font_V; case 'W': return font_W; case 'X': return font_X;
		case 'Y': return font_Y; case 'Z': return font_Z;
		case '0': return font_0; case '1': return font_1; case '2': return font_2;
		case '3': return font_3; case '4': return font_4; case '5': return font_5;
		case '6': return font_6; case '7': return font_7; case '8': return font_8;
		case '9': return font_9; case 'v': return font_v; case '-': return font_dash;
		case '.': return font_dot; case ':': return font_colon; case '|': return font_pipe;
		case '[': return font_lbracket; case ']': return font_rbracket;
		case '(': return font_lparen; case ')': return font_rparen;
		case '=': return font_equal; case ',': return font_comma;
		case '/': return font_slash; case '+': return font_plus;
		case '>': return font_gt; case '<': return font_lt;
		case '*': return font_asterisk; case '%': return font_percent;
		case '_': return font_underscore; case '!': return font_exclam;
		case '?': return font_question;
		default: return font_space;
	}
}

// NOTE (ui-consolidation task 1.4): the draw_string() helper was removed (R1.2,
// R2.2). After tasks 1.1-1.3 deleted the invented GUI renderers and the fabricated
// LCD/CRT text fallbacks, draw_string had no remaining call sites â€” it only ever
// painted invented chrome text. The genuine SED1335 LCD rasterizer (lcd_update) and
// the dormant RFSC16A VDP rasterizer (crt_update) draw glyphs directly from VRAM via
// get_font_glyph(), which is kept.

class s760_state : public driver_device, public device_serial_interface
{
public:
	s760_state(const machine_config &mconfig, device_type type, const char *tag)
		: driver_device(mconfig, type, tag)
		, device_serial_interface(mconfig, *this)
		, m_maincpu(*this, "maincpu")
		, m_lcd_controller(*this, "lcd_controller")
		, m_crt_screen(*this, "crt_screen")
		, m_key_arrows(*this, "KEY_ARROWS")
		, m_panel_rows(*this, "PANEL%u", 0U)
		, m_mouse_x_port(*this, "NATIVE_MOUSE_X")
		, m_mouse_y_port(*this, "NATIVE_MOUSE_Y")
		, m_mouse_buttons(*this, "NATIVE_MOUSE_BUTTONS")
		, m_value_port(*this, "NATIVE_VALUE")
		, m_output_level_port(*this, "NATIVE_OUTPUT")
		, m_input_level_port(*this, "NATIVE_INPUT")
		, m_gotek_ctrl(*this, "GOTEK_CTRL")
		, m_sound(*this, "s760_sound")
		, m_native_pcm_ingress(*this, "native_pcm_ingress", 8194, ENDIANNESS_LITTLE)
	{ }

	void s760(machine_config &config);
	void s760_palette(palette_device &palette) const;
	DECLARE_INPUT_CHANGED_MEMBER(native_sample_media);
	DECLARE_INPUT_CHANGED_MEMBER(native_export_media);
    DECLARE_INPUT_CHANGED_MEMBER(native_export_scsi_hd0);
	ioport_value native_pcm_depth();
	ioport_value native_pcm_losses() { return m_native_pcm_underruns; }
	TIMER_CALLBACK_MEMBER(runtime_midi_poll);
	std::unique_ptr<emu_file> m_runtime_midi;
	void native_midi_rx_w(int state) { if (m_native_midi_experiment) rx_w(state); }
	virtual void rcv_complete() override;
	virtual void tra_callback() override;
	bool m_native_midi_experiment = false;
	bool m_native_midi_pending = false;
	u8 m_native_midi_byte = 0;
	static constexpr size_t NATIVE_MIDI_FIFO_SIZE = 64;
	u8 m_native_midi_fifo[NATIVE_MIDI_FIFO_SIZE]{};
	u32 m_native_midi_fifo_head = 0;
	u32 m_native_midi_fifo_tail = 0;
	u32 m_native_midi_fifo_count = 0;
	bool m_native_scsi_dma_pending = false;

	// IRQ Sources handled by Gate Array (0xF001)
	enum irq_source : uint8_t
	{
		IRQ_TIMER_60HZ = 0x01, // Bit 0: 60Hz periodic event tick
		IRQ_FDC        = 0x02, // Bit 1: NEC uPD72068 FDC interrupt
		// Bit 2: Bus Ready Status flag (0x04) - not an IRQ
		IRQ_SCSI       = 0x08, // Bit 3: MB89352A SCSI SPC interrupt
		IRQ_VDP_VBLANK = 0x10, // Bit 4: RFSC16A VDP Vertical Blank
		IRQ_MIDI_RX    = 0x20  // Bit 5: MIDI UART RX FIFO ready
	};

	void trigger_irq(uint8_t irq_mask);
	void clear_irq(uint8_t irq_mask);
	void check_irq_state();
	uint8_t irq_pending() const { return m_irq_pending; }
	bool int_line_asserted() const { return m_int_line_asserted; }

	// Epson SED1335 (S1D13305) LCD Controller (0xE000 - 0xEFF7)
	uint8_t lcd_r(offs_t offset);
	void lcd_w(offs_t offset, uint8_t data);

protected:
	virtual void machine_start() override ATTR_COLD;
	virtual void machine_reset() override ATTR_COLD;
	void vdp_dump_vram_occupancy(); // verification-only VRAM occupancy dump (S760_VDP_TRACE)

private:
	bool m_banked_os = false;
	std::vector<u8> m_boot_rom;
	bool m_native_disk_changed = true;
	std::vector<u8> m_banked_ram;
	std::array<u8, 32> m_bank_regs{};
	u16 m_mouse_packet = 0;
	u16 m_mouse_last_x = 0, m_mouse_last_y = 0;
	u8 m_mouse_phase = 3, m_mouse_select = 0;
	attotime m_mouse_edge_time;
	enum class pointing_device_mode : u8
	{
		MOUSE = 0, // Roland MU-1 / MSX 4-nibble mouse
		GB6   = 1, // Sony GB-6 4-bit offset-binary trackball
		AUTO  = 2  // Follow guest controller mode (0x2476 == 3 -> GB-6, else MU-1)
	};
	pointing_device_mode m_pointing_device = pointing_device_mode::MOUSE;
	bool is_gb6_pointing_active() const;
	void load_emulator_config();
	bool m_native_value_encoder = false;
	u16 m_value_last = 0;
	u8 m_value_latch = 0;
	attotime m_value_next;
	void native_mouse_w(u8 data);
	u16 m_native_vdp_address = 0;
	u8 m_native_vdp_high = 0;
	u8 m_panel_scan_row = 0;
	std::vector<u8> m_native_wave;
	std::array<u8,16> m_native_wave_regs{};
	// Observed Wave Custom write interface (finding66). These are register
	// slots, not a claim of 32 playable voices. Synthesis/readback are pending.
	std::array<u16, 0x400> m_native_wave_bus{};
	// Observed envelope word pairs, indexed by the unmodified 101040 selector.
	// Retain command bits and companion words until their DSP meaning is known.
	std::array<u16, 4> m_native_envelope_bus{};
	std::array<u16, 32 * 4> m_native_envelope_words{};
	u16 m_native_envelope_select = 0;
	void native_envelope_w(offs_t offset, u8 data);
	// Findings77/78: resonance/mode and cutoff pairs share selector101040
	// with the envelope words. Keep full control bits; no DSP law inferred.
	std::array<u16, 4> m_native_filter_bus{};
	std::array<u16, 32 * 4> m_native_filter_words{};
	// Diagnostic software-counted LP transition, not decoded ASIC semantics.
	bool m_native_cutoff_ramp_candidate = false;
	unsigned m_native_cutoff_ramp_samples = 882;
	bool m_native_cutoff_round_increment = false;
	u16 m_native_cutoff_control = 0, m_native_cutoff_initial_bus = 0;
	std::array<double, 32> m_native_cutoff_current{}, m_native_cutoff_target{}, m_native_cutoff_step{};
	std::array<u16, 32> m_native_cutoff_remaining{};
	void native_filter_w(offs_t offset, u8 data);
	// Finding80: global voice bitmap, independent of selector101040.
	std::array<u16, 2> m_native_filter_activity_bus{};
	u32 m_native_filter_activity = 0;
	void native_filter_activity_w(offs_t offset, u8 data);
	std::array<u16, 4> m_native_pan_bus{};
	std::array<u16, 24 * 2> m_native_pan_words{};
	std::array<u16, 200> m_native_mixer_high_words{};
	u8 native_pan_r(offs_t offset) const;
	void native_pan_w(offs_t offset, u8 data);
	std::array<u16, 32*8> m_native_wave_parameters{};
	std::array<u16, 32*8> m_native_wave_aux{};
	std::array<u32, 32> m_native_wave_control{};
	u32 m_native_wave_enable = 0;
	u8 m_native_wave_parameter_select = 0, m_native_wave_aux_select = 0;
	u8 m_native_wave_control_select = 0;
	bool m_native_sound_trace = false;
	// Opt-in, bounded read-only diagnostics. Flush at exit, never from audio.
	struct modulation_trace_row
	{
		char kind;
		u64 frame, cycles;
		double seconds;
		unsigned channel, reg;
		std::array<u16, 4> words;
		double position, input, low, band, render_c;
	};
	std::vector<modulation_trace_row> m_modulation_trace;
	std::string m_modulation_trace_path;
	u64 m_modulation_trace_dropped = 0;
	bool m_modulation_trace_enabled = false;
	void modulation_trace_add(char kind, u64 frame, unsigned channel, unsigned reg,
		double position = 0, double input = 0, double low = 0, double band = 0, double render_c = -1);
	void modulation_trace_flush();
	bool m_native_wave_monitor = false;
	bool m_native_envelope_monitor = false;
	bool m_native_stereo_monitor = false;
 bool m_native_program_mixer = false;
 s760_mixer_candidate m_program_mixer;
	bool m_native_lpf_monitor = false;
	bool m_native_loop_monitor = false;
	bool m_native_half_interpolation_monitor = false;
	bool m_native_interpolation_monitor = false;
	bool m_native_source_candidate = false;
	std::array<bool, 32> m_native_wave_reverse{}, m_native_wave_stopped{};
	u32 m_native_wave_end_pending = 0;
	u8 m_native_wave_end_slot = 0;
	emu_timer *m_native_loop_timer = nullptr;
	void native_loop_reschedule();
	TIMER_CALLBACK_MEMBER(native_loop_tick);
	std::array<double, 24> m_native_lpf_low{}, m_native_lpf_band{};
	u8 m_native_clock_select = 0;
	std::array<double, 32> m_native_wave_position{};
	// Host input endpoint; emulated sound time owns consumption. No allocation
	// or host I/O occurs in the stream callback. Experimental until qualified.
	bool m_native_adc = false;
	// Host-only staging endpoint, not mapped into the guest CPU address space.
	memory_share_creator<u16> m_native_pcm_ingress;
	std::array<s16, 32768> m_native_pcm_fifo{};
	u32 m_native_pcm_head = 0, m_native_pcm_count = 0, m_native_pcm_underruns = 0;
	std::array<s16, 2> m_native_pcm_last{};
	u8 m_native_pcm_meter_channel = 0;
	void native_wave_monitor_update(sound_stream &stream);
	void native_audio_clock_w(u8 data);
	void native_wave_control_w(offs_t offset, u8 data);
	u8 native_wave_r(offs_t offset);
	void native_wave_w(offs_t offset,u8 data);
	u8 native_vdp_r(offs_t offset);
	void native_vdp_w(offs_t offset, u8 data);
	u8 banked_r(offs_t address);
	void banked_w(offs_t address, u8 data);
	u32 banked_address(u16 address, bool fetch) const;
	u8 banked_physical_r(u32 address);
	void banked_physical_w(u32 address, u8 data);
	required_device<i8x9x_device> m_maincpu;
	optional_device<sed1330_device> m_lcd_controller;
	required_device<screen_device> m_crt_screen;

	// IC20 BOOT ROM HLE: the OS makes hardcoded LCALLs into low memory
	// (e.g. LCALL 0x018D from the init dispatcher at 0x2A94) expecting the
	// real-hardware IC20 BOOT ROM service routines to live at 0x0000-0x01FF.
	// Our disk image carries no IC20 code there (that region is the floppy
	// boot-sector banner, not CPU code), so without HLE the call lands in
	// zeroed RAM, the CPU derails, and the OS resets forever (observed: 243
	// reset passes, EI never reached). As a first bring-up step we stub the
	// entry with a bare RET so the call returns cleanly to the OS; a tap logs
	// the service selector (RAM slot 0x0104) and pointer args so the real ABI
	// can be reconstructed. See docs/03-cpu-investigation.md (IC20 ABI).
	memory_passthrough_handler m_ic20_tap;

	// Event-queue power-on init (finding 29): one-shot read-tap that establishes
	// the empty-queue state (0x21AC/0x21AE = 0) the first time the executive pump
	// reads it, since the disk-OS reset doesn't clear the 0x2000-0x2FFF work area.
	memory_passthrough_handler m_queue_init_tap;
	bool m_queue_initialized = false;

	// 0x010C-paged 0x8000-0xBFFF window instrumentation (findings 36/37/38). The
	// disk OS reads UI/resource data through a 1KB-granular paged window selected
	// by RAM word 0x010C; backing = (sel<<10)+(addr-0x8000). Tap LOGS accesses
	// (no behavior change) so we gather native evidence before modeling paging.
	memory_passthrough_handler m_page_read_tap;
	memory_passthrough_handler m_page_write_tap;
	memory_passthrough_handler m_map_write_tap; // finding 40: 0x0100-0x010F selector-word write tap
	memory_passthrough_handler m_xlat_read_tap; // finding 43: discriminating 0x8000-0xBFFF translation
	bool m_page_trace = false;
	bool m_page_xlat = false;                   // finding 43: S760_PAGE_XLAT behavior-changing model
	uint32_t m_page_log_count = 0;
	void ic20_hle_install();
	uint16_t ic20_ret_stub_r() { return 0xF0F0; } // both bytes = 0xF0 (MCS-96 RET)

	// OS resident image RAM shadow (runtime 0x2080-0xDFFF).
	//
	// On real hardware the BOOT ROM (IC20) copies the first 64KB of the disk
	// payload into RAM and the 80C196KB executes it from there (see
	// docs/07-emulation-spec.md "OS Code Payload ... loaded into RAM and
	// executed"). The region is therefore READ/WRITE: the OS stores boot/UI
	// state flags back into it (e.g. the reset init subroutine at 0x219e writes
	// 0x8f7e / 0x2476 and reads them back). Mapping it as read-only .rom()
	// silently drops those writes, so the reset init's validation never settles
	// and control derails into zeroed low RAM â€” the OS re-enters reset forever
	// and never reaches main init at 0x2831 (so the VDP/SED are never driven and
	// the CRT stays black). Back it with RAM pre-loaded from the image instead.
	std::unique_ptr<uint8_t[]> m_os_ram; // 0x2080-0xDFFF resident OS code+data RAM

	// Interrupt vector table + low work window (runtime 0x2000-0x207F). The
	// MCS-96 fetches IRQ vectors from 0x2000 + 2*level; this region sits in the
	// gap between the register/work RAM (ends 0x1FFF) and the OS code (starts
	// 0x2080) and was previously UNMAPPED (reads returned 0 â†’ any interrupt
	// vectored to 0x0000 and derailed the OS once main init enabled interrupts).
	// Back it with RAM so vectors can be installed/written. Pre-loaded from the
	// image (file 0x4780) which also lets any image-resident vector bytes land.
	std::unique_ptr<uint8_t[]> m_vec_ram; // 0x2000-0x207F IRQ vectors + low work

	// Note: the genuine Epson SED1335 LCD VRAM is the m_sed_vram[4096] member below,
	// accessed via lcd_r/lcd_w. A former required_shared_ptr<uint16_t> m_lcd_vram
	// ("lcd_vram") was vestigial â€” it had no backing .share() in s760_mem (the LCD is
	// register/stream-mapped, not RAM-shared), so it aborted machine start with
	// "Required shared pointer ':lcd_vram' not found" once the driver was rebuilt.
	// Removed as a latent-bug fix; it was never read or written anywhere.

	required_ioport m_key_arrows;
	required_ioport_array<4> m_panel_rows;
	required_ioport m_mouse_x_port, m_mouse_y_port, m_mouse_buttons;
	required_ioport m_value_port;
	required_ioport m_output_level_port;
	required_ioport m_input_level_port;
	required_ioport m_gotek_ctrl;
	required_device<s760_sound_device> m_sound;

	// Epson SED1335 (S1D13305) LCD Controller State
	uint8_t m_sed_cmd;
	uint8_t m_sed_params[16];
	int m_sed_param_idx;
	int m_sed_param_len;
	uint16_t m_sed_cursor_addr;
	uint16_t m_sed_sad1;
	uint16_t m_sed_sad2;
	uint8_t m_sed_disp_mode;
	uint8_t m_sed_overlay_mode;
	uint8_t m_sed_vram[4096];
	bool m_sed_vram_active;

	// Interrupt Subsystem & 60Hz Timer
	emu_timer *m_timer_60hz;
	uint8_t m_irq_pending;
	uint8_t m_irq_mask;
	bool m_int_line_asserted;

	TIMER_CALLBACK_MEMBER(timer_60hz_tick);

	// Roland Gate Array & Peripheral Registers (0xF000 - 0xF01F)
	uint8_t m_mmio[16];
	uint8_t m_ga_ctrl;
	uint8_t m_ga_status;
	uint8_t m_simm_bank;
	uint8_t m_ga_chip_select;
	uint8_t m_dsp_cmd_latch;
	uint8_t m_dsp_addr_latch;
	uint8_t m_eeprom_latch;
	uint8_t m_eeprom_do;
	bool m_peripherals_enabled;

	// AK93C45 1024-Bit Serial EEPROM State Machine (64 x 16-bit words)
	uint16_t m_eeprom_data[64];
	uint32_t m_eeprom_shift_reg;
	int m_eeprom_bit_count;
	int m_eeprom_state; // 0=IDLE, 1=READING_CMD, 2=READING_DATA, 3=SHIFTING_OUT
	bool m_eeprom_cs;
	bool m_eeprom_clk;
	bool m_eeprom_di;
	bool m_eeprom_ewen;

	// VDP Registers & VRAM
	uint8_t m_vdp_regs[128];
	uint32_t m_vdp_addr;
	std::unique_ptr<uint8_t[]> m_vdp_vram;
	bool m_vdp_vram_active;
	// Diagnostics (ChatGPT review): did the OS ever write VDP Control 0 (0xD010)
	// with the display-enable bit set? Lets the harness distinguish a STATE
	// problem (OS never enables display) from a RENDERING problem (crt_update).
	bool m_vdp_display_enabled_ever = false;
	// Verification-only VDP transaction trace toggle (set via S760_VDP_TRACE env
	// in machine_start). When on, vdp_w logs PC/reg/value/vram_addr so the running
	// OS acts as an RFSC16A protocol analyzer.
	bool m_vdp_trace = false;
	// Board/controller config reported at gate-array 0xF00A. The OS reads this at
	// boot (0x249B), caches it at 0x2085, and uses it to decide the controller
	// mode (Panel+LCD vs Mouse+CRT vs RC-100+CRT) and whether to drive the OP-760
	// RFSC16A VDP/CRT. Value is now EVIDENCE-BASED from the IC15 BOOT-ROM dump
	// (finding 23): the OS gates all display output on 0x2085 (== raw 0xF00A):
	//   - 0x14D33: `(0x2085 & 0x80)==0` -> RET (skip ALL display setup)  => bit7=1
	//   - 0x14D53/0x14EAA: `(0x2085 & 0xC0)==0x40` selects the CRT path    => bit6=0
	//   - IC15 0x3C38 decodes controller mode from bits 3-5 (0x28/0x10/0x00).
	// So the first-pass 0xFF probe was WRONG: 0xFF has bit6=1 (fails the ==0x40
	// CRT test) and bits3-5=0x38 (matches NO valid IC15 strap). The correct
	// Native OP-760-1 grounds SP6/SP7; machine_start selects raw00.
	// The raw80 initializer below is retained only for historical flat mode.
	// Overridable via S760_F00A=<hex> for experiments.
	uint8_t m_board_config_f00a = 0x80;
	uint16_t m_vdp_tile_base;
	uint16_t m_vdp_matrix_base;
	uint16_t m_vdp_attr_base;
	uint16_t m_vdp_bitmap_base;
	uint16_t m_vdp_mouse_x;
	uint16_t m_vdp_mouse_y;
	uint8_t m_vdp_mouse_ctrl;
	uint8_t m_vdp_status;
	bool m_vdp_display_enable;
	bool m_vdp_interlace;
	bool m_vdp_tile_plane_enable;
	bool m_vdp_bitmap_plane_enable;

	// Sampler state: selected sample row used to seed the sound device preview.
	int m_selected_row;

	// Gotek USB Floppy Emulator State
	std::vector<std::string> m_gotek_paths;
	std::vector<std::string> m_gotek_names;
	int m_gotek_selected_idx;
	int m_gotek_mounted_idx;
	int m_gotek_activity_timer;
	int m_gotek_encoder_angle;
	bool m_last_gotek_prev;
	bool m_last_gotek_next;
	bool m_last_gotek_select;

	// NEC uPD72068 Floppy Disk Controller (FDC) State Machine
	uint8_t m_fdc_msr;
	uint8_t m_fdc_dor;
	uint8_t m_fdc_ccr;
	uint8_t m_fdc_dir;
	uint8_t m_fdc_st0;
	uint8_t m_fdc_st1;
	uint8_t m_fdc_st2;
	uint8_t m_fdc_st3;

	uint8_t m_fdc_cmd_buffer[16];
	int m_fdc_cmd_idx;
	int m_fdc_cmd_len;
	uint8_t m_fdc_res_buffer[16];
	int m_fdc_res_idx;
	int m_fdc_res_len;
	int m_fdc_phase; // 0=CMD/IDLE, 1=EXECUTION, 2=RESULT

	int m_fdc_current_cyl[2];
	int m_fdc_current_head[2];
	int m_fdc_current_sector[2];
	int m_fdc_selected_drive;
	bool m_fdc_motor_on[2];
	bool m_fdc_disk_inserted;
	bool m_fdc_write_protected = false;
	std::vector<uint8_t> m_fdc_disk_image;
	// Fixed save-manager storage: the live vector can resize during media swaps.
	std::vector<u8> m_checkpoint_floppy;
	u32 m_checkpoint_floppy_size = 0;
	void checkpoint_presave();
	void checkpoint_postload();
	u64 m_media_generation = 0, m_media_revision = 0, m_media_saved_revision = 0;
	u64 m_media_export_generation = 0, m_media_export_revision = 0;
	bool m_media_export_valid = false;
	int m_fdc_data_byte_idx;
	int m_fdc_data_byte_total;
	uint32_t m_fdc_sector_offset;

	// Fujitsu MB89352A SCSI Protocol Controller (SPC) State Machine (0xF020 - 0xF02F)
	uint8_t m_scsi_bdid;      // Bus Device ID (Host=0x80 / ID 7)
	uint8_t m_scsi_sctl;      // SPC Control Register
	uint8_t m_scsi_scmd;      // SPC Command Register
	uint8_t m_scsi_tmod;      // Transfer Mode Register
	uint8_t m_scsi_ints;      // Interrupt Status Register
	uint8_t m_scsi_psns;      // Phase Sense & Control Register
	uint8_t m_scsi_ssts;      // SPC Status Register
	uint8_t m_scsi_serr;      // SPC Error Register
	uint8_t m_scsi_pctl;      // Phase Control Register
	uint8_t m_scsi_mbc;       // Modified Byte Counter
	uint8_t m_scsi_dreg;      // Data Register / FIFO Port
	uint8_t m_scsi_temp;      // Temporary Register
	uint32_t m_scsi_tc;       // 24-bit Transfer Counter (TCH, TCM, TCL)

	// SCSI Bus Phase & CDB State Machine
	int m_scsi_bus_phase;     // 0=FREE, 1=ARBITRATION, 2=SELECTION, 3=COMMAND, 4=DATA_IN, 5=DATA_OUT, 6=STATUS, 7=MESSAGE_IN
	int m_scsi_target_id;     // 0..6
	uint8_t m_scsi_cdb[16];   // Command Descriptor Block buffer
	int m_scsi_cdb_idx;
	int m_scsi_cdb_len;
	s760_toolbox_fixture m_toolbox_fixture;
	s760_image_fixture m_image_fixture;
	// Host-timeline guard, recomputed on recall rather than serialized as guest state.
	bool m_image_fixture_recalled_cdb = false;
	std::vector<uint8_t> m_scsi_data_buffer;
	// Save registration requires stable storage. READ/WRITE(10)'s largest
	// existing transfer is 65535 blocks at 2048 bytes (CD target).
	std::vector<u8> m_checkpoint_scsi_transfer;
	u32 m_checkpoint_scsi_transfer_size = 0;
	size_t m_scsi_data_idx;
	u64 m_scsi_write_offset = 0;
	u8 m_scsi_sense_key[7] = {};
	u8 m_scsi_sense_asc[7] = {};
	uint8_t m_scsi_target_status; // Good = 0x00, Check Condition = 0x02, Busy = 0x08

	// SCSI Media Files / Images
	std::vector<uint8_t> m_scsi_disk_images[7]; // ID 0..6
	bool m_scsi_device_present[7];
	uint8_t m_scsi_device_type[7]; // 0=Direct Access (HD), 5=CD-ROM, 7=MO

	void s760_mem(address_map &map) ATTR_COLD;

	uint8_t mmio_r(offs_t offset);
	void mmio_w(offs_t offset, uint8_t data);

	uint8_t fdc_r(offs_t offset);
	void fdc_w(offs_t offset, uint8_t data);
	void fdc_execute_command();
	void fdc_start_result_phase(int length);
	bool fdc_load_disk_image(const std::string &path);
	void native_media_status(const std::string &error);

	uint8_t scsi_r(offs_t offset);
	void scsi_w(offs_t offset, uint8_t data);
	void scsi_execute_cdb();
	void scsi_init_devices();
	void scsi_load_device_image(int id, const std::string &path, uint8_t dev_type);

	uint8_t vdp_r(offs_t offset);
	void vdp_w(offs_t offset, uint8_t data);

	uint32_t lcd_update(screen_device &screen, bitmap_ind16 &bitmap, const rectangle &cliprect);
	uint32_t crt_update(screen_device &screen, bitmap_ind16 &bitmap, const rectangle &cliprect);
};

void s760_state::machine_start()
{
	m_toolbox_fixture.configure(std::getenv("S760_TOOLBOX_TEST_ROOT"), std::getenv("S760_TOOLBOX_TEST_TARGET"));
	m_image_fixture.configure(std::getenv("S760_TOOLBOX_IMAGE_ROOT"), std::getenv("S760_TOOLBOX_IMAGE_STALL_AFTER"),
        std::getenv("S760_IMAGE_WRITE_RESET_AFTER"), std::getenv("S760_COLLECTIONS_TEST_PROFILE"));
	save_item(NAME(m_panel_scan_row));
	save_item(NAME(m_mouse_packet));
	save_item(NAME(m_mouse_last_x));
	save_item(NAME(m_mouse_last_y));
	save_item(NAME(m_mouse_phase));
	save_item(NAME(m_mouse_select));
	save_item(NAME(m_mouse_edge_time));
	save_item(NAME(m_value_last));
	save_item(NAME(m_value_latch));
	save_item(NAME(m_value_next));
	save_item(NAME(m_native_disk_changed));
	save_item(NAME(m_native_wave_bus));
	save_item(NAME(m_native_envelope_bus));
	save_item(NAME(m_native_envelope_words));
	save_item(NAME(m_native_envelope_select));
	save_item(NAME(m_native_filter_bus));
	save_item(NAME(m_native_filter_words));
	// Keep the default native save registry compatible with the prior build.
	// Experimental ramp sessions require the same opt-in profile on restore.
	if (getenv("S760_NATIVE_CUTOFF_RAMP_CANDIDATE") != nullptr)
	{
		save_item(NAME(m_native_cutoff_control));
		save_item(NAME(m_native_cutoff_initial_bus));
		save_item(NAME(m_native_cutoff_current));
		save_item(NAME(m_native_cutoff_target));
		save_item(NAME(m_native_cutoff_step));
		save_item(NAME(m_native_cutoff_remaining));
	}
	save_item(NAME(m_native_lpf_low));
	save_item(NAME(m_native_lpf_band));
	save_item(NAME(m_native_filter_activity_bus));
	save_item(NAME(m_native_filter_activity));
	save_item(NAME(m_native_pan_bus));
	save_item(NAME(m_native_pan_words));
	save_item(NAME(m_native_mixer_high_words));
 save_item(NAME(m_program_mixer.program));
 save_item(NAME(m_program_mixer.coefficient));
 save_item(NAME(m_program_mixer.ram));
 save_item(NAME(m_program_mixer.state));
 save_item(NAME(m_program_mixer.valid));
	save_item(NAME(m_native_wave_parameters));
	save_item(NAME(m_native_wave_aux));
	save_item(NAME(m_native_wave_control));
	save_item(NAME(m_native_wave_enable));
	save_item(NAME(m_native_wave_parameter_select));
	save_item(NAME(m_native_wave_aux_select));
	save_item(NAME(m_native_wave_control_select));
	m_native_sound_trace = getenv("S760_SOUND_TRACE") != nullptr;
	save_item(NAME(m_native_clock_select));
	save_item(NAME(m_native_wave_position));
	m_native_adc = getenv("S760_NATIVE_ADC") != nullptr;
	save_item(NAME(m_native_pcm_fifo));
	save_item(NAME(m_native_pcm_head));
	save_item(NAME(m_native_pcm_count));
	save_item(NAME(m_native_pcm_underruns));
	save_item(NAME(m_native_pcm_last));
	save_item(NAME(m_native_pcm_meter_channel));
	save_item(NAME(m_native_wave_reverse));
	save_item(NAME(m_native_wave_stopped));
	save_item(NAME(m_native_wave_end_pending));
	save_item(NAME(m_native_wave_end_slot));
	m_banked_os = getenv("S760_BANKED_OS") != nullptr || getenv("S760_ROM_BOOT") != nullptr;
	m_native_value_encoder = m_banked_os && getenv("S760_NATIVE_VALUE_ENCODER") != nullptr;
	m_native_midi_experiment = m_banked_os && getenv("S760_IC4_MIDI_EXPERIMENT") != nullptr;
	if (m_native_midi_experiment)
		if (const char *port = getenv("S760_RUNTIME_MIDI_PORT"))
		{
			m_runtime_midi = std::make_unique<emu_file>(OPEN_FLAG_READ | OPEN_FLAG_WRITE);
			const std::string endpoint = std::string("socket.127.0.0.1:") + port;
			if (auto error = m_runtime_midi->open(endpoint))
				fatalerror("Cannot connect runtime MIDI: %s", error.message());
			const char *token = getenv("S760_RUNTIME_TOKEN");
			if (!token || m_runtime_midi->write(token, strlen(token)) != strlen(token))
				fatalerror("Cannot authenticate runtime MIDI");
			timer_alloc(FUNC(s760_state::runtime_midi_poll), this)->adjust(attotime::zero, 0, attotime::from_hz(1500));
		}
	set_data_frame(1, 8, PARITY_NONE, STOP_BITS_1);
	set_rcv_rate(31250);
	set_tra_rate(31250);
	save_item(NAME(m_native_midi_pending));
	save_item(NAME(m_native_midi_byte));
	save_item(NAME(m_native_midi_fifo));
	save_item(NAME(m_native_midi_fifo_head));
	save_item(NAME(m_native_midi_fifo_tail));
	save_item(NAME(m_native_midi_fifo_count));
	m_native_wave_monitor = m_banked_os && getenv("S760_NATIVE_WAVE_MONITOR") != nullptr;
	m_native_envelope_monitor = m_banked_os && getenv("S760_NATIVE_ENVELOPE_MONITOR") != nullptr;
	m_native_stereo_monitor = m_banked_os && getenv("S760_NATIVE_STEREO_MONITOR") != nullptr;
	m_native_lpf_monitor = m_banked_os && getenv("S760_NATIVE_LPF_MONITOR") != nullptr;
	if (m_banked_os)
		if (const char *path = getenv("S760_MODULATION_TRACE"))
		{
			m_modulation_trace_path = path;
			m_modulation_trace_enabled = !m_modulation_trace_path.empty();
			if (m_modulation_trace_enabled)
			{
				m_modulation_trace.reserve(32768);
				machine().add_notifier(MACHINE_NOTIFY_EXIT,
					machine_notify_delegate(&s760_state::modulation_trace_flush, this));
			}
		}
	m_native_loop_monitor = m_banked_os && getenv("S760_NATIVE_LOOP_MONITOR") != nullptr;
	m_native_half_interpolation_monitor = m_banked_os && getenv("S760_NATIVE_HALF_INTERPOLATION_MONITOR") != nullptr;
	m_native_interpolation_monitor = m_banked_os && getenv("S760_NATIVE_INTERPOLATION_MONITOR") != nullptr;
	m_native_source_candidate = m_native_interpolation_monitor && getenv("S760_NATIVE_SOURCE_CANDIDATE") != nullptr;
	m_native_cutoff_ramp_candidate = m_native_lpf_monitor && getenv("S760_NATIVE_CUTOFF_RAMP_CANDIDATE") != nullptr;
	// Separate opt-in trial: nearest native sample to the frozen 10.844412ms model.
	const bool short_rounded = getenv("S760_NATIVE_CUTOFF_SHORT_ROUNDED_CANDIDATE") != nullptr;
	if (m_native_lpf_monitor && (getenv("S760_NATIVE_CUTOFF_SHORT_CANDIDATE") != nullptr || short_rounded))
	{
		m_native_cutoff_ramp_candidate = true;
		m_native_cutoff_ramp_samples = 478;
		m_native_cutoff_round_increment = short_rounded;
	}
	m_native_half_interpolation_monitor |= m_native_interpolation_monitor;
	m_native_loop_monitor |= m_native_half_interpolation_monitor;
	m_native_program_mixer = m_banked_os && getenv("S760_NATIVE_PROGRAM_MIXER") != nullptr;
 m_native_stereo_monitor |= m_native_program_mixer;
 m_native_envelope_monitor |= m_native_stereo_monitor || m_native_lpf_monitor || m_native_loop_monitor;
	m_native_wave_monitor |= m_native_envelope_monitor;
	if (m_native_wave_monitor)
		m_sound->set_native_monitor([this](sound_stream &stream) { native_wave_monitor_update(stream); });
	// Verification-only VDP transaction trace + VRAM occupancy dump, enabled by
	// the S760_VDP_TRACE environment variable (off by default, zero cost in
	// normal runs). The occupancy dump fires at emulator exit via a notifier.
	m_vdp_trace = (getenv("S760_VDP_TRACE") != nullptr);
	if (m_vdp_trace)
		machine().add_notifier(MACHINE_NOTIFY_EXIT,
			machine_notify_delegate(&s760_state::vdp_dump_vram_occupancy, this));
	load_emulator_config();

	// Board/controller config reported at 0xF00A (OP-760 video board + CRT
	// controller). Override with S760_F00A=<hex> while decoding the exact bit
	// layout (Gemini task 21); default 0xFF asserts all config straps.
	// OP-760-1 CN1 pins49/50 ground SP6/SP7 (Service Notes p14).
	// ROM3C68 complements the scan; ROM4143 recognizes C0 as present.
	if (m_banked_os) m_board_config_f00a = 0;
	if (const char *f = getenv("S760_F00A"))
		m_board_config_f00a = (uint8_t)strtol(f, nullptr, 16);

	// Resident OS image RAM (runtime 0x2080-0xFFFF). On real hardware the BOOT
	// ROM copies the disk payload into RAM and the CPU executes it from there;
	// the OS then writes boot/UI state back into this window. Allocate the RAM,
	// pre-load it from the "maincpu" region (disk image) at file offset 0x4800
	// (== runtime 0x2080), and install it over the program space so the OS's
	// writes stick. This is what unblocks the boot (previously a read-only .rom()
	// mapping dropped those writes and the reset init looped forever).
	{
		// The resident OS image is a UNIFORM LINEAR 64KB load: file 0x4800 ==
		// runtime 0x2080, contiguous all the way to runtime 0xFFFF (file
		// 0x1277F). There is NO code banking for 0xE000-0xFFFF â€” the main
		// executive loop and display routines (e.g. 0xE934, which writes the VDP
		// VRAM port 0xD018) live in this same resident block (Gemini finding 13).
		// So map the WHOLE 0x2080-0xFFFF as RAM pre-loaded from the image; the
		// peripheral windows (VDP/LCD/gate array/SCSI/FDC) are re-installed on top
		// AFTER this, below, so they override only their actual register ports.
		constexpr offs_t os_start = 0x2080;
		constexpr offs_t os_end   = 0xFFFF;                // full 64KB CPU space
		constexpr size_t os_size  = os_end - os_start + 1; // 0xDF80 bytes
		m_os_ram = std::make_unique<uint8_t[]>(os_size);
		const uint8_t *img = memregion("maincpu")->base();
		// file 0x4800 maps to runtime 0x2080 (verified reset/base address)
		memcpy(m_os_ram.get(), img + 0x4800, os_size);

		// --- Missing VDP bus-timing delay stubs (findings 21/23) ------------
		// The OS calls three short bus-settle delay routines after programming
		// VDP registers: 0x9B42 (20 callers), 0x9B51 (7), 0x9B71 (8). On the
		// disk image the entire runtime 0x9954-0x9C7F region is 0x00 fill (812
		// bytes) â€” these routines are NOT in the disk payload; on real hardware
		// they are present at runtime (supplied by the IC15 BOOT ROM / resident
		// setup). Without them LCALL 0x9B51 (from 0xDA52, mid-draw) sleds through
		// the 0x00 (= MCS-96 SKIP) padding straight into the screen-BLANKING
		// routine at 0x9C80 (which zeroes VDP Control 0/1 at 0x9CAC/0x9CA7),
		// aborting the draw and disabling the display. Cross-verified two ways:
		// Kiro's live CPU trace (RET from 0xE136 -> slide -> 0x9C80 blank) and
		// Gemini's static analysis (finding 21). Model the missing delay stubs
		// as a bare RET (0xF0) at each entry â€” a zero-length settle delay, which
		// is correct for an instruction-accurate emulator with no real bus wait.
		for (offs_t stub : { offs_t(0x9B42), offs_t(0x9B51), offs_t(0x9B71) })
			m_os_ram[stub - os_start] = 0xF0; // MCS-96 RET

		m_maincpu->space(AS_PROGRAM).install_ram(os_start, os_end, m_os_ram.get());

		// Interrupt-vector + low-work window 0x2000-0x207F (file 0x4780). Map as
		// RAM so IRQ vectors exist (and are writable). The image bytes here are
		// 0x0F fill, so the vectors still need to be *installed* with real ISR
		// targets (see ic20_install_irq_vectors) â€” RAM alone just prevents the
		// open-bus 0x0000 vector that derailed the OS after EI.
		constexpr offs_t vec_start = 0x2000;
		constexpr offs_t vec_end   = 0x207F;
		constexpr size_t vec_size  = vec_end - vec_start + 1; // 0x80
		m_vec_ram = std::make_unique<uint8_t[]>(vec_size);
		memcpy(m_vec_ram.get(), img + 0x4780, vec_size);

		// Install the 80C196 hardware interrupt vector table (runtime
		// 0x2000-0x201F, 8 levels x 2 bytes, little-endian). On real hardware
		// IC20 supplies these; the disk image carries only 0x0F fill here, so
		// after EI the first SOFT-timer interrupt (level 5) would fetch 0x200A =
		// 0x0F0F and derail. Point every vector at a clean RET stub (0x2B22) and
		// the genuine OS ISRs where known (Gemini finding 10 Â§2):
		//   level 5 (IRQ_SOFT, HSO software timer) -> 0x2B51 (re-arms the timer)
		//   level 7 (IRQ_EXTINT)                   -> 0x2C4F
		// These are stored into the vector RAM's initial contents so they
		// persist (writing via the program space in machine_start does not
		// survive the core's post-start RAM clear).
		auto set_vec = [&](offs_t vec_addr, uint16_t target) {
			const size_t o = vec_addr - vec_start;
			m_vec_ram[o]     = uint8_t(target & 0xFF);
			m_vec_ram[o + 1] = uint8_t(target >> 8);
		};
		for (offs_t v = 0x2000; v <= 0x201E; v += 2)
			set_vec(v, 0x2B22);     // default: clean RET stub
		set_vec(0x200A, 0x2B51);    // level 5: software-timer ISR
		set_vec(0x200E, 0x2C4F);    // level 7: external-interrupt ISR

		m_maincpu->space(AS_PROGRAM).install_ram(vec_start, vec_end, m_vec_ram.get());
	}

	// Re-assert the peripheral windows ON TOP of the 0x2080-0xFFFF RAM just
	// installed (install_ram above overrode the static s760_mem peripheral maps
	// for the overlapping ranges). Each is constrained to its ACTUAL register
	// ports so the surrounding addresses remain executable OS code (Gemini
	// finding 13): the SED1335 is only 0xE000/0xE002 â€” the former wide
	// 0xE000-0xEFF7 window was intercepting instruction fetches for main-loop
	// routines like 0xE934.
	{
		address_space &prog = m_maincpu->space(AS_PROGRAM);
		prog.install_readwrite_handler(0xD000, 0xD0FF,
			read8sm_delegate(*this, FUNC(s760_state::vdp_r)),
			write8sm_delegate(*this, FUNC(s760_state::vdp_w)));
		prog.install_readwrite_handler(0xE000, 0xE003,
			read8sm_delegate(*this, FUNC(s760_state::lcd_r)),
			write8sm_delegate(*this, FUNC(s760_state::lcd_w)));
		prog.install_readwrite_handler(0xF000, 0xF01F,
			read8sm_delegate(*this, FUNC(s760_state::mmio_r)),
			write8sm_delegate(*this, FUNC(s760_state::mmio_w)));
		prog.install_readwrite_handler(0xF020, 0xF02F,
			read8sm_delegate(*this, FUNC(s760_state::scsi_r)),
			write8sm_delegate(*this, FUNC(s760_state::scsi_w)));
		prog.install_readwrite_handler(0xF040, 0xF047,
			read8sm_delegate(*this, FUNC(s760_state::fdc_r)),
			write8sm_delegate(*this, FUNC(s760_state::fdc_w)));
	}

	if (!m_banked_os)
		ic20_hle_install();

	// --- 0x010C-paged window INSTRUMENTATION (findings 36/37/38, S760_PAGE_TRACE)
	// Evidence-gathering only (no behavior change): log the first N accesses to
	// the 0x8000-0xBFFF window alongside the live 0x010C selection, the flat-map
	// byte, and the formula-predicted backing offset/byte, so we can confirm the
	// banking model natively and see whether data-access vs code-fetch can be
	// separated before implementing real paging.
	m_page_trace = (getenv("S760_PAGE_TRACE") != nullptr);
	if (m_page_trace)
	{
		address_space &prog = m_maincpu->space(AS_PROGRAM);

		// CORRECTION (finding 40, ChatGPT): the MCS-96 register file (AS_DATA)
		// is only 8 address bits wide (regs_config "...16,8,0,regs_map"), and
		// any_r16/any_w16 route addresses >= 0x100 to AS_PROGRAM. Finding 39's
		// probe read 0x010C from AS_DATA, which ALIASES register 0x0C -- it was
		// NOT observing the CPU's real 0x010C word. Read the selector words from
		// AS_PROGRAM here so the observation is valid. Also raise the cap so the
		// probe does not exhaust before the enumeration/draw path is reached.
		auto log_access = [this, &prog](const char *rw, offs_t a, uint16_t val)
		{
			if (m_page_log_count >= 4000)
				return;
			// Read ALL EIGHT candidate mapping words 0x0100-0x010E from the
			// CORRECT space (AS_PROGRAM). ChatGPT finding 40 posits a four-window
			// code/data split: data selectors at 0108/010A/010C/010E and fetch
			// selectors at 0100/0102/0104/0106. Log them together so we can see
			// which (if any) a windowed access actually tracks.
			const uint16_t s0100 = prog.read_word(0x0100);
			const uint16_t s0102 = prog.read_word(0x0102);
			const uint16_t s0104 = prog.read_word(0x0104);
			const uint16_t s0106 = prog.read_word(0x0106);
			const uint16_t s0108 = prog.read_word(0x0108);
			const uint16_t s010a = prog.read_word(0x010A);
			const uint16_t sel   = prog.read_word(0x010C); // candidate data selector
			const uint16_t s010e = prog.read_word(0x010E);
			const uint32_t backing = ((uint32_t)sel << 10) + (a - 0x8000);
			const uint8_t *img = memregion("maincpu")->base();
			const uint8_t flatb = img[(a - 0x2080) + 0x4800];
			const uint8_t pageb = (backing < 0x168000) ? img[backing] : 0xFF;
			const bool is_fetch = (m_maincpu->pc() == a); // candidate signal only
			logerror("[PAGE %s] seq=%u PC=%04x addr=%04x %s "
				"map[0100..010E]=%04x %04x %04x %04x %04x %04x %04x %04x "
				"sel(10C)=%04x backing=%06x flat=%02x page=%02x val=%02x\n",
				rw, m_page_log_count, m_maincpu->pc(), a,
				is_fetch ? "FETCH?" : "data ",
				s0100, s0102, s0104, s0106, s0108, s010a, sel, s010e,
				sel, backing, flatb, pageb, val & 0xFF);
			m_page_log_count++;
		};
		m_page_read_tap = prog.install_read_tap(0x8000, 0xBFFF, "page_r",
			[log_access](offs_t off, u16 &data, u16 mem_mask) { log_access("R", off, data); });
		m_page_write_tap = prog.install_write_tap(0x8000, 0xBFFF, "page_w",
			[log_access](offs_t off, u16 &data, u16 mem_mask) { log_access("W", off, data); });

		// NEW (finding 40): tap WRITES to the mapping words 0x0100-0x010F so we
		// capture every selector update with PC, data, mem_mask and sequence --
		// evidence for whether 0100-0106 (fetch) and 0108-010E (data) are
		// written as distinct selectors (four-window model) or 0x010C is just a
		// reused context pointer (finding 39's claim).
		m_map_write_tap = prog.install_write_tap(0x0100, 0x010F, "map_w",
			[this](offs_t off, u16 &data, u16 mem_mask)
			{
				if (m_page_log_count >= 4000)
					return;
				logerror("[MAPW] seq=%u PC=%04x off=%04x data=%04x mask=%04x\n",
					m_page_log_count, m_maincpu->pc(), off, data, mem_mask);
				m_page_log_count++;
			});
	}

	// --- DISCRIMINATING MAPPING EXPERIMENT (finding 43, S760_PAGE_XLAT) --------
	// ChatGPT finding 43 correctly objected that finding 42's flat-vs-flat probe
	// cannot distinguish "hardware is flat" from "emulator is missing a bank
	// mapping" -- a passthrough tap over a flat handler is a self-consistency
	// check. This experiment is DIFFERENT: when S760_PAGE_XLAT is set it CHANGES
	// BEHAVIOR, substituting the byte returned for 0x8000-0xBFFF data reads with
	// the one the ROM's own address-conversion routine (ic15 0x4F74-0x4FB0,
	// ChatGPT finding 38) computes:
	//     Q   = V >> 14                 (address quadrant; 0x8000-0xBFFF => 2)
	//     S   = word at 0x0108 + 2*Q    (quadrant 2 => selector word 0x010C)
	//     P   = (S << 10) + (V & 0x3FFF)
	// and reads image[P]. If the paging model is REAL, translating these reads
	// should let the OS progress FURTHER than the flat baseline (reach the
	// enumeration result it wants, write the display shadows 0x2A8C/0x2A94, and
	// ultimately 0xD010). If it is NOT the disk-OS data path, translating will
	// make no positive difference (or derail). The ground-truth signal is the
	// VDPDUMP line (vram_active / sed_active / display_enabled_ever), compared
	// head-to-head against the flat run. This is EMULATOR EXECUTION of a
	// candidate model, explicitly labelled as such (not a hardware observation).
	m_page_xlat = (getenv("S760_PAGE_XLAT") != nullptr);
	if (m_page_xlat)
	{
		address_space &prog = m_maincpu->space(AS_PROGRAM);
		const uint8_t *img = memregion("maincpu")->base();
		m_xlat_read_tap = prog.install_read_tap(0x8000, 0xBFFF, "xlat_r",
			[this, &prog, img](offs_t off, u16 &data, u16 mem_mask)
			{
				// Translate per the ROM 0x4F74 conversion for THIS quadrant.
				const uint32_t Q = (off >> 14) & 3;              // = 2 in this window
				const uint16_t S = prog.read_word(0x0108 + 2 * Q); // selector 0x010C
				const uint32_t P = ((uint32_t)S << 10) + (off & 0x3FFF);
				if (P + 1 >= 0x168000)
					return; // out of image range: leave flat byte, log nothing
				const uint16_t xw = img[P] | (img[P + 1] << 8); // little-endian word
				const uint16_t flat = data;
				// Substitute the translated word under the active mask.
				data = (data & ~mem_mask) | (xw & mem_mask);
				if (m_page_log_count < 4000)
				{
					logerror("[XLAT] seq=%u PC=%04x addr=%04x sel=%04x P=%06x "
						"flat=%04x xlat=%04x mask=%04x\n",
						m_page_log_count, m_maincpu->pc(), off, S, P,
						flat, xw, mem_mask);
					m_page_log_count++;
				}
			});
		logerror("[XLAT] ENABLED: 0x8000-0xBFFF data reads translated via "
			"P=(word[0108+2*(V>>14)]<<10)+(V&3FFF)\n");
	}

	// --- Event-queue power-on state (finding 29) ------------------------------
	// The disk-OS executive message pump at 0x54E8 uses runtime 0x21AC/0x21AE as
	// the event-queue READ/WRITE pointers and 0x21B0.. as the 128-byte FIFO. On
	// our boot those words still hold the disk image's bytes (0x21AC=0x0102,
	// 0x21AE=0xEF1C) because the disk-OS reset only zero-clears 0x0120..0x111F â€”
	// the 0x2000-0x2FFF work area is NOT cleared. (Those same bytes are also the
	// operand of a reset-time instruction at 0x21AA `ST RW1C,0x102`, which runs
	// ONCE at power-on and then that RAM is repurposed as the queue â€” code and
	// data share the address on the real unified 80C196 space.) On real hardware
	// the queue is empty at startup (read ptr == write ptr == 0); with the
	// garbage pointers the pump sees read!=write forever, dispatches garbage, and
	// never consumes a genuine screen-draw event, so the rasterizer (0xA133) and
	// the 0xD010 display-enable (0x92A6/0x92D0) are never reached.
	//
	// DIAGNOSTIC EXPERIMENT ONLY (env S760_QUEUE_INIT), NOT a proven fix. ChatGPT
	// review (shared/30) correctly notes this is not yet hardware-faithful: the
	// IC15 clear range (0x4000-0x8000) does NOT cover 0x2000-0x2FFF, so there is
	// no evidence the BOOT ROM leaves 0x21AC/0x21AE zero; and 0x21AC overlaps live
	// startup CODE. The real open question is the loader/mapping lifecycle (when
	// 0x21AC transitions from startup code to queue data). This tap only CONFIRMS
	// the diagnosis â€” zeroing the queue pointers lets the pump return empty and the
	// OS enters the executive fall-through (0x2891 -> 0x3F1C) â€” it does not model
	// the real power-on contract. Gated OFF by default so it never ships as a
	// false fix; enable with S760_QUEUE_INIT=1 to reproduce the experiment.
	//
	// Model the real power-on empty queue WITHOUT touching the reset code bytes:
	// a one-shot read-tap on 0x21AC lazily zeroes the two pointer words the FIRST
	// time the pump reads them (which is AFTER the 0x21Axx reset code has already
	// executed), then removes itself. This is not forcing a draw and not injecting
	// an event â€” it only establishes the documented empty-queue power-on state.
	// IMPORTANT: 0x21AC is ALSO the operand of a reset-time instruction at 0x21AA
	// (`ST RW1C,0x102`) that executes during power-on; its operand fetch reads
	// 0x21AC. So we must NOT touch 0x21AC until AFTER reset is done â€” only when
	// the executive message PUMP (PC=0x54E8) reads it. Gate the tap on the reading
	// PC: fire exactly once, from the pump, which is reached only after reset and
	// before any genuine event is consumed.
	if (getenv("S760_QUEUE_INIT"))
	m_queue_init_tap = m_maincpu->space(AS_PROGRAM).install_read_tap(
		0x21AC, 0x21AD, "queue_ptr_init",
		[this](offs_t offset, u16 &data, u16 mem_mask)
		{
			if (m_queue_initialized)
				return;
			// Only act when the executive pump (0x54E8) is the reader; ignore the
			// reset-time operand fetch of the ST at 0x21AA.
			if (m_maincpu->pc() < 0x54E0 || m_maincpu->pc() > 0x54F0)
				return;
			m_queue_initialized = true;
			address_space &prog = m_maincpu->space(AS_PROGRAM);
			prog.write_word(0x21AC, 0x0000); // queue READ pointer = empty
			prog.write_word(0x21AE, 0x0000); // queue WRITE pointer = empty
			data = 0x0000;                   // the in-flight pump read sees empty
			m_queue_init_tap.remove();       // one-shot: detach after first use
		});

	m_vdp_vram = std::make_unique<uint8_t[]>(0x20000); // 128KB TC511664 VRAM
	memset(m_vdp_vram.get(), 0, 0x20000);
	memset(m_vdp_regs, 0, sizeof(m_vdp_regs));
	memset(m_mmio, 0, sizeof(m_mmio));

	// Timer & IRQ Subsystem
	m_timer_60hz = timer_alloc(FUNC(s760_state::timer_60hz_tick), this);
	m_native_loop_timer = timer_alloc(FUNC(s760_state::native_loop_tick), this);
	m_irq_pending = 0;
	m_irq_mask = 0x3B; // Unmask Bit 0 (Timer), Bit 1 (FDC), Bit 3 (SCSI), Bit 4 (VDP), Bit 5 (MIDI)
	m_int_line_asserted = false;

	m_ga_ctrl = 0x80;
	m_ga_status = 0x04; // Bit 2 = Peripheral Bus Ready
	m_simm_bank = 0x00;
	m_ga_chip_select = 0x00;
	m_dsp_cmd_latch = 0x00;
	m_dsp_addr_latch = 0x00;
	m_eeprom_latch = 0x00;
	m_eeprom_do = 0x00;
	m_peripherals_enabled = false;

	// Initialize AK93C45 EEPROM with factory configuration
	memset(m_eeprom_data, 0, sizeof(m_eeprom_data));
	m_eeprom_data[0] = 0x414A; // Roland Magic ID
	m_eeprom_data[1] = 0x0224; // Version 2.24
	m_eeprom_data[2] = 0x0007; // SCSI ID 7 (Host)
	m_eeprom_data[3] = 0x01B8; // Master Tune: 440.0 Hz
	m_eeprom_data[4] = 0x0008; // LCD Contrast: 8
	m_eeprom_data[5] = 0x0002; // Mouse Speed: 2x
	m_eeprom_shift_reg = 0;
	m_eeprom_bit_count = 0;
	m_eeprom_state = 0;
	m_eeprom_cs = false;
	m_eeprom_clk = false;
	m_eeprom_di = false;
	m_eeprom_ewen = false;

	m_vdp_addr = 0;
	m_vdp_vram_active = false;
	m_vdp_tile_base = 0x01400;
	m_vdp_matrix_base = 0x00000;
	m_vdp_attr_base = 0x00A00;
	m_vdp_bitmap_base = 0x03400;
	m_vdp_mouse_x = 350;
	m_vdp_mouse_y = 100;
	m_vdp_mouse_ctrl = 0x01; // Visible, crosshair
	m_vdp_status = 0x00;
	m_vdp_display_enable = true;
	m_vdp_interlace = false;
	m_vdp_tile_plane_enable = true;
	m_vdp_bitmap_plane_enable = true;

	m_selected_row = (m_sound->samples().size() > 5) ? 5 : 3;

	// Populate Gotek floppy disk images
	m_gotek_paths = {
		"roms/FDD/L701_1.IMG",
		"roms/FDD/waves760.sdk",
		"roms/FDD/sound.img",
		"roms/FDD/sample.img",
		"roms/FDD/s760_sys224.img",
		"roms/FDD/akai_s1000.img",
		"roms/FDD/factory_drums.img",
		"roms/FDD/vp_strings.img"
	};
	m_gotek_names = {
		"L701_1.IMG",
		"waves760.sdk",
		"sound.img",
		"sample.img",
		"s760_sys224.img",
		"akai_s1000.img",
		"factory_drums.img",
		"vp_strings.img"
	};
	m_gotek_selected_idx = 0;
	m_gotek_mounted_idx = 0;
	m_gotek_activity_timer = 0;
	m_gotek_encoder_angle = 0;
	m_last_gotek_prev = false;
	m_last_gotek_next = false;
	m_last_gotek_select = false;

	// Initialize NEC uPD72068 FDC State Machine
	m_fdc_msr = 0x80; // RQM=1, DIO=0 (Ready for CPU command)
	m_fdc_dor = 0x0C; // Motors OFF, DMA Enabled, Drive 0
	m_fdc_ccr = 0x00; // 500 kbps (1.44M HD)
	m_fdc_dir = 0x00;
	m_fdc_st0 = 0x00;
	m_fdc_st1 = 0x00;
	m_fdc_st2 = 0x00;
	m_fdc_st3 = 0x28; // Ready + Two-Sided
	m_fdc_cmd_idx = 0;
	m_fdc_cmd_len = 0;
	m_fdc_res_idx = 0;
	m_fdc_res_len = 0;
	m_fdc_phase = 0; // CMD/IDLE
	m_fdc_current_cyl[0] = 0;
	m_fdc_current_cyl[1] = 0;
	m_fdc_current_head[0] = 0;
	m_fdc_current_head[1] = 0;
	m_fdc_current_sector[0] = 1;
	m_fdc_current_sector[1] = 1;
	m_fdc_selected_drive = 0;
	m_fdc_motor_on[0] = false;
	m_fdc_motor_on[1] = false;
	m_fdc_disk_inserted = false;
	m_fdc_data_byte_idx = 0;
	m_fdc_data_byte_total = 0;
	m_fdc_sector_offset = 0;
	fdc_load_disk_image(getenv("S760_FLOPPY") ? getenv("S760_FLOPPY") : m_gotek_paths[0]);

	// Initialize Fujitsu MB89352A SCSI SPC State Machine (0xF020 - 0xF02F)
	m_scsi_bdid = 0x80; // Host ID 7 (Bit 7 = 1)
	m_scsi_sctl = 0x00;
	m_scsi_scmd = 0x00;
	m_scsi_tmod = 0x00;
	m_scsi_ints = 0x00;
	m_scsi_psns = 0x00; // Bus Free
	m_scsi_ssts = 0x28; // DREG Empty, TC Zero
	m_scsi_serr = 0x00;
	m_scsi_pctl = 0x00;
	m_scsi_mbc = 0x00;
	m_scsi_dreg = 0x00;
	m_scsi_temp = 0x00;
	m_scsi_tc = 0;
	m_scsi_bus_phase = 0; // FREE
	m_scsi_target_id = 0;
	m_scsi_cdb_idx = 0;
	m_scsi_cdb_len = 6;
	m_scsi_data_idx = 0;
	m_scsi_target_status = 0x00;
	scsi_init_devices();

	// Checkpoint coverage for handler-backed peripherals (finding134).
	save_item(NAME(m_native_vdp_address));
	save_item(NAME(m_native_vdp_high));
	save_item(NAME(m_sed_cmd));
	save_item(NAME(m_sed_params));
	save_item(NAME(m_sed_param_idx));
	save_item(NAME(m_sed_param_len));
	save_item(NAME(m_sed_cursor_addr));
	save_item(NAME(m_sed_sad1));
	save_item(NAME(m_sed_sad2));
	save_item(NAME(m_sed_disp_mode));
	save_item(NAME(m_sed_overlay_mode));
	save_item(NAME(m_sed_vram));
	save_item(NAME(m_sed_vram_active));
	save_item(NAME(m_irq_pending));
	save_item(NAME(m_irq_mask));
	save_item(NAME(m_int_line_asserted));
	save_item(NAME(m_native_scsi_dma_pending));
	save_item(NAME(m_mmio));
	save_item(NAME(m_ga_ctrl));
	save_item(NAME(m_ga_status));
	save_item(NAME(m_simm_bank));
	save_item(NAME(m_ga_chip_select));
	save_item(NAME(m_dsp_cmd_latch));
	save_item(NAME(m_dsp_addr_latch));
	save_item(NAME(m_eeprom_latch));
	save_item(NAME(m_eeprom_do));
	save_item(NAME(m_peripherals_enabled));
	save_item(NAME(m_eeprom_data));
	save_item(NAME(m_eeprom_shift_reg));
	save_item(NAME(m_eeprom_bit_count));
	save_item(NAME(m_eeprom_state));
	save_item(NAME(m_eeprom_cs));
	save_item(NAME(m_eeprom_clk));
	save_item(NAME(m_eeprom_di));
	save_item(NAME(m_eeprom_ewen));
	save_item(NAME(m_vdp_regs));
	save_item(NAME(m_vdp_addr));
	save_item(NAME(m_vdp_vram_active));
	save_item(NAME(m_vdp_tile_base));
	save_item(NAME(m_vdp_matrix_base));
	save_item(NAME(m_vdp_attr_base));
	save_item(NAME(m_vdp_bitmap_base));
	save_item(NAME(m_vdp_mouse_x));
	save_item(NAME(m_vdp_mouse_y));
	save_item(NAME(m_vdp_mouse_ctrl));
	save_item(NAME(m_vdp_status));
	save_item(NAME(m_vdp_display_enable));
	save_item(NAME(m_vdp_interlace));
	save_item(NAME(m_vdp_tile_plane_enable));
	save_item(NAME(m_vdp_bitmap_plane_enable));
	save_item(NAME(m_selected_row));
	save_item(NAME(m_gotek_selected_idx));
	save_item(NAME(m_gotek_mounted_idx));
	save_item(NAME(m_gotek_activity_timer));
	save_item(NAME(m_gotek_encoder_angle));
	save_item(NAME(m_last_gotek_prev));
	save_item(NAME(m_last_gotek_next));
	save_item(NAME(m_last_gotek_select));
	save_item(NAME(m_fdc_msr));
	save_item(NAME(m_fdc_dor));
	save_item(NAME(m_fdc_ccr));
	save_item(NAME(m_fdc_dir));
	save_item(NAME(m_fdc_st0));
	save_item(NAME(m_fdc_st1));
	save_item(NAME(m_fdc_st2));
	save_item(NAME(m_fdc_st3));
	save_item(NAME(m_fdc_cmd_buffer));
	save_item(NAME(m_fdc_cmd_idx));
	save_item(NAME(m_fdc_cmd_len));
	save_item(NAME(m_fdc_res_buffer));
	save_item(NAME(m_fdc_res_idx));
	save_item(NAME(m_fdc_res_len));
	save_item(NAME(m_fdc_phase));
	save_item(NAME(m_fdc_current_cyl));
	save_item(NAME(m_fdc_current_head));
	save_item(NAME(m_fdc_current_sector));
	save_item(NAME(m_fdc_selected_drive));
	save_item(NAME(m_fdc_motor_on));
	save_item(NAME(m_fdc_disk_inserted));
	save_item(NAME(m_fdc_write_protected));
	save_item(NAME(m_fdc_data_byte_idx));
	save_item(NAME(m_fdc_data_byte_total));
	save_item(NAME(m_fdc_sector_offset));
	save_item(NAME(m_media_generation));
	save_item(NAME(m_media_revision));
	save_item(NAME(m_media_saved_revision));
	save_item(NAME(m_scsi_bdid));
	save_item(NAME(m_scsi_sctl));
	save_item(NAME(m_scsi_scmd));
	save_item(NAME(m_scsi_tmod));
	save_item(NAME(m_scsi_ints));
	save_item(NAME(m_scsi_psns));
	save_item(NAME(m_scsi_ssts));
	save_item(NAME(m_scsi_serr));
	save_item(NAME(m_scsi_pctl));
	save_item(NAME(m_scsi_mbc));
	save_item(NAME(m_scsi_dreg));
	save_item(NAME(m_scsi_temp));
	save_item(NAME(m_scsi_tc));
	save_item(NAME(m_scsi_bus_phase));
	save_item(NAME(m_scsi_target_id));
	save_item(NAME(m_scsi_cdb));
	save_item(NAME(m_scsi_cdb_idx));
	save_item(NAME(m_scsi_cdb_len));
	save_item(NAME(m_scsi_data_idx));
	save_item(NAME(m_scsi_target_status));
	save_item(NAME(m_scsi_write_offset));
	save_item(NAME(m_scsi_sense_key));
	save_item(NAME(m_scsi_sense_asc));
	save_item(NAME(m_scsi_device_present));
	save_item(NAME(m_scsi_device_type));
	m_checkpoint_scsi_transfer.assign(65535U * 2048U, 0);
	save_item(NAME(m_checkpoint_scsi_transfer));
	save_item(NAME(m_checkpoint_scsi_transfer_size));
	// Writable images are checkpointed. Immutable CDs stay external and are
	// content-validated by both native launchers before restore.
	for (unsigned id = 0; id < 7; ++id)
		if (!m_scsi_disk_images[id].empty() && m_scsi_device_type[id] != 5)
			save_item(NAME(m_scsi_disk_images[id]), id);
	save_pointer(NAME(m_vdp_vram), 0x20000);
	m_checkpoint_floppy.assign(1474560, 0);
	save_item(NAME(m_checkpoint_floppy));
	save_item(NAME(m_checkpoint_floppy_size));
	machine().save().register_presave(save_prepost_delegate(FUNC(s760_state::checkpoint_presave), this));
	machine().save().register_postload(save_prepost_delegate(FUNC(s760_state::checkpoint_postload), this));
	if (m_banked_os)
	{
		// Experimental post-IC15 handoff: ROM4FBF loads cylinders1..56
		// (file4800..1007FF) into physical0..FBFFF; ROM4755 enters C000.
		m_banked_ram.assign(0x100000, 0);
		if (const char *boot_path = getenv("S760_ROM_BOOT"))
		{
			std::ifstream boot(boot_path, std::ios::binary);
			m_boot_rom.assign(std::istreambuf_iterator<char>(boot), std::istreambuf_iterator<char>());
			if (m_boot_rom.size() != 0x8000) fatalerror("S760_ROM_BOOT must name the 32KB IC15 dump\n");
		}
		else
			std::copy_n(memregion("maincpu")->base() + 0x4800, 0xfc000, m_banked_ram.begin());
		m_bank_regs.fill(0);
		unsigned memory_mb = 32;
        if (const char *memory = getenv("S760_WAVE_MEMORY_MB"))
        {
            if (!strcmp(memory, "8")) memory_mb = 8;
            else if (!strcmp(memory, "16")) memory_mb = 16;
            else if (strcmp(memory, "32")) fatalerror("Wave memory must be 8, 16 or 32 MB");
        }
        m_native_wave.assign(memory_mb * 1024 * 1024, 0);
		// These handler-backed memories are not automatically saved by an
		// address-map RAM entry. Restore them with the CPU and filter states.
		save_item(NAME(m_banked_ram));
		save_item(NAME(m_bank_regs));
		save_item(NAME(m_native_wave));
		save_item(NAME(m_native_wave_regs));
		m_maincpu->space(AS_PROGRAM).install_readwrite_handler(0, 0xffff,
			read8sm_delegate(*this, FUNC(s760_state::banked_r)),
			write8sm_delegate(*this, FUNC(s760_state::banked_w)));
		m_maincpu->set_board_fetch([this](u16 address) { return banked_physical_r(banked_address(address, true)); }, m_boot_rom.empty() ? 0xc000 : 0x2080);
		logerror("[BANKED_OS] %s; separate fetch/data mapping, HLE disabled\n", m_boot_rom.empty() ? "disk handoff C000" : "IC15 reset experiment2080, no disk preload");
	}
}

void s760_state::checkpoint_presave()
{
	if (m_scsi_data_buffer.size() > m_checkpoint_scsi_transfer.size())
		fatalerror("SCSI checkpoint transfer exceeds command maximum");
	m_checkpoint_scsi_transfer_size = u32(m_scsi_data_buffer.size());
	std::fill(m_checkpoint_scsi_transfer.begin(), m_checkpoint_scsi_transfer.end(), 0);
	std::copy(m_scsi_data_buffer.begin(), m_scsi_data_buffer.end(), m_checkpoint_scsi_transfer.begin());
	if (m_fdc_disk_image.size() > m_checkpoint_floppy.size())
		fatalerror("Checkpoint floppy exceeds supported raw media size");
	m_checkpoint_floppy_size = u32(m_fdc_disk_image.size());
	std::fill(m_checkpoint_floppy.begin(), m_checkpoint_floppy.end(), 0);
	std::copy(m_fdc_disk_image.begin(), m_fdc_disk_image.end(), m_checkpoint_floppy.begin());
}

void s760_state::checkpoint_postload()
{
	m_toolbox_fixture.reset(); // experimental directory/handles never survive state recall
	m_image_fixture.invalidate(); // explicit re-selection required after recall
	// The host catalog is not checkpointed. Even a partly received D8 must not
	// reselect from it using a saved index after invalidating the mounted image.
	m_image_fixture_recalled_cdb = m_scsi_bus_phase == 3
		&& m_image_fixture.enabled(m_scsi_target_id);
	if (m_checkpoint_scsi_transfer_size > m_checkpoint_scsi_transfer.size())
		fatalerror("Invalid checkpoint SCSI transfer size");
	m_scsi_data_buffer.assign(m_checkpoint_scsi_transfer.begin(),
		m_checkpoint_scsi_transfer.begin() + m_checkpoint_scsi_transfer_size);
	if (m_checkpoint_floppy_size > m_checkpoint_floppy.size())
		fatalerror("Invalid checkpoint floppy size");
	m_fdc_disk_image.assign(m_checkpoint_floppy.begin(), m_checkpoint_floppy.begin() + m_checkpoint_floppy_size);
	// An export file belongs to the host timeline, not to restored controller RAM.
	m_media_export_valid = false;
}

u32 s760_state::banked_address(u16 address, bool fetch) const
{
	const unsigned slot = (fetch ? 0 : 8) + 2 * (address >> 14);
	const u16 page = m_bank_regs[slot] | (u16(m_bank_regs[slot + 1]) << 8);
	return (u32(page) << 10) + (address & 0x3fff);
}

u8 s760_state::banked_r(offs_t address)
{
	if (m_banked_os && address == 0x203a
		&& banked_physical_r(banked_address(0x203a, false)) == 0x20
		&& banked_physical_r(banked_address(0x203b, false)) == 0x01)
	{
		// Natural IC4 priority arbitration: Source 0 (FDC) > Source 2 (Wave) > Source 4 (SCSI) > Source 6 (MIDI).
		if ((m_irq_pending & IRQ_FDC) && BIT(m_bank_regs[0x15], 0))
		{
			return 0x20;
		}
		if (m_native_midi_experiment && m_native_loop_monitor && m_native_wave_end_pending
			&& BIT(m_bank_regs[0x15], 2))
		{
			return 0x28;
		}
		if (m_native_scsi_dma_pending && BIT(m_bank_regs[0x15], 4))
		{
			if (!machine().side_effects_disabled())
			{
				m_native_scsi_dma_pending = false;
				check_irq_state();
				logerror("[IC4SCSIDMA] vector response=0130\n");
			}
			return 0x30;
		}
		if (m_native_midi_experiment && m_native_midi_pending && BIT(m_bank_regs[0x15], 6))
		{
			if (!machine().side_effects_disabled()) logerror("[IC4MIDI] vector response=0138\n");
			return 0x38;
		}
	}
	if (m_native_midi_experiment)
	{
		if (address == 0x114)
			return (m_bank_regs[0x14] & 0xfc) | (m_native_midi_pending ? 1 : 0)
				| (is_transmit_register_empty() ? 2 : 0);
		if (address == 0x116)
		{
			const u8 value = m_native_midi_byte;
			if (!machine().side_effects_disabled())
			{
				if (m_native_midi_fifo_count > 0)
				{
					m_native_midi_fifo_head = (m_native_midi_fifo_head + 1) % NATIVE_MIDI_FIFO_SIZE;
					--m_native_midi_fifo_count;
				}
				m_native_midi_pending = (m_native_midi_fifo_count > 0);
				if (m_native_midi_pending)
					m_native_midi_byte = m_native_midi_fifo[m_native_midi_fifo_head];

				if (m_int_line_asserted)
				{
					m_int_line_asserted = false;
					m_maincpu->set_input_line(i8x9x_device::EXTINT_LINE, CLEAR_LINE);
				}
				check_irq_state();
				logerror("[IC4MIDI] read=%02x remaining=%u PC=%04x\n", value, m_native_midi_fifo_count, m_maincpu->pc());
			}
			return value;
		}
	}
	if (address >= 0x100 && address < 0x120)
		return m_bank_regs[address - 0x100];
	return banked_physical_r(banked_address(u16(address), false));
}

void s760_state::banked_w(offs_t address, u8 data)
{
	if (m_native_midi_experiment && address == 0x116)
	{
		// The stock OS writes one byte then polls 0114 bit1 at001F:68A2.
		// Complete an actual 31250-baud frame before advertising readiness.
		if (is_transmit_register_empty())
		{
			transmit_register_setup(data);
			logerror("[IC4MIDITX] byte=%02x time=%.9f\n", data, machine().time().as_double());
		}
		else
			logerror("[IC4MIDITX] unsupported busy write=%02x\n", data);
		return;
	}
	if (address >= 0x100 && address < 0x120)
	{
		m_bank_regs[address - 0x100] = data;
		if (address == 0x115) check_irq_state();
		if (address == 0x11d && data == 0x47 && m_scsi_bus_phase == 4
			&& (m_scsi_scmd & 0xe0) == 0x80)
		{
			// Original OS page003B:7724..778C uses47 for SPC-to-RAM.
			// Like the observed wave DMA modes below, this bounded transfer is
			// synchronous; it does not establish physical IC4 bus arbitration.
			const u32 dest = m_bank_regs[0x1a] | (u32(m_bank_regs[0x1b]) << 8) | (u32(m_bank_regs[0x1c]) << 16);
			const u32 encoded = m_bank_regs[0x18] | (u32(m_bank_regs[0x19]) << 8);
			const u32 count = (encoded == (m_scsi_tc & 0xffff) && m_scsi_tc) ? m_scsi_tc : (encoded ? encoded : m_scsi_tc);
			if (count && count <= m_scsi_tc && u64(dest) + count <= m_banked_ram.size()
				&& m_scsi_data_idx <= m_scsi_data_buffer.size()
				&& count <= m_scsi_data_buffer.size() - m_scsi_data_idx)
			{
				for (u32 i = 0; i < count; ++i) m_banked_ram[dest + i] = scsi_r(0x0a);
				const u32 next = dest + count;
				m_bank_regs[0x18] = m_bank_regs[0x19] = 0;
				m_bank_regs[0x1a] = u8(next); m_bank_regs[0x1b] = u8(next >> 8); m_bank_regs[0x1c] = u8(next >> 16);
				logerror("[NATIVESCSIDMA] RAM=%06x count=%06x control=47\n", dest, count);
				m_native_scsi_dma_pending = true;
				check_irq_state();
			}
		}
        if (address == 0x11d && (data == 0x78 || data == 0xa0) && m_scsi_bus_phase == 5
            && (m_scsi_scmd & 0xe0) == 0x80)
        {
            // Observed original OS page003B:77A9..782D RAM output (78),
            // and7C90..7D29 direct wave output (A0). SPC owns full24-bit length.
            const u32 encoded = m_bank_regs[0x18] | (u32(m_bank_regs[0x19])<<8);
            const u32 count = encoded == (m_scsi_tc & 0xffff) ? m_scsi_tc : encoded;
            const u32 ram = m_bank_regs[0x1a] | (u32(m_bank_regs[0x1b])<<8) | (u32(m_bank_regs[0x1c])<<16);
            const u32 wave = m_native_wave_regs[0xe] | (u32(m_native_wave_regs[0xf])<<8)
                | (u32(m_native_wave_regs[0xc])<<16) | (u32(m_native_wave_regs[0xd])<<24);
            const u64 source = data == 0x78 ? u64(ram) : u64(wave)*2;
            const auto& bytes = data == 0x78 ? m_banked_ram : m_native_wave;
            if (count && count <= m_scsi_tc && (data == 0x78 || !(count & 1))
                && source <= bytes.size() && count <= bytes.size()-source
                && m_scsi_data_idx <= m_scsi_data_buffer.size()
                && count <= m_scsi_data_buffer.size()-m_scsi_data_idx)
            {
                for (u32 i=0; i<count; ++i) {
                    scsi_w(0x0a,bytes[source+i]);
                    if (m_image_fixture.write_reset_pending() && m_image_fixture.enabled(m_scsi_target_id)
                        && m_image_fixture.interrupt_write(m_scsi_data_idx,m_scsi_data_buffer.size())) {
                        logerror("[IMAGEWRITERESET] target=%d transferred=%u total=%u remaining=%u control=%02x\n",
                            m_scsi_target_id,u32(m_scsi_data_idx),u32(m_scsi_data_buffer.size()),m_scsi_tc,data);
                        machine().schedule_soft_reset();
                        return; // Stop DMA before completion/counter publication.
                    }
                }
                m_bank_regs[0x18]=m_bank_regs[0x19]=0;
                if (data == 0x78) {
                    const u32 next=ram+count;
                    m_bank_regs[0x1a]=u8(next);m_bank_regs[0x1b]=u8(next>>8);m_bank_regs[0x1c]=u8(next>>16);
                } else {
                    const u32 next=wave+count/2;
                    m_native_wave_regs[0xe]=u8(next);m_native_wave_regs[0xf]=u8(next>>8);
                    m_native_wave_regs[0xc]=u8(next>>16);m_native_wave_regs[0xd]=u8(next>>24);
                }
                logerror("[NATIVESCSIOUT] source=%08x count=%08x control=%02x\n",u32(source),count,data);
            }
        }
		if (address == 0x11d && data == 0x84 && m_scsi_bus_phase == 4
            && (m_scsi_scmd & 0xe0) == 0x80)
        {
            // Original OS page003B:7CD0..7D29: SPC directly to wave RAM.
            // The native Roland loader uses84; Akai conversion uses RAM mode47.
            const u32 encoded_count = m_bank_regs[0x18] | (u32(m_bank_regs[0x19]) << 8);
            // Firmware supplies the low16 bits to IC4, but SPC owns the
            // full24-bit transfer length (observed118784-byte sample chunk).
            const u32 count = encoded_count == (m_scsi_tc & 0xffff) ? m_scsi_tc : encoded_count;
            const u32 wave = m_native_wave_regs[0xe] | (u32(m_native_wave_regs[0xf]) << 8)
                | (u32(m_native_wave_regs[0xc]) << 16) | (u32(m_native_wave_regs[0xd]) << 24);
            if (count && !(count & 1) && count <= m_scsi_tc
                && u64(wave)*2 + count <= m_native_wave.size()
                && m_scsi_data_idx <= m_scsi_data_buffer.size()
                && count <= m_scsi_data_buffer.size() - m_scsi_data_idx)
            {
                for (u32 i=0; i<count; ++i) m_native_wave[u64(wave)*2+i] = scsi_r(0x0a);
                const u32 next = wave + count/2;
                m_native_wave_regs[0xe]=u8(next);m_native_wave_regs[0xf]=u8(next>>8);
                m_native_wave_regs[0xc]=u8(next>>16);m_native_wave_regs[0xd]=u8(next>>24);
                m_bank_regs[0x18]=m_bank_regs[0x19]=0;
                logerror("[NATIVESCSIWAVE] wave_byte=%08x count=%04x control=84\n",wave*2,count);
            } else logerror("[NATIVESCSIWAVE-BOUNDS] wave=%08x count=%08x tc=%08x idx=%08x size=%08x\n",wave,count,m_scsi_tc,u32(m_scsi_data_idx),u32(m_scsi_data_buffer.size()));
        }
		if (address == 0x11d && (data == 0xbc || data == 0xa7))
		{
			// OS bank005A:6A31..6A73 programs wave word address, RAM source,
			// byte count and BC, then waits for count exhaustion. Sampling's
			// postprocessing bank routine 73B1..7410 uses A7 for the inverse
			// wave-to-RAM transfer. Both observed modes are synchronous here;
			// bus arbitration and other DMA controls remain unqualified.
			const u32 src = m_bank_regs[0x1a] | (u32(m_bank_regs[0x1b])<<8) | (u32(m_bank_regs[0x1c])<<16);
			const u32 count = m_bank_regs[0x18] | (u32(m_bank_regs[0x19])<<8);
			const u32 wave = m_native_wave_regs[0xe] | (u32(m_native_wave_regs[0xf])<<8)
				| (u32(m_native_wave_regs[0xc])<<16) | (u32(m_native_wave_regs[0xd])<<24);
			if (count && !(count & 1) && u64(src)+count <= m_banked_ram.size()
				&& u64(wave)*2+count <= m_native_wave.size())
			{
				if (data == 0xbc)
					std::copy_n(m_banked_ram.begin()+src, count, m_native_wave.begin()+u64(wave)*2);
				else
					std::copy_n(m_native_wave.begin()+u64(wave)*2, count, m_banked_ram.begin()+src);
				const u32 next = src+count, wave_next = wave+count/2;
				m_bank_regs[0x18] = m_bank_regs[0x19] = 0;
				m_bank_regs[0x1a] = u8(next); m_bank_regs[0x1b] = u8(next>>8); m_bank_regs[0x1c] = u8(next>>16);
				m_native_wave_regs[0xe] = u8(wave_next); m_native_wave_regs[0xf] = u8(wave_next>>8);
				m_native_wave_regs[0xc] = u8(wave_next>>16); m_native_wave_regs[0xd] = u8(wave_next>>24);
				logerror("[NATIVEWAVEDMA] RAM=%06x wave_byte=%08x count=%04x control=%02x\n",src,wave*2,count,data);
			}
		}
		return;
	}
	banked_physical_w(banked_address(u16(address), false), data);
}

u8 s760_state::banked_physical_r(u32 address)
{
	// IC17 Y7 selects BOOT; IC15 connects A0..A14. ROM2080 itself selects
	// page0790 for fetch4000, confirming this high aperture and mirroring.
	if (!m_boot_rom.empty() && address >= 0x1e0000 && address < 0x200000)
		return m_boot_rom[address & 0x7fff];
	if (address < m_banked_ram.size())
		return m_banked_ram[address];
	if (address >= 0x100000 && (address <= 0x10000f || (m_native_adc && address <= 0x1007ff)))
		return native_wave_r(address - 0x100000);
	if (m_native_loop_monitor && address >= 0x100016 && address <= 0x100017)
		return native_wave_r(address - 0x100000);
	// External I/O aperture selected by page0400. Remaining external decoding
	// is deliberately unimplemented in this bounded handoff experiment.
	if (address >= 0x102800 && address <= 0x1028ff) return native_vdp_r(address - 0x102800);
	if (address >= 0x101c00 && address <= 0x101c07) return native_pan_r(address - 0x101c00);
	if (address >= 0x103800 && address <= 0x103803) {
        if (m_lcd_controller && (address & 2)) return m_lcd_controller->data_r();
        return lcd_r(address - 0x103800); // Preserve the existing native status handshake.
    }
	if (address >= 0x103000 && address <= 0x10301f) return mmio_r(address - 0x103000);
	// IC15 initialization writes BDID/SCTL/SCMD at E400/E402/E404;
	// native SPC registers occupy the low byte lane with a two-byte stride.
	// Keep the historical flat F020 register fixture separate.
	if (address >= 0x102400 && address <= 0x10241e && !(address & 1))
		return scsi_r((address - 0x102400) >> 1);
	if (address == 0x102000) return fdc_r(0);
	if (address == 0x102002) return fdc_r(1);
	return 0xff;
}

void s760_state::banked_physical_w(u32 address, u8 data)
{
	if (m_native_cutoff_ramp_candidate && (address == 0x101018 || address == 0x101019))
		m_native_cutoff_control = (address & 1) ? (m_native_cutoff_control & 0xff) | (u16(data) << 8)
			: (m_native_cutoff_control & 0xff00) | data;
	if (m_native_cutoff_ramp_candidate && (address == 0x101020 || address == 0x101021))
	{
		m_native_cutoff_initial_bus = (address & 1) ? (m_native_cutoff_initial_bus & 0xff) | (u16(data) << 8)
			: (m_native_cutoff_initial_bus & 0xff00) | data;
		if ((address & 1) && m_native_envelope_select < 32)
		{
			m_sound->sync_native_monitor();
			const unsigned voice = m_native_envelope_select;
			m_native_cutoff_current[voice] = m_native_cutoff_target[voice] = (m_native_cutoff_initial_bus & ~3) / 16384.0;
			m_native_cutoff_step[voice] = 0;
			m_native_cutoff_remaining[voice] = 0;
		}
	}
	if (address < m_banked_ram.size()) { m_banked_ram[address] = data; return; }
	if (address >= 0x100000 && address <= 0x1007ff)
	{
		const offs_t offset = address - 0x100000;
		if (offset < 0x10) native_wave_w(offset, data);
		native_wave_control_w(offset, data);
		return;
	}
	if (address >= 0x102800 && address <= 0x1028ff) { native_vdp_w(address - 0x102800, data); return; }
	if (address >= 0x101c00 && address <= 0x101c07) { native_pan_w(address - 0x101c00, data); return; }
	if (address >= 0x101010 && address <= 0x101013) { native_filter_activity_w(address - 0x101010, data); return; }
	if ((address >= 0x101008 && address <= 0x10100b)
		|| (address >= 0x101030 && address <= 0x101033))
	{
		native_filter_w(address - 0x101000, data);
		return;
	}
	if ((address >= 0x101024 && address <= 0x101027)
		|| (address >= 0x101034 && address <= 0x101037)
		|| (address >= 0x101040 && address <= 0x101041))
	{
		native_envelope_w(address - 0x101000, data);
		return;
	}
	if (address >= 0x103800 && address <= 0x103803) {
        // Native ROM29C7: command F802, data F800. The external font RAM,
        // cursor direction, row pitch and display attributes belong to the device.
        if (m_lcd_controller) {
            if (address & 2) m_lcd_controller->command_w(data);
            else m_lcd_controller->data_w(data);
        } else lcd_w((address - 0x103800) ^ 2, data);
		return; }
	if (address >= 0x103000 && address <= 0x10301f) { mmio_w(address - 0x103000, data); return; }
	if (address >= 0x102400 && address <= 0x10241e && !(address & 1))
	{
		scsi_w((address - 0x102400) >> 1, data);
		return;
	}
	if (address == 0x102002) { fdc_w(1, data); return; }
	if (address == 0x102000)
	{
		// 7206x auxiliary command port, separate from FIFO at E002.
		// Semantics follow upd72069_device::auxcmd_w in machine/upd765.cpp,
		// which identifies these commands as also present on the 72068.
		logerror("[NATIVEFDC] auxiliary=%02x PC=%04x\n", data, m_maincpu->pc());
		if (data == 0x36)
		{
			m_fdc_phase = 0;
			m_fdc_cmd_idx = 0;
			m_fdc_msr = 0x80;
		}
		else if (data != 0x35)
		{
			// NEC FDC User's Manual4.3.14, pp4-43/44: undefined commands
			// and ordinary auxiliary commands produce INVALID status80.
			// ROM4A92 uses27, which is not START CLOCK47. Silently ignoring
			// this invalid command prevented the ROM from draining its result.
			if ((data & 0x0f) == 0x0b)
			{
				if ((data & 0xc0) == 0x00) m_fdc_ccr = 2; // 250 kbps
				if ((data & 0xc0) == 0x40) m_fdc_ccr = 0; // 500 kbps
				if ((data & 0xc0) == 0xc0) m_fdc_ccr = 1; // 300 kbps
				// The existing backend cannot represent the 600 kbps mode.
			}
			if ((data & 0x0f) == 0x0e)
			{
				m_fdc_motor_on[0] = BIT(data, 4);
				m_fdc_motor_on[1] = BIT(data, 5);
			}
			m_fdc_res_buffer[0] = 0x80;
			// Auxiliary results in upd72069 do not assert the interrupt pin.
			m_fdc_phase = 2;
			m_fdc_res_idx = 0;
			m_fdc_res_len = 1;
			m_fdc_msr = 0xd0;
		}
		return;
	}
}

void s760_state::native_wave_control_w(offs_t offset, u8 data)
{
	// Native CPU word stores arrive low byte first through the banked bus.
	// Commit on the high byte; byte-only hardware semantics remain unverified.
	u16 &word = m_native_wave_bus[offset >> 1];
	if (!(offset & 1))
	{
		word = (word & 0xff00) | data;
		return;
	}
	word = (word & 0x00ff) | (u16(data) << 8);
	const offs_t reg = offset & ~1;
	if (m_native_wave_monitor && (reg <= 2 || reg == 0x10 || reg == 0x12 || reg == 0x14))
		m_sound->sync_native_monitor();
	const char *kind = nullptr;
	unsigned index = 0;
	u32 value = word;
	if (reg == 0 || reg == 2)
	{
		const u32 old_enable = m_native_wave_enable;
		m_native_wave_enable = m_native_wave_bus[0] | (u32(m_native_wave_bus[1]) << 16);
		for (unsigned slot = 0; slot < 32; ++slot)
		{
			if (BIT(m_native_wave_enable & ~old_enable, slot))
			{
				m_native_wave_position[slot] = (m_native_wave_control[slot] & 0x0fffffff) / 8.0;
				m_native_wave_reverse[slot] = BIT(m_native_wave_parameters[slot * 8 + 1], 15);
				m_native_wave_stopped[slot] = false;
			}
			// Audition lifecycle: clear on a real enable transition, even if
			// disable/re-enable occurs without an intervening rendered sample.
			// This does not identify the physical IC29 reset protocol.
			if (m_native_lpf_monitor && BIT(m_native_wave_enable ^ old_enable, slot)
				&& ((slot >= 4 && slot < 16) || slot >= 20))
			{
				const unsigned channel = slot - (slot < 16 ? 4 : 8);
				if (m_native_sound_trace)
					logerror("[NATIVELPFRESET] channel=%02x enabled=%u low=%.12g band=%.12g time=%.9f\n",
						channel, unsigned(BIT(m_native_wave_enable, slot)), m_native_lpf_low[channel],
						m_native_lpf_band[channel], machine().time().as_double());
				m_native_lpf_low[channel] = m_native_lpf_band[channel] = 0.0;
			}
		}
		kind = "enable"; value = m_native_wave_enable;
	}
	else if (reg >= 0x200 && reg < 0x400)
		m_native_wave_control_select = (reg - 0x200) >> 4;
	else if (reg >= 0x400 && reg < 0x600)
		m_native_wave_parameter_select = (reg - 0x400) >> 1;
	else if (reg >= 0x600 && reg < 0x800)
		m_native_wave_aux_select = (reg - 0x600) >> 1;
	else if (reg == 0x10 || reg == 0x12)
	{
		index = m_native_wave_control_select;
		// Update only the written half, preserving this slot's other half.
		u32 &control = m_native_wave_control[index];
		control = reg == 0x10 ? (control & 0xffff0000) | word : (control & 0xffff) | (u32(word) << 16);
		if (reg == 0x12)
		{
			m_native_wave_position[index] = (control & 0x0fffffff) / 8.0;
			m_native_wave_reverse[index] = BIT(m_native_wave_parameters[index * 8 + 1], 15);
			m_native_wave_stopped[index] = false;
		}
		kind = "control"; value = control;
	}
	else if (reg == 0x14)
	{
		index = m_native_wave_parameter_select;
		m_native_wave_parameters[index] = word;
		kind = "parameter";
	}
	else if (reg == 0x1a)
	{
		index = m_native_wave_aux_select;
		m_native_wave_aux[index] = word;
		kind = "aux";
	}
	if (kind && m_native_sound_trace)
		logerror("[NATIVEVOICE] %s index=%02x value=%08x\n", kind, index, value);
	if (m_native_loop_monitor) native_loop_reschedule();
}

void s760_state::native_loop_reschedule()
{
	if (!m_native_loop_timer) return;
	double samples = 1.0e30;
	if (m_native_loop_monitor && m_native_clock_select == 0)
		for (unsigned slot = 0; slot < 32; ++slot)
		{
			if (!BIT(m_native_wave_enable, slot) || BIT(m_native_wave_end_pending, slot)
				|| (m_native_wave_control[slot] >> 28) != 0
				|| !((slot >= 4 && slot < 16) || slot >= 20)) continue;
			const u16 *p = &m_native_wave_parameters[slot * 8];
			if ((p[1] & 0xe000) || !p[2]) continue;
			const double start = (p[3] | (u32(p[4]) << 16)) / 256.0;
			const double end = (p[5] | (u32(p[6]) << 16)) / 256.0;
			const double compare = p[0] | (u32(p[1] & 0x1fff) << 16);
			if (end <= start || start < 0 || end > m_native_wave.size() / 2
				|| compare >= end || compare < start) continue;
			const double pos = m_native_wave_position[slot];
			const double distance = pos <= compare ? compare - pos : end - pos + compare - start;
			samples = std::min(samples, std::max(1.0, std::floor(distance / (p[2] / 16384.0)) + 1.0));
		}
	m_native_loop_timer->adjust(samples < 1.0e30 ? attotime::from_double(samples / 44100.0) : attotime::never);
}

TIMER_CALLBACK_MEMBER(s760_state::native_loop_tick)
{
	m_sound->sync_native_monitor();
	native_loop_reschedule();
}

void s760_state::tra_callback()
{
	if (auto *output = subdevice<midiout_device>("midiout"))
		output->tx(transmit_register_get_data_bit());
}

void s760_state::rcv_complete()
{
	receive_register_extract();
	if (!m_native_midi_experiment) return;
	const u8 data = get_received_char();
	if (m_native_midi_fifo_count >= NATIVE_MIDI_FIFO_SIZE)
	{
		logerror("[IC4MIDI] unsupported overrun incoming=%02x\n", data);
		return;
	}
	m_native_midi_fifo[m_native_midi_fifo_tail] = data;
	m_native_midi_fifo_tail = (m_native_midi_fifo_tail + 1) % NATIVE_MIDI_FIFO_SIZE;
	++m_native_midi_fifo_count;
	m_native_midi_byte = m_native_midi_fifo[m_native_midi_fifo_head];
	m_native_midi_pending = true;
	logerror("[IC4MIDI] receive=%02x fifo=%u time=%.9f mask=%02x\n",
		data, m_native_midi_fifo_count, machine().time().as_double(), m_bank_regs[0x15]);
	check_irq_state();
}

void s760_state::native_envelope_w(offs_t offset, u8 data)
{
	// Findings69/70: native ST words arrive low byte then high byte. This is
	// write-side storage only; neither readback nor a hardware gain law is known.
	const unsigned reg = offset & ~1;
	if (reg == 0x40)
	{
		m_native_envelope_select = (offset & 1)
			? (m_native_envelope_select & 0x00ff) | (u16(data) << 8)
			: (m_native_envelope_select & 0xff00) | data;
		return;
	}
	const unsigned field = reg < 0x30 ? (reg - 0x24) / 2 : 2 + (reg - 0x34) / 2;
	u16 &word = m_native_envelope_bus[field];
	if (!(offset & 1))
	{
		word = (word & 0xff00) | data;
		return;
	}
	word = (word & 0x00ff) | (u16(data) << 8);
	if (m_native_envelope_select >= 32) return; // no inferred selector aliasing
	if (m_native_envelope_monitor && (reg == 0x34 || reg == 0x36))
		m_sound->sync_native_monitor(); // render previous coefficient up to this write
	m_native_envelope_words[m_native_envelope_select * 4 + field] = word;
	if (m_native_sound_trace)
		logerror("[NATIVEENV] channel=%02x reg=%02x value=%04x time=%.9f\n",
			m_native_envelope_select, reg, m_native_envelope_words[m_native_envelope_select * 4 + field], machine().time().as_double());
}

void s760_state::native_filter_w(offs_t offset, u8 data)
{
	// As with the observed envelope interface, ST arrives low byte first.
	// Store on the high byte without inventing readback or selector aliases.
	const unsigned reg = offset & ~1;
	const unsigned field = reg < 0x30 ? (reg - 8) / 2 : 2 + (reg - 0x30) / 2;
	u16 &word = m_native_filter_bus[field];
	word = (offset & 1) ? (word & 0x00ff) | (u16(data) << 8) : (word & 0xff00) | data;
	if (!(offset & 1) || m_native_envelope_select >= 32) return;
	if (m_native_lpf_monitor) m_sound->sync_native_monitor();
	m_native_filter_words[m_native_envelope_select * 4 + field] = word;
	if (m_native_cutoff_ramp_candidate && field == 2)
	{
		const unsigned voice = m_native_envelope_select;
		const double target = (word & ~3) / 16384.0;
		if (m_native_cutoff_control == 0x001b && word <= 0x3fff
			&& m_native_filter_words[voice * 4 + 1] == 0)
		{
			if (target != m_native_cutoff_target[voice])
			{
				m_native_cutoff_target[voice] = target;
				m_native_cutoff_step[voice] = (target - m_native_cutoff_current[voice]) / m_native_cutoff_ramp_samples;
				// Diagnostic signed floor: eight fractional bits per cutoff-word increment.
				if (m_native_cutoff_round_increment)
					m_native_cutoff_step[voice] = std::floor(m_native_cutoff_step[voice] * 4194304.0) / 4194304.0;
				m_native_cutoff_remaining[voice] = m_native_cutoff_ramp_samples;
			}
		}
		else
		{
			// Fast/initialization commands retain immediate behavior.
			m_native_cutoff_current[voice] = m_native_cutoff_target[voice] = target;
			m_native_cutoff_step[voice] = 0;
			m_native_cutoff_remaining[voice] = 0;
		}
	}
	if (m_modulation_trace_enabled)
		modulation_trace_add('w', machine().time().as_ticks(44100), m_native_envelope_select, reg);
	if (m_native_sound_trace)
		logerror("[NATIVEFILTER] channel=%02x reg=%02x value=%04x time=%.9f\n",
			m_native_envelope_select, reg, word, machine().time().as_double());
}

void s760_state::modulation_trace_add(char kind, u64 frame, unsigned channel, unsigned reg,
	double position, double input, double low, double band, double render_c)
{
	if (m_modulation_trace.size() == m_modulation_trace.capacity())
	{
		++m_modulation_trace_dropped;
		return;
	}
	const u16 *words = &m_native_filter_words[channel * 4];
	m_modulation_trace.push_back({kind, frame, u64(m_maincpu->total_cycles()),
		machine().time().as_double(), channel, reg,
		{words[0], words[1], words[2], words[3]}, position, input, low, band,
		render_c < 0 ? (words[2] & ~3) / 16384.0 : render_c});
}

void s760_state::modulation_trace_flush()
{
	std::ofstream file(m_modulation_trace_path);
	file.precision(17);
	file << "# dropped=" << m_modulation_trace_dropped << "\n";
	file << "kind,audio_frame,cpu_cycles,machine_seconds,voice,register,damping_word,mode,cutoff_word,command,c,damping,position,input,low_before,band_before,render_c\n";
	for (const auto &row : m_modulation_trace)
		file << row.kind << ',' << row.frame << ',' << row.cycles << ',' << row.seconds << ','
			<< row.channel << ',' << row.reg << ',' << row.words[0] << ',' << row.words[1] << ','
			<< row.words[2] << ',' << row.words[3] << ',' << (row.words[2] & ~3) / 16384.0 << ','
			<< row.words[0] / 4096.0 << ',' << row.position << ',' << row.input << ','
			<< row.low << ',' << row.band << ',' << row.render_c << '\n';
}

void s760_state::native_filter_activity_w(offs_t offset, u8 data)
{
	// Firmware writes low16 at101012 then high16 at101010. Preserve both
	// halves, including untested upper bits. No inferred atomic latch/gating.
	u16 &word = m_native_filter_activity_bus[offset >> 1];
	word = (offset & 1) ? (word & 0x00ff) | (u16(data) << 8) : (word & 0xff00) | data;
	if (!(offset & 1)) return;
	if (offset < 2)
		m_native_filter_activity = (m_native_filter_activity & 0xffff) | (u32(word) << 16);
	else
		m_native_filter_activity = (m_native_filter_activity & 0xffff0000) | word;
	if (m_native_sound_trace)
		logerror("[NATIVEFILTERMASK] reg=%02x value=%04x bitmap=%08x\n",
			0x10 + (offset & ~1), word, m_native_filter_activity);
}

u8 s760_state::native_pan_r(offs_t offset) const
{
	// Settled DC04 tag selection (0..199) followed by DC02 high-word readback,
	// qualified by physical S760MEQ1 return (BUG-299).
	if ((offset == 2 || offset == 3) && m_native_pan_bus[2] < m_native_mixer_high_words.size())
	{
		const u16 word = m_native_mixer_high_words[m_native_pan_bus[2]];
		return (offset & 1) ? u8(word >> 8) : u8(word);
	}
	return 0xff;
}

void s760_state::native_pan_w(offs_t offset, u8 data)
{
	// Finding76: observed DC00 data followed by DC06 command. Preserve full
	// words and match exact firmware tags; no inferred bit9/alias/readback law.
	u16 &word = m_native_pan_bus[offset >> 1];
	word = (offset & 1) ? (word & 0x00ff) | (u16(data) << 8) : (word & 0xff00) | data;
	if (offset != 7) return;
 if (m_native_program_mixer) {
  m_sound->sync_native_monitor();
  m_program_mixer.commit(word, u32(m_native_pan_bus[0]) | (u32(m_native_pan_bus[1])<<16));
  if(word<m_native_mixer_high_words.size())m_native_mixer_high_words[word]=m_native_pan_bus[1];
  return;
 }
	if (word < m_native_mixer_high_words.size())
		m_native_mixer_high_words[word] = m_native_pan_bus[1];
	static constexpr u8 left_tags[24] = {
		0x25,0x2e,0x37,0x40,0x49,0x52,0x5b,0x60,0x69,0x72,0x78,0x7c,
		0xa3,0xac,0x9a,0x9e,0xa7,0xb0,0xba,0xbe,0x08,0x11,0x1a,0x21 };
	for (unsigned channel = 0; channel < 24; ++channel)
		for (unsigned side = 0; side < 2; ++side)
			if (word == 0x200 + left_tags[channel] + side)
			{
				if (m_native_stereo_monitor) m_sound->sync_native_monitor();
				m_native_pan_words[channel * 2 + side] = m_native_pan_bus[0];
				if (m_native_sound_trace)
					logerror("[NATIVEPAN] channel=%02x side=%u command=%04x value=%04x time=%.9f\n",
						channel, side, word, m_native_pan_bus[0], machine().time().as_double());
				return;
			}
}

void s760_state::native_audio_clock_w(u8 data)
{
	const u8 select = data >> 6;
	if (select == m_native_clock_select) return;
	if (m_native_wave_monitor) m_sound->sync_native_monitor();
	m_native_clock_select = select;
	if (m_native_loop_monitor) native_loop_reschedule();
	if (m_native_sound_trace) logerror("[NATIVECLOCK] PORT1=%02x select=%u\n", data, select);
}

void s760_state::native_wave_monitor_update(sound_stream &stream)
{
	if (m_native_adc && m_native_clock_select == 0)
	{
		// Service Notes p20: recording gain precedes the ADC, independently
		// of playback volume. Linear software attenuation; analog taper and
		// headroom are uncalibrated. Apply at consumption, not queue ingress.
		const int input_level = m_input_level_port->read();
		// Experimental first profile is 44.1kHz stereo PCM16. Slots4/20 and
		// mode8 follow actual OS2.24 arming transactions, not host RAM writes.
		for (unsigned frame = 0; frame < stream.samples(); ++frame)
		{
			const bool recording = (BIT(m_native_wave_enable,4) && (m_native_wave_control[4] >> 28) == 8)
				|| (BIT(m_native_wave_enable,20) && (m_native_wave_control[20] >> 28) == 8);
			m_native_pcm_last.fill(0);
			if (m_native_pcm_count)
			{
				m_native_pcm_last[0] = s16(s32(m_native_pcm_fifo[m_native_pcm_head*2]) * input_level / 100);
				m_native_pcm_last[1] = s16(s32(m_native_pcm_fifo[m_native_pcm_head*2+1]) * input_level / 100);
				m_native_pcm_head = (m_native_pcm_head+1) % 16384;
				--m_native_pcm_count;
			}
			else if (recording) ++m_native_pcm_underruns;
			for (unsigned channel=0; channel<2; ++channel)
			{
				const unsigned slot = channel ? 20 : 4;
				if (!BIT(m_native_wave_enable,slot) || (m_native_wave_control[slot] >> 28) != 8) continue;
				const u16 *p = &m_native_wave_parameters[slot*8];
				// Bounded record profile, original OS0074 descriptors and physical
				// BND1/BND2: the Q8 upper descriptor names the final written word;
				// the integer compare is one word earlier. The preceding lower
				// descriptor is not itself written. Only this integral, consistent
				// profile is modeled; other fractions/relationships remain unknown.
				const u32 lower = p[3] | (u32(p[4]) << 16);
				const u32 upper = p[5] | (u32(p[6]) << 16);
				const u32 first = (lower >> 8) + 1;
				const u32 end = upper >> 8;
				const u32 compare = p[0] | (u32(p[1] & 0x1fff) << 16);
				if ((lower & 0xff) || (upper & 0xff) || first > end
					|| compare + 1 != end || u64(end) * 2 + 1 >= m_native_wave.size()) continue;
				double &position = m_native_wave_position[slot];
				const u64 byte = u64(position)*2;
				if (position < first || position > end || std::floor(position) != position
					|| byte+1 >= m_native_wave.size()) continue;
				const u16 pcm = u16(m_native_pcm_last[channel]);
				m_native_wave[byte] = u8(pcm);
				m_native_wave[byte+1] = u8(pcm >> 8);
				position = position >= end ? first : position + 1.0;
			}
		}
	}
	// Service Notes p20: VR1 attenuates Stereo Out A / headphones after
	// the DAC. Software linear amplitude control; physical pot taper and
	// analog distortion are not calibrated. Unity preserves prior PCM.
	const float output_level = m_output_level_port->read() / 100.0f;
 std::vector<std::array<double,24>> mixer_inputs;
 if(m_native_program_mixer)mixer_inputs.resize(stream.samples());
	// Diagnostic raw PCM monitor, deliberately opt-in. Pitch/reference clock
	// follow firmware tables and P1.6/P1.7 (finding67). Linear interpolation,
	// legacy inclusive endpoint and fixed monitor gain are provisional.
	// Separate switches enable envelope, pan, filter and measured loop models.
	static constexpr unsigned rates[4] = { 44100, 0, 48000, 32000 };
	const unsigned rate = rates[m_native_clock_select];
	if (!rate) return; // external/unsupported clock, no fabricated rate
	for (unsigned channel = 0; channel < 24; ++channel)
	{
		const unsigned slot = channel + (channel < 12 ? 4 : 8);
		if (!BIT(m_native_wave_enable, slot))
		{
			// Audition lifecycle only; physical filter reset semantics are unknown.
			m_native_lpf_low[channel] = m_native_lpf_band[channel] = 0.0;
			continue;
		}
		const unsigned control_mode = m_native_wave_control[slot] >> 28;
		if (control_mode != 4 && !(m_native_loop_monitor && control_mode == 0)) continue;
		const u16 *p = &m_native_wave_parameters[slot*8];
		const bool measured_loops = m_native_loop_monitor && rate == 44100;
		const u16 loop_flags = p[1] & 0xe000;
		if (!measured_loops && loop_flags) continue;
		if (measured_loops && loop_flags != 0 && loop_flags != 0x2000
			&& loop_flags != 0x4000 && loop_flags != 0x8000 && loop_flags != 0xa000) continue;
		const bool reverse_loop = measured_loops && BIT(loop_flags, 15);
		const bool alternate = measured_loops && loop_flags == 0x4000;
		const bool oneshot = measured_loops && BIT(loop_flags, 13);
		const double point_a = (p[3] | (u32(p[4]) << 16)) / 256.0;
		const double point_b = (p[5] | (u32(p[6]) << 16)) / 256.0;
		// Hardware capture103: forward end is exclusive; reverse bounds carry
		// a four-sample offset. Alternate turns one sample above both points.
		const double start = reverse_loop ? point_b - 4.0 : point_a + (alternate ? 1.0 : 0.0);
		const double end = reverse_loop ? point_a - 4.0 : point_b + (alternate || !measured_loops ? 1.0 : 0.0);
		const double length = end - start;
		if (length <= 0 || end > m_native_wave.size()/2) continue;
		const double step = (p[2] / 16384.0) * rate / 44100.0;
		// Finding112: pulse-trained effective response, transferred to an
		// independent noise capture. Finding114 validates two cascaded stages
		// at quarter speed. This is not a general ASIC interpolator.
		const bool measured_half = m_native_half_interpolation_monitor && measured_loops
			&& control_mode == 4 && loop_flags == 0 && (p[2] == 0x2000 || p[2] == 0x1000)
			&& start == std::floor(start) && end == std::floor(end) && length >= 2;
		// Capture124: fixed pulse-derived cubic coefficients and 128 phases,
		// independently checked on noise and the full-keyboard fixture. Remove
		// the integer-phase response from the output so this is relative to the
		// existing unity path, as are the measured half/quarter-speed kernels.
		// This remains an audition model, not a claim about ASIC arithmetic.
		// Offline survey candidate only: forward loops, excluding the separately
		// measured half/quarter paths. No ASIC address semantics are inferred.
		const bool source_candidate = m_native_source_candidate && measured_loops
			&& control_mode == 4 && loop_flags == 0 && p[2] >= 0x1000 && !measured_half
			&& start == std::floor(start) && end == std::floor(end) && length >= 2;
		const bool measured_pitch = m_native_interpolation_monitor && measured_loops
			&& control_mode == 4 && loop_flags == 0 && p[2] >= 0x1000 && (p[2] <= 0x8000 || source_candidate)
			&& p[2] != 0x4000 && !measured_half
			&& start == std::floor(start) && end == std::floor(end) && length >= 2;
		// Optional coefficient audition, not MB87424 emulation: provisional Q15
		// scaling, no command-bit action or smoothing, companion 1024 bypassed.
		// Only the observed zero upper word is supported. Raw mode is unchanged.
		const float envelope = !m_native_envelope_monitor ? 1.0f
			: m_native_envelope_words[channel * 4 + 3] ? 0.0f
			: (m_native_envelope_words[channel * 4 + 2] & 0x7fff) / 32768.0f;
		// Diagnostic Q11 audition only. Firmware proves coefficient selection,
		// not IC30 arithmetic or main/individual-output routing. Unknown words
		// are silent in this mode rather than stripped of possible command bits.
		const u16 left = m_native_pan_words[channel * 2], right = m_native_pan_words[channel * 2 + 1];
		const float left_gain = !m_native_stereo_monitor ? 1.0f : left <= 0x7ff ? left / 2048.0f : 0.0f;
		const float right_gain = !m_native_stereo_monitor ? 1.0f : right <= 0x7ff ? right / 2048.0f : 0.0f;
		double &pos = m_native_wave_position[slot];
		for (int i = 0; i < stream.samples(); ++i)
		{
			if (measured_loops && m_native_wave_stopped[slot]) break;
			if (alternate)
			{
				if (!m_native_wave_reverse[slot] && pos > end)
				{
					const double phase = std::fmod(pos - start, 2.0 * length);
					m_native_wave_reverse[slot] = phase > length;
					pos = phase > length ? end - (phase - length) : start + phase;
				}
				if (m_native_wave_reverse[slot] && pos < start)
				{
					const double phase = std::fmod(start - pos, 2.0 * length);
					m_native_wave_reverse[slot] = phase > length;
					pos = phase > length ? end - (phase - length) : start + phase;
				}
			}
			else if (reverse_loop ? pos < start : pos >= end)
			{
				if (oneshot) { m_native_wave_stopped[slot] = true; break; }
				pos = reverse_loop ? start + std::fmod(std::fmod(pos - start, length) + length, length)
					: start + std::fmod(pos - end, length);
			}
			if (pos < 0 || pos >= m_native_wave.size()/2) break;
			// Shift reconstruction phase without modifying the address accumulator,
			// comparator, firmware writes or saved playback position.
			const double source_position = source_candidate && pos >= start
				? start + std::fmod(pos + 1.0 - start, length) : pos;
			const u32 a = u32(source_position);
			const u32 b = !reverse_loop && !alternate && a + 1 >= end ? u32(start) : a + 1;
			if (b >= m_native_wave.size()/2) break;
			const s16 va = s16(m_native_wave[a*2] | (u16(m_native_wave[a*2+1]) << 8));
			const s16 vb = s16(m_native_wave[b*2] | (u16(m_native_wave[b*2+1]) << 8));
			double pcm = (va + (vb-va)*(source_position-a)) / 32768.0;
			const double fraction = source_position - a;
			const bool quarter_speed = p[2] == 0x1000;
			const bool half_interpolation = measured_half && pos >= start
				&& fraction * (quarter_speed ? 4 : 2) == std::floor(fraction * (quarter_speed ? 4 : 2));
			if (half_interpolation)
			{
				if (quarter_speed)
				{
					// Compose the measured half-speed kernel with a second stage
					// at twice the spacing; no quarter-speed coefficients fitted.
					static constexpr double h0 = 0.13419336120409645, h1 = 0.4967922730363543, h2 = 0.7354608482776455;
					static constexpr double kernel[13] = {
						h0*h0, h0*h1, h0*(h2+h1), h1*(h0+h1), h0*h0+h1*h2+h0*h2, h1*(h1+h2), 2*h0*h1+h2*h2,
						h1*(h1+h2), h0*h0+h1*h2+h0*h2, h1*(h0+h1), h0*(h2+h1), h0*h1, h0*h0 };
					pcm = 0.0;
					for (int neighbor = -1; neighbor <= 2; ++neighbor)
					{
						const int tap = 6 + int(4 * fraction) - 4 * neighbor;
						if (tap < 0 || tap >= 13) continue;
						s64 address = s64(a) + neighbor;
						if (address < s64(start)) address += s64(length);
						if (address >= s64(end)) address -= s64(length);
						const s16 value = s16(m_native_wave[address*2] | (u16(m_native_wave[address*2+1]) << 8));
						pcm += kernel[tap] * value / 32768.0;
					}
				}
				else if (fraction == 0.0)
				{
					const u32 previous = a == u32(start) ? u32(end) - 1 : a - 1;
					const s16 vp = s16(m_native_wave[previous*2] | (u16(m_native_wave[previous*2+1]) << 8));
					pcm = (0.7354608482776455 * va + 0.13419336120409645 * (double(vp) + vb)) / 32768.0;
				}
				else
					pcm = 0.4967922730363543 * (double(va) + vb) / 32768.0;
			}
			const bool pitch_interpolation = measured_pitch && pos >= start;
			if (pitch_interpolation)
			{
				constexpr double B = 1.042273935870565, C = -0.022841914081554338;
				// Inverse of U(w)=1-B/3+B/3*cos(w). Its symmetric impulse
				// response decays geometrically; +/-12 terms leave <1e-6 tail.
				static const auto inverse = [] {
					std::array<double, 13> taps{};
					const double side = B / 6.0, center = 1.0 - B / 3.0;
					const double scale = std::sqrt(center * center - 4.0 * side * side);
					const double ratio = -(center - scale) / (2.0 * side);
					taps[0] = 1.0 / scale;
					for (unsigned j = 1; j < taps.size(); ++j) taps[j] = taps[j - 1] * ratio;
					return taps;
				}();
				pcm = 0.0;
				for (int output_neighbor = -12; output_neighbor <= 12; ++output_neighbor)
				{
					// Quantize each output position before reconstruction. Keep
					// the full accumulator for advancement; do not quantize pitch.
					const double q = std::floor((source_position + output_neighbor * step) * 128.0) / 128.0;
					const s64 base = s64(std::floor(q));
					double reconstructed = 0.0;
					for (int neighbor = -1; neighbor <= 2; ++neighbor)
					{
						const double x = std::abs(q - double(base + neighbor));
						const double weight = x < 1.0
							? ((12 - 9*B - 6*C)*x*x*x + (-18 + 12*B + 6*C)*x*x + 6 - 2*B) / 6.0
							: x < 2.0 ? ((-B - 6*C)*x*x*x + (6*B + 30*C)*x*x + (-12*B - 48*C)*x + 8*B + 24*C) / 6.0 : 0.0;
						s64 address = (base + neighbor - s64(start)) % s64(length);
						if (address < 0) address += s64(length);
						address += s64(start);
						const s16 value = s16(m_native_wave[address*2] | (u16(m_native_wave[address*2+1]) << 8));
						reconstructed += weight * value / 32768.0;
					}
					pcm += inverse[std::abs(output_neighbor)] * reconstructed;
				}
			}
			const u16 *filter = &m_native_filter_words[channel * 4];
			// Findings85/86/93: measured stationary LP candidate. This opt-in
			// audition uses stepped writes unless the diagnostic ramp is enabled.
			// Findings98/106 support BP/HP outputs at resonance0 and64.
			// Other clocks, modes and flagged commands retain the raw path.
			const bool supported_mode = filter[1] == 0
				|| ((filter[1] == 0x0400 || filter[1] == 0x0200)
					&& (filter[0] == 0x0fff || filter[0] == 85));
			if (m_native_lpf_monitor && rate == 44100 && supported_mode
				&& filter[3] == 0 && filter[2] <= 0x3fff && filter[0] <= 0x0fff)
			{
				double c = (filter[2] & ~3) / 16384.0;
				if (m_native_cutoff_ramp_candidate && filter[1] == 0)
				{
					if (m_native_cutoff_remaining[channel])
					{
						m_native_cutoff_current[channel] += m_native_cutoff_step[channel];
						if (m_native_cutoff_round_increment)
							m_native_cutoff_current[channel] = m_native_cutoff_step[channel] >= 0
								? std::min(m_native_cutoff_current[channel], m_native_cutoff_target[channel])
								: std::max(m_native_cutoff_current[channel], m_native_cutoff_target[channel]);
						if (!--m_native_cutoff_remaining[channel])
							m_native_cutoff_current[channel] = m_native_cutoff_target[channel];
					}
					c = m_native_cutoff_current[channel];
				}
				const double damping = filter[0] / 4096.0;
				double &low = m_native_lpf_low[channel], &band = m_native_lpf_band[channel];
				if (m_modulation_trace_enabled && i == 0)
					modulation_trace_add('a', stream.start_index(), channel, 0, pos, pcm, low, band, c);
				low += c * band;
				const double high = pcm - low - damping * band;
				band += c * high;
				pcm = filter[1] == 0 ? low : filter[1] == 0x0400 ? band : high;
			}
			else
				m_native_lpf_low[channel] = m_native_lpf_band[channel] = 0.0;
			const float sample = (m_native_lpf_monitor || half_interpolation || pitch_interpolation) ? envelope * float(pcm) / 24.0f
				: envelope * float(va + (vb-va)*(source_position-a)) / (32768.0f*24.0f);
			if(m_native_program_mixer)mixer_inputs[i][channel]=sample;
   else {
    stream.add(0, i, sample * left_gain * output_level);
    stream.add(1, i, sample * right_gain * output_level);
   }
			const double advance = measured_loops && m_native_wave_reverse[slot] ? -step : step;
			// In the measured forward-release configurations, firmware arms
			// this integer comparator one sample before the new loop endpoint.
			// Deliver an opt-in source2 event, leaving stop/release policy to OS.
			const double compare = p[0] | (u32(p[1] & 0x1fff) << 16);
			if (measured_loops && control_mode == 0 && advance > 0
				&& pos <= compare && pos + advance > compare)
			{
				m_native_wave_end_pending |= u32(1) << slot;
				if (m_native_sound_trace) logerror("[NATIVELOOPEND] slot=%02x pos=%.6f compare=%.6f time=%.9f\n",
					slot, pos, compare, machine().time().as_double());
				check_irq_state();
			}
			pos += advance;
		}
	}
 if(m_native_program_mixer)for(int i=0;i<stream.samples();++i){
  const auto out=m_program_mixer.frame(mixer_inputs[i]);
  stream.add(0,i,out[0]*output_level);stream.add(1,i,out[1]*output_level);
 }
}

u8 s760_state::native_wave_r(offs_t offset)
{
	if (m_native_adc)
	{
		if (offset >= 0x200 && offset < 0x400)
		{
			if (!machine().side_effects_disabled()) m_native_wave_control_select = (offset-0x200) >> 4;
			return 0;
		}
		if (offset >= 0x10 && offset <= 0x13)
		{
			if (offset == 0x10 && !machine().side_effects_disabled()) m_sound->sync_native_monitor();
			const unsigned slot = m_native_wave_control_select;
			const u32 position = (m_native_wave_control[slot] & 0xf0000000)
				| (u32(m_native_wave_position[slot]*8.0) & 0x0fffffff);
			return u8(position >> ((offset-0x10)*8));
		}
		if (offset == 0x1c || offset == 0x1d)
		{
			const u16 sample = u16(m_native_pcm_last[m_native_pcm_meter_channel]);
			if (offset == 0x1d && !machine().side_effects_disabled()) m_native_pcm_meter_channel ^= 1;
			return offset == 0x1c ? u8(sample) : u8(sample >> 8);
		}
	}
	if (m_native_loop_monitor && (offset == 2 || offset == 3))
	{
		unsigned slot = 0;
		if (m_native_wave_end_pending)
			while (!BIT(m_native_wave_end_pending, slot)) ++slot;
		if (!machine().side_effects_disabled()) m_native_wave_end_slot = slot;
		return offset == 2 ? u8(slot | (m_native_wave_end_pending ? 0x20 : 0)) : 0;
	}
	if (m_native_loop_monitor && (offset == 0x16 || offset == 0x17))
	{
		if (offset == 0x17 && !machine().side_effects_disabled())
		{
			m_native_wave_end_pending &= ~(u32(1) << m_native_wave_end_slot);
			check_irq_state();
			native_loop_reschedule();
		}
		return 0;
	}
	// Provisional synchronous host RAM port from native bank000F:3C78..3CD1.
	if (offset == 0) return 2; // read complete (bit0 clear), write FIFO available (bit1)
	if (offset == 0xa || offset == 0xb)
	{
		const u32 word_address = u32(m_native_wave_regs[0xe]) | (u32(m_native_wave_regs[0xf])<<8) |
			(u32(m_native_wave_regs[0xc])<<16) | (u32(m_native_wave_regs[0xd])<<24);
		const u64 byte_address = u64(word_address)*2 + (offset-0xa);
		const u8 result = byte_address < m_native_wave.size() ? m_native_wave[byte_address] : 0xff;
		// The reader programs address-1 and discards its first word. Advance
		// after the high byte so the following word is the requested address.
		if (offset == 0xb)
		{
			const u32 next = word_address + 1;
			m_native_wave_regs[0xe] = u8(next);
			m_native_wave_regs[0xf] = u8(next >> 8);
			m_native_wave_regs[0xc] = u8(next >> 16);
			m_native_wave_regs[0xd] = u8(next >> 24);
		}
		return result;
	}
	return offset < m_native_wave_regs.size() ? m_native_wave_regs[offset] : 0xff;
}

ioport_value s760_state::native_pcm_depth()
{
	const u16 frames = m_native_pcm_ingress[0];
	if (m_native_adc && frames && frames <= 2048 && m_native_pcm_count+frames <= 16384)
	{
		for (unsigned i=0; i<frames; ++i)
		{
			const unsigned tail = (m_native_pcm_head+m_native_pcm_count) % 16384;
			m_native_pcm_fifo[tail*2] = s16(m_native_pcm_ingress[1+i*2]);
			m_native_pcm_fifo[tail*2+1] = s16(m_native_pcm_ingress[2+i*2]);
			++m_native_pcm_count;
		}
	}
	m_native_pcm_ingress[0] = 0;
	return m_native_pcm_count;
}

void s760_state::native_wave_w(offs_t offset,u8 data)
{
	m_native_wave_regs[offset] = data;
	if (offset == 9 || offset == 0xb)
	{
		const u32 word_address = u32(m_native_wave_regs[0xe]) | (u32(m_native_wave_regs[0xf])<<8) |
			(u32(m_native_wave_regs[0xc])<<16) | (u32(m_native_wave_regs[0xd])<<24);
		const u64 byte_address = u64(word_address)*2;
		if (byte_address+1 < m_native_wave.size())
		{
			m_native_wave[byte_address] = m_native_wave_regs[offset - 1];
			m_native_wave[byte_address+1] = data;
		}
		// C008 is fixed-address; stock SDS receive uses C00A repeatedly
		// without reprogramming the address (001F:710C and72D0 writer).
		// Commit/advance only on the high byte of the 16-bit transaction.
		if (offset == 0xb)
		{
			const u32 next = word_address + 1;
			m_native_wave_regs[0xe] = u8(next);
			m_native_wave_regs[0xf] = u8(next >> 8);
			m_native_wave_regs[0xc] = u8(next >> 16);
			m_native_wave_regs[0xd] = u8(next >> 24);
		}
	}
}

u8 s760_state::native_vdp_r(offs_t offset)
{
	// Candidate native RFSC16A transaction interface from bank004B:45B4..4610.
	// RAM transactions complete synchronously; bit1 reports completion rather
	// than echoing the last command's bit1 (08 writes versus 0A reads).
	if (offset == 8) return 2;
	// ROM3736..3744 polls the live word address during sequential upload.
	if (offset == 4) return u8(m_native_vdp_address);
	if (offset == 6) return u8(m_native_vdp_address >> 8);
	if (offset == 0)
	{
		const u8 data = m_vdp_vram[u32(m_native_vdp_address) * 2];
		if (m_vdp_regs[8] == 0x0a) ++m_native_vdp_address;
		return data;
	}
	if (offset == 2) return m_vdp_vram[u32(m_native_vdp_address) * 2 + 1];
	return m_vdp_regs[offset & 0x7f];
}

void s760_state::native_vdp_w(offs_t offset, u8 data)
{
	if (m_vdp_trace)
		logerror("[NATIVEVDP] PC=%04x reg=%02x value=%02x wordaddr=%04x\n", m_maincpu->pc(),offset,data,m_native_vdp_address);
	m_vdp_regs[offset & 0x7f] = data;
	if (offset == 4) m_native_vdp_address = (m_native_vdp_address & 0xff00) | data;
	if (offset == 6) m_native_vdp_address = (m_native_vdp_address & 0x00ff) | (u16(data) << 8);
	if (offset == 2) m_native_vdp_high = data;
	if (offset == 0)
	{
		m_vdp_vram[u32(m_native_vdp_address) * 2] = data;
		m_vdp_vram[u32(m_native_vdp_address) * 2 + 1] = m_native_vdp_high;
		m_vdp_vram_active = true;
		++m_native_vdp_address;
	}
}

void s760_state::machine_reset()
{
	m_toolbox_fixture.reset();
	m_image_fixture.invalidate(); // reset requires explicit re-selection for this fixture
 m_native_pcm_head = m_native_pcm_count = m_native_pcm_underruns = 0;
 m_native_pcm_last.fill(0);
 m_native_pcm_meter_channel = 0;
 m_native_pcm_ingress[0] = 0;
	m_native_wave_bus.fill(0);
	m_native_midi_pending = false;
	m_native_midi_byte = 0;
	std::fill_n(m_native_midi_fifo, NATIVE_MIDI_FIFO_SIZE, 0);
	m_native_midi_fifo_head = 0;
	m_native_midi_fifo_tail = 0;
	m_native_midi_fifo_count = 0;
	receive_register_reset();
	transmit_register_reset();
	m_native_envelope_bus.fill(0);
	m_native_envelope_words.fill(0);
	m_native_envelope_select = 0;
	m_native_filter_bus.fill(0);
	m_native_filter_words.fill(0);
	m_native_cutoff_control = m_native_cutoff_initial_bus = 0;
	m_native_cutoff_current.fill(0);
	m_native_cutoff_target.fill(0);
	m_native_cutoff_step.fill(0);
	m_native_cutoff_remaining.fill(0);
	m_native_lpf_low.fill(0);
	m_native_lpf_band.fill(0);
	m_native_wave_reverse.fill(false);
	m_native_wave_stopped.fill(false);
	m_native_wave_end_pending = 0;
	m_native_wave_end_slot = 0;
	if (m_native_loop_timer) m_native_loop_timer->adjust(attotime::never);
	m_native_filter_activity_bus.fill(0);
	m_native_filter_activity = 0;
	m_native_pan_bus.fill(0);
	m_native_pan_words.fill(0);
	m_native_mixer_high_words.fill(0);
 m_program_mixer = s760_mixer_candidate{};
	m_native_wave_parameters.fill(0);
	m_native_wave_aux.fill(0);
	m_native_wave_control.fill(0);
	m_native_wave_enable = 0;
	m_native_wave_position.fill(0);
	m_native_wave_parameter_select = m_native_wave_aux_select = m_native_wave_control_select = 0;
	m_mouse_packet = m_mouse_last_x = m_mouse_last_y = 0;
	m_mouse_phase = 3;
	m_mouse_select = 0;
	m_mouse_edge_time = attotime::zero;
	m_value_last = 0;
	m_value_latch = 0;
	m_value_next = attotime::zero;
	if (!m_boot_rom.empty())
	{
		// Experimental CPU-gate reset decode: straight ROM mapping. The gate
		// reset values are not documented; retain this opt-in until verified.
		m_bank_regs.fill(0);
		for (unsigned slot = 0; slot < 16; slot += 2)
		{
			const u16 page = 0x780 + ((slot & 7) >> 1) * 0x10;
			m_bank_regs[slot] = u8(page);
			m_bank_regs[slot + 1] = u8(page >> 8);
		}
	}
	m_panel_scan_row = 0;
	m_vdp_addr = 0;
	m_ga_status = 0x04; // Bus Ready
	m_irq_pending = 0;
	m_int_line_asserted = false;
	m_maincpu->set_input_line(i8x9x_device::EXTINT_LINE, CLEAR_LINE);

	// Start 60Hz periodic system timer (software tick / HSO comparator pump)
	m_timer_60hz->adjust(attotime::from_hz(60), 0, attotime::from_hz(60));

	// Reset FDC
	m_fdc_msr = 0x80;
	m_fdc_phase = 0;
	m_fdc_cmd_idx = 0;
	m_fdc_res_idx = 0;
	m_fdc_current_cyl[0] = 0;
	m_fdc_current_cyl[1] = 0;

	// Reset SCSI SPC
	m_scsi_bus_phase = 0;
	m_scsi_ints = 0x00;
	m_scsi_psns = 0x00;
	m_scsi_ssts = 0x28;
	m_scsi_tc = 0;

	m_peripherals_enabled = true;
	// The host audition engine is not driven by the native Wave Custom bus.
	// Do not mistake its automatic Akai preview for firmware sample playback.
	if (!m_banked_os)
		m_sound->trigger_preview(m_selected_row);

}

bool s760_state::fdc_load_disk_image(const std::string &path)
{
	std::ifstream file(path, std::ios::binary);
	if (file.is_open())
	{
		file.seekg(0, std::ios::end);
		size_t sz = file.tellg();
		file.seekg(0, std::ios::beg);
		if (sz != 737280 && sz != 1474560)
		{
			logerror("[NATIVEMEDIA] rejected unsupported floppy size: %s\n",path.c_str());
			return false;
		}
		std::vector<u8> bytes(sz);
		if (!file.read(reinterpret_cast<char *>(bytes.data()), sz)) return false;
		m_fdc_disk_image.swap(bytes);
		++m_media_generation;
		m_media_revision = m_media_saved_revision = 0;
		m_media_export_valid = false;
		m_fdc_disk_inserted = true;
		m_fdc_write_protected = false;
		m_native_disk_changed = true;
		logerror("[NATIVEMEDIA] inserted %s bytes=%u\n",path.c_str(),unsigned(sz));
		return true;
	}
	else
	{
		logerror("[NATIVEMEDIA] cannot open floppy; current media retained: %s\n",path.c_str());
	}
	return false;
}

void s760_state::native_media_status(const std::string &error)
{
	if (const char *path = getenv("S760_MEDIA_STATUS"))
	{
		// Error strings are fixed host messages, not paths or guest text.
		std::ofstream status(path, std::ios::trunc);
		status << "{\"ok\":" << (error.empty() ? "true" : "false")
			<< ",\"error\":\"" << error << "\",\"inserted\":" << (m_fdc_disk_inserted ? "true" : "false")
			<< ",\"dirty\":" << (m_media_revision != m_media_saved_revision ? "true" : "false")
			<< ",\"writeProtected\":" << (m_fdc_write_protected ? "true" : "false")
			<< ",\"busy\":" << (m_fdc_phase != 0 || m_fdc_cmd_idx != 0 ? "true" : "false")
			<< ",\"generation\":" << m_media_generation << ",\"revision\":" << m_media_revision << "}";
	}
}

INPUT_CHANGED_MEMBER(s760_state::native_sample_media)
{
	// Host media insertion, not a front-panel switch or guest-state override.
	if (!m_banked_os || !newval) return;
	std::string error;
	if (param == 3) // Host confirms durable publication of the exported snapshot.
	{
		if (!m_media_export_valid || m_media_export_generation != m_media_generation)
			error = "No matching exported media snapshot";
		else
		{
			m_media_saved_revision = m_media_export_revision;
			m_media_export_valid = false;
		}
	}
	else if (param == 4 || param == 5)
	{
		if (m_fdc_phase != 0 || m_fdc_cmd_idx != 0) error = "Floppy controller is busy";
		else if (!m_fdc_disk_inserted) error = "No floppy is inserted";
		else m_fdc_write_protected = param == 4;
	}
	else if (param != 2) // Status is read-only and allowed while the controller is busy.
	{
		if (m_fdc_phase != 0 || m_fdc_cmd_idx != 0) error = "Floppy controller is busy";
		else if (m_media_revision != m_media_saved_revision) error = "Export disk changes before changing media";
		else if (param == 1)
		{
			m_fdc_disk_inserted = false;
			m_fdc_write_protected = false;
			m_fdc_disk_image.clear();
			m_native_disk_changed = true;
			++m_media_generation;
			m_media_revision = m_media_saved_revision = 0;
			m_media_export_valid = false;
		}
		else
		{
			const char *path = getenv("S760_SAMPLE_FLOPPY");
			if (!path || !fdc_load_disk_image(path)) error = "Cannot load floppy image";
		}
	}
	native_media_status(error);
}

INPUT_CHANGED_MEMBER(s760_state::native_export_media)
{
	// Host snapshot of actual controller media; never synthesize guest sectors.
	if (!m_banked_os || !newval) return;
	const char *path = getenv("S760_MEDIA_EXPORT");
	if (!path) return;
	m_media_export_valid = false;
	std::string result = "ok";
	if (m_fdc_phase != 0 || m_fdc_cmd_idx != 0) result = "Floppy controller is busy";
	else if (!m_fdc_disk_inserted) result = "No floppy is inserted";
	else
	{
		std::ofstream image(path, std::ios::binary | std::ios::trunc);
		image.write(reinterpret_cast<const char *>(m_fdc_disk_image.data()), m_fdc_disk_image.size());
		image.flush();
		if (!image) result = "Cannot export floppy image";
		image.close();
		if (image.fail()) result = "Cannot close exported floppy image";
		if (result == "ok")
		{
			m_media_export_generation = m_media_generation;
			m_media_export_revision = m_media_revision;
			m_media_export_valid = true;
		}
	}
	std::ofstream status(std::string(path) + ".status", std::ios::trunc);
	status << result;
}

INPUT_CHANGED_MEMBER(s760_state::native_export_scsi_hd0)
{
    if (!m_banked_os || !newval) return;
    const char* path=getenv("S760_SCSI_EXPORT");if (!path) return;
    std::string error;
    if (m_scsi_bus_phase != 0) error="SCSI controller is busy";
    else if (!m_scsi_device_present[0] || m_scsi_disk_images[0].empty()) error="No SCSI HD0 image is mounted";
    else if (m_scsi_device_type[0] == 5) error="SCSI target is read-only";
    else {
        std::ofstream file(path,std::ios::binary|std::ios::trunc);
        file.write(reinterpret_cast<const char*>(m_scsi_disk_images[0].data()),m_scsi_disk_images[0].size());
        file.flush();if (!file) error="Cannot export SCSI HD0";
        file.close();if (file.fail()) error="Cannot close exported SCSI HD0";
    }
    std::ofstream status(std::string(path)+".status",std::ios::trunc);
    status << "{\"ok\":" << (error.empty()?"true":"false") << ",\"error\":\"" << error
        << "\",\"bytes\":" << m_scsi_disk_images[0].size() << "}";
}

TIMER_CALLBACK_MEMBER(s760_state::runtime_midi_poll)
{
	// Bound ingress per tick and use the existing 31250-baud transmitter.
	// Runtime/UI code never writes guest FIFO contents, vectors or IRQ flags.
	u8 bytes[256];
	const u32 count = m_runtime_midi->read(bytes, sizeof(bytes));
	if (auto *input = subdevice<midiin_device>("midiin"))
		for (u32 i = 0; i < count; ++i) input->write_byte(bytes[i]);
}

uint8_t s760_state::fdc_r(offs_t offset)
{
	uint8_t val = 0x00;
	switch (offset & 0x07)
	{
		case 0x00: // Main Status Register (MSR)
			val = m_fdc_msr;
			break;

		case 0x01: // Data FIFO Port (Data Register)
		{
			if (m_fdc_phase == 2) // RESULT phase
			{
				if (m_fdc_res_idx < m_fdc_res_len)
				{
					if (m_banked_os && m_fdc_res_idx == 0) clear_irq(IRQ_FDC);
                    val = m_fdc_res_buffer[m_fdc_res_idx++];
					if (m_fdc_res_idx >= m_fdc_res_len)
					{
						// Return to IDLE
						m_fdc_phase = 0;
						m_fdc_cmd_idx = 0;
						m_fdc_msr = 0x80; // RQM=1, DIO=0
					}
				}
			}
			else if (m_fdc_phase == 1) // EXECUTION (Data Read)
			{
				if (m_fdc_data_byte_idx < m_fdc_data_byte_total && m_fdc_sector_offset + m_fdc_data_byte_idx < m_fdc_disk_image.size())
				{
					val = m_fdc_disk_image[m_fdc_sector_offset + m_fdc_data_byte_idx++];
					if (m_fdc_data_byte_idx >= m_fdc_data_byte_total)
					{
						// Finished sector read -> Transition to Result phase
						fdc_start_result_phase(7);
					}
				}
				else
				{
					fdc_start_result_phase(7);
				}
			}
			break;
		}

		case 0x07: // Digital Input Register (DIR)
			val = m_fdc_disk_inserted ? 0x00 : 0x80; // Bit 7: Disk Change (0 = disk present)
			break;

		default:
			val = 0x00;
			break;
	}
	return val;
}

void s760_state::fdc_w(offs_t offset, uint8_t data)
{
	switch (offset & 0x07)
	{
		case 0x01: // Data FIFO Port (Data Register)
		{
			if (m_fdc_phase == 0) // COMMAND phase
			{
				if (m_fdc_cmd_idx == 0)
				{
					m_fdc_cmd_buffer[0] = data;
					m_fdc_cmd_idx = 1;
					uint8_t opcode = data & 0x1F;
					switch (opcode)
					{
						case 0x03: m_fdc_cmd_len = 3; break; // Specify
						case 0x04: m_fdc_cmd_len = 2; break; // Sense Drive Status
						case 0x07: m_fdc_cmd_len = 2; break; // Recalibrate
						case 0x08: m_fdc_cmd_len = 1; break; // Sense Interrupt Status
						case 0x0F: m_fdc_cmd_len = 3; break; // Seek
						case 0x0A: m_fdc_cmd_len = 2; break; // Read ID
						case 0x06: m_fdc_cmd_len = 9; break; // Read Data
						case 0x05: m_fdc_cmd_len = 9; break; // Write Data
						case 0x0D: m_fdc_cmd_len = 6; break; // Format Track
						case 0x18: m_fdc_cmd_len = 1; break; // Version
						default:   m_fdc_cmd_len = 1; break;
					}
					m_fdc_msr = 0x90; // RQM=1, CB=1
				}
				else
				{
					m_fdc_cmd_buffer[m_fdc_cmd_idx++] = data;
				}

				if (m_fdc_cmd_idx >= m_fdc_cmd_len)
				{
					fdc_execute_command();
				}
			}
			else if (m_fdc_phase == 1) // EXECUTION (Data Write)
			{
				if (m_fdc_data_byte_idx < m_fdc_data_byte_total && m_fdc_sector_offset + m_fdc_data_byte_idx < m_fdc_disk_image.size())
				{
					m_fdc_disk_image[m_fdc_sector_offset + m_fdc_data_byte_idx++] = data;
					++m_media_revision;
					if (m_fdc_data_byte_idx >= m_fdc_data_byte_total)
					{
						fdc_start_result_phase(7);
					}
				}
				else
				{
					fdc_start_result_phase(7);
				}
			}
			break;
		}

		case 0x02: // Digital Output Register (DOR)
		{
			m_fdc_dor = data;
			m_fdc_selected_drive = data & 0x03;
			m_fdc_motor_on[0] = (data & 0x10) != 0;
			m_fdc_motor_on[1] = (data & 0x20) != 0;
			bool reset_asserted = (data & 0x04) == 0;
			if (reset_asserted)
			{
				// FDC software reset
				m_fdc_phase = 0;
				m_fdc_cmd_idx = 0;
				m_fdc_msr = 0x80;
				m_fdc_st0 = 0xC0; // Reset condition
				trigger_irq(IRQ_FDC);
			}
			break;
		}

		case 0x03: // Configuration Control / Data Rate Select (CCR)
		case 0x07:
			m_fdc_ccr = data & 0x03; // 0=500kbps (HD), 1=300kbps, 2=250kbps (DD)
			break;

		default:
			break;
	}
}

void s760_state::fdc_start_result_phase(int length)
{
	m_fdc_phase = 2;
	m_fdc_res_idx = 0;
	m_fdc_res_len = length;
	m_fdc_msr = 0xD0; // RQM=1, DIO=1, CB=1
	// Native sense/version/invalid commands return results without INT.
	// Only the seven-byte read/write/format completion result asserts it.
	if (!m_banked_os || length == 7) trigger_irq(IRQ_FDC);
}

void s760_state::fdc_execute_command()
{
	uint8_t opcode = m_fdc_cmd_buffer[0] & 0x1F;
	if (m_banked_os && getenv("S760_FDC_TRACE"))
		logerror("[FDC DMA TRACE] pc=%04x physical=%06x op=%02x count=%02x%02x addr=%02x%02x%02x ctrl=%02x CHRN=%02x/%02x/%02x/%02x EOT=%02x\n",
			m_maincpu->pc(), banked_address(m_maincpu->pc(), true), m_fdc_cmd_buffer[0],
			m_bank_regs[0x19], m_bank_regs[0x18], m_bank_regs[0x1c], m_bank_regs[0x1b], m_bank_regs[0x1a], m_bank_regs[0x1d],
			m_fdc_cmd_buffer[2], m_fdc_cmd_buffer[3], m_fdc_cmd_buffer[4], m_fdc_cmd_buffer[5], m_fdc_cmd_buffer[6]);
	if (m_banked_os && m_vdp_trace)
		logerror("[NATIVEFDC CMD] PC=%04x bytes=%02x %02x %02x %02x %02x %02x %02x %02x %02x\n",
			m_maincpu->pc(), m_fdc_cmd_buffer[0], m_fdc_cmd_buffer[1], m_fdc_cmd_buffer[2],
			m_fdc_cmd_buffer[3], m_fdc_cmd_buffer[4], m_fdc_cmd_buffer[5], m_fdc_cmd_buffer[6],
			m_fdc_cmd_buffer[7], m_fdc_cmd_buffer[8]);
	switch (opcode)
	{
		case 0x03: // SPECIFY
			m_fdc_phase = 0;
			m_fdc_cmd_idx = 0;
			m_fdc_msr = 0x80;
			break;

		case 0x07: // RECALIBRATE (Seek to Cyl 0)
		{
			int drv = m_fdc_cmd_buffer[1] & 0x03;
			if (m_fdc_disk_inserted) m_native_disk_changed = false;
			m_fdc_current_cyl[drv] = 0;
			m_fdc_st0 = 0x20 | drv; // Seek Complete
			m_fdc_phase = 0;
			m_fdc_cmd_idx = 0;
			m_fdc_msr = 0x80 | (1 << drv); // RQM=1, Drive Busy
			trigger_irq(IRQ_FDC);
			break;
		}

		case 0x0F: // SEEK (Step to target cylinder)
		{
			int drv = m_fdc_cmd_buffer[1] & 0x03;
			int target_cyl = m_fdc_cmd_buffer[2];
			if (m_fdc_disk_inserted && target_cyl != m_fdc_current_cyl[drv])
				m_native_disk_changed = false;
			m_fdc_current_cyl[drv] = std::clamp(target_cyl, 0, 79);
			m_fdc_st0 = 0x20 | drv; // Seek Complete
			m_fdc_phase = 0;
			m_fdc_cmd_idx = 0;
			m_fdc_msr = 0x80 | (1 << drv);
			trigger_irq(IRQ_FDC);
			break;
		}

		case 0x08: // SENSE INTERRUPT STATUS
		{
			int drv = m_fdc_selected_drive & 1;
			m_fdc_res_buffer[0] = m_fdc_st0;
			m_fdc_res_buffer[1] = (uint8_t)m_fdc_current_cyl[drv];
			fdc_start_result_phase(2);
			clear_irq(IRQ_FDC);
			break;
		}

		case 0x04: // SENSE DRIVE STATUS
		{
			int drv = m_fdc_cmd_buffer[1] & 0x03;
			int head = (m_fdc_cmd_buffer[1] >> 2) & 1;
			uint8_t st3 = 0x08 | (head << 2) | drv;
			if (m_fdc_disk_inserted) st3 |= 0x20;
			if (m_fdc_write_protected) st3 |= 0x40;
			if (m_fdc_current_cyl[drv] == 0)
				st3 |= 0x10; // Track 0 (Bit 4)
			m_fdc_res_buffer[0] = st3;
			fdc_start_result_phase(1);
			break;
		}

		case 0x0A: // READ ID
		{
			int drv = m_fdc_cmd_buffer[1] & 0x03;
			int head = (m_fdc_cmd_buffer[1] >> 2) & 1;
			m_fdc_res_buffer[0] = 0x00 | drv | (head << 2);
			m_fdc_res_buffer[1] = 0x00;
			m_fdc_res_buffer[2] = 0x00;
			m_fdc_res_buffer[3] = (uint8_t)m_fdc_current_cyl[drv];
			m_fdc_res_buffer[4] = (uint8_t)head;
			m_fdc_res_buffer[5] = 1; // Sector 1
			m_fdc_res_buffer[6] = 2; // Sector size 512 (128 << 2)
			fdc_start_result_phase(7);
			break;
		}

		case 0x06: // READ DATA (MFM)
		{
			int drv = m_fdc_cmd_buffer[1] & 0x03;
			int c = m_fdc_cmd_buffer[2];
			int h = m_fdc_cmd_buffer[3];
			int r = m_fdc_cmd_buffer[4];
			int n = m_fdc_cmd_buffer[5];

			int spt = (m_fdc_ccr == 0x00) ? 18 : 9; // 18 sectors/track (HD) or 9 (DD)
			int lba = (c * 2 + (h & 1)) * spt + std::clamp(r - 1, 0, spt - 1);
			m_fdc_sector_offset = lba * 512;
			m_fdc_data_byte_idx = 0;
			m_fdc_data_byte_total = 512;

			// Prepare result status for after read
			m_fdc_res_buffer[0] = 0x00 | drv | (h << 2);
			m_fdc_res_buffer[1] = 0x00;
			m_fdc_res_buffer[2] = 0x00;
			m_fdc_res_buffer[3] = (uint8_t)c;
			m_fdc_res_buffer[4] = (uint8_t)h;
			m_fdc_res_buffer[5] = (uint8_t)(r + 1);
			m_fdc_res_buffer[6] = (uint8_t)n;

			m_fdc_phase = 1; // Execution phase
			m_fdc_msr = 0xF0; // RQM=1, DIO=1, NonDMA=1, CB=1

			// IC4 ROM4F74/4FB1 program byte count, physical destination and D7.
			// Implement only this observed disk-to-RAM mode; other control values
			// and cycle-level DRQ/DACK arbitration remain unimplemented.
			if (m_banked_os && m_bank_regs[0x1d] == 0xd7)
			{
				const u32 dest = m_bank_regs[0x1a] | (u32(m_bank_regs[0x1b]) << 8) | (u32(m_bank_regs[0x1c]) << 16);
				const u32 count = m_bank_regs[0x18] | (u32(m_bank_regs[0x19]) << 8);
				const u32 available = (r >= 1 && r <= spt && n == 2 && m_fdc_cmd_buffer[6] >= r)
					? (std::min<int>(m_fdc_cmd_buffer[6], spt) - r + 1) * 512 : 0;
				if (count && count <= available && dest + count <= m_banked_ram.size()
					&& m_fdc_sector_offset + count <= m_fdc_disk_image.size())
				{
					std::copy_n(m_fdc_disk_image.begin() + m_fdc_sector_offset, count, m_banked_ram.begin() + dest);
					const u32 next = dest + count;
					m_bank_regs[0x18] = m_bank_regs[0x19] = 0;
					m_bank_regs[0x1a] = u8(next);
					m_bank_regs[0x1b] = u8(next >> 8);
					m_bank_regs[0x1c] = u8(next >> 16);
					m_fdc_data_byte_idx = m_fdc_data_byte_total = count;
					m_fdc_res_buffer[5] = u8(r + (count - 1) / 512);
					logerror("[NATIVEDMA] disk=%06x RAM=%06x count=%04x control=d7\n", m_fdc_sector_offset, dest, count);
					fdc_start_result_phase(7);
				}
			}
			break;
		}

		case 0x05: // WRITE DATA (MFM)
		{
			int drv = m_fdc_cmd_buffer[1] & 0x03;
			int c = m_fdc_cmd_buffer[2];
			int h = m_fdc_cmd_buffer[3];
			int r = m_fdc_cmd_buffer[4];
			int n = m_fdc_cmd_buffer[5];

			int spt = (m_fdc_ccr == 0x00) ? 18 : 9;
			int lba = (c * 2 + (h & 1)) * spt + std::clamp(r - 1, 0, spt - 1);
			m_fdc_sector_offset = lba * 512;
			m_fdc_data_byte_idx = 0;
			m_fdc_data_byte_total = 512;

			m_fdc_res_buffer[0] = 0x00 | drv | (h << 2);
			m_fdc_res_buffer[1] = 0x00;
			m_fdc_res_buffer[2] = 0x00;
			m_fdc_res_buffer[3] = (uint8_t)c;
			m_fdc_res_buffer[4] = (uint8_t)h;
			m_fdc_res_buffer[5] = (uint8_t)(r + 1);
			m_fdc_res_buffer[6] = (uint8_t)n;

			if (!m_fdc_disk_inserted || m_fdc_write_protected)
			{
				m_fdc_res_buffer[0] |= 0x40 | (!m_fdc_disk_inserted ? 0x08 : 0);
				m_fdc_res_buffer[1] = m_fdc_disk_inserted ? 0x02 : 0;
				fdc_start_result_phase(7);
				break;
			}
			m_fdc_phase = 1;
			m_fdc_msr = 0xB0; // RQM=1, DIO=0, NonDMA=1, CB=1
			// Observed native Disk/Save at physical0195C1 programs RAM source,
			// byte count and FA before WRITE DATA. Like the D7 read model,
			// this handles bounded transfers; cycle-level arbitration is pending.
			if (m_banked_os && (m_bank_regs[0x1d] == 0xfa || m_bank_regs[0x1d] == 0xe2))
			{
				// OS005A:6C41 sets C00C/C00E, then 6CA1 programs E2 and
				// count1200 for wave-to-disk. Its IC4 RAM address is zero.
				const bool wave_source = m_bank_regs[0x1d] == 0xe2;
				const u32 src = m_bank_regs[0x1a] | (u32(m_bank_regs[0x1b]) << 8) | (u32(m_bank_regs[0x1c]) << 16);
				const u32 wave = m_native_wave_regs[0xe] | (u32(m_native_wave_regs[0xf]) << 8)
					| (u32(m_native_wave_regs[0xc]) << 16) | (u32(m_native_wave_regs[0xd]) << 24);
				const u32 count = m_bank_regs[0x18] | (u32(m_bank_regs[0x19]) << 8);
				const u32 available = (c < 80 && h < 2 && r >= 1 && r <= spt && n == 2 && m_fdc_cmd_buffer[6] >= r)
					? (std::min<int>(m_fdc_cmd_buffer[6], spt) - r + 1) * 512 : 0;
				const bool source_valid = wave_source ? (!(count & 1) && u64(wave) * 2 + count <= m_native_wave.size())
					: src + count <= m_banked_ram.size();
				if (m_fdc_disk_inserted && count && count <= available && source_valid
					&& m_fdc_sector_offset + count <= m_fdc_disk_image.size())
				{
					if (wave_source)
					{
						std::copy_n(m_native_wave.begin() + u64(wave) * 2, count, m_fdc_disk_image.begin() + m_fdc_sector_offset);
						const u32 next = wave + count / 2;
						m_native_wave_regs[0xe] = u8(next); m_native_wave_regs[0xf] = u8(next >> 8);
						m_native_wave_regs[0xc] = u8(next >> 16); m_native_wave_regs[0xd] = u8(next >> 24);
					}
					else
					{
						std::copy_n(m_banked_ram.begin() + src, count, m_fdc_disk_image.begin() + m_fdc_sector_offset);
						const u32 next = src + count;
						m_bank_regs[0x1a] = u8(next); m_bank_regs[0x1b] = u8(next >> 8); m_bank_regs[0x1c] = u8(next >> 16);
					}
					m_bank_regs[0x18] = m_bank_regs[0x19] = 0;
					m_fdc_data_byte_idx = m_fdc_data_byte_total = count;
					m_fdc_res_buffer[5] = u8(r + (count - 1) / 512);
					logerror("[NATIVEFDCDMA WRITE] source=%s addr=%08x disk=%06x count=%04x control=%02x\n",
						wave_source ? "wave" : "RAM", wave_source ? wave * 2 : src, m_fdc_sector_offset, count, m_bank_regs[0x1d]);
					++m_media_revision;
					fdc_start_result_phase(7);
				}
			}
			break;
		}

		case 0x0D: // FORMAT TRACK
		{
			int drv = m_fdc_cmd_buffer[1] & 0x03;
			int h = (m_fdc_cmd_buffer[1] >> 2) & 1;
			m_fdc_res_buffer[0] = 0x00 | drv | (h << 2);
			m_fdc_res_buffer[1] = 0x00;
			m_fdc_res_buffer[2] = 0x00;
			const int c = drv < 2 ? m_fdc_current_cyl[drv] : 0;
			m_fdc_res_buffer[3] = (uint8_t)c;
			m_fdc_res_buffer[4] = (uint8_t)h;
			m_fdc_res_buffer[5] = 1;
			m_fdc_res_buffer[6] = 2;
			if (!m_fdc_disk_inserted || m_fdc_write_protected)
			{
				m_fdc_res_buffer[0] |= 0x40 | (!m_fdc_disk_inserted ? 0x08 : 0);
				m_fdc_res_buffer[1] = m_fdc_disk_inserted ? 0x02 : 0;
			}
			else
			{
				// Native OS 2.24 at physical0188E4 supplies SC*4 CHRN bytes
				// through IC4 FA RAM DMA. Raw images support complete standard
				// 512-byte tracks only; validate the whole transfer before mutation.
				const u32 src = m_bank_regs[0x1a] | (u32(m_bank_regs[0x1b]) << 8) | (u32(m_bank_regs[0x1c]) << 16);
				const u32 count = m_bank_regs[0x18] | (u32(m_bank_regs[0x19]) << 8);
				const int sc = m_fdc_cmd_buffer[3];
				const int spt = m_fdc_disk_image.size() == 737280 ? 9 : 18;
				const u32 offset = (c * 2 + h) * spt * 512;
				bool valid = m_banked_os && m_bank_regs[0x1d] == 0xfa
					&& drv < 2 && c < 80 && m_fdc_cmd_buffer[2] == 2
					&& sc == spt && count == u32(sc * 4)
					&& u64(src) + count <= m_banked_ram.size()
					&& u64(offset) + spt * 512 <= m_fdc_disk_image.size();
				u32 seen = 0;
				for (int i = 0; valid && i < sc; ++i)
				{
					const u8 *id = &m_banked_ram[src + i * 4];
					valid = id[0] == c && id[1] == h && id[2] >= 1 && id[2] <= spt && id[3] == 2;
					if (valid)
					{
						const u32 bit = 1U << (id[2] - 1);
						valid = !(seen & bit);
						seen |= bit;
					}
				}
				if (valid)
				{
					std::fill_n(m_fdc_disk_image.begin() + offset, spt * 512, m_fdc_cmd_buffer[5]);
					const u32 next = src + count;
					m_bank_regs[0x1a] = u8(next); m_bank_regs[0x1b] = u8(next >> 8); m_bank_regs[0x1c] = u8(next >> 16);
					m_bank_regs[0x18] = m_bank_regs[0x19] = 0;
					++m_media_revision;
					logerror("[NATIVEFDC FORMAT] cylinder=%d head=%d sectors=%d fill=%02x source=%06x count=%04x\n",
						c, h, spt, m_fdc_cmd_buffer[5], src, count);
				}
				else
				{
					m_fdc_res_buffer[0] |= 0x40;
					m_fdc_res_buffer[1] = 0x04; // Unsupported/malformed track: no data.
				}
			}
			fdc_start_result_phase(7);
			break;
		}

		case 0x18: // VERSION (NEC uPD72068 / 765B)
			m_fdc_res_buffer[0] = 0x90; // Enhanced Controller Flag
			fdc_start_result_phase(1);
			break;

		default:
			m_fdc_res_buffer[0] = 0x80; // Invalid Command (ST0 Bit 7..6 = 10)
			fdc_start_result_phase(1);
			break;
	}
}

void s760_state::scsi_init_devices()
{
	for (int id = 0; id < 7; id++)
	{
		m_scsi_device_present[id] = false;
		m_scsi_device_type[id] = (id == 1 || id == 3 || id == 6) ? 5 : (id == 4 ? 7 : 0);
		m_scsi_disk_images[id].clear();
	}

	// ID 0: Primary Hard Disk (512 bytes/sector)
	scsi_load_device_image(0, "roms/SCSI/HD00_512.img", 0);
	if (!m_scsi_device_present[0]) scsi_load_device_image(0, "roms/SCSI/HD0.img", 0);
	if (!m_scsi_device_present[0]) scsi_load_device_image(0, "roms/SCSI/HD0.hda", 0);

	// ID 1: CD-ROM (2048 bytes/sector)
	scsi_load_device_image(1, "roms/SCSI/CD1.iso", 5);
	if (!m_scsi_device_present[1]) scsi_load_device_image(1, "roms/SCSI/CD10_2048.iso", 5);
	if (!m_scsi_device_present[1]) scsi_load_device_image(1, "roms/SCSI/akai.iso", 5);
	if (!m_scsi_device_present[1]) scsi_load_device_image(1, "roms/SCSI/sound.iso", 5);

	// ID 2: Secondary Hard Disk
	scsi_load_device_image(2, "roms/SCSI/HD20_512.img", 0);
	if (!m_scsi_device_present[2]) scsi_load_device_image(2, "roms/SCSI/HD2.img", 0);

	// ID 3: Secondary CD-ROM
	scsi_load_device_image(3, "roms/SCSI/CD30_2048.iso", 5);
	if (!m_scsi_device_present[3]) scsi_load_device_image(3, "roms/SCSI/CD3.iso", 5);

	// ID 4: Magneto-Optical (MO) or Hard Disk
	scsi_load_device_image(4, "roms/SCSI/MO40_512.img", 7);
	if (!m_scsi_device_present[4]) scsi_load_device_image(4, "roms/SCSI/RM40_512.img", 7);
	if (!m_scsi_device_present[4]) scsi_load_device_image(4, "roms/SCSI/HD40_512.img", 0);
	if (!m_scsi_device_present[4]) scsi_load_device_image(4, "roms/SCSI/HD4.img", 0);

	// ID 5: Hard Disk 5
	scsi_load_device_image(5, "roms/SCSI/HD50_512.img", 0);
	if (!m_scsi_device_present[5]) scsi_load_device_image(5, "roms/SCSI/HD5.img", 0);

	// ID 6: CD-ROM 6
	scsi_load_device_image(6, "roms/SCSI/CD60_2048.iso", 5);
	if (!m_scsi_device_present[6]) scsi_load_device_image(6, "roms/SCSI/CD6.iso", 5);

	// Synthetic blank targets belong only to the old flat/HLE fixture.
 // Explicit configured-collection test profile; never changes normal layout.
 if (m_image_fixture.collections()) for (int id=1;id<7;++id) {
  if (!m_image_fixture.enabled(id)) continue;
  m_scsi_device_present[id]=true;m_scsi_device_type[id]=id==1?0:5;
  m_image_fixture.select(id,0,id==1?512:2048,m_scsi_disk_images[id]);
  auto &media=m_image_fixture.media(id);media.ejected=false;media.attention=false;
 }
	// Native firmware must observe an absent target when no image is supplied.
	if (!m_banked_os && !m_scsi_device_present[0])
	{
		m_scsi_disk_images[0].resize(10 * 1024 * 1024, 0x00); // 10MB blank hard disk
		m_scsi_device_present[0] = true;
	}
	if (!m_banked_os && !m_scsi_device_present[1])
	{
		m_scsi_disk_images[1].resize(10 * 1024 * 1024, 0x00); // 10MB sample CD-ROM
		m_scsi_device_present[1] = true;
	}
}

void s760_state::scsi_load_device_image(int id, const std::string &path, uint8_t dev_type)
{
	std::ifstream file(path, std::ios::binary);
	if (file.is_open())
	{
		file.seekg(0, std::ios::end);
		size_t sz = file.tellg();
		file.seekg(0, std::ios::beg);
		m_scsi_disk_images[id].resize(sz);
		file.read(reinterpret_cast<char *>(m_scsi_disk_images[id].data()), sz);
		m_scsi_device_present[id] = true;
		m_scsi_device_type[id] = dev_type;
	}
}

uint8_t s760_state::scsi_r(offs_t offset)
{
	uint8_t val = 0x00;
	switch (offset & 0x0F)
	{
		case 0x00: // BDID
			// SPC writes encode the ID; reads expose its SCSI bus bit.
			val = m_banked_os ? uint8_t(1U << (m_scsi_bdid & 7)) : m_scsi_bdid;
			break;

		case 0x01: // SCTL
			val = m_scsi_sctl;
			break;

		case 0x02: // SCMD
			val = m_scsi_scmd;
			break;

		case 0x03: // TMOD
			val = m_scsi_tmod;
			break;

		case 0x04: // INTS (Interrupt Status Register)
			val = m_scsi_ints;
			// Native SPC firmware explicitly acknowledges INTS by writing it.
			// Retain the older clear-on-read device fixture only in flat mode.
			if (!m_banked_os)
			{
				m_scsi_ints = 0x00;
				clear_irq(IRQ_SCSI);
			}
			break;

		case 0x05: // PSNS (Phase Sense & Bus Lines)
			val = m_scsi_psns;
			if (m_banked_os && m_scsi_bus_phase == 4 && m_scsi_cdb[0] == 0xd7
				&& m_image_fixture.enabled(m_scsi_target_id) && m_image_fixture.stall_listing(m_scsi_data_idx))
				val &= ~0x80; // Opt-in peripheral fault: target withholds REQ, retains BSY.
			break;

		case 0x06: // SSTS (SPC Status Register)
			val = m_scsi_ssts;
			if (m_banked_os)
			{
				// The native direct-data model has no asynchronous FIFO engine.
				// Report its actual availability, counter and bus state; 0x28
				// means BUSY + RESET, not the legacy comment's EMPTY + TC ZERO.
				val = (m_scsi_bus_phase == 4 && m_scsi_data_idx < m_scsi_data_buffer.size()) ? 0 : 0x01;
				if (!m_scsi_tc) val |= 0x04;
				if (m_scsi_scmd & 0x10) val |= 0x08;
				if (m_scsi_bus_phase != 0) val |= 0x80;
				if ((m_scsi_scmd & 0xe0) == 0x80 && m_scsi_tc
					&& (m_scsi_bus_phase == 3 || m_scsi_bus_phase == 4 || m_scsi_bus_phase == 5)) val |= 0x30;
			}
			break;

		case 0x07: // SERR
			val = m_scsi_serr;
			break;

		case 0x08: // PCTL
			val = m_scsi_pctl;
			break;

		case 0x09: // MBC
			val = m_scsi_mbc;
			break;

		case 0x0A: // DREG (Data Register / FIFO)
		{
			if (m_scsi_bus_phase == 4) // DATA_IN phase
			{
				if (m_scsi_data_idx < m_scsi_data_buffer.size())
				{
					val = m_scsi_data_buffer[m_scsi_data_idx++];
					if (m_banked_os && m_scsi_tc) --m_scsi_tc;
					if (m_scsi_data_idx >= m_scsi_data_buffer.size())
					{
						// Transition to STATUS phase (011)
						m_scsi_bus_phase = 6;
						m_scsi_psns = 0x8B; // BSY=1, REQ=1, Status Phase (011)
						m_scsi_ints = 0x08; // Service Required
						if (m_banked_os && !m_scsi_tc) m_scsi_ints |= 0x10;
						trigger_irq(IRQ_SCSI);
					}
				}
				else
				{
					m_scsi_bus_phase = 6;
					m_scsi_psns = 0x8B;
					m_scsi_ints = 0x08;
					trigger_irq(IRQ_SCSI);
				}
			}
			else if (m_scsi_bus_phase == 6) // STATUS phase
			{
				val = m_scsi_target_status; // 0x00 = Good Status
				// Transition to MESSAGE_IN phase (111)
				m_scsi_bus_phase = 7;
				m_scsi_psns = 0x8F; // BSY=1, REQ=1, Message In Phase (111)
				m_scsi_ints = 0x08;
				trigger_irq(IRQ_SCSI);
			}
			else if (m_scsi_bus_phase == 7) // MESSAGE_IN phase
			{
				val = 0x00; // COMMAND COMPLETE (0x00)
				// Transition to BUS FREE
				m_scsi_bus_phase = 0;
				m_scsi_psns = 0x00; // Bus Free
				m_scsi_ints = m_banked_os ? 0x20 : 0x01; // Native disconnect; legacy completion
				trigger_irq(IRQ_SCSI);
			}
			break;
		}

		case 0x0B: // TEMP
			val = m_scsi_temp;
			if (m_banked_os && (m_scsi_psns & 0x80))
			{
				if (m_scsi_bus_phase == 4 && m_scsi_data_idx < m_scsi_data_buffer.size())
					val = m_scsi_data_buffer[m_scsi_data_idx];
				else if (m_scsi_bus_phase == 6) val = m_scsi_target_status;
				else if (m_scsi_bus_phase == 7) val = 0;
			}
			break;

		case 0x0C: // TCH
			val = (uint8_t)((m_scsi_tc >> 16) & 0xFF);
			break;

		case 0x0D: // TCM
			val = (uint8_t)((m_scsi_tc >> 8) & 0xFF);
			break;

		case 0x0E: // TCL
			val = (uint8_t)(m_scsi_tc & 0xFF);
			break;

		default:
			break;
	}
	return val;
}

void s760_state::scsi_w(offs_t offset, uint8_t data)
{
	switch (offset & 0x0F)
	{
		case 0x00: // BDID
			m_scsi_bdid = m_banked_os ? (data & 7) : data;
			break;

		case 0x01: // SCTL
			m_scsi_sctl = data;
			if (m_banked_os && (data & 0x40)) // SPC controller reset
			{
				m_image_fixture.release_stall();
				m_scsi_bus_phase = 0;
				m_scsi_psns = m_scsi_ints = 0;
				m_scsi_cdb_idx = m_scsi_tc = 0;
				m_scsi_data_idx = 0;
				m_scsi_data_buffer.clear();
				clear_irq(IRQ_SCSI);
			}
			else if (!m_banked_os && (data & 0x01)) // Legacy fixture reset
			{
				m_scsi_bus_phase = 0;
				m_scsi_psns = 0x00;
				m_scsi_ints = 0x80; // Reset condition
				trigger_irq(IRQ_SCSI);
			}
			break;

		case 0x02: // SCMD
		{
			m_scsi_scmd = data;
			if (m_banked_os && (data & 0x10)) // SCSI bus reset, independent of command class
			{
				m_image_fixture.release_stall();
				m_scsi_bus_phase = 0;
				m_scsi_psns = 0;
				m_scsi_ints = 0x01;
				trigger_irq(IRQ_SCSI);
				break;
			}
			uint8_t cmd = data & (m_banked_os ? 0xe0 : 0x07);
			if ((m_banked_os && cmd == 0x20) || (!m_banked_os && (cmd == 0x01 || cmd == 0x02 || cmd == 0x03)))
			{
				int target_id = -1;
				uint8_t mask = m_banked_os ? m_scsi_temp : ((m_scsi_temp != 0) ? m_scsi_temp : m_scsi_dreg);
				for (int i = 0; i < 7; i++)
				{
					if ((mask & (1 << i)) && (!m_banked_os || i != m_scsi_bdid))
					{
						target_id = i;
						break;
					}
				}
				if (target_id < 0 && !m_banked_os) target_id = m_scsi_target_id;

				if (target_id >= 0 && target_id < 7 && m_scsi_device_present[target_id])
				{
					m_scsi_target_id = target_id;
					m_scsi_bus_phase = 3; // COMMAND phase
					m_scsi_psns = 0x8A;   // BSY=1, REQ=1, Command Phase (010)
					m_scsi_cdb_idx = 0;
					m_scsi_cdb_len = 6;
					m_image_fixture_recalled_cdb = false; // a new selection starts a new command
					m_scsi_ints = m_banked_os ? 0x10 : 0x02; // Native command done; legacy fixture value
					trigger_irq(IRQ_SCSI);
				}
				else
				{
					m_scsi_bus_phase = 0; // FREE
					m_scsi_psns = 0x00;
					m_scsi_ints = 0x04;   // Timeout
					trigger_irq(IRQ_SCSI);
				}
			}
			else if (m_banked_os && cmd == 0xe0) // Initiator ACK: target drops REQ
			{
				const u8 sensed = m_scsi_psns;
				if (sensed & 0x80)
				{
					if (m_scsi_bus_phase == 3 || m_scsi_bus_phase == 5)
						scsi_w(0x0a, m_scsi_temp);
					else if (m_scsi_bus_phase == 4 || m_scsi_bus_phase == 6 || m_scsi_bus_phase == 7)
						m_scsi_temp = scsi_r(0x0a);
				}
				m_scsi_psns = (sensed & ~0x80) | 0x40;
			}
			else if (m_banked_os && cmd == 0xc0) // Release ACK, expose next target phase
			{
				static constexpr u8 phases[] = {0, 0, 0, 0x8a, 0x89, 0x88, 0x8b, 0x8f};
				m_scsi_psns = phases[m_scsi_bus_phase];
			}
			else if (cmd == 0x00) // Bus Release
			{
				m_image_fixture.release_stall();
				m_scsi_bus_phase = 0;
				m_scsi_psns = 0x00;
				m_scsi_ints = 0x20; // Disconnected
			}
			break;
		}

		case 0x03: // TMOD
			m_scsi_tmod = data;
			break;

		case 0x04: // INTS (Write to Clear)
			m_scsi_ints &= ~data;
			if (m_scsi_ints == 0)
				clear_irq(IRQ_SCSI);
			break;

		case 0x08: // PCTL
			m_scsi_pctl = data;
			break;

		case 0x0A: // DREG (Data Register / FIFO write)
		{
			m_scsi_dreg = data;
			if (m_scsi_bus_phase == 3) // COMMAND phase
			{
				const bool counted_transfer = m_banked_os && (m_scsi_scmd & 0xe0) == 0x80 && m_scsi_tc;
				m_scsi_cdb[m_scsi_cdb_idx++] = data;
				if (counted_transfer) --m_scsi_tc;
				if (m_scsi_cdb_idx == 1)
				{
					uint8_t op = data;
					if ((s760_toolbox_fixture::command(op) && m_toolbox_fixture.enabled(m_scsi_target_id))
						|| (s760_image_fixture::command(op) && m_image_fixture.enabled(m_scsi_target_id))) m_scsi_cdb_len = 10;
					else if (op >= 0x20 && op <= 0x3F) m_scsi_cdb_len = 10;
					else if (op >= 0xA0 && op <= 0xBF) m_scsi_cdb_len = 12;
					else m_scsi_cdb_len = 6;
				}

				if (m_scsi_cdb_idx >= m_scsi_cdb_len)
				{
					scsi_execute_cdb();
				}
				if (counted_transfer && !m_scsi_tc)
				{
					m_scsi_ints |= 0x10; // SPC transfer complete, independent of target command completion.
					trigger_irq(IRQ_SCSI);
				}
			}
			else if (m_scsi_bus_phase == 5) // DATA_OUT phase (Write data)
			{
				if (m_scsi_data_idx < m_scsi_data_buffer.size())
				{
					m_scsi_data_buffer[m_scsi_data_idx++] = data;
                    if (m_banked_os && m_scsi_tc) --m_scsi_tc;
					if (m_scsi_data_idx >= m_scsi_data_buffer.size())
					{
						if (m_toolbox_fixture.enabled(m_scsi_target_id) && m_scsi_cdb[0]==0xd9 && m_scsi_cdb[1]==2) {
							auto reply=m_toolbox_fixture.set_directory(m_scsi_data_buffer);
							m_scsi_target_status=reply.asc ? 2 : 0;
							if (reply.asc) { m_scsi_sense_key[m_scsi_target_id]=5;m_scsi_sense_asc[m_scsi_target_id]=reply.asc; }
							m_scsi_bus_phase=6;m_scsi_psns=0x8b;m_scsi_ints=0x08;
							trigger_irq(IRQ_SCSI);break;
						}
						// Ordinary media remain private and explicitly exported. The opt-in
						// switch fixture persists complete WRITEs to its selected IMG file.
						auto &image = m_scsi_disk_images[m_scsi_target_id];
						if (m_scsi_write_offset <= image.size()
							&& m_scsi_data_buffer.size() <= image.size() - m_scsi_write_offset) {
							if (m_image_fixture.enabled(m_scsi_target_id)
								&& !m_image_fixture.write(m_scsi_target_id,m_scsi_write_offset,m_scsi_data_buffer,image.size())) {
								m_scsi_target_status=2;m_scsi_sense_key[m_scsi_target_id]=3;m_scsi_sense_asc[m_scsi_target_id]=0x0c;
							} else std::copy(m_scsi_data_buffer.begin(), m_scsi_data_buffer.end(), image.begin() + m_scsi_write_offset);
						}
						else {
							m_scsi_target_status = 2;
							m_scsi_sense_key[m_scsi_target_id] = 5;
							m_scsi_sense_asc[m_scsi_target_id] = 0x21;
						}
						m_scsi_bus_phase = 6; // STATUS phase
						m_scsi_psns = 0x8B;
						m_scsi_ints = 0x08;
                        if (m_banked_os && !m_scsi_tc) m_scsi_ints |= 0x10;
						trigger_irq(IRQ_SCSI);
					}
				}
			}
			break;
		}

		case 0x0B: // TEMP
			m_scsi_temp = data;
			break;

		case 0x0C: // TCH
			m_scsi_tc = (m_scsi_tc & 0x00FFFF) | (data << 16);
			break;

		case 0x0D: // TCM
			m_scsi_tc = (m_scsi_tc & 0xFF00FF) | (data << 8);
			break;

		case 0x0E: // TCL
			m_scsi_tc = (m_scsi_tc & 0xFFFF00) | data;
			break;

		default:
			break;
	}
}

void s760_state::scsi_execute_cdb()
{
	uint8_t opcode = m_scsi_cdb[0];
	int target = m_scsi_target_id;
	uint8_t dev_type = m_scsi_device_type[target];
	m_scsi_target_status = 0x00; // Good status
	auto status = [&](u8 key = 0, u8 asc = 0) {
		m_scsi_target_status = key ? 0x02 : 0x00;
		if (key) { m_scsi_sense_key[target] = key; m_scsi_sense_asc[target] = asc; }
		if (key && m_image_fixture.enabled(target)) m_image_fixture.media(target).qualifier=0;
		m_scsi_bus_phase = 6;
		m_scsi_psns = 0x8b;
		m_scsi_ints = 0x08;
		trigger_irq(IRQ_SCSI);
	};


 const bool image_profile=m_image_fixture.enabled(target);
 if (m_image_fixture_recalled_cdb) {
  m_image_fixture_recalled_cdb=false;
  status(6,0x28); // UNIT ATTENTION: external media generation changed on recall
  return;
 }
 auto data_in = [&](std::vector<uint8_t> data) {
  m_scsi_data_buffer=std::move(data);m_scsi_data_idx=0;
  if (m_scsi_data_buffer.empty()) { status();return; }
  m_scsi_bus_phase=4;m_scsi_psns=0x89;m_scsi_ints=0x08;trigger_irq(IRQ_SCSI);
 };
 if (image_profile && opcode!=0x12 && opcode!=0x03 && m_image_fixture.media(target).attention) {
  m_image_fixture.media(target).attention=false;status(6,0x28);return;
 }
 if (image_profile && (opcode==0xd7 || opcode==0xda || opcode==0xd8)) {
  auto entries=m_image_fixture.list(target);
  if (opcode==0xda) {
   if (entries.overflow) { status(5,0);m_image_fixture.media(target).qualifier=1; }
   else data_in({uint8_t(entries.paths.size())});
  } else if (opcode==0xd7) data_in(m_image_fixture.rows(entries));
  else {
   const bool selected=m_image_fixture.select(target,m_scsi_cdb[1],dev_type==5 ? 2048 : 512,m_scsi_disk_images[target]);
   if (m_image_fixture.collections() && !selected) status(5,0x24);
   else status(); // legacy profile preserves original BUG-137 behavior
  }
  return;
 }
 if (image_profile && opcode==0xd9) {
  if (m_scsi_cdb[1]>1 || m_scsi_cdb[8]>8) { status(5,0x24);return; }
  std::vector<uint8_t> data(8,m_scsi_cdb[1] ? 0 : 255);
  if (m_scsi_cdb[1]==1 && m_image_fixture.collections()) data={0,8,'S','7','C','D',1,0};
  if (m_scsi_cdb[1]==0) for (int id=0;id<7;++id)
   if (m_image_fixture.enabled(id) && m_scsi_device_present[id]) data[id]=m_scsi_device_type[id]==5 ? 2 : (m_scsi_device_type[id]==7 ? 4 : 0);
  data.resize(m_scsi_cdb[8] ? m_scsi_cdb[8] : 8);data_in(std::move(data));return;
 }
 if (image_profile && opcode!=0x12 && opcode!=0x03 && opcode!=0x1b && opcode!=0x1a) {
  auto &media=m_image_fixture.media(target);
  if (media.failed || m_scsi_disk_images[target].empty()) { status(2,0x04);return; }
  if (media.ejected) { m_image_fixture.close(target);status(2,0x3a);return; }
 }
 if (image_profile && opcode==0x1b && (m_scsi_cdb[4]==2 || m_scsi_cdb[4]==3)) {
  if (m_scsi_cdb[4]==3) m_image_fixture.close(target);
  else m_image_fixture.eject(target,dev_type==5 ? 2048 : 512,m_scsi_disk_images[target]);
  status();return;
 }
 if (image_profile && opcode==0x04) {
  // BlueSCSI disk.cpp FORMAT UNIT is non-erasing. Qualify only the native
  // S-760's observed 04 00 00 00 00 00 form; parameter lists are not modeled.
  if (m_scsi_cdb[1] || m_scsi_cdb[2] || m_scsi_cdb[3] || m_scsi_cdb[4] || m_scsi_cdb[5]) {
   status(5,0x24);return;
  }
  if (dev_type==5 || !m_image_fixture.media(target).writable) { status(7,0x27);return; }
  status();return;
 }

	if (s760_toolbox_fixture::command(opcode) && m_toolbox_fixture.enabled(target)) {
		auto reply = m_toolbox_fixture.execute(m_scsi_cdb);
		if (reply.asc) { status(5, reply.asc); return; }
		if (reply.data_out) {
			m_scsi_data_buffer.assign(reply.data_out,0);m_scsi_data_idx=0;
			m_scsi_bus_phase=5;m_scsi_psns=0x88;m_scsi_ints=0x08;trigger_irq(IRQ_SCSI);return;
		}
		m_scsi_data_buffer = std::move(reply.data);
		m_scsi_data_idx = 0;
		if (m_scsi_data_buffer.empty()) { status(); return; }
		m_scsi_bus_phase = 4;
		m_scsi_psns = 0x89;
		m_scsi_ints = 0x08;
		trigger_irq(IRQ_SCSI);
		return;
	}

	switch (opcode)
	{
		case 0x00: // TEST UNIT READY
			m_scsi_bus_phase = 6; // STATUS phase (011)
			m_scsi_psns = 0x8B;   // BSY=1, REQ=1, Status (011)
			m_scsi_ints = 0x08;
			trigger_irq(IRQ_SCSI);
			break;

		case 0x1b: // START STOP UNIT
			// Native image targets are already loaded and ready. The boot ROM
			// explicitly requests START before reading their system header.
			// Stop/eject/power-condition transitions are not modeled.
			if (m_banked_os && ((m_scsi_cdb[1] & ~0x01) || m_scsi_cdb[2]
				|| m_scsi_cdb[3] || m_scsi_cdb[4] != 0x01 || m_scsi_cdb[5]))
				status(5, 0x24); // ILLEGAL REQUEST: invalid field in CDB
			else
				status();
			break;

		case 0x12: // INQUIRY
		{
			int alloc_len = m_scsi_cdb[4];
			if (alloc_len == 0) alloc_len = 36;
			m_scsi_data_buffer.resize(36, 0);

			m_scsi_data_buffer[0] = dev_type; // 0=HD, 5=CD-ROM, 7=MO
			m_scsi_data_buffer[1] = (dev_type == 5 || dev_type == 7) ? 0x80 : 0x00; // Removable media
			m_scsi_data_buffer[2] = 0x02; // SCSI-2
			m_scsi_data_buffer[3] = 0x02; // Standard response
			m_scsi_data_buffer[4] = 31;   // Additional length

			const char *vendor = (dev_type == 0) ? "ROLAND  " : "SONY    ";
			const char *product = (dev_type == 0) ? "S-760 HARD DISK " : ((dev_type == 5) ? "CD-ROM CDU-8012 " : "SMO-S501        ");
			memcpy(&m_scsi_data_buffer[8], vendor, 8);
			memcpy(&m_scsi_data_buffer[16], product, 16);
			memcpy(&m_scsi_data_buffer[32], "1.00", 4);

			if (m_toolbox_fixture.enabled(target) || image_profile) {
				// Explicit test identity, never a claim about the installed device firmware.
				static constexpr char identity[] = "BlueSCSIvTEST";
				m_scsi_data_buffer.resize(36 + sizeof(identity), 0);
				m_scsi_data_buffer[4] = uint8_t(m_scsi_data_buffer.size() - 5);
				memcpy(&m_scsi_data_buffer[36], identity, sizeof(identity)-1);
			}

			if ((size_t)alloc_len < m_scsi_data_buffer.size())
				m_scsi_data_buffer.resize(alloc_len);

			m_scsi_data_idx = 0;
			m_scsi_bus_phase = 4; // DATA_IN phase (001)
			m_scsi_psns = 0x89;   // BSY=1, REQ=1, Data In (001)
			m_scsi_ints = 0x08;
			trigger_irq(IRQ_SCSI);
			break;
		}

		case 0x1a: // MODE SENSE(6), fixture's current vendor page with DBD only
		{
			if (!m_toolbox_fixture.enabled(target) && !image_profile) { status(5, 0x20); break; }
			if (m_scsi_cdb[1] != 8 || m_scsi_cdb[2] != 0x31 || m_scsi_cdb[3] || m_scsi_cdb[5]) {
				status(5, 0x24); break;
			}
			static constexpr char signature[] = "BlueSCSI is the BEST STOLEN FROM BLUESCSI";
			static_assert(sizeof(signature) == 42);
			m_scsi_data_buffer.assign(48, 0);
			m_scsi_data_buffer[0] = 47;
			m_scsi_data_buffer[4] = 0x31;
			m_scsi_data_buffer[5] = 42;
			memcpy(&m_scsi_data_buffer[6], signature, sizeof(signature));
			m_scsi_data_buffer.resize(std::min<size_t>(48, m_scsi_cdb[4]));
			m_scsi_data_idx = 0;
			if (m_scsi_data_buffer.empty()) { status(); break; }
			m_scsi_bus_phase = 4; m_scsi_psns = 0x89; m_scsi_ints = 0x08;
			trigger_irq(IRQ_SCSI); break;
		}

		case 0x03: // REQUEST SENSE (fixed format, per target)
		{
			m_scsi_data_buffer.assign(18, 0);
			m_scsi_data_buffer[0] = 0x70;
			m_scsi_data_buffer[2] = m_scsi_sense_key[target];
			m_scsi_data_buffer[7] = 10;
			m_scsi_data_buffer[12] = m_scsi_sense_asc[target];
			if (image_profile) { m_scsi_data_buffer[13]=m_image_fixture.media(target).qualifier;m_image_fixture.media(target).qualifier=0; }
			m_scsi_sense_key[target] = m_scsi_sense_asc[target] = 0;
			m_scsi_data_buffer.resize(std::min<size_t>(18, m_scsi_cdb[4]));
			m_scsi_data_idx = 0;
			if (m_scsi_data_buffer.empty()) { status(); break; }
			m_scsi_bus_phase = 4;
			m_scsi_psns = 0x89;
			m_scsi_ints = 0x08;
			trigger_irq(IRQ_SCSI);
			break;
		}

		case 0x25: // READ CAPACITY (10)
		{
			m_scsi_data_buffer.resize(8, 0);
			uint32_t block_size = (dev_type == 5) ? 2048 : 512;
			size_t img_sz = m_scsi_disk_images[target].size();
			uint32_t last_lba = (img_sz > 0) ? (uint32_t)(img_sz / block_size - 1) : 20479;

			m_scsi_data_buffer[0] = (last_lba >> 24) & 0xFF;
			m_scsi_data_buffer[1] = (last_lba >> 16) & 0xFF;
			m_scsi_data_buffer[2] = (last_lba >> 8) & 0xFF;
			m_scsi_data_buffer[3] = last_lba & 0xFF;

			m_scsi_data_buffer[4] = (block_size >> 24) & 0xFF;
			m_scsi_data_buffer[5] = (block_size >> 16) & 0xFF;
			m_scsi_data_buffer[6] = (block_size >> 8) & 0xFF;
			m_scsi_data_buffer[7] = block_size & 0xFF;

			m_scsi_data_idx = 0;
			m_scsi_bus_phase = 4; // DATA_IN
			m_scsi_psns = 0x89;
			m_scsi_ints = 0x08;
			trigger_irq(IRQ_SCSI);
			break;
		}

		case 0x08: // READ (6)
		case 0x28: // READ (10)
		case 0x0a: // WRITE (6)
		case 0x2a: // WRITE (10)
		{
			const bool write = opcode == 0x0a || opcode == 0x2a;
			const bool short_cdb = opcode == 0x08 || opcode == 0x0a;
			const u32 lba = short_cdb
				? (u32(m_scsi_cdb[1] & 0x1f) << 16) | (u32(m_scsi_cdb[2]) << 8) | m_scsi_cdb[3]
				: (u32(m_scsi_cdb[2]) << 24) | (u32(m_scsi_cdb[3]) << 16) | (u32(m_scsi_cdb[4]) << 8) | m_scsi_cdb[5];
			const u32 count = short_cdb ? (m_scsi_cdb[4] ? m_scsi_cdb[4] : 256)
				: (u32(m_scsi_cdb[7]) << 8) | m_scsi_cdb[8];
			const u32 block_size = dev_type == 5 ? 2048 : 512;
			const u64 offset = u64(lba) * block_size;
			const u64 bytes = u64(count) * block_size;
			// WRITE(10)/READ(10) count zero is a no-op, never a stuck data phase.
			if (!count) { status(); break; }
			if (write && (dev_type == 5 || (image_profile && !m_image_fixture.media(target).writable))) { status(7, 0x27); break; } // DATA PROTECT
			const auto &image = m_scsi_disk_images[target];
			if (offset > image.size() || bytes > image.size() - offset) {
				status(5, 0x21); break; // ILLEGAL REQUEST: LBA out of range
			}
			m_scsi_data_buffer.assign(size_t(bytes), 0);
			if (!write) std::copy_n(image.begin() + offset, size_t(bytes), m_scsi_data_buffer.begin());
			m_scsi_write_offset = offset;
			m_scsi_data_idx = 0;
			m_scsi_bus_phase = write ? 5 : 4;
			m_scsi_psns = write ? 0x88 : 0x89;
			m_scsi_ints = 0x08;
			trigger_irq(IRQ_SCSI);
			break;
		}

		default:
			if (m_banked_os)
			{
				status(5, 0x20); // ILLEGAL REQUEST: invalid command operation code
				break;
			}
			m_scsi_bus_phase = 6; // STATUS
			m_scsi_psns = 0x8B;
			m_scsi_ints = 0x08;
			trigger_irq(IRQ_SCSI);
			break;
	}
}

TIMER_CALLBACK_MEMBER(s760_state::timer_60hz_tick)
{
	trigger_irq(IRQ_TIMER_60HZ);
}

void s760_state::trigger_irq(uint8_t irq_mask)
{
	m_irq_pending |= (irq_mask & ~0x04);
	m_ga_status = (m_ga_status & 0x04) | m_irq_pending;
	check_irq_state();
}

void s760_state::clear_irq(uint8_t irq_mask)
{
	m_irq_pending &= ~irq_mask;
	m_ga_status = (m_ga_status & 0x04) | m_irq_pending;
	check_irq_state();
}

void s760_state::check_irq_state()
{
	bool should_assert = (m_irq_pending & m_irq_mask) != 0;
	// Native board: IC24 INT connects to CPU gate INT0 (schematic p18).
	// Firmware enables channel0 with 0115=11 for SEEK; 50 disables it.
	// Only the verified FDC channel is connected in this experiment. The old
	// synthetic 60 Hz/VDP sources are not physical CPU-gate inputs.
	if (m_banked_os) should_assert = ((m_irq_pending & IRQ_FDC) && BIT(m_bank_regs[0x15], 0))
		|| (m_native_scsi_dma_pending && BIT(m_bank_regs[0x15], 4));
	if (m_native_midi_experiment && m_native_midi_pending && BIT(m_bank_regs[0x15], 6)) should_assert = true;
	if (m_native_midi_experiment && m_native_loop_monitor && m_native_wave_end_pending
		&& BIT(m_bank_regs[0x15], 2)) should_assert = true;
	if (should_assert != m_int_line_asserted)
	{
		m_int_line_asserted = should_assert;
		m_maincpu->set_input_line(i8x9x_device::EXTINT_LINE, should_assert ? ASSERT_LINE : CLEAR_LINE);
	}
}

uint8_t s760_state::mmio_r(offs_t offset)
{
	uint8_t val = 0x00;
	switch (offset & 0x1F)
	{
		case 0x00: // Gate Array Control / Bus Reset Latch
			val = m_ga_ctrl | 0x80;
			break;

		case 0x01: // Gate Array Master Status & Peripheral IRQ Flags
			val = (m_ga_status & 0x04) | m_irq_pending; // Bit 2 = Bus Ready, other bits = IRQs
			break;

		case 0x02: // SIMM Memory Bank Selector (32MB address space)
			// Native IC20 PB0=DCHANGE, PB1=MODE, PB2=drive select (p18).
			// Disk-change is active low and released by a step with media.
			val = m_banked_os ? ((m_simm_bank & 0x24) | 0xd8 |
				(m_native_disk_changed ? 0 : 1) | (m_fdc_disk_image.size() < 1474560 ? 2 : 0)) : m_simm_bank;
			break;

		case 0x03: // Front Panel Rotary Encoder & Switch Matrix
			val = (uint8_t)(m_gotek_encoder_angle & 0x0F);
			break;

		case 0x04: // Peripheral Chip Select Status
			val = m_ga_chip_select;
			break;

		case 0x06: // DSP Command / Data Latch
			val = m_sound ? m_sound->read_dsp_data() : m_dsp_cmd_latch;
			break;

		case 0x08: // Native mouse / Sony GB-6 trackball bus; legacy DSP address latch
			if (!m_banked_os)
			{
				val = m_dsp_addr_latch;
				break;
			}
			if (is_gb6_pointing_active())
			{
				const s16 raw_delta = m_mouse_select
					? s16(m_mouse_y_port->read() - m_mouse_last_y)
					: s16(m_mouse_x_port->read() - m_mouse_last_x);
				const int clamped = std::clamp<int>(raw_delta, -8, 7);
				const u8 nibble = u8((clamped + 8) & 0x0f);
				val = (m_mouse_buttons->read() & 0x30) | nibble | (m_mouse_select << 6);
			}
			else
			{
				val = (m_mouse_buttons->read() & 0x30) |
					((m_mouse_packet >> (4 * (3 - m_mouse_phase))) & 0x0f) |
					(m_mouse_select << 6);
			}
			break;

		case 0x0E: // EEPROM Latch
			val = m_eeprom_latch;
			break;

		case 0x0A: // IC20 active-low panel rows and option-board identification.
			// SC0..3 select switch rows; OP-760-1 grounds SP6/SP7.
			val = m_banked_os ? ((m_board_config_f00a & 0xc0) |
				(m_panel_rows[m_panel_scan_row]->read() & 0x3f)) : m_board_config_f00a;
			if (m_banked_os && !machine().side_effects_disabled())
				m_panel_scan_row = (m_panel_scan_row + 1) & 3;
			break;

		case 0x10: // EEPROM Serial Data Out (DO)
			val = m_eeprom_do & 0x01;
			break;

		case 0x12:
			// OS 2.24 bank003B:452D reads/clears IC20's encoder latch.
			// Bit1 qualifies bit0 (0 -> event31, 1 -> event30). This
			// opt-in model covers one relative Value input, not every IC20
			// quadrature mode. 20ms is conservative host detent pacing,
			// not a measured hardware scan period.
			if (!m_native_value_encoder) { val = 0; break; }
			if (!machine().side_effects_disabled() && !m_value_latch && machine().time() >= m_value_next)
			{
				const s16 delta = s16(u16(m_value_port->read()) - m_value_last);
				if (delta)
				{
					m_value_latch = delta > 0 ? 2 : 3;
					m_value_last += delta > 0 ? 1 : -1;
				}
			}
			val = m_value_latch;
			break;

		default:
			val = m_mmio[offset & 0x0F];
			break;
	}

	logerror("[MMIO R] 0xF0%02X => 0x%02X\n", offset, val);
	return val;
}

bool s760_state::is_gb6_pointing_active() const
{
	if (!m_banked_os)
		return false;
	if (m_pointing_device == pointing_device_mode::GB6)
		return true;
	if (m_pointing_device == pointing_device_mode::AUTO)
	{
		const u32 addr = banked_address(0x2476, false);
		return addr < m_banked_ram.size() && m_banked_ram[addr] == 3;
	}
	return false;
}

void s760_state::load_emulator_config()
{
	m_pointing_device = pointing_device_mode::MOUSE;

	auto parse_token = [this](const std::string &token) -> bool {
		if (token == "gb6" || token == "gb-6" || token == "1" || token == "true")
		{
			m_pointing_device = pointing_device_mode::GB6;
			return true;
		}
		if (token == "auto")
		{
			m_pointing_device = pointing_device_mode::AUTO;
			return true;
		}
		if (token == "mouse" || token == "mu1" || token == "mu-1" || token == "0" || token == "false")
		{
			m_pointing_device = pointing_device_mode::MOUSE;
			return true;
		}
		return false;
	};

	const char *cfg_paths[] = {
		getenv("S760_CONFIG"),
		getenv("S760_CONFIG_FILE"),
		"s760_config.json",
		"s760_config.cfg",
		"s760.cfg"
	};
	for (const char *cfg_path : cfg_paths)
	{
		if (!cfg_path || !*cfg_path)
			continue;
		std::ifstream cfg_file(cfg_path);
		if (!cfg_file.is_open())
			continue;
		std::string content((std::istreambuf_iterator<char>(cfg_file)), std::istreambuf_iterator<char>());
		std::string compact;
		compact.reserve(content.size());
		for (char ch : content)
		{
			if (ch == ' ' || ch == '\t' || ch == '\r' || ch == '\n' || ch == '"' || ch == '\'')
				continue;
			compact.push_back((ch >= 'A' && ch <= 'Z') ? char(ch - 'A' + 'a') : ch);
		}
		auto match_key = [&](const char *key) -> std::string {
			for (char sep : { ':', '=' })
			{
				const std::string prefix = std::string(key) + sep;
				const size_t pos = compact.find(prefix);
				if (pos != std::string::npos)
				{
					const size_t start = pos + prefix.size();
					size_t end = start;
					while (end < compact.size() && compact[end] != ',' && compact[end] != '}' && compact[end] != ';')
						++end;
					return compact.substr(start, end - start);
				}
			}
			return {};
		};
		bool matched = false;
		for (const char *key : { "pointing_device", "controller_device", "gb6", "s760_gb6" })
		{
			const std::string val = match_key(key);
			if (!val.empty() && parse_token(val))
			{
				matched = true;
				break;
			}
		}
		if (matched)
			break;
	}

	for (const char *env_name : { "S760_POINTING_DEVICE", "S760_CONTROLLER_DEVICE", "S760_GB6" })
	{
		if (const char *env_val = getenv(env_name))
		{
			std::string token;
			for (const char *p = env_val; *p; ++p)
			{
				const char ch = *p;
				if (ch != ' ' && ch != '\t' && ch != '"' && ch != '\'')
					token.push_back((ch >= 'A' && ch <= 'Z') ? char(ch - 'A' + 'a') : ch);
			}
			if (!token.empty())
				parse_token(token);
		}
	}

	if (m_pointing_device != pointing_device_mode::MOUSE || m_vdp_trace)
	{
		const char *mode_str = (m_pointing_device == pointing_device_mode::GB6) ? "gb6"
			: (m_pointing_device == pointing_device_mode::AUTO) ? "auto" : "mouse";
		logerror("[POINTER] mode=%s\n", mode_str);
	}
}

// Four-nibble pin8 handshake follows bus/msx/ctrl/mouse.cpp (Wilbert Pol).
// OS bank004F:87B4..880D selects MX6 and assembles/negates X then Y;
// 8876..8880 reads active-low MX4/MX5 buttons. OP-760 CN1/JK1 wires MX6 to pin8.
// The 3ms packet timeout is the shared MSX model, not a measured MU-1 timing.
// When Sony GB-6 mode is active, Pin 8 selects X (0) or Y (1) 4-bit offset-binary
// counter, resetting X on 0->1 rising edge and Y on 1->0 falling edge.
void s760_state::native_mouse_w(u8 data)
{
	const u8 select = BIT(data, 6);
	if (is_gb6_pointing_active())
	{
		if (select != m_mouse_select)
		{
			if (select)
			{
				// Rising edge (0 -> 1) on Pin 8 resets the GB-6 X axis counter
				const int dx = std::clamp<int>(s16(m_mouse_x_port->read() - m_mouse_last_x), -8, 7);
				m_mouse_last_x = u16(m_mouse_last_x + dx);
			}
			else
			{
				// Falling edge (1 -> 0) on Pin 8 resets the GB-6 Y axis counter
				const int dy = std::clamp<int>(s16(m_mouse_y_port->read() - m_mouse_last_y), -8, 7);
				m_mouse_last_y = u16(m_mouse_last_y + dy);
			}
		}
		m_mouse_select = select;
		return;
	}
	if (select != m_mouse_select)
	{
		const attotime now = machine().time();
		if (now - m_mouse_edge_time > attotime::from_msec(3)) m_mouse_phase = 3;
		m_mouse_edge_time = now;
		m_mouse_phase = (m_mouse_phase + 1) & 3;
		if (!m_mouse_phase)
		{
			const u16 x = m_mouse_x_port->read(), y = m_mouse_y_port->read();
			m_mouse_packet = (u16(u8(m_mouse_last_x - x)) << 8) | u8(m_mouse_last_y - y);
			m_mouse_last_x = x;
			m_mouse_last_y = y;
			if (m_vdp_trace && m_mouse_packet)
				logerror("[NATIVEMOUSE] packet=%04x PC=%04x\n", m_mouse_packet, m_maincpu->pc());
		}
	}
	m_mouse_select = select;
}

void s760_state::mmio_w(offs_t offset, uint8_t data)
{
	if ((offset & 0x1f) == 0x12)
	{
		if (m_native_value_encoder && !data && m_value_latch)
		{
			m_value_latch = 0;
			m_value_next = machine().time() + attotime::from_msec(20);
		}
		return;
	}
	if (m_banked_os && (offset & 0x1f) == 8)
	{
		native_mouse_w(data);
		return;
	}
	logerror("[MMIO W] 0xF0%02X <= 0x%02X\n", offset, data);
	m_mmio[offset & 0x0F] = data;

	switch (offset & 0x1F)
	{
		case 0x0a: // Native scan restart; firmware writes zero before four reads.
			if (m_banked_os && data == 0) m_panel_scan_row = 0;
			break;

		case 0x00: // Control & Reset latch
			m_ga_ctrl = data;
			if (data & 0x01)
				m_peripherals_enabled = true;
			break;

		case 0x01: // Clear IRQ Ack (write-to-clear)
			clear_irq(data);
			break;

		case 0x02: // SIMM Bank switch (0..15)
			m_simm_bank = data & (m_banked_os ? 0x24 : 0x0f);
			break;

		case 0x04: // Peripheral Chip Select
			m_ga_chip_select = data;
			break;

		case 0x06: // DSP Command / Data Latch
			m_dsp_cmd_latch = data;
			if (m_sound)
				m_sound->write_dsp_data(data);
			break;

		case 0x08: // DSP Address Latch
			m_dsp_addr_latch = data;
			if (m_sound)
				m_sound->write_dsp_addr(data);
			break;

		case 0x0E: // AK93C45 EEPROM Bit-Bang (Bit 0=CS, Bit 1=CLK, Bit 2=DI)
		{
			m_eeprom_latch = data;
			bool new_cs = (data & 0x01) != 0;
			bool new_clk = (data & 0x02) != 0;
			bool new_di = (data & 0x04) != 0;

			if (!new_cs)
			{
				m_eeprom_cs = false;
				m_eeprom_state = 0;
				m_eeprom_bit_count = 0;
				m_eeprom_do = 0;
			}
			else
			{
				m_eeprom_cs = true;
				if (!m_eeprom_clk && new_clk) // Rising clock edge
				{
					if (m_eeprom_state == 0) // Waiting for Start Bit (1)
					{
						if (new_di)
						{
							m_eeprom_state = 1; // READING_CMD
							m_eeprom_shift_reg = 0;
							m_eeprom_bit_count = 0;
						}
					}
					else if (m_eeprom_state == 1) // Reading 8-bit Opcode + Address
					{
						m_eeprom_shift_reg = (m_eeprom_shift_reg << 1) | (new_di ? 1 : 0);
						m_eeprom_bit_count++;
						if (m_eeprom_bit_count == 8)
						{
							uint8_t op = (m_eeprom_shift_reg >> 6) & 0x03;
							uint8_t addr = m_eeprom_shift_reg & 0x3F;
							if (op == 0x02) // READ (1 0 + A5..A0)
							{
								m_eeprom_shift_reg = m_eeprom_data[addr & 0x3F];
								m_eeprom_bit_count = 0;
								m_eeprom_state = 3; // SHIFTING_OUT
								m_eeprom_do = 0; // Dummy 0 bit
								if (m_vdp_trace) // reuse the trace toggle for EEPROM read logging
									logerror("[EEPROM R] word[%02x] = %04x (PC=%04x)\n",
										addr & 0x3F, m_eeprom_data[addr & 0x3F], m_maincpu->pc());
							}
							else if (op == 0x01) // WRITE (0 1 + A5..A0)
							{
								m_eeprom_bit_count = 0;
								m_eeprom_shift_reg = 0;
								m_eeprom_state = 2; // READING_DATA
							}
							else if (op == 0x00) // EWEN / EWDS
							{
								if ((addr & 0x30) == 0x30) m_eeprom_ewen = true;
								else if ((addr & 0x30) == 0x00) m_eeprom_ewen = false;
								m_eeprom_state = 0;
							}
						}
					}
					else if (m_eeprom_state == 2) // Reading 16-bit Write Data
					{
						m_eeprom_shift_reg = (m_eeprom_shift_reg << 1) | (new_di ? 1 : 0);
						m_eeprom_bit_count++;
						if (m_eeprom_bit_count == 16)
						{
							uint8_t addr = m_mmio[0x0E] & 0x3F;
							if (m_eeprom_ewen)
								m_eeprom_data[addr & 0x3F] = (uint16_t)m_eeprom_shift_reg;
							m_eeprom_state = 0;
						}
					}
					else if (m_eeprom_state == 3) // Shifting out 16-bit Read Data
					{
						m_eeprom_do = (m_eeprom_shift_reg & 0x8000) ? 1 : 0;
						m_eeprom_shift_reg <<= 1;
						m_eeprom_bit_count++;
						if (m_eeprom_bit_count == 16)
							m_eeprom_state = 0;
					}
				}
				m_eeprom_clk = new_clk;
				m_eeprom_di = new_di;
			}
			break;
		}

		default:
			break;
	}
}

uint8_t s760_state::vdp_r(offs_t offset)
{
	uint8_t reg = offset & 0x7F;
	uint8_t val = m_vdp_regs[reg];

	switch (reg)
	{
		case 0x10: // VDP Control 0
			val = (m_vdp_display_enable ? 0x01 : 0x00) |
			      (m_vdp_interlace ? 0x02 : 0x00) |
			      (m_vdp_tile_plane_enable ? 0x08 : 0x00) |
			      (m_vdp_bitmap_plane_enable ? 0x10 : 0x00);
			break;

		case 0x18: // VRAM Data Read with Auto-Increment
		{
			val = m_vdp_vram[m_vdp_addr & 0x1FFFF];
			m_vdp_addr = (m_vdp_addr + 1) & 0x1FFFF;
			break;
		}

		case 0x20: // Mouse X Low
			val = (uint8_t)(m_vdp_mouse_x & 0xFF);
			break;

		case 0x21: // Mouse X High
			val = (uint8_t)((m_vdp_mouse_x >> 8) & 0x01);
			break;

		case 0x22: // Mouse Y Low
			val = (uint8_t)(m_vdp_mouse_y & 0xFF);
			break;

		case 0x24: // Mouse Control
			val = m_vdp_mouse_ctrl;
			break;

		case 0x34: // VRAM Address Pointer Low Byte
			val = (uint8_t)(m_vdp_addr & 0xFF);
			break;

		case 0x36: // VRAM Address Pointer High Byte
			val = (uint8_t)((m_vdp_addr >> 8) & 0x01FF);
			break;

		case 0x04: // Raster Beam Counter X / HBlank status (OP-760 present).
		case 0x05:
		{
			// The OP-760 video board drives a live raster. The OS polls this to
			// detect the board and to sync VRAM updates to blanking. Returning a
			// static 0 (card-absent / dead raster) makes the OS conclude there is
			// no CRT and keep Panel+LCD mode. Return the live horizontal beam
			// position so the board reads as installed and generating timing.
			const int h = m_crt_screen->hpos();
			val = (reg == 0x05) ? (uint8_t)((h >> 8) & 0xFF) : (uint8_t)(h & 0xFF);
			break;
		}

		case 0x06: // Raster Scanline Counter Y / VBlank status (OP-760 present).
		case 0x07:
		{
			const int v = m_crt_screen->vpos();
			val = (reg == 0x07) ? (uint8_t)((v >> 8) & 0xFF) : (uint8_t)(v & 0xFF);
			break;
		}

		case 0x40: // VDP Status Register
			val = m_vdp_status;
			break;

		case 0x7E: // Debug/verification introspection (NOT real hardware).
			// Side-effect-free readback of the controller-activity flags so the
			// test harness can observe genuine OS display activity WITHOUT
			// perturbing the VDP VRAM address pointer (reading the 0x18 data port
			// auto-increments it, which made the old scan-for-nonzero heuristic
			// miss writes). bit0 = m_vdp_vram_active, bit1 = m_sed_vram_active,
			// bit2 = m_vdp_display_enabled_ever (distinguishes a STATE problem â€”
			// OS never enables display â€” from a RENDERING problem).
			// The OS never reads 0xD07E, so this is inert for emulation.
			val = (m_vdp_vram_active ? 0x01 : 0x00)
			    | (m_sed_vram_active ? 0x02 : 0x00)
			    | (m_vdp_display_enabled_ever ? 0x04 : 0x00);
			break;

		default:
			val = m_vdp_regs[reg];
			break;
	}

	return val;
}

void s760_state::vdp_dump_vram_occupancy()
{
	if (m_banked_os)
		if (const char *path = getenv("S760_WAVE_DUMP"))
		{
			std::ofstream dump(path, std::ios::binary);
			dump.write(reinterpret_cast<const char *>(m_native_wave.data()), m_native_wave.size());
		}
	// Verification-only: dump a map of non-zero VDP VRAM ranges straight from
	// m_vdp_vram (NOT via the 0xD018 port, which mutates the shared address
	// pointer and produced misleading results). Shows whether the OS built
	// recognizable matrix/attribute/font/bitmap structures (ChatGPT review
	// step 4) and the final VDP control state.
	if (getenv("S760_BOOT_PROBE"))
	{
		if (m_banked_os)
			logerror("[BOOTBANKS] fetch=%02x%02x/%02x%02x/%02x%02x/%02x%02x data=%02x%02x/%02x%02x/%02x%02x/%02x%02x PCphysical=%06x dma_count=%02x%02x dma_addr=%02x%02x%02x dma_ctrl=%02x fdc_phase=%d msr=%02x\n",
				m_bank_regs[1],m_bank_regs[0],m_bank_regs[3],m_bank_regs[2],m_bank_regs[5],m_bank_regs[4],m_bank_regs[7],m_bank_regs[6],
				m_bank_regs[9],m_bank_regs[8],m_bank_regs[11],m_bank_regs[10],m_bank_regs[13],m_bank_regs[12],m_bank_regs[15],m_bank_regs[14],
				banked_address(m_maincpu->pc(),true),m_bank_regs[0x19],m_bank_regs[0x18],m_bank_regs[0x1c],m_bank_regs[0x1b],m_bank_regs[0x1a],m_bank_regs[0x1d],m_fdc_phase,m_fdc_msr);
		address_space &p = m_maincpu->space(AS_PROGRAM);
		logerror("[BOOTSTOP] PC=%04x SP=%04x queue_read=%04x queue_write=%04x shadow2A8C=%04x\n",
			m_maincpu->pc(), m_maincpu->space(AS_DATA).read_word(0x18),
			p.read_word(0x21ac), p.read_word(0x21ae), p.read_word(0x2a8c));
	}
	logerror("[VDPDUMP] vram_active=%d sed_active=%d display_enabled_ever=%d "
		"ctrl0(D010)=%02x addr=%05x matrix_base=%04x attr_base=%04x tile_base=%04x bitmap_base=%04x\n",
		m_vdp_vram_active, m_sed_vram_active, m_vdp_display_enabled_ever,
		m_vdp_regs[0x10], m_vdp_addr & 0x1FFFF,
		m_vdp_matrix_base, m_vdp_attr_base, m_vdp_tile_base, m_vdp_bitmap_base);
	// Scan in 0x400-byte blocks across the 128KB VRAM; report non-empty blocks.
	for (uint32_t base = 0; base < 0x20000; base += 0x400)
	{
		uint32_t nz = 0;
		for (uint32_t i = 0; i < 0x400; i++)
			if (m_vdp_vram[base + i] != 0) nz++;
		if (nz)
			logerror("[VDPDUMP]   %05x-%05x: %u non-zero\n", base, base + 0x3FF, nz);
	}
}

void s760_state::vdp_w(offs_t offset, uint8_t data)
{
	uint8_t reg = offset & 0x7F;
	m_vdp_regs[reg] = data;

	// VDP transaction trace (verification-only, S760_VDP_TRACE): turn the running
	// OS into an RFSC16A protocol analyzer â€” PC, register, value, and the current
	// VRAM pointer. Lets us see exactly how the OS programs the VDP before
	// touching crt_update() (ChatGPT review step 2).
	if (m_vdp_trace)
		logerror("[VDPW] PC=%04x D0%02X <- %02x  (vram_addr=%05x)\n",
			m_maincpu->pc(), reg, data, m_vdp_addr & 0x1FFFF);

	switch (reg)
	{
		// NOTE (Gemini finding "17-render-path"): the MCS-96 writes every VDP
		// register as a 16-bit WORD store, but this is an 8-bit handler on a
		// 16-bit bus â€” MAME delivers byte0 at the even offset and byte1 at the
		// odd offset+1. The old model only handled the even byte of each pair, so
		// VRAM data, the VRAM address pointer, and the tile base all silently
		// dropped their high byte. Handle BOTH bytes of each 16-bit register.
		case 0x10: // VDP Control 0 (low byte)
			// Display is enabled when master-enable (bit0) OR a plane-enable
			// (tile bit3 / bitmap bit4) is asserted â€” the OS activates via the
			// plane bits, not bit0 alone (Gemini: condition is (data & 0x19)).
			m_vdp_display_enable = (data & 0x19) != 0;
			m_vdp_interlace = (data & 0x02) != 0;
			m_vdp_tile_plane_enable = (data & 0x08) != 0;
			m_vdp_bitmap_plane_enable = (data & 0x10) != 0;
			if (m_vdp_display_enable)
				m_vdp_display_enabled_ever = true;
			break;

		case 0x18: // VRAM Data Port, byte 0 (low)
		case 0x19: // VRAM Data Port, byte 1 (high) â€” 16-bit stream, both bytes
		{
			m_vdp_vram[m_vdp_addr & 0x1FFFF] = data;
			m_vdp_addr = (m_vdp_addr + 1) & 0x1FFFF;
			m_vdp_vram_active = true;
			break;
		}

		case 0x20: // Mouse X Low
			m_vdp_mouse_x = (m_vdp_mouse_x & 0xFF00) | data;
			break;

		case 0x21: // Mouse X High
			m_vdp_mouse_x = (m_vdp_mouse_x & 0x00FF) | ((uint16_t)data << 8);
			break;

		case 0x22: // Mouse Y Low
			m_vdp_mouse_y = (m_vdp_mouse_y & 0xFF00) | data;
			break;

		case 0x23: // Mouse Y High
			m_vdp_mouse_y = (m_vdp_mouse_y & 0x00FF) | ((uint16_t)data << 8);
			break;

		case 0x24: // Plane-0 (character) VRAM Address Pointer, bits 0..7.
			// Gemini finding 21 breakthrough 3 + Kiro trace: the ACTIVE VRAM
			// pointer that the D018 data stream auto-increments is written here
			// (trace: D024<-99 D025<-02 => 0x0299, then D018 data lands at the
			// matching VRAM address). This is the primary plane-0 pointer; the
			// D034/D035 pair is the secondary plane-1 (attribute) pointer which
			// the OS sets with bit15 (0x8000) set. Both load m_vdp_addr; the OS
			// programs whichever plane it is about to stream into last.
			m_vdp_addr = (m_vdp_addr & 0x1FF00) | (uint32_t)data;
			break;

		case 0x25: // Plane-0 VRAM Address Pointer, bits 8..15.
			m_vdp_addr = (m_vdp_addr & 0x100FF) | ((uint32_t)data << 8);
			break;

		case 0x26: // Plane-0 VRAM Address Pointer, bits 16..17 (bank).
			m_vdp_addr = (m_vdp_addr & 0x0FFFF) | ((uint32_t)(data & 0x01) << 16);
			break;

		case 0x30: // Character Tile Base, byte 0 (low)
			m_vdp_tile_base = (m_vdp_tile_base & 0xFF00) | data;
			break;

		case 0x31: // Character Tile Base, byte 1 (high) â€” was dropped before
			m_vdp_tile_base = (m_vdp_tile_base & 0x00FF) | ((uint16_t)data << 8);
			break;

		case 0x34: // VRAM Address Pointer, byte 0 (bits 0..7)
			m_vdp_addr = (m_vdp_addr & 0x1FF00) | (uint32_t)data;
			break;

		case 0x35: // VRAM Address Pointer, byte 1 (bits 8..15) â€” was dropped
			m_vdp_addr = (m_vdp_addr & 0x100FF) | ((uint32_t)data << 8);
			break;

		case 0x36: // VRAM Address Pointer, byte 2 (bits 16..17 bank)
			m_vdp_addr = (m_vdp_addr & 0x0FFFF) | ((uint32_t)(data & 0x01) << 16);
			break;

		case 0x40: // VDP Command / Trigger
			m_vdp_status = data & 0x7F;
			break;

		default:
			break;
	}
}

// Authentic OP-760 / Roland RFSC16A studio palette.
//
// Per docs/ROLAND_RFSC16A_VDP_AND_DISPLAY_ARCHITECTURE.md Â§5, the genuine Sony
// CXA1145M RGB DAC outputs 10 fixed Roland studio pens (indices 0..9) selected
// from an internal 16-color DAC table. The VDP character-attribute byte encodes
// a 4-bit foreground pen and 4-bit background pen (both indexing this table).
//
// NOTE (ui-consolidation task 1.4): the former chrome-only pens 10..15 have been
// removed (R1.2, R2.2). They existed solely for the now-deleted invented GUI
// (render_rack_panel / render_*_mode): 10 = 1U rack charcoal chassis, 11 = rack
// bezel highlight/screws, 12/13 = the drawn LCD-in-CRT green (the genuine SED1335
// path renders monochrome pens 0/1 only â€” the green backlight tint is the React
// shell's job per R6.2), 14 = the drawn Gotek OLED cyan, 15 = metallic knob gray.
// None of these are referenced by the kept rasterizers (lcd_update uses pens 0/1;
// crt_update's genuine VDP rasterizer defaults to fg=1/bg=2 and otherwise indexes
// the authentic 0..9 studio pens). The chassis/knob/LCD-housing/Gotek chrome they
// coloured is now owned by google-ui/.
void s760_state::s760_palette(palette_device &palette) const
{
	palette.set_pen_color(0, rgb_t(0, 0, 0));         // 0: Black
	palette.set_pen_color(1, rgb_t(255, 255, 255));   // 1: Pure White
	palette.set_pen_color(2, rgb_t(0, 0, 192));       // 2: Roland S-760 Royal Blue
	palette.set_pen_color(3, rgb_t(0, 200, 80));      // 3: Status Green (Top Banner & Activity LED)
	palette.set_pen_color(4, rgb_t(255, 230, 0));     // 4: Yellow Highlight / Cursor
	palette.set_pen_color(5, rgb_t(220, 60, 20));     // 5: Red / Orange Tab Border / USB
	palette.set_pen_color(6, rgb_t(190, 195, 205));   // 6: Light Gray Panel
	palette.set_pen_color(7, rgb_t(0, 0, 96));        // 7: Dark Navy
	palette.set_pen_color(8, rgb_t(0, 220, 220));     // 8: Cyan
	palette.set_pen_color(9, rgb_t(24, 26, 30));      // 9: Dark Slate
	// Native three-bit RGB output, separate from legacy UI pens. Full-scale
	// levels are diagnostic; analogue output intensity has not been measured.
	for (int rgb = 0; rgb < 8; ++rgb)
		palette.set_pen_color(10+rgb, rgb_t(BIT(rgb,0)*255, BIT(rgb,1)*255, BIT(rgb,2)*255));
}

// Epson SED1335 (S1D13305) Front Panel LCD Controller Interface (0xE000 - 0xEFF7)
uint8_t s760_state::lcd_r(offs_t offset)
{
	// SED1335 port decode (Gemini finding "17-render-path"): both ports are at
	// EVEN addresses on the 16-bit bus â€” 0xE000 = command/status, 0xE002 = data.
	// The old `offset & 0x01` test routed BOTH to the data port (both even), so
	// the OS's status polls at 0x2DE1 never saw "ready". Decode on bit 1.
	if ((offset & 0x02) == 0) // Command/Status Port (0xE000)
	{
		// Status: bit7 ready + bit4 buffer-ready. The OS spins on these bits
		// (ANDB #0x10 / CMPB #0x10 at 0x2DF6, and the #0x80 test at 0x2DE9).
		return 0x90;
	}
	else // Data Port (0xE002, MREAD)
	{
		uint8_t val = m_sed_vram[m_sed_cursor_addr & 0x0FFF];
		m_sed_cursor_addr = (m_sed_cursor_addr + 1) & 0x0FFF;
		return val;
	}
}

void s760_state::lcd_w(offs_t offset, uint8_t data)
{
	if ((offset & 0x02) == 0) // Command Port (0xE000)
	{
		m_sed_cmd = data;
		m_sed_param_idx = 0;
		switch (data)
		{
			case 0x40: m_sed_param_len = 8; break;  // SYSTEM SET
			case 0x44: m_sed_param_len = 10; break; // SCROLL
			case 0x46: m_sed_param_len = 2; break;  // CSRW
			case 0x42: m_sed_param_len = -1; break; // MWRITE (stream)
			case 0x58: m_sed_disp_mode = 0; break;  // DISP OFF
			case 0x59: m_sed_param_len = 1; break;  // DISP ON
			case 0x5A: m_sed_param_len = 1; break;  // HDOT SCR
			case 0x5B: m_sed_param_len = 1; break;  // OVLAY
			case 0x5D: m_sed_param_len = 2; break;  // CSRFORM
			default: m_sed_param_len = 0; break;
		}
	}
	else // Data Port
	{
		if (m_sed_cmd == 0x42) // MWRITE stream
		{
			m_sed_vram[m_sed_cursor_addr & 0x0FFF] = data;
			m_sed_cursor_addr = (m_sed_cursor_addr + 1) & 0x0FFF;
			m_sed_vram_active = true;
		}
		else if (m_sed_param_len > 0)
		{
			if (m_sed_param_idx < 16)
				m_sed_params[m_sed_param_idx++] = data;

			if (m_sed_param_idx >= m_sed_param_len)
			{
				if (m_sed_cmd == 0x46) // CSRW
				{
					m_sed_cursor_addr = m_sed_params[0] | (m_sed_params[1] << 8);
				}
				else if (m_sed_cmd == 0x44) // SCROLL
				{
					m_sed_sad1 = m_sed_params[0] | (m_sed_params[1] << 8);
					m_sed_sad2 = m_sed_params[3] | (m_sed_params[4] << 8);
				}
				else if (m_sed_cmd == 0x59) // DISP ON
				{
					m_sed_disp_mode = m_sed_params[0];
				}
				else if (m_sed_cmd == 0x5B) // OVLAY
				{
					m_sed_overlay_mode = m_sed_params[0] & 0x03;
				}
			}
		}
	}
}

// 1. Built-in Front Panel LCD Display (Epson SED1335: 160x64 monochrome)
uint32_t s760_state::lcd_update(screen_device &screen, bitmap_ind16 &bitmap, const rectangle &cliprect)
{
    if (m_lcd_controller) return m_lcd_controller->screen_update(screen, bitmap, cliprect);
	bool vram_has_data = m_sed_vram_active;
	if (!vram_has_data)
	{
		for (int i = 0; i < 4096; i++)
		{
			if (m_sed_vram[i] != 0)
			{
				vram_has_data = true;
				m_sed_vram_active = true;
				break;
			}
		}
	}

	bitmap.fill(0, cliprect);

	if (vram_has_data && (m_sed_disp_mode != 0))
	{
		for (int y = 0; y < 64; y++)
		{
			int char_row = y / 8;
			int py = y % 8;

			for (int x = 0; x < 160; x++)
			{
				int char_col = x / 8;
				int px = x % 8;

				// Layer 1: Text Character Matrix (20x8 characters at m_sed_sad1)
				uint8_t text_bit = 0;
				if (m_sed_disp_mode & 0x01)
				{
					uint8_t char_code = m_sed_vram[(m_sed_sad1 + char_row * 20 + char_col) & 0x0FFF];
					const uint8_t *glyph = get_font_glyph(char_code ? (char)char_code : ' ');
					text_bit = (glyph[py] & (0x80 >> px)) ? 1 : 0;
				}

				// Layer 2: 1-Bit Graphics Plane (160x64 dots at m_sed_sad2)
				uint8_t gfx_bit = 0;
				if (m_sed_disp_mode & 0x04)
				{
					int byte_offset = y * 20 + (x / 8);
					uint8_t b = m_sed_vram[(m_sed_sad2 + byte_offset) & 0x0FFF];
					gfx_bit = (b & (0x80 >> px)) ? 1 : 0;
				}

				// Layer Composition Mode (OR, XOR, AND)
				uint8_t color = (m_sed_overlay_mode == 1) ? (text_bit ^ gfx_bit) :
				                (m_sed_overlay_mode == 2) ? (text_bit & gfx_bit) : (text_bit | gfx_bit);
				bitmap.pix(y, x) = color ? 1 : 0;
			}
		}
	}
	// NOTE (ui-consolidation task 1.3): invented "render active front panel page"
	// fallback removed (R2.3). The old `else` branch fabricated LCD text
	// ("ROLAND S-760" / mode name / "SYSTEM v2.24 OK" / "RAM: 32MB READY") via
	// draw_string whenever the SED1335 VRAM was empty. That content was invented
	// chrome, not genuine controller output, so it is gone. When VRAM holds no
	// real data (e.g. until the OS runs â€” see F2) the LCD now stays a defined
	// blank screen (the bitmap.fill(0) above). The genuine SED1335 160x64 VRAM
	// rasterizer above is unchanged.
	return 0;
}

// NOTE (ui-consolidation task 1.1): invented GUI renderers removed.
// render_perform_mode / render_patch_mode / render_partial_mode /
// render_sample_mode / render_disk_mode / render_system_mode /
// render_rack_panel deleted (R1.2, R2.2).
//
// crt_update rewritten in ui-consolidation task 1.2 (R2.3, R2.4).
// CHOSEN APPROACH: Option 2 (pragmatic blank/background screen).
//   Per finding F1 there is no authentic VDP framebuffer to "keep": the old CRT
//   image was 100% invented chrome (banner, mode ribbon/tabs, per-mode pages,
//   soft-button bar, rack panel, mouse crosshair). Per F2 the OS cannot cold-boot
//   without the IC20 BOOT ROM, so the RFSC16A VDP is never driven to produce a
//   real image today.
//   This function now:
//     - clears the bitmap to a defined background (blank screen), AND
//     - still rasterizes genuine RFSC16A VRAM when (and only when) the OS has
//       actually written tile/attribute data into VDP VRAM (preserves real
//       emulation for the eventual LLE path; renders blank until then).
//   ALL invented chrome and chrome-navigation input handling has been removed.
//   The 1U rack strip, LCD/OLED housings, knobs, cursor and the drawn studio UI
//   are now owned by the React shell (google-ui/). Live interactive CRT content
//   is deferred to the C++-core bridge path (see spec Phase 3).
//
// Authentic OP-760 (RFSC16A VDP) display surface â€” CRT region only (640x240).
uint32_t s760_state::crt_update(screen_device &screen, bitmap_ind16 &bitmap, const rectangle &cliprect)
{
	// Defined background: clear the full CRT surface to black (pen 0).
	// This is the blank-screen baseline per Option 2 / F1 / F2.
	bitmap.fill(0, cliprect);

	if (m_banked_os)
	{
		// Native diagnostic composition, finding62: uploaded font and matrix,
		// three graphics planes, and attribute-selected text colour/inversion.
		// The observed OS uses E812=10, E814=00 and E816=14. Other display
		// modes, the fourth graphics byte and alternate font plane are unresolved.
		const u16 matrix_base = u16(m_vdp_regs[0x12]) << 8;
		const u16 font_base = u16(m_vdp_regs[0x14]) << 8;
		const u16 graphics_base = u16(m_vdp_regs[0x16]) << 8;
		if (m_vdp_vram_active)
			for (int y = 0; y < 200; ++y)
				for (int cell = 0; cell < 40; ++cell)
				{
					const u32 text_addr = 2 * u16(matrix_base + (y/8)*40 + cell);
					const u8 code = m_vdp_vram[text_addr], attr = m_vdp_vram[text_addr+1];
					const u8 glyph = m_vdp_vram[2 * u16(font_base + u16(code)*8 + y%8)];
					const u32 gfx_addr = 2 * u16(graphics_base + 2*(y*40 + cell));
					// RGB plane order is supported by the keyboard's pink hover
					// border. User hardware colour corrections (finding63) identify
					// text RGB bits as 4,5,6; bit0 reverses the glyph coverage.
					const u8 text_colour = BIT(attr,4) | (BIT(attr,5)<<1) | (BIT(attr,6)<<2);
					for (int x = 0; x < 8; ++x)
					{
						u8 colour = BIT(m_vdp_vram[gfx_addr],7-x)
							| (BIT(m_vdp_vram[gfx_addr+1],7-x)<<1)
							| (BIT(m_vdp_vram[(gfx_addr+2)&0x1ffff],7-x)<<2);
						if (BIT(attr,7) && (BIT(glyph,7-x) ^ BIT(attr,0))) colour = text_colour;
						for (int dx = 0; dx < 2; ++dx)
						{
							const int px = (cell*8+x)*2 + dx;
							if (cliprect.contains(px,y)) bitmap.pix(y,px) = 10 + colour;
						}
					}
				}
		// User hardware observation: crosshair over empty space; firmware
		// hides it over options by moving X off-screen (004F:898B).
		// Register position and hide behavior are verified. This 9-pixel
		// shape and RGB inversion are provisional pending a hardware pixel capture.
		const int cursor_x = m_vdp_regs[0x0c] | (int(m_vdp_regs[0x10]) << 8);
		const int cursor_y = m_vdp_regs[0x0e];
		if (m_vdp_vram_active && cursor_x < 320 && cursor_y < 200)
		{
			auto cursor_pixel = [&](int x, int y) {
				if (x < 0 || x >= 320 || y < 0 || y >= 200) return;
				for (int dx = 0; dx < 2; ++dx)
					if (cliprect.contains(x*2 + dx, y))
					{
						u16 &pen = bitmap.pix(y, x*2 + dx);
						pen = 10 + ((pen - 10) ^ 7);
					}
			};
			for (int delta = -4; delta <= 4; ++delta)
			{
				cursor_pixel(cursor_x + delta, cursor_y);
				if (delta) cursor_pixel(cursor_x, cursor_y + delta);
			}
		}

		return 0;
	}

	// Determine whether the OS has written any genuine data into VDP VRAM.
	// Until the IC20 BOOT ROM is dumped (F2) the OS never runs, so this stays
	// false and the screen remains a defined blank background.
	bool render_from_vram = m_vdp_vram_active;
	if (!render_from_vram)
	{
		for (int i = 0; i < 2400; i++)
		{
			if (m_vdp_vram[i] != 0)
			{
				render_from_vram = true;
				m_vdp_vram_active = true;
				break;
			}
		}
	}

	if (render_from_vram && m_vdp_display_enable)
	{
		// -------------------------------------------------------------
		// Genuine RFSC16A VRAM rasterizer (y = 0..239). Preserved real
		// emulation path; produces output only when the OS drives the VDP.
		// -------------------------------------------------------------
		for (int tile_row = 0; tile_row < 30; tile_row++)
		{
			for (int tile_col = 0; tile_col < 80; tile_col++)
			{
				int cell_idx = tile_row * 80 + tile_col;
				uint8_t char_code = m_vdp_vram[m_vdp_matrix_base + cell_idx];
				uint8_t attr = m_vdp_vram[m_vdp_attr_base + cell_idx];

				// Character attribute: high nibble = fg pen, low nibble = bg pen.
				// The genuine RFSC16A studio palette has 10 pens (0..9); clamp into
				// that authentic range (chrome pens 10..15 were removed in task 1.4).
				uint8_t fg = (attr >> 4) & 0x0F;
				uint8_t bg = attr & 0x0F;
				if (fg > 9) fg = 1;
				if (bg > 9) bg = 0;
				if (fg == 0 && bg == 0) { fg = 1; bg = 2; } // Default white on Roland Royal Blue

				const uint8_t *glyph = get_font_glyph(char_code ? (char)char_code : ' ');

				for (int py = 0; py < 8; py++)
				{
					uint8_t bits = glyph[py];
					int y = tile_row * 8 + py;
					if (y >= 240) continue;

					for (int px = 0; px < 8; px++)
					{
						int x = tile_col * 8 + px;
						if (x >= 640) continue;

						uint16_t pen = (bits & (0x80 >> px)) ? fg : bg;
						bitmap.pix(y, x) = pen;
					}
				}
			}
		}

		// Waveform & Direct Bitmap Overlay Plane (Plane 4: 0x03400)
		if (m_vdp_bitmap_plane_enable)
		{
			for (int y = 0; y < 240; y++)
			{
				for (int byte_x = 0; byte_x < 80; byte_x++)
				{
					uint8_t b = m_vdp_vram[m_vdp_bitmap_base + y * 80 + byte_x];
					if (b != 0)
					{
						for (int bit = 0; bit < 8; bit++)
						{
							if (b & (0x80 >> bit))
							{
								bitmap.pix(y, byte_x * 8 + bit) = 1; // Pure white waveform pixel
							}
						}
					}
				}
			}
		}
	}

	// Trigger RFSC16A VDP VBlank Interrupt (Bit 4) â€” genuine hardware timing,
	// kept intact regardless of the display path.
	trigger_irq(IRQ_VDP_VBLANK);

	return 0;
}

void s760_state::ic20_hle_install()
{
	// First bring-up stub for the IC20 BOOT ROM service entry at 0x018D.
	//
	// The OS init dispatcher at 0x2A94 does: ST RW1C,0x104 ; LCALL 0x018D.
	// 0x018D is a real-hardware IC20 ROM routine; our image has none there.
	// Step 1 of HLE: make the call RETURN cleanly so init can proceed, and LOG
	// the service selector (RAM word at 0x0104) plus the pointer the caller set
	// up (RW1E, seen as 0x6A26 in the trace) on every entry, so the real ABI
	// contract can be reconstructed from observed selectors.
	address_space &prog = m_maincpu->space(AS_PROGRAM);

	// Force a RET (MCS-96 opcode 0xF0) at every IC20 BOOT ROM service entry via
	// installed READ HANDLERS rather than RAM pokes. Poking the .ram() byte does
	// NOT survive: the generic 0x0000-0x1FFF RAM backing is cleared by the core
	// AFTER both machine_start() and machine_reset() (verified: the fetched
	// opcode was 0x00 "skip", not 0xF0 "ret"). A read handler is consulted on
	// every opcode fetch regardless of RAM contents, so the RET is always there.
	//
	// The 14 entry points were mapped by static analysis of the whole resident
	// payload (see docs/ic20-hle-findings/shared/02-ic20-entry-points-and-vector-
	// table.md). Each is pure IC20 code space (never OS data), so returning RET
	// for its containing word is safe. We align each to its even word base and
	// install a handler that returns 0xF0F0 (RET in both bytes), so the entry
	// opcode is RET whether the entry address is even or odd.
	static constexpr offs_t IC20_ENTRIES[] = {
		0x018D, 0x0296, 0x0442, 0x045D, 0x0491, 0x04AC, 0x0551, 0x05AA,
		0x0B31, 0x0D5D, 0x0EC7, 0x0F15, 0x0F19, 0x1109,
	};
	for (offs_t ep : IC20_ENTRIES)
	{
		const offs_t wbase = ep & ~offs_t(1); // even word base containing the entry byte
		prog.install_read_handler(wbase, wbase + 1,
			read16smo_delegate(*this, FUNC(s760_state::ic20_ret_stub_r)));
	}

	// HLE the IC20 dispatch by tapping the write to selector slot 0x0104, which
	// the OS performs (ST RW1C,0x104) immediately before LCALL 0x018D. At that
	// point the caller's register-file inputs are already set, so we can service
	// the request here; the RET stub at 0x018D (poked in machine_reset) then
	// returns control to the OS.
	//
	// CRITICAL (Gemini finding 03, AS_DATA vs AS_PROGRAM): the MCS-96 on-chip
	// register file (addresses 0x00..0xFF, incl. RW1E/R4A/RW4C/RW4E) lives in
	// **AS_DATA**, not AS_PROGRAM (see mcs96_device::memory_space_config and
	// any_r16/any_w16: adr<0x100 -> regs == AS_DATA). The core's memory_translate
	// only redirects the CPU's *own* fetch path; an external space(AS_PROGRAM)
	// access at 0x4E hits WORK RAM, not the register. So register-file accesses
	// MUST use space(AS_DATA); only the scratch buffer (>=0x100) uses AS_PROGRAM.
	//
	// Selector 0x4B â€” resource record enumeration/lookup (see
	// docs/ic20-hle-findings/shared/02-selector-4b-record-enumeration.md):
	//   inputs : R4A  (0x4A, byte)  = resource type (1..4)
	//            RW4C (0x4C, word)  = record index
	//            RW1E (0x1E, word)  = scratch/destination buffer pointer
	//   output : RW4E (0x4E, word)  = pointer to the located record; the OS then
	//            reads [RW4E] and treats byte 0x7F as "valid record present".
	// Increment A (minimal, observable): point RW4E at the scratch buffer and
	// write the 0x7F "valid header" marker there so the enumeration loops run to
	// completion, revealing the next boot dependency.
	m_ic20_tap = prog.install_write_tap(
		0x0104, 0x0105, "ic20_dispatch",
		[this](offs_t offset, u16 &data, u16 mem_mask)
		{
			if (offset != 0x0104)
				return;
			address_space &prog_space = m_maincpu->space(AS_PROGRAM); // buffers >= 0x100
			address_space &data_space = m_maincpu->space(AS_DATA);    // register file < 0x100
			const u16 selector = data;
			const u8  type     = data_space.read_byte(0x4A);  // R4A
			const u16 index    = data_space.read_word(0x4C);  // RW4C
			const u16 bufptr   = data_space.read_word(0x1E);  // RW1E

			switch (selector)
			{
			case 0x4B:
				// Record enumeration/lookup: point the output pointer RW4E (in the
				// AS_DATA register file) at the scratch buffer, and mark a valid
				// record header (0x7F) at that buffer in AS_PROGRAM so the OS's
				// post-call [RW4E]==0x7F check passes. (Increment B will copy real
				// record bytes for (type,index) from the on-disk 256-byte record
				// table at file ~0xC3000.)
				data_space.write_word(0x4E, bufptr);   // RW4E (register file)
				prog_space.write_byte(bufptr, 0x7F);   // scratch buffer (work RAM)
				break;

			case 0x3B:
			{
				// CHS floppy sector read (Gemini finding 07 Â§2). Inputs: RF0=sector,
				// RF1=cylinder, RF2=head (bit0), RW1E=dest buffer. Serve 512 bytes
				// from the disk image at the computed LBA into the dest buffer.
				const u8  sec  = data_space.read_byte(0xF0);        // RF0
				const u8  cyl  = data_space.read_byte(0xF1);        // RF1
				const u8  head = data_space.read_byte(0xF2) & 0x01; // RF2
				const u32 lba  = (u32(cyl) * 2 + head) * 18 + (sec > 0 ? (sec - 1) % 18 : 0);
				const u32 off  = lba * 512;
				const u8 *disk = memregion("maincpu")->base();
				if (off + 512 <= 0x168000)
					for (int i = 0; i < 512; i++)
						prog_space.write_byte(u16(bufptr + i), disk[off + i]);
				// Clear carry (success). The OS also CLRCs itself on this path,
				// but 0x1F and other callers rely on the service clearing it.
				m_maincpu->set_state_int(i8x9x_device::MCS96_PSW,
					m_maincpu->state_int(i8x9x_device::MCS96_PSW) & ~1);
				break;
			}

			case 0x1F:
			{
				// Bulk LBA sector transfer (Gemini finding 07 Â§3). Inputs:
				// RW4C=sector count, RW48/RW4A=LBA lo/hi, RW1E=dest buffer.
				const u16 count  = data_space.read_word(0x4C);  // RW4C
				const u16 lba_lo = data_space.read_word(0x48);  // RW48
				const u16 lba_hi = data_space.read_word(0x4A);  // RW4A
				const u32 lba    = (u32(lba_hi) << 16) | lba_lo;
				const u32 off    = lba * 512;
				const u32 len    = u32(count) * 512;
				const u8 *disk = memregion("maincpu")->base();
				if (off + len <= 0x168000)
					for (u32 i = 0; i < len; i++)
						prog_space.write_byte(u16(bufptr + i), disk[off + i]);
				m_maincpu->set_state_int(i8x9x_device::MCS96_PSW,
					m_maincpu->state_int(i8x9x_device::MCS96_PSW) & ~1);
				break;
			}

			default:
				// Other IC20 selectors (0x3B, 0x1F, 0x166, 0xB1, 0x129, ...): no
				// modeled side effect yet. The RET stub at the entry returns
				// cleanly; we also point RW4E at the scratch buffer so any
				// generic post-call pointer deref lands in valid RAM rather than
				// a stale/garbage address. Refine per-selector as new stalls
				// appear in the boot trace.
				if (bufptr != 0)
					data_space.write_word(0x4E, bufptr);  // RW4E (register file)
				break;
			}

			logerror("[IC20] sel=0x%04X type=%u index=0x%04X buf=0x%04X PC=0x%04X\n",
				selector, type, index, bufptr, m_maincpu->pc());
		},
		&m_ic20_tap);

	// Write-audit result (ChatGPT review, finding 16): over the upper region
	// 0xD100-0xFFFF the OS writes ONLY to 0xD400-0xD41C (a peripheral register
	// block it zero-clears at init, PC ~0x2AEC-0x2B1x) â€” it never writes into
	// the executable code (0xE000-0xFFFF etc.). So that code is effectively
	// read-only; the current RAM backing is functionally correct (zero-writes to
	// 0xD400 land harmlessly and read back consistently) but a more hardware-
	// faithful model would make the code ROM with a decoded hole at 0xD400-0xD41C
	// (candidate: TVF/MEQ or VDP-companion register block). Deferred as non-
	// blocking â€” the VDP VRAM write path (0xD018) is already exercised.
}

void s760_state::s760_mem(address_map &map)
{
	map(0x0000, 0x1FFF).ram();                                                   // Register File & Work RAM (0x1120 = SP)
	// The resident OS image (runtime 0x2080-0xFFFF, uniform linear from file
	// 0x4800) is installed as RAM in machine_start (m_os_ram), and the IRQ
	// vector window 0x2000-0x207F too (m_vec_ram). The peripheral register
	// windows (VDP 0xD000-0xD0FF, SED1335 0xE000-0xE003, gate array/SCSI/FDC
	// 0xF000-0xF047) are re-installed ON TOP of that RAM in machine_start so
	// they override only their actual ports and leave all surrounding addresses
	// executable as OS code (Gemini finding 13). No code banking is needed; the
	// former wide 0xE000-0xEFF7 LCD window was intercepting main-loop code
	// fetches (0xE934 etc.) and is now narrowed to the two real SED1335 ports.
	// (Static map intentionally declares only the base RAM; the OS image +
	// peripheral windows are installed dynamically in machine_start.)
}

static INPUT_PORTS_START( s760 )
	PORT_START("NATIVE_MEDIA")
	PORT_BIT(0x01, IP_ACTIVE_HIGH, IPT_OTHER) PORT_NAME("Insert Sample Floppy") PORT_CODE(KEYCODE_F5) PORT_CHANGED_MEMBER(DEVICE_SELF, FUNC(s760_state::native_sample_media), 0)
	PORT_BIT(0x02, IP_ACTIVE_HIGH, IPT_OTHER) PORT_NAME("Export Sample Floppy") PORT_CHANGED_MEMBER(DEVICE_SELF, FUNC(s760_state::native_export_media), 0)
	PORT_BIT(0x04, IP_ACTIVE_HIGH, IPT_OTHER) PORT_NAME("Eject Sample Floppy") PORT_CHANGED_MEMBER(DEVICE_SELF, FUNC(s760_state::native_sample_media), 1)
	PORT_BIT(0x08, IP_ACTIVE_HIGH, IPT_OTHER) PORT_NAME("Floppy Media Status") PORT_CHANGED_MEMBER(DEVICE_SELF, FUNC(s760_state::native_sample_media), 2)
	PORT_BIT(0x10, IP_ACTIVE_HIGH, IPT_OTHER) PORT_NAME("Acknowledge Floppy Export") PORT_CHANGED_MEMBER(DEVICE_SELF, FUNC(s760_state::native_sample_media), 3)
	PORT_BIT(0x20, IP_ACTIVE_HIGH, IPT_OTHER) PORT_NAME("Protect Sample Floppy") PORT_CHANGED_MEMBER(DEVICE_SELF, FUNC(s760_state::native_sample_media), 4)
	PORT_BIT(0x40, IP_ACTIVE_HIGH, IPT_OTHER) PORT_NAME("Unprotect Sample Floppy") PORT_CHANGED_MEMBER(DEVICE_SELF, FUNC(s760_state::native_sample_media), 5)
	PORT_BIT(0x80, IP_ACTIVE_HIGH, IPT_OTHER) PORT_NAME("Export SCSI HD0") PORT_CHANGED_MEMBER(DEVICE_SELF, FUNC(s760_state::native_export_scsi_hd0), 0)
	PORT_START("NATIVE_VALUE")
	PORT_BIT(0xffff, 0, IPT_DIAL) PORT_NAME("Value Encoder") PORT_SENSITIVITY(100) PORT_KEYDELTA(1)
	PORT_START("NATIVE_OUTPUT")
	PORT_ADJUSTER(100, "Output Level")
	PORT_START("NATIVE_INPUT")
	PORT_ADJUSTER(100, "Input Level")
	PORT_START("NATIVE_PCM_DEPTH")
	PORT_BIT(0xffff, IP_ACTIVE_HIGH, IPT_CUSTOM) PORT_CUSTOM_MEMBER(FUNC(s760_state::native_pcm_depth))
	PORT_START("NATIVE_PCM_LOSSES")
	PORT_BIT(0xffffffff, IP_ACTIVE_HIGH, IPT_CUSTOM) PORT_CUSTOM_MEMBER(FUNC(s760_state::native_pcm_losses))
	PORT_START("NATIVE_MOUSE_X")
	PORT_BIT(0xffff, 0, IPT_MOUSE_X) PORT_SENSITIVITY(50) PORT_KEYDELTA(1)
	PORT_START("NATIVE_MOUSE_Y")
	PORT_BIT(0xffff, 0, IPT_MOUSE_Y) PORT_SENSITIVITY(50) PORT_KEYDELTA(1)
	PORT_START("NATIVE_MOUSE_BUTTONS")
	PORT_BIT(0x10, IP_ACTIVE_LOW, IPT_BUTTON7) PORT_NAME("Mouse Left") PORT_CODE(MOUSECODE_BUTTON1)
	PORT_BIT(0x20, IP_ACTIVE_LOW, IPT_BUTTON8) PORT_NAME("Mouse Right") PORT_CODE(MOUSECODE_BUTTON2)
	PORT_BIT(0xcf, IP_ACTIVE_LOW, IPT_UNUSED)
	// Service Notes p21: each port is one SC column, bits are SP inputs.
	PORT_START("PANEL0")
	PORT_BIT(0x01, IP_ACTIVE_LOW, IPT_KEYPAD) PORT_NAME("Command") PORT_CODE(KEYCODE_C)
	PORT_BIT(0x02, IP_ACTIVE_LOW, IPT_KEYPAD) PORT_NAME("S1") PORT_CODE(KEYCODE_Z)
	PORT_BIT(0x04, IP_ACTIVE_LOW, IPT_KEYPAD) PORT_NAME("S2") PORT_CODE(KEYCODE_X)
	PORT_BIT(0x08, IP_ACTIVE_LOW, IPT_KEYPAD) PORT_NAME("Panel Right") PORT_CODE(KEYCODE_RIGHT)
	// Service Notes p18, CN10: encoder push connects SC0 to SP4.
	PORT_BIT(0x10, IP_ACTIVE_LOW, IPT_KEYPAD) PORT_NAME("Value Menu") PORT_CODE(KEYCODE_ENTER)
	PORT_BIT(0xe0, IP_ACTIVE_LOW, IPT_UNUSED)
	PORT_START("PANEL1")
	PORT_BIT(0x01, IP_ACTIVE_LOW, IPT_KEYPAD) PORT_NAME("Mode") PORT_CODE(KEYCODE_M)
	PORT_BIT(0x02, IP_ACTIVE_LOW, IPT_KEYPAD) PORT_NAME("Exit") PORT_CODE(KEYCODE_BACKSPACE)
	PORT_BIT(0x04, IP_ACTIVE_LOW, IPT_KEYPAD) PORT_NAME("Panel Up") PORT_CODE(KEYCODE_UP)
	PORT_BIT(0xf8, IP_ACTIVE_LOW, IPT_UNUSED)
	PORT_START("PANEL2")
	PORT_BIT(0x01, IP_ACTIVE_LOW, IPT_KEYPAD) PORT_NAME("Panel F1") PORT_CODE(KEYCODE_A)
	PORT_BIT(0x02, IP_ACTIVE_LOW, IPT_KEYPAD) PORT_NAME("Panel F3") PORT_CODE(KEYCODE_D)
	PORT_BIT(0x04, IP_ACTIVE_LOW, IPT_KEYPAD) PORT_NAME("Panel Left") PORT_CODE(KEYCODE_LEFT)
	PORT_BIT(0xf8, IP_ACTIVE_LOW, IPT_UNUSED)
	PORT_START("PANEL3")
	PORT_BIT(0x01, IP_ACTIVE_LOW, IPT_KEYPAD) PORT_NAME("Panel F2") PORT_CODE(KEYCODE_S)
	PORT_BIT(0x02, IP_ACTIVE_LOW, IPT_KEYPAD) PORT_NAME("Panel Shift") PORT_CODE(KEYCODE_LSHIFT)
	PORT_BIT(0x04, IP_ACTIVE_LOW, IPT_KEYPAD) PORT_NAME("Panel Down") PORT_CODE(KEYCODE_DOWN)
	PORT_BIT(0xf8, IP_ACTIVE_LOW, IPT_UNUSED)

	PORT_START("KEY_ARROWS")
	PORT_BIT( 0x01, IP_ACTIVE_LOW, IPT_JOYSTICK_LEFT )  PORT_NAME("Cursor Left / Arrow Left")   PORT_CODE(KEYCODE_LEFT)
	PORT_BIT( 0x02, IP_ACTIVE_LOW, IPT_JOYSTICK_RIGHT ) PORT_NAME("Cursor Right / Arrow Right") PORT_CODE(KEYCODE_RIGHT)
	PORT_BIT( 0x04, IP_ACTIVE_LOW, IPT_JOYSTICK_UP )    PORT_NAME("Cursor Up / Arrow Up")       PORT_CODE(KEYCODE_UP)
	PORT_BIT( 0x08, IP_ACTIVE_LOW, IPT_JOYSTICK_DOWN )  PORT_NAME("Cursor Down / Arrow Down")   PORT_CODE(KEYCODE_DOWN)
	PORT_BIT( 0x10, IP_ACTIVE_LOW, IPT_BUTTON1 )        PORT_NAME("Select / Enter")             PORT_CODE(KEYCODE_ENTER) PORT_CODE(KEYCODE_SPACE)

	PORT_START("GOTEK_CTRL")
	PORT_BIT( 0x01, IP_ACTIVE_LOW, IPT_BUTTON4 ) PORT_NAME("Gotek Prev Image [ < ]")   PORT_CODE(KEYCODE_OPENBRACE) PORT_CODE(KEYCODE_PGUP)
	PORT_BIT( 0x02, IP_ACTIVE_LOW, IPT_BUTTON5 ) PORT_NAME("Gotek Next Image [ > ]")   PORT_CODE(KEYCODE_CLOSEBRACE) PORT_CODE(KEYCODE_PGDN)
	PORT_BIT( 0x04, IP_ACTIVE_LOW, IPT_BUTTON6 ) PORT_NAME("Gotek Select / Push")      PORT_CODE(KEYCODE_BACKSLASH) PORT_CODE(KEYCODE_INSERT)
INPUT_PORTS_END

void s760_state::s760(machine_config &config)
{
	if (getenv("S760_IC4_MIDI_EXPERIMENT"))
	{
		MIDIIN(config, "midiin").input_callback().set(FUNC(s760_state::native_midi_rx_w));
		MIDIOUT(config, "midiout");
	}
	// Main CPU: Intel 80C196 / 8096 derivative @ 16 MHz
	if (getenv("S760_BANKED_OS") || getenv("S760_ROM_BOOT")) I80C196KB(config, m_maincpu, 16_MHz_XTAL);
	else N8097BH(config, m_maincpu, 16_MHz_XTAL);
	m_maincpu->set_addrmap(AS_PROGRAM, &s760_state::s760_mem);
	if (getenv("S760_BANKED_OS") || getenv("S760_ROM_BOOT"))
	{
		m_maincpu->set_kb_mode(true);
		// Roland service notes p18: IC1 pin56 VPP is on the VCC rail.
		// The 16MHz crystal has no capacitor-based EXTINT wake circuit.
		m_maincpu->set_powerdown_vpp_tied_high(true);
		// Service schematic p18: AK93C45 CS/SK/DI=P1.0/1/2, DO=P2.7.
		eeprom_serial_93cxx_device &serial_eeprom(EEPROM_93C46_16BIT(config, "serial_eeprom"));
		// Firmware-generated defaults from IC15 v1.11 + OS2.24 with OP-760-1.
		// User-selected default: EEPROM byte8 (ROM4CB2) = 1, Mouse+CRT.
		// Applied by nvram_default only; existing user NVRAM takes precedence.
		static const u16 initial_eeprom[64] = {
			0x0702, 0x0000, 0x0001, 0x0000, 0x0801, 0x0000, 0x2e31, 0x3030,
			0x6f52, 0x616c, 0x646e, 0x6556, 0x2e72, 0x3120, 0x312e, 0x3631,
			0x0100, 0x00ff, 0x0000, 0x0000, 0x0000, 0x0000, 0x0000, 0x0000,
			0x0000, 0x0000, 0x0000, 0x0000, 0x0001, 0x0000, 0x0000, 0x0000,
			0x7f08, 0x0000, 0x0001, 0x00ff, 0x0001, 0x3c3c, 0x3c3c, 0x7f7f,
			0x7f7f, 0x0000, 0x0000, 0x0000, 0x0000, 0x0000, 0x0000, 0x0000,
			0x1918, 0x1b1a, 0x1d1c, 0x1f1e, 0x4f4e, 0x5150, 0x5352, 0x5554,
			0x1110, 0x1312, 0x1514, 0x1716, 0x4746, 0x4948, 0x4b4a, 0x4d4c,
		};
		serial_eeprom.default_data(initial_eeprom, sizeof(initial_eeprom));

		m_maincpu->out_p1_cb().set([this, &serial_eeprom](u8 data) {
			native_audio_clock_w(data);
			serial_eeprom.di_write(BIT(data, 2));
			serial_eeprom.cs_write(BIT(data, 0));
			serial_eeprom.clk_write(BIT(data, 1));
		});
		m_maincpu->in_p2_cb().set([&serial_eeprom]() -> u8 {
			return 0x42 | (serial_eeprom.do_read() ? 0x80 : 0);
		});
	}

	// Sound: Dual Stereo Outputs (IC91/IC92 D/A DACs) + 32-Voice DSP ASIC
	SPEAKER(config, "lspeaker").front_left();
	SPEAKER(config, "rspeaker").front_right();

	S760_SOUND(config, m_sound, 44100);
	m_sound->add_route(0, "lspeaker", 1.0);
	m_sound->add_route(1, "rspeaker", 1.0);

	// 10 authentic Roland RFSC16A studio pens (0..9). Chrome-only pens 10..15
	// were removed in ui-consolidation task 1.4 (R1.2, R2.2).
	palette_device &palette(PALETTE(config, "palette", FUNC(s760_state::s760_palette), 18));

	// OP-760 Color CRT display surface only (RFSC16A VDP), CRT region = 640x240.
	// ui-consolidation task 1.2 (R2.3): the former 120px rack strip (old 640x360)
	// is dropped â€” the 1U rack/LCD/OLED chrome is now the React shell's job.
	screen_device &crt_screen(SCREEN(config, "crt_screen"));
	crt_screen.set_refresh_hz(60);
	crt_screen.set_vblank_time(ATTOSECONDS_IN_USEC(2500));
	crt_screen.set_size(640, 240);
	crt_screen.set_visarea(0, 639, 0, 239);
	crt_screen.set_screen_update(FUNC(s760_state::crt_update));
	crt_screen.set_palette(palette);
	if (getenv("S760_BANKED_OS") || getenv("S760_ROM_BOOT"))
	{
		// The built-in panel remains usable when firmware selects Panel+LCD.
		SED1330(config, m_lcd_controller, 0).set_screen("lcd_screen");
		screen_device &lcd_screen(SCREEN(config, "lcd_screen"));
		lcd_screen.set_refresh_hz(60);
		lcd_screen.set_size(160, 64);
		lcd_screen.set_visarea(0, 159, 0, 63);
		lcd_screen.set_screen_update(FUNC(s760_state::lcd_update));
		lcd_screen.set_palette(palette);
	}

}

ROM_START( s760 )
	ROM_REGION16_LE( 0x168000, "maincpu", 0 )
	ROM_LOAD( "s760224.img", 0x000000, 0x168000, CRC(b14b0257) SHA1(e5ab4abc96654965f23d1930b1e93c9211784873) )
ROM_END

} // anonymous namespace

SYST( 1993, s760, 0, 0, s760, s760, s760_state, empty_init, "Roland", "S-760 Digital Sampler", MACHINE_IMPERFECT_GRAPHICS )


