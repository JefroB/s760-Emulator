"""Shared Native MAME and Native VST3 E2E user-journey harness for all 3 S-760 OS versions
(Original OS 2.24, S-760 OS Next, and S-760FX).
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
SAMPLE_CLAV = ROOT / "roms" / "FDD" / "IMGs" / "Clav_D6" / "Clav_D6_1of3.IMG"
SAMPLE_ACOUSTIC = ROOT / "roms" / "FDD" / "IMGs" / "Acoustic" / "Acoustic_1of4.IMG"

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

VST3_JOURNEY_HOST_CPP = r"""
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

struct Vst3Instance {
    IComponent* comp = nullptr;
    IAudioProcessor* proc = nullptr;
    IEditController* ctrl = nullptr;
    IMidiMapping* midi = nullptr;

    void create(IPluginFactory* factory, PClassInfo info) {
        TUID comp_iid = INLINE_UID(0xE831FF31, 0xF2D54301, 0x928EBBEE, 0x25697802);
        TUID proc_iid = INLINE_UID(0x42043F99, 0xB7DA453C, 0xA569E79D, 0x9AAEC33D);
        TUID ctrl_iid = INLINE_UID(0xDCD7BBE3, 0x7742448D, 0xA874AACC, 0x979C759E);
        TUID midi_iid = INLINE_UID(0xDF0FF9F7, 0x49B74669, 0xB63AB732, 0x7ADBF5E5);
        void* obj = nullptr;
        check(factory->createInstance(reinterpret_cast<char*>(info.cid), reinterpret_cast<char*>(comp_iid), &obj) == kResultOk && obj, "createInstance failed");
        comp = static_cast<IComponent*>(obj);
        obj = nullptr; check(comp->queryInterface(proc_iid, &obj) == kResultOk && obj, "QI IAudioProcessor failed");
        proc = static_cast<IAudioProcessor*>(obj);
        obj = nullptr; check(comp->queryInterface(ctrl_iid, &obj) == kResultOk && obj, "QI IEditController failed");
        ctrl = static_cast<IEditController*>(obj);
        obj = nullptr; check(comp->queryInterface(midi_iid, &obj) == kResultOk && obj, "QI IMidiMapping failed");
        midi = static_cast<IMidiMapping*>(obj);
        check(comp->initialize(nullptr) == kResultOk, "initialize failed");
    }

    void pump(double sr, const std::vector<int>& block_sizes, int total_blocks) {
        int max_blk = 512;
        for (int b : block_sizes) if (b > max_blk) max_blk = b;
        ProcessSetup setup{0, 0, max_blk, sr};
        check(proc->setupProcessing(setup) == kResultOk, "setupProcessing failed");
        check(comp->setActive(true) == kResultOk, "setActive(true) failed");
        check(proc->setProcessing(true) == kResultOk, "setProcessing(true) failed");

        std::vector<float> inL(max_blk), inR(max_blk), outL(max_blk), outR(max_blk);
        float* inCh[2] = {inL.data(), inR.data()};
        float* outCh[2] = {outL.data(), outR.data()};
        AudioBusBuffers inBus{2, 0}; inBus.channelBuffers32 = inCh;
        AudioBusBuffers outBus{2, 0}; outBus.channelBuffers32 = outCh;
        SingleEventList events;

        uint32_t cc74_id = 0, cc71_id = 0, cc64_id = 0;
        check(midi->getMidiControllerAssignment(0, 0, 74, cc74_id) == kResultOk, "CC74 map failed");
        check(midi->getMidiControllerAssignment(0, 0, 71, cc71_id) == kResultOk, "CC71 map failed");
        check(midi->getMidiControllerAssignment(0, 0, 64, cc64_id) == kResultOk, "CC64 map failed");

        for (int blk = 0; blk < total_blocks; ++blk) {
            int ns = block_sizes[blk % block_sizes.size()];
            for (int i = 0; i < ns; ++i) {
                float s = 0.25f * std::sinf(0.04f * (float)(blk * 256 + i));
                inL[i] = s; inR[i] = s;
                outL[i] = 0.0f; outR[i] = 0.0f;
            }
            if (blk == 10) ctrl->setParamNormalized(cc74_id, 0.75);
            if (blk == 15) ctrl->setParamNormalized(cc71_id, 0.50);
            if (blk == 25) ctrl->setParamNormalized(cc64_id, 1.0);
            if (blk == 55) ctrl->setParamNormalized(cc64_id, 0.0);

            events.active = false;
            if (blk == 12) {
                events.active = true; events.ev.type = 0;
                events.ev.noteOn.channel = 0; events.ev.noteOn.pitch = 60; events.ev.noteOn.velocity = 0.9f;
            } else if (blk == 20) {
                events.active = true; events.ev.type = 0;
                events.ev.noteOn.channel = 1; events.ev.noteOn.pitch = 64; events.ev.noteOn.velocity = 0.8f;
            } else if (blk == 45) {
                events.active = true; events.ev.type = 1;
                events.ev.noteOff.channel = 0; events.ev.noteOff.pitch = 60; events.ev.noteOff.velocity = 0.0f;
            } else if (blk == 50) {
                events.active = true; events.ev.type = 1;
                events.ev.noteOff.channel = 1; events.ev.noteOff.pitch = 64; events.ev.noteOff.velocity = 0.0f;
            }

            ProcessData pd{};
            pd.numSamples = ns;
            pd.numInputs = 1; pd.inputs = &inBus;
            pd.numOutputs = 1; pd.outputs = &outBus;
            pd.inputEvents = &events;
            check(proc->process(pd) == kResultOk, "process failed");
            for (int i = 0; i < ns; ++i) {
                check(std::isfinite(outL[i]) && std::isfinite(outR[i]), "Non-finite PCM");
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(10));
        }
        check(proc->setProcessing(false) == kResultOk, "setProcessing(false) failed");
    }

    size_t roundtrip_state() {
        MemStream st;
        check(comp->getState(&st) == kResultOk && !st.data.empty(), "getState failed");
        st.pos = 0;
        check(comp->setState(&st) == kResultOk, "setState failed");
        return st.data.size();
    }

    void destroy() {
        if (comp) { comp->setActive(false); comp->terminate(); }
        if (midi) midi->release();
        if (ctrl) ctrl->release();
        if (proc) proc->release();
        if (comp) comp->release();
        comp = nullptr; proc = nullptr; ctrl = nullptr; midi = nullptr;
    }
};

int wmain(int argc, wchar_t** argv) {
    try {
        check(argc == 6, "Usage: vst3_journey_host DLL ROOT STATE_ROOT SYSTEM_DISK MODE");
        std::filesystem::path dll_path = argv[1];
        std::filesystem::path root = argv[2];
        std::filesystem::path state_root = argv[3];
        std::filesystem::path sys_disk = argv[4];
        std::wstring mode = argv[5];
        std::filesystem::path boot_rom = root / L"roms" / L"BOOT" / L"Roland_S-760_v1.11.BIN";

        _wputenv_s(L"S760_NATIVE_ROOT", root.c_str());
        _wputenv_s(L"S760_NATIVE_STATE_ROOT", state_root.c_str());
        _wputenv_s(L"S760_BOOT_ROM", boot_rom.c_str());
        _wputenv_s(L"S760_SYSTEM_DISK", sys_disk.c_str());

        HMODULE mod = LoadLibraryW(dll_path.c_str());
        check(mod != nullptr, "LoadLibraryW failed");
        auto get_factory = reinterpret_cast<IPluginFactory*(*)()>(GetProcAddress(mod, "GetPluginFactory"));
        check(get_factory != nullptr, "Missing GetPluginFactory");
        IPluginFactory* factory = get_factory();
        check(factory != nullptr && factory->countClasses() >= 1, "No classes");
        PClassInfo info{};
        check(factory->getClassInfo(0, &info) == kResultOk, "getClassInfo failed");

        if (mode == L"session_44k") {
            Vst3Instance a;
            a.create(factory, info);
            check(a.ctrl->getParameterCount() > 0, "No parameters");
            a.pump(44100.0, {512}, 80);
            size_t sz = a.roundtrip_state();
            a.destroy();
            std::cout << "VST3_JOURNEY_OK mode=session_44k state_bytes=" << sz << "\n";
        } else if (mode == L"varblock_48k") {
            Vst3Instance a;
            a.create(factory, info);
            a.pump(48000.0, {128, 256, 512, 192}, 80);
            size_t sz = a.roundtrip_state();
            /* Re-activate and pump after state reload */
            a.pump(48000.0, {256, 512}, 25);
            a.destroy();
            std::cout << "VST3_JOURNEY_OK mode=varblock_48k state_bytes=" << sz << "\n";
        } else if (mode == L"multi_instance") {
            Vst3Instance a, b;
            a.create(factory, info);
            b.create(factory, info);
            a.pump(44100.0, {512}, 40);
            b.pump(48000.0, {256}, 40);
            unsigned dirs = 0;
            for (const auto& e : std::filesystem::directory_iterator(state_root)) {
                if (e.is_directory()) ++dirs;
            }
            check(dirs >= 2, "Expected >= 2 isolated child state directories");
            size_t sza = a.roundtrip_state();
            size_t szb = b.roundtrip_state();
            a.destroy();
            b.destroy();
            std::cout << "VST3_JOURNEY_OK mode=multi_instance dirs=" << dirs << " sza=" << sza << " szb=" << szb << "\n";
        } else if (mode == L"stress_96k_multich") {
            Vst3Instance a;
            a.create(factory, info);
            /* Sweep MIDI CC1/CC7/CC10/CC74/CC71/CC123 across channels 0..7 at 96 kHz */
            for (int16_t ch = 0; ch < 8; ++ch) {
                uint32_t id = 0;
                if (a.midi->getMidiControllerAssignment(0, ch, 7, id) == kResultOk) a.ctrl->setParamNormalized(id, 0.8);
                if (a.midi->getMidiControllerAssignment(0, ch, 10, id) == kResultOk) a.ctrl->setParamNormalized(id, 0.125 * ch);
                if (a.midi->getMidiControllerAssignment(0, ch, 1, id) == kResultOk) a.ctrl->setParamNormalized(id, 0.4);
                if (a.midi->getMidiControllerAssignment(0, ch, 129, id) == kResultOk) a.ctrl->setParamNormalized(id, 0.65); /* Pitch Bend */
            }
            a.pump(96000.0, {64, 128, 256, 512}, 80);
            /* All Notes Off (CC123) on ch 0..7 */
            for (int16_t ch = 0; ch < 8; ++ch) {
                uint32_t id = 0;
                if (a.midi->getMidiControllerAssignment(0, ch, 123, id) == kResultOk) a.ctrl->setParamNormalized(id, 0.0);
            }
            size_t sz = a.roundtrip_state();
            a.destroy();
            std::cout << "VST3_JOURNEY_OK mode=stress_96k_multich state_bytes=" << sz << "\n";
        } else if (mode == L"corrupt_state_recovery") {
            Vst3Instance a;
            a.create(factory, info);
            a.pump(44100.0, {512}, 40);
            MemStream good;
            check(a.comp->getState(&good) == kResultOk && !good.data.empty(), "getState failed");
            /* Feed corrupt/truncated state: must fail gracefully without crashing */
            MemStream bad;
            const char junk[] = "CORRUPT_S760_STATE";
            bad.data.assign(junk, junk + sizeof(junk));
            bad.pos = 0;
            tresult bad_res = a.comp->setState(&bad);
            check(bad_res != kResultOk, "Corrupt state was unexpectedly accepted");
            /* Restore valid state and verify plugin still processes finite PCM */
            good.pos = 0;
            check(a.comp->setState(&good) == kResultOk, "Valid state restore after corrupt rejection failed");
            a.pump(44100.0, {512}, 20);
            a.destroy();
            std::cout << "VST3_JOURNEY_OK mode=corrupt_state_recovery state_bytes=" << good.data.size() << "\n";
        } else {
            throw std::runtime_error("Unknown mode");
        }
        FreeLibrary(mod);
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "VST3_JOURNEY_FAIL: " << ex.what() << "\n";
        return 1;
    }
}
"""


def build_vst3_journey_host(build_dir: Path):
    env = get_msvc_env()
    if env is None or not VST3.is_file():
        pytest.skip("MSVC cl.exe or build/Release/Roland_S760.vst3 not present")
    src = build_dir / "vst3_journey_host.cpp"
    exe = build_dir / "vst3_journey_host.exe"
    src.write_text(VST3_JOURNEY_HOST_CPP, encoding="utf-8")
    res = subprocess.run(
        ["cl", "/nologo", "/std:c++17", "/EHsc", "/O1", f"/I{ROOT / 'core' / 'include'}", str(src), f"/Fe:{exe}"],
        cwd=build_dir, env=env, text=True, capture_output=True,
    )
    assert res.returncode == 0, f"VST3 journey host build failed:\n{res.stdout}\n{res.stderr}"
    return exe, env


def run_vst3_journey(exe: Path, env: dict, tmp_path: Path, os_key: str, img_path: Path, mode: str):
    if not (ROM.is_file() and img_path.is_file()):
        pytest.skip(f"Missing Boot ROM or {img_path}")
    state_root = tmp_path / f"vst3_{os_key}_{mode}"
    state_root.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(
        [str(exe), str(VST3), str(ROOT), str(state_root), str(img_path), mode],
        cwd=tmp_path, env=env, text=True, capture_output=True, timeout=120,
    )
    assert res.returncode == 0, f"{os_key}/{mode} VST3 E2E failed:\n{res.stdout}\n{res.stderr}"
    assert "VST3_JOURNEY_OK" in res.stdout, f"Unexpected stdout: {res.stdout}"


def run_mame_lua_journey(
    tmp_path: Path,
    name: str,
    img_path: Path,
    lua_script: str,
    str_seconds: int = 45,
    extra_env: dict | None = None,
    bluescsi_img: Path | None = None,
) -> dict:
    if not (MAME.is_file() and ROM.is_file() and img_path.is_file()):
        pytest.skip(f"Missing MAME, Boot ROM, or {img_path}")
    work = tmp_path / name
    if work.exists():
        shutil.rmtree(work)
    (work / "roms" / "s760").mkdir(parents=True)
    (work / "nvram").mkdir()
    (work / "cfg").mkdir()
    shutil.copyfile(img_path, work / "roms" / "s760" / "s760224.img")
    (work / "journey.lua").write_text(lua_script, encoding="utf-8")

    env = dict(os.environ)
    env.update({
        "S760_ROM_BOOT": str(ROM),
        "S760_FLOPPY": str(work / "roms" / "s760" / "s760224.img"),
        "S760_SAMPLE_FLOPPY": str(SAMPLE_CLAV if SAMPLE_CLAV.is_file() else work / "roms/s760/s760224.img"),
        "S760_POINTING_DEVICE": "mouse",
        "S760_NATIVE_VALUE_ENCODER": "1",
    })
    if bluescsi_img and bluescsi_img.is_file():
        bs = work / "bluescsi" / "HD10"
        bs.mkdir(parents=True)
        shutil.copyfile(bluescsi_img, bs / "01_CLAV_D6.IMG")
        if SAMPLE_ACOUSTIC.is_file():
            shutil.copyfile(SAMPLE_ACOUSTIC, bs / "02_ACOUSTIC.IMG")
        env["S760_TOOLBOX_IMAGE_ROOT"] = str(work / "bluescsi")
        env["S760_COLLECTIONS_TEST_PROFILE"] = "1"
    if extra_env:
        env.update(extra_env)

    cmd = [
        str(MAME), "s760",
        "-rompath", str(work / "roms"),
        "-nvram_directory", str(work / "nvram"),
        "-cfg_directory", str(work / "cfg"),
        "-video", "none", "-sound", "none", "-samplerate", "44100",
        "-skip_gameinfo", "-nothrottle", "-autoboot_delay", "0",
        "-autoboot_script", str(work / "journey.lua"),
        "-str", str(str_seconds),
    ]
    result = subprocess.run(cmd, cwd=work, env=env, text=True, capture_output=True, timeout=180)
    jp = work / "journey.json"
    assert result.returncode == 0 and jp.is_file(), (
        f"{name}: MAME exited with code {result.returncode}; journey.json present: {jp.is_file()}\n"
        f"{result.stdout[-3000:]}{result.stderr[-3000:]}"
    )
    return json.loads(jp.read_text(encoding="utf-8"))
