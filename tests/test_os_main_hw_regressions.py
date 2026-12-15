"""Host regressions for the OS Next redraw MIDI and audio restart paths.

The harness includes the actual os_main.c so its private gate and audio arming
functions run unchanged. It uses the existing OS Next SysEx host fixture for the
engine, UI and storage dependencies; no physical MIDI or audio device is used.
"""
from pathlib import Path
import shutil
import subprocess

import pytest

from tests.c_line_coverage import get_msvc_env
from tests.test_os_next_midi_sysex import MIDI_SYSEX_HARNESS_C


ROOT = Path(__file__).resolve().parents[1]


REGRESSION_C = r"""
/* MSVC does not implement GCC's section/noinline spelling used on target. */
#define __attribute__(x)
#include "os_main.c"

static unsigned board_arms, eq_rewrites, boost_rewrites;
static unsigned ic30_data, ic30_slot;
static unsigned eq_value, boost_value;
static unsigned midi_tx_attempts, midi_raw_writes;
static unsigned crt_words_written;
static int midi_tx_result = S760_OK;
static int accept_text_row(void *user, uint8_t row, const uint16_t cells[OS_TXT_COLS]) {
    (void)user; (void)row; (void)cells; return S760_OK;
}

int __s760_wave_init(void) { return S760_OK; }
int s760_bsp_configure(unsigned controller) { (void)controller; return S760_OK; }
unsigned s760_bsp_controller(void) { return 0U; }
unsigned s760_bsp_capabilities(void) { return 0U; }
int s760_bsp_open(unsigned kind, s760_device *out) { (void)kind; *out = 1; return S760_OK; }
int s760_panel_read(s760_device handle, s760_panel_state *out) { (void)handle; memset(out, 0, sizeof(*out)); return S760_OK; }
int s760_pointer_read(s760_device handle, s760_pointer_state *out) { (void)handle; memset(out, 0, sizeof(*out)); return S760_OK; }
int s760_midi_read(s760_device handle, uint8_t *out, unsigned ticks) { (void)handle; (void)out; (void)ticks; return S760_AGAIN; }
int s760_midi_write(s760_device handle, uint8_t value, unsigned ticks) {
    (void)handle; (void)value; (void)ticks;
    ++midi_tx_attempts;
    return midi_tx_result;
}
uint16_t s760_timer_now(void) { return 0U; }
void __s760_bsp_arm(unsigned ticks) { (void)ticks; }
void __s760_midi_rx_isr(void) {}
int __s760_console_batch(unsigned cmd, unsigned addr, const uint16_t *words, unsigned count) {
    (void)cmd; (void)addr; (void)words;
    crt_words_written += count;
    return S760_OK;
}
void __s760_audio_parameter(unsigned reg, unsigned value) { (void)reg; (void)value; }
void __s760_audio_voice_start(unsigned slot) { (void)slot; }
void __s760_audio_position_set(unsigned slot, uint32_t pos) { (void)slot; (void)pos; }
void __s760_board_audio_note(unsigned ch) { (void)ch; }
void __s760_board_audio_gains(unsigned ch, unsigned l, unsigned r) { (void)ch; (void)l; (void)r; }
unsigned __s760_bsp_read(unsigned port) { (void)port; return 0U; }
void __s760_bsp_write(unsigned port, unsigned value) {
    (void)value;
    if (port == 0x116U) ++midi_raw_writes;
}
void __s760_audio_clock(unsigned bits) { (void)bits; }
void __s760_board_audio_initial(void) {
    ++board_arms;
    eq_value = 0x1400U;
    boost_value = 0x1400U;
}
void __s760_bsp_write16(unsigned port, unsigned value) {
    if (port == 0xDC00U) ic30_data = value;
    if (port == 0xDC06U) {
        ic30_slot = value;
        if (ic30_slot == (0x200U | 7U)) { eq_value = ic30_data; ++eq_rewrites; }
        if (ic30_slot == (0x200U | 188U)) { boost_value = ic30_data; ++boost_rewrites; }
    }
}

static void test_six_value_sample_write_during_redraw(void) {
    os_engine_ctx *eng = os_engine_global();
    os_editor_ctx *ed = os_editor_global();
    os_storage_init(&g_storage, 0x1000000UL);
    os_editor_init(ed);
    os_engine_init(eng, 0U);
    os_ui_init(&g_ui, 0U, &g_storage, eng, ed);
    g_storage.loaded_count = 1U;
    g_storage.loaded[0].in_use = 1U;
    g_storage.loaded[0].root_key = 60U;
    g_storage.loaded[0].low_key = 0U;
    g_storage.loaded[0].high_key = 127U;
    g_storage.loaded[0].zone_group = 0U;
    g_storage.loaded[0].loop_mode = 0U;
    g_storage.loaded[0].is_stereo = 0U;

    s_ui_sysex_host = eng->sysex_host;
    s_ui_sysex_host_user = eng->sysex_host_user;
    eng->sysex_host = hw_sysex_host_gate;
    eng->sysex_host_user = NULL;
    s_midi_defer_n = 0U;
    s_midi_hold = 0U;

    uint8_t msg[] = {0xF0,0x41,0x10,0x57,0x12,0x30,0x00,
                     67,21,100,3,2,1,0,0xF7};
    msg[13] = roland_checksum(msg + 5, 8U);
    memcpy((void *)s_midi_rx_ring, msg, sizeof(msg));
    s_midi_rx_tail = 0U;
    s_midi_rx_head = (uint8_t)sizeof(msg);
    s_midi_irq_active = 1U;
    os_storage_ready = 1U;
    os_render_yield_hook = hw_midi_service_nested;
    os_text_init(&g_text, accept_text_row, NULL);
    check(os_text_present(&g_text, &g_ui) == S760_OK, "CRT redraw failed");
    check(g_storage.loaded[0].root_key == 60U, "host write must wait for redraw completion");
    hw_midi_replay_deferred();
    fprintf(stderr, "sample fields after replay: %u,%u,%u,%u,%u,%u\n",
            g_storage.loaded[0].root_key, g_storage.loaded[0].low_key,
            g_storage.loaded[0].high_key, g_storage.loaded[0].zone_group,
            g_storage.loaded[0].loop_mode, g_storage.loaded[0].is_stereo);
    check(g_storage.loaded[0].root_key == 67U && g_storage.loaded[0].low_key == 21U &&
          g_storage.loaded[0].high_key == 100U && g_storage.loaded[0].zone_group == 3U &&
          g_storage.loaded[0].loop_mode == 2U && g_storage.loaded[0].is_stereo == 1U,
          "all six sample-slot values must replay after redraw");
}

static void test_eq_and_booster_after_audio_restart(void) {
    os_engine_ctx *eng = os_engine_global();
    os_engine_init(eng, 0U);
    s_hw_audio_armed = 0U;
    board_arms = eq_rewrites = boost_rewrites = 0U;
    hw_audio_arm_once();
    check(board_arms == 1U, "initial audio arm missing");

    eng->out_eq[0].low_gain_db = 6;
    eng->out_eq[0].high_gain_db = -6;
    eng->out_eq[0].bypass = 0U;
    eng->digital_booster = 2U; /* +6 dB */
    hw_ic30_apply_eq(eng, 0U);
    hw_ic30_apply_booster(eng->digital_booster);
    check(eq_value == k_eq_low[6][0] && boost_value == 0x2400U,
          "pre-record user EQ/boost were not installed");

    eq_rewrites = boost_rewrites = 0U;
    s_hw_audio_armed = 0U; /* recording completion forces this restart */
    s_hw_voice_mask = 0U;
    hw_audio_arm_once();
    fprintf(stderr, "restart chip writes: EQ=%u booster=%u; values=%04X,%04X\n",
            eq_rewrites, boost_rewrites, eq_value, boost_value);
    check(board_arms == 2U, "audio board was not restarted");
    check(eq_rewrites > 0U && eq_value == k_eq_low[6][0],
          "chosen EQ must be sent to IC30 after restart");
    check(boost_rewrites > 0U && boost_value == 0x2400U,
          "chosen booster must be sent to IC30 after restart");
}

static void test_midi_tx_timeout(void) {
    dev_midi = 1U;
    midi_tx_result = S760_TIMEOUT;
    int result = hw_midi_tx_cb(NULL, 0xF0U);
    check(midi_raw_writes == 0U, "TX timeout must never write the busy UART");
    check(result == S760_TIMEOUT, "TX timeout must reach the caller");
    midi_tx_result = S760_OK;
    check(hw_midi_tx_cb(NULL, 0xF0U) == S760_OK && midi_tx_attempts == 2U,
          "ready MIDI must still use the BSP transmitter");
}

static void test_chrome_yields_to_deferred_screen_change(void) {
    os_engine_ctx *eng = os_engine_global();
    os_engine_init(eng, 0U);
    os_ui_init(&g_ui, 0U, NULL, eng, NULL);
    s_ui_sysex_host = eng->sysex_host;
    s_ui_sysex_host_user = eng->sysex_host_user;
    eng->sysex_host = hw_sysex_host_gate;
    eng->sysex_host_user = NULL;
    os_has_crt = 1U;
    s_midi_irq_active = 1U;

    uint8_t msg[] = {0xF0,0x41,0x10,0x57,0x12,0x40,0x00,OS_SCR_SYSTEM,0,0xF7};
    msg[8] = roland_checksum(msg + 5, 3U);
    memcpy((void *)s_midi_rx_ring, msg, sizeof(msg));
    s_midi_rx_head = (uint8_t)sizeof(msg);
    present_hybrid_crt(0U);

    check(crt_words_written == 80U, "deferred screen change must stop drawing after the current row");
    check(s_chrome_screen == 0xFFU && g_ui.screen == OS_SCR_BROWSER,
          "partial chrome must remain dirty and the command must wait for the main loop");
    hw_midi_replay_deferred();
    check(g_ui.screen == OS_SCR_SYSTEM, "main loop must apply the deferred screen change");
    present_hybrid_crt(0U);
    check(s_chrome_screen == OS_SCR_SYSTEM && crt_words_written > 80U,
          "the new screen must draw to completion");
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    if (!strcmp(argv[1], "redraw")) test_six_value_sample_write_during_redraw();
    else if (!strcmp(argv[1], "restart")) test_eq_and_booster_after_audio_restart();
    else if (!strcmp(argv[1], "tx-timeout")) test_midi_tx_timeout();
    else if (!strcmp(argv[1], "chrome-yield")) test_chrome_yields_to_deferred_screen_change();
    else return 2;
    return 0;
}
"""


@pytest.fixture(scope="module")
def os_main_host_binary(tmp_path_factory):
    env = get_msvc_env()
    if env is None:
        pytest.skip("MSVC cl.exe not found")
    work = tmp_path_factory.mktemp("os_main_hw_regressions")
    inc = work / "inc" / "s760"
    inc.mkdir(parents=True)
    for header in (ROOT / "compiler/sysroot/include/s760").glob("*.h"):
        shutil.copyfile(header, inc / header.name)
    base = MIDI_SYSEX_HARNESS_C.split("\nint main(void) {", 1)[0]
    base = "\n".join(line for line in base.splitlines() if not line.startswith("int s760_midi_write("))
    source = work / "os_main_host_regressions.c"
    source.write_text(base + "\n" + REGRESSION_C, encoding="utf-8")
    binary = work / "os_main_host_regressions.exe"
    sources = [
        source,
        *(ROOT / "os/src" / name for name in (
            "os_input.c", "os_gfx.c", "os_lcd.c", "os_wav.c", "os_engine.c",
            "os_editor.c", "os_storage.c", "os_text.c", "os_ui.c", "os_ota.c",
        )),
        ROOT / "tests/fixtures/os_next_ota_bsp.c",
        *(ROOT / "compiler/bsp" / name for name in (
            "midi.c", "synth.c", "roland_fs.c", "akai_fs.c",
        )),
    ]
    cmd = [
        "cl", "/nologo", "/std:c11", "/W2", "/O1", "/Gy",
        f"/I{ROOT / 'os/src'}", f"/I{ROOT / 'os/include'}",
        f"/I{work / 'inc'}", *(str(path) for path in sources),
        f"/Fe:{binary}", "/link", "/OPT:REF",
    ]
    built = subprocess.run(cmd, cwd=work, env=env, text=True, capture_output=True)
    assert built.returncode == 0, f"Host build failed:\n{built.stdout}\n{built.stderr}"
    return binary, env


def _run_case(os_main_host_binary, mode):
    binary, env = os_main_host_binary
    result = subprocess.run([str(binary), mode], cwd=binary.parent, env=env,
                            text=True, capture_output=True, timeout=30)
    assert result.returncode == 0, f"{mode} failed:\n{result.stdout}\n{result.stderr}"


def test_six_value_sample_sysex_is_deferred_during_redraw(os_main_host_binary):
    _run_case(os_main_host_binary, "redraw")


def test_eq_and_booster_are_reapplied_after_recording_restart(os_main_host_binary):
    _run_case(os_main_host_binary, "restart")


def test_midi_tx_timeout_does_not_write_busy_uart(os_main_host_binary):
    _run_case(os_main_host_binary, "tx-timeout")


def test_deferred_screen_change_yields_after_current_chrome_row(os_main_host_binary):
    _run_case(os_main_host_binary, "chrome-yield")
