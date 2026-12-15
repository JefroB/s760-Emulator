"""End-to-End (E2E) Test Matrix for ALL 3 S-760 OS Versions in BOTH Emulators:
  1. Original Roland S-760 OS 2.24 (S760224.IMG)
  2. S-760 OS Next (temp/work/os-next/S760NEXT.IMG)
  3. S-760FX Real-Time Effects OS (temp/work/s760fx/S760FX.IMG)

Each OS version is tested E2E in:
  A. Native MAME emulator (mames760.exe): IC15 handoff, live CRT + graphical LCD rendering,
     front-panel UI interaction, and frame/display state updates.
  B. Native VST3 Plugin (build/Release/Roland_S760.vst3): real DLL LoadLibraryW ->
     GetPluginFactory -> IComponent / IAudioProcessor / IEditController / IMidiMapping ->
     setupProcessing(44100, 512) -> setActive -> setProcessing -> real audio/MIDI process()
     blocks with native child MAME boot -> getState/setState round-trip -> clean teardown.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path
import pytest

from tests.c_line_coverage import get_msvc_env

ROOT = Path(__file__).resolve().parents[1]
MAME = ROOT / "mame-source" / "mames760.exe"
ROM = ROOT / "roms" / "BOOT" / "Roland_S-760_v1.11.BIN"
VST3 = ROOT / "build" / "Release" / "Roland_S760.vst3"

OS224_CANDIDATES = [
    ROOT / "roms" / "OS" / "S760224.IMG",
    ROOT / "roms" / "System" / "S760224.IMG",
    ROOT / "S760224.IMG",
]
OS224_IMG = next((p for p in OS224_CANDIDATES if p.is_file()), OS224_CANDIDATES[-1])
OSNEXT_IMG = next(
    (p for p in [ROOT / "releases/os-images/S760NEXT.IMG", ROOT / "temp/work/os-next/S760NEXT.IMG"] if p.is_file()),
    ROOT / "releases/os-images/S760NEXT.IMG",
)
S760FX_IMG = next(
    (p for p in [ROOT / "releases/os-images/S760FX.IMG", ROOT / "temp/work/s760fx/S760FX.IMG"] if p.is_file()),
    ROOT / "releases/os-images/S760FX.IMG",
)

OS_MATRIX = [
    pytest.param("os224", OS224_IMG, 15.0, id="Original_OS_2.24"),
    pytest.param("osnext", OSNEXT_IMG, 13.0, id="S760_OS_Next"),
    pytest.param("s760fx", S760FX_IMG, 13.0, id="S760FX"),
]

MAME_E2E_LUA = r"""
local m = manager.machine
local cpu = m.devices[':maincpu']
local p = cpu.spaces['program']
local boot_t = __BOOT_T__

local handoff = false
local vdp_writes = 0
_G.ht = p:install_write_tap(0x106, 0x107, 'ho', function()
    if not handoff and cpu.state['PC'].value == 0x4755 then handoff = true end
end)
_G.vt = p:install_write_tap(0xe800, 0xe81f, 'vs', function()
    if handoff then vdp_writes = vdp_writes + 1 end
end)

local function set_in(port, mask, val)
    local pt = m.ioport.ports[port]
    if pt then pt:field(mask):set_value(val) end
end
local function lit_count(tag)
    local s = m.screens[tag]
    if not s then return 0 end
    local pix = s:pixels(); local n = #pix; local lit = 0
    for i = 1, n, 16 do
        if ((pix:byte(i) or 0) + (pix:byte(i+1) or 0) + (pix:byte(i+2) or 0)) >= 200 then lit = lit + 1 end
    end
    return lit
end

local phase, t0 = 0, 0
local boot_crt, boot_lcd, post_crt, post_lcd, post_vdp = 0, 0, 0, 0, 0
emu.register_frame_done(function()
    local now = m.time:as_double()
    if phase == 0 then
        if handoff and now >= boot_t then
            boot_crt = lit_count(':crt_screen')
            boot_lcd = lit_count(':lcd_screen')
            set_in(':PANEL1', 1, 1) -- MODE (:PANEL1, 0x01) / navigation tap
            t0 = now; phase = 1
        end
    elseif phase == 1 then
        if (now - t0) >= 0.45 then
            set_in(':PANEL1', 1, 0)
            t0 = now; phase = 2
        end
    elseif phase == 2 then
        if (now - t0) >= 1.5 then
            post_crt = lit_count(':crt_screen')
            post_lcd = lit_count(':lcd_screen')
            post_vdp = vdp_writes
            local f = assert(io.open('e2e.json', 'w'))
            f:write(string.format(
                '{"handoff":%s,"vdp_writes":%d,"boot_crt":%d,"boot_lcd":%d,"post_crt":%d,"post_lcd":%d}\n',
                handoff and 'true' or 'false', post_vdp, boot_crt, boot_lcd, post_crt, post_lcd
            ))
            f:close()
            m:exit(); phase = 3
        end
    end
end)
"""

VST3_E2E_HOST_CPP = r"""
#define NOMINMAX
#include <windows.h>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <iostream>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>
#include "s760/vst3_defs.h"

using namespace Steinberg;

class MemStream : public IBStream {
public:
    std::vector<uint8_t> data;
    size_t pos = 0;
    tresult queryInterface(const TUID, void**) override { return kResultFalse; }
    uint32_t addRef() override { return 1; }
    uint32_t release() override { return 1; }
    tresult read(void* buffer, int32_t numBytes, int32_t* numBytesRead) override {
        size_t avail = (pos < data.size()) ? (data.size() - pos) : 0;
        size_t n = (numBytes > 0 && (size_t)numBytes < avail) ? (size_t)numBytes : avail;
        if (n > 0) std::memcpy(buffer, data.data() + pos, n);
        pos += n;
        if (numBytesRead) *numBytesRead = (int32_t)n;
        return kResultOk;
    }
    tresult write(void* buffer, int32_t numBytes, int32_t* numBytesWritten) override {
        if (numBytes <= 0) { if (numBytesWritten) *numBytesWritten = 0; return kResultOk; }
        if (pos + (size_t)numBytes > data.size()) data.resize(pos + (size_t)numBytes);
        std::memcpy(data.data() + pos, buffer, (size_t)numBytes);
        pos += (size_t)numBytes;
        if (numBytesWritten) *numBytesWritten = numBytes;
        return kResultOk;
    }
    tresult seek(int64_t p, int32_t mode, int64_t* result) override {
        int64_t np = (mode == 0) ? p : (mode == 1 ? (int64_t)pos + p : (int64_t)data.size() + p);
        if (np < 0) np = 0;
        pos = (size_t)np;
        if (result) *result = (int64_t)pos;
        return kResultOk;
    }
    tresult tell(int64_t* result) override {
        if (result) *result = (int64_t)pos;
        return kResultOk;
    }
};

class SingleEventList : public IEventList {
public:
    Event ev{};
    bool active = false;
    tresult queryInterface(const TUID, void**) override { return kResultFalse; }
    uint32_t addRef() override { return 1; }
    uint32_t release() override { return 1; }
    int32_t getEventCount() override { return active ? 1 : 0; }
    tresult getEvent(int32_t i, Event& e) override {
        if (i != 0 || !active) return kResultFalse;
        e = ev;
        return kResultOk;
    }
    tresult addEvent(Event&) override { return kResultFalse; }
};

static void check(bool ok, const char* msg) {
    if (!ok) throw std::runtime_error(msg);
}

int wmain(int argc, wchar_t** argv) {
    try {
        check(argc == 5, "Usage: vst3_e2e_host VST3_DLL ROOT STATE_ROOT SYSTEM_DISK");
        std::filesystem::path dll_path = argv[1];
        std::filesystem::path root = argv[2];
        std::filesystem::path state_root = argv[3];
        std::filesystem::path sys_disk = argv[4];
        std::filesystem::path boot_rom = root / L"roms" / L"BOOT" / L"Roland_S-760_v1.11.BIN";

        _wputenv_s(L"S760_NATIVE_ROOT", root.c_str());
        _wputenv_s(L"S760_NATIVE_STATE_ROOT", state_root.c_str());
        _wputenv_s(L"S760_BOOT_ROM", boot_rom.c_str());
        _wputenv_s(L"S760_SYSTEM_DISK", sys_disk.c_str());

        HMODULE mod = LoadLibraryW(dll_path.c_str());
        check(mod != nullptr, "LoadLibraryW failed on Roland_S760.vst3");
        auto get_factory = reinterpret_cast<IPluginFactory*(*)()>(GetProcAddress(mod, "GetPluginFactory"));
        check(get_factory != nullptr, "Missing GetPluginFactory export");
        IPluginFactory* factory = get_factory();
        check(factory != nullptr && factory->countClasses() >= 1, "Factory has no classes");

        PClassInfo info{};
        check(factory->getClassInfo(0, &info) == kResultOk, "getClassInfo(0) failed");

        TUID comp_iid = INLINE_UID(0xE831FF31, 0xF2D54301, 0x928EBBEE, 0x25697802);
        TUID proc_iid = INLINE_UID(0x42043F99, 0xB7DA453C, 0xA569E79D, 0x9AAEC33D);
        TUID ctrl_iid = INLINE_UID(0xDCD7BBE3, 0x7742448D, 0xA874AACC, 0x979C759E);
        TUID midi_iid = INLINE_UID(0xDF0FF9F7, 0x49B74669, 0xB63AB732, 0x7ADBF5E5);

        void* comp_obj = nullptr;
        check(factory->createInstance(reinterpret_cast<char*>(info.cid), reinterpret_cast<char*>(comp_iid), &comp_obj) == kResultOk && comp_obj,
              "createInstance(IComponent) failed");
        auto* comp = static_cast<IComponent*>(comp_obj);

        void* proc_obj = nullptr;
        check(comp->queryInterface(proc_iid, &proc_obj) == kResultOk && proc_obj, "QI IAudioProcessor failed");
        auto* proc = static_cast<IAudioProcessor*>(proc_obj);

        void* ctrl_obj = nullptr;
        check(comp->queryInterface(ctrl_iid, &ctrl_obj) == kResultOk && ctrl_obj, "QI IEditController failed");
        auto* ctrl = static_cast<IEditController*>(ctrl_obj);

        void* midi_obj = nullptr;
        check(comp->queryInterface(midi_iid, &midi_obj) == kResultOk && midi_obj, "QI IMidiMapping failed");
        auto* midi = static_cast<IMidiMapping*>(midi_obj);

        check(comp->initialize(nullptr) == kResultOk, "IComponent::initialize failed");
        check(ctrl->getParameterCount() > 0, "IEditController::getParameterCount == 0");
        uint32_t cc74_id = 0;
        check(midi->getMidiControllerAssignment(0, 0, 74, cc74_id) == kResultOk, "CC74 MIDI mapping failed");

        ProcessSetup setup{0, 0, 512, 44100.0};
        check(proc->setupProcessing(setup) == kResultOk, "setupProcessing failed");
        check(comp->setActive(true) == kResultOk, "setActive(true) failed");
        check(proc->setProcessing(true) == kResultOk, "setProcessing(true) failed");

        float inL[512]{}, inR[512]{}, outL[512]{}, outR[512]{};
        float* inCh[2] = {inL, inR};
        float* outCh[2] = {outL, outR};
        AudioBusBuffers inBus{2, 0}; inBus.channelBuffers32 = inCh;
        AudioBusBuffers outBus{2, 0}; outBus.channelBuffers32 = outCh;
        SingleEventList events;

        /* Pump 120 blocks (~1.4s real audio + MIDI Note On/Off) to let native child run & verify finite PCM */
        for (int blk = 0; blk < 120; ++blk) {
            for (int i = 0; i < 512; ++i) {
                float s = 0.25f * std::sinf(0.05f * (float)(blk * 512 + i));
                inL[i] = s; inR[i] = s;
                outL[i] = 0.0f; outR[i] = 0.0f;
            }
            events.active = false;
            if (blk == 20) {
                events.active = true;
                events.ev.type = 0; /* kNoteOnEvent */
                events.ev.noteOn.channel = 0; events.ev.noteOn.pitch = 60; events.ev.noteOn.velocity = 0.85f;
            } else if (blk == 60) {
                events.active = true;
                events.ev.type = 1; /* kNoteOffEvent */
                events.ev.noteOff.channel = 0; events.ev.noteOff.pitch = 60; events.ev.noteOff.velocity = 0.0f;
            }
            ProcessData pd{};
            pd.numSamples = 512;
            pd.numInputs = 1; pd.inputs = &inBus;
            pd.numOutputs = 1; pd.outputs = &outBus;
            pd.inputEvents = &events;
            check(proc->process(pd) == kResultOk, "IAudioProcessor::process failed");
            for (int i = 0; i < 512; ++i) {
                check(std::isfinite(outL[i]) && std::isfinite(outR[i]), "Non-finite PCM output");
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(15));
        }

        /* Verify native runtime spawned a private child directory under state_root */
        unsigned child_dirs = 0;
        for (const auto& entry : std::filesystem::directory_iterator(state_root)) {
            if (entry.is_directory()) ++child_dirs;
        }
        check(child_dirs >= 1, "VST3 did not spawn isolated native child runtime directory");

        /* Quiesce realtime processing before VST3 state save/restore round-trip */
        check(proc->setProcessing(false) == kResultOk, "setProcessing(false) failed");

        /* State save/restore round-trip */
        MemStream st;
        check(comp->getState(&st) == kResultOk && !st.data.empty(), "getState failed or empty");
        st.pos = 0;
        check(comp->setState(&st) == kResultOk, "setState round-trip failed");

        check(comp->setActive(false) == kResultOk, "setActive(false) failed");
        check(comp->terminate() == kResultOk, "terminate failed");
        midi->release();
        ctrl->release();
        proc->release();
        comp->release();
        FreeLibrary(mod);
        std::cout << "VST3_E2E_OK state_bytes=" << st.data.size() << " child_dirs=" << child_dirs << "\n";
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "VST3_E2E_FAIL: " << ex.what() << "\n";
        return 1;
    }
}
"""


@pytest.fixture(scope="module")
def vst3_e2e_host_exe(tmp_path_factory):
    env = get_msvc_env()
    if env is None or not VST3.is_file():
        pytest.skip("MSVC cl.exe or build/Release/Roland_S760.vst3 not present")
    build_dir = tmp_path_factory.mktemp("vst3_e2e_host")
    src = build_dir / "vst3_e2e_host.cpp"
    exe = build_dir / "vst3_e2e_host.exe"
    src.write_text(VST3_E2E_HOST_CPP, encoding="utf-8")
    res = subprocess.run(
        ["cl", "/nologo", "/std:c++17", "/EHsc", "/O1", f"/I{ROOT / 'core' / 'include'}", str(src), f"/Fe:{exe}"],
        cwd=build_dir, env=env, text=True, capture_output=True,
    )
    assert res.returncode == 0, f"Failed to build VST3 E2E host:\n{res.stdout}\n{res.stderr}"
    return exe, env


@pytest.mark.parametrize("os_key,img_path,boot_t", OS_MATRIX)
def test_e2e_native_mame_all_os_versions(tmp_path: Path, os_key: str, img_path: Path, boot_t: float):
    if not (MAME.is_file() and ROM.is_file() and img_path.is_file()):
        pytest.skip(f"Missing MAME, Boot ROM, or {img_path}")
    work = tmp_path / f"mame_e2e_{os_key}"
    (work / "roms" / "s760").mkdir(parents=True)
    (work / "nvram").mkdir()
    (work / "cfg").mkdir()
    shutil.copyfile(img_path, work / "roms" / "s760" / "s760224.img")
    (work / "e2e.lua").write_text(MAME_E2E_LUA.replace("__BOOT_T__", str(boot_t)), encoding="utf-8")

    env = dict(os.environ)
    env.update({
        "S760_ROM_BOOT": str(ROM),
        "S760_FLOPPY": str(work / "roms" / "s760" / "s760224.img"),
        "S760_SAMPLE_FLOPPY": str(work / "roms" / "s760" / "s760224.img"),
        "S760_POINTING_DEVICE": "mouse",
        "S760_NATIVE_VALUE_ENCODER": "1",
    })
    cmd = [
        str(MAME), "s760",
        "-rompath", str(work / "roms"),
        "-nvram_directory", str(work / "nvram"),
        "-cfg_directory", str(work / "cfg"),
        "-video", "none", "-sound", "none", "-samplerate", "44100",
        "-skip_gameinfo", "-nothrottle", "-autoboot_delay", "0",
        "-autoboot_script", str(work / "e2e.lua"),
        "-str", "40",
    ]
    subprocess.run(cmd, cwd=work, env=env, text=True, capture_output=True, timeout=120)
    jp = work / "e2e.json"
    assert jp.is_file(), f"{os_key}: MAME E2E did not emit e2e.json"
    data = json.loads(jp.read_text(encoding="utf-8"))
    assert data["handoff"] is True, f"{os_key}: IC15 -> OS handoff failed"
    assert data["vdp_writes"] > 500, f"{os_key}: insufficient CRT VDP activity: {data}"
    assert data["boot_crt"] > 100 and data["post_crt"] > 100, f"{os_key}: blank CRT: {data}"
    assert data["boot_lcd"] > 10 and data["post_lcd"] > 10, f"{os_key}: blank LCD: {data}"


@pytest.mark.parametrize("os_key,img_path,boot_t", OS_MATRIX)
def test_e2e_vst3_plugin_all_os_versions(tmp_path: Path, vst3_e2e_host_exe, os_key: str, img_path: Path, boot_t: float):
    if not (ROM.is_file() and img_path.is_file()):
        pytest.skip(f"Missing Boot ROM or {img_path}")
    exe, env = vst3_e2e_host_exe
    state_root = tmp_path / f"vst3_state_{os_key}"
    state_root.mkdir(parents=True)
    res = subprocess.run(
        [str(exe), str(VST3), str(ROOT), str(state_root), str(img_path)],
        cwd=tmp_path, env=env, text=True, capture_output=True, timeout=120,
    )
    assert res.returncode == 0, f"{os_key} VST3 E2E failed:\n{res.stdout}\n{res.stderr}"
    assert "VST3_E2E_OK" in res.stdout, f"{os_key} VST3 E2E unexpected output: {res.stdout}"
