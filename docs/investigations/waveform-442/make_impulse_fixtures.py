"""Build isolated-impulse floppy images for the original-OS waveform experiment.

Run from any directory: python docs/investigations/waveform-442/make_impulse_fixtures.py
The preserved Roland template and system image are never modified.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "temp/work/waveform-442"
POSITIONS = (53, 411, 977, 1501, 2089, 2737, 3359, 3907)


def make_spec(level):
    wave = [0] * 4096
    for i, position in enumerate(POSITIONS):
        wave[position] = level if i % 2 == 0 else -level
    return {
        "volume_name": "PEAK TEST" if level == 28000 else "QUIET PEAK",
        "performance_name": "PEAK TEST" if level == 28000 else "QUIET PEAK",
        "patches": [{"name": "IMPULSES", "partial": 0}],
        "partials": [{"name": "IMPULSES", "tvf_mode": "bypass"}],
        "samples": [{
            "name": "IMPULSES" if level == 28000 else "QUIET IMPULSE",
            "root_key": 60,
            "sample_points": {"start": 0, "loop_start": 0, "loop_end": 4095,
                              "release_start": 4096, "release_end": 4607},
            "sample_rate": 44100,
            "loop_mode": "one_shot",
            "pcm": {"samples": wave},
        }],
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for level, filename in ((28000, "IMPULSES.IMG"), (1000, "QUIETIMP.IMG")):
        spec_path = OUT / f"impulse-{level}-spec.json"
        spec_path.write_text(json.dumps(make_spec(level)), encoding="utf-8")
        subprocess.run([sys.executable, str(ROOT / "scripts/build_sample_disk.py"),
                        "--spec", str(spec_path), "--out", str(OUT / filename)],
                       check=True, cwd=ROOT)


if __name__ == "__main__":
    main()
