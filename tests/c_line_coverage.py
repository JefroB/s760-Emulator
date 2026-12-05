"""Lightweight C11 source-level line coverage instrumentation for MSVC cl.exe tests.
Instruments temporary copies of C source files (never modifying originals) with
COV_HIT(file_id, line_no) probes, compiles via MSVC cl.exe, and parses exact per-file
line coverage reports.
"""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

COV_HEADER = r"""#ifndef S760_COV_RT_H
#define S760_COV_RT_H
#include <stdint.h>
void s760_cov_hit(int fid, int line);
void s760_cov_dump(const char *path);
#define COV_HIT(f, l) s760_cov_hit((f), (l))
#endif
"""


def get_msvc_env():
    cl = shutil.which("cl")
    if not cl:
        return None
    setup = Path(cl).parents[7] / "Common7/Tools/VsDevCmd.bat"
    init = subprocess.run(
        f'cmd /d /c call "{setup}" -no_logo -arch=x64 >nul && set',
        text=True, capture_output=True, check=True,
    )
    return dict(
        line.split("=", 1)
        for line in init.stdout.splitlines()
        if "=" in line and not line.startswith("=")
    )


def instrument_c_file(src_path: Path, dst_path: Path, fid: int) -> list[int]:
    """Insert COV_HIT(fid, lineno) before safe standalone statements inside function bodies."""
    raw = src_path.read_text(encoding="utf-8")
    lines = raw.splitlines()
    out = ['#include "s760_cov_rt.h"']
    exec_lines: list[int] = []

    brace_depth = 0
    in_block_comment = False
    prev_ended_stmt = True
    prev_line_ctrl_no_brace = False
    in_struct_or_init = 0

    for idx, line in enumerate(lines, start=1):
        s = line.strip()
        # Strip inline block comments for heuristic analysis
        clean = s
        if in_block_comment:
            if "*/" in clean:
                in_block_comment = False
                clean = clean.split("*/", 1)[1].strip()
            else:
                out.append(line)
                continue
        if "/*" in clean:
            before, after = clean.split("/*", 1)
            if "*/" in after:
                clean = (before + " " + after.split("*/", 1)[1]).strip()
            else:
                in_block_comment = True
                clean = before.strip()
        if "//" in clean:
            clean = clean.split("//", 1)[0].strip()

        can_probe = False
        if (
            brace_depth >= 1
            and in_struct_or_init == 0
            and prev_ended_stmt
            and not prev_line_ctrl_no_brace
            and clean
            and not clean.startswith(("#", "{", "}", "else", "case ", "default:", "typedef ", "static ", "const ", "enum ", "struct ", "union "))
            and not re.match(r"^[A-Za-z_]\w*\s*:$", clean)  # label:
        ):
            # Only probe lines that look like executable statements (not pure declarations with = {)
            is_decl = bool(re.match(
                r"^(?:unsigned|signed|int|char|short|long|void|uint\d+_t|int\d+_t|size_t|os_\w+|s760_\w+|fx_\w+)\b",
                clean,
            ))
            if not is_decl:
                can_probe = True

        if can_probe:
            exec_lines.append(idx)
            indent = line[: len(line) - len(line.lstrip())]
            out.append(f"{indent}COV_HIT({fid}, {idx}); {line.lstrip()}")
        else:
            out.append(line)

        # Update brace/init tracking
        if re.search(r"=\s*\{\s*$", clean) or re.match(r"^(?:static\s+)?(?:const\s+)?(?:struct|enum|union)\b.*\{\s*$", clean):
            in_struct_or_init += 1
        opens = clean.count("{")
        closes = clean.count("}")
        if in_struct_or_init > 0:
            in_struct_or_init = max(0, in_struct_or_init + opens - closes - (1 if re.search(r"=\s*\{\s*$", clean) or re.match(r"^(?:static\s+)?(?:const\s+)?(?:struct|enum|union)\b.*\{\s*$", clean) else 0))
            if clean.endswith("};"):
                in_struct_or_init = 0
        brace_depth = max(0, brace_depth + opens - closes)

        if clean:
            prev_ended_stmt = clean.endswith((";", "{", "}")) or clean.startswith("#")
            prev_line_ctrl_no_brace = bool(
                re.match(r"^(?:if|else\s+if|for|while|switch)\s*\(.*\)\s*$", clean)
                or clean == "else"
            )

    dst_path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return exec_lines


def write_cov_runtime(dst_dir: Path, file_meta: list[tuple[str, list[int]]]) -> Path:
    (dst_dir / "s760_cov_rt.h").write_text(COV_HEADER, encoding="utf-8")
    max_lines = max((max(ls) if ls else 1) for _, ls in file_meta) + 2
    nfiles = len(file_meta)
    names_c = ", ".join(f'"{name}"' for name, _ in file_meta)
    rt = f"""#include "s760_cov_rt.h"
#include <stdio.h>
static uint8_t g_cov_hits[{nfiles}][{max_lines}];
static const char *g_cov_names[{nfiles}] = {{{names_c}}};
void s760_cov_hit(int fid, int line) {{
    if (fid >= 0 && fid < {nfiles} && line >= 0 && line < {max_lines}) g_cov_hits[fid][line] = 1U;
}}
void s760_cov_dump(const char *path) {{
    FILE *f = fopen(path, "w");
    if (!f) return;
    fprintf(f, "{{\\n");
    for (int i = 0; i < {nfiles}; ++i) {{
        fprintf(f, "  \\"%s\\": [", g_cov_names[i]);
        int first = 1;
        for (int l = 0; l < {max_lines}; ++l) {{
            if (g_cov_hits[i][l]) {{
                if (!first) fprintf(f, ",");
                fprintf(f, "%d", l);
                first = 0;
            }}
        }}
        fprintf(f, "]%s\\n", (i + 1 < {nfiles}) ? "," : "");
    }}
    fprintf(f, "}}\\n");
    fclose(f);
}}
"""
    rt_path = dst_dir / "s760_cov_rt.c"
    rt_path.write_text(rt, encoding="utf-8")
    return rt_path


def run_instrumented_suite(
    tmp_path: Path,
    target_files: list[Path],
    extra_srcs: list[Path],
    harness_c: str,
    include_dirs: list[Path],
    defines: list[str] | None = None,
) -> dict[str, dict]:
    env = get_msvc_env()
    if env is None:
        raise RuntimeError("MSVC cl.exe not found")

    cov_dir = tmp_path / "cov_src"
    cov_dir.mkdir(parents=True, exist_ok=True)
    inc_s760 = tmp_path / "inc" / "s760"
    inc_s760.mkdir(parents=True, exist_ok=True)
    for h in (ROOT / "compiler/sysroot/include/s760").glob("*.h"):
        shutil.copyfile(h, inc_s760 / h.name)

    file_meta: list[tuple[str, list[int]]] = []
    inst_srcs: list[Path] = []
    for fid, src in enumerate(target_files):
        dst = cov_dir / src.name
        exec_lines = instrument_c_file(src, dst, fid)
        file_meta.append((src.name, exec_lines))
        inst_srcs.append(dst)

    rt_c = write_cov_runtime(cov_dir, file_meta)
    harness = cov_dir / "unit_harness.c"
    harness.write_text(harness_c, encoding="utf-8")
    exe = tmp_path / "unit_cov.exe"
    cov_json = tmp_path / "cov.json"

    cmd = ["cl", "/nologo", "/std:c11", "/W2", "/O1", f"/I{cov_dir}", f"/I{tmp_path / 'inc'}"]
    for inc in include_dirs:
        cmd.append(f"/I{inc}")
    for d in (defines or []):
        cmd.append(f"/D{d}")
    cmd.extend([str(harness), str(rt_c)] + [str(p) for p in inst_srcs] + [str(p) for p in extra_srcs])
    cmd.append(f"/Fe:{exe}")

    res = subprocess.run(cmd, cwd=tmp_path, env=env, text=True, capture_output=True)
    if res.returncode != 0:
        raise AssertionError(f"cl.exe compile failed:\n{res.stdout}\n{res.stderr}")

    run = subprocess.run([str(exe), str(cov_json)], cwd=tmp_path, env=env, text=True, capture_output=True, timeout=60)
    if run.returncode != 0:
        raise AssertionError(f"unit_cov.exe failed (rc={run.returncode}):\n{run.stdout}\n{run.stderr}")

    raw_hits = json.loads(cov_json.read_text(encoding="utf-8"))
    report = {}
    for name, exec_lines in file_meta:
        hit_set = set(raw_hits.get(name, []))
        covered = sorted(l for l in exec_lines if l in hit_set)
        missed = sorted(l for l in exec_lines if l not in hit_set)
        pct = (100.0 * len(covered) / len(exec_lines)) if exec_lines else 100.0
        report[name] = {
            "total": len(exec_lines),
            "covered": len(covered),
            "missed": missed,
            "pct": round(pct, 1),
        }
    return report
