# Version 2 project workflow

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

Run `python -m compiler.s760_project COMMAND project.json -o OUTPUT` from the
repository root. The installed SDK workflow is separately gated by task 23.
This driver uses the identified compiler configured in `llvm/prototype-tools.json`.

```json
{
  "schema_version": 2,
  "target_id": "roland-s760-s80c196kb-v1",
  "abi_id": "s760-abi-v1",
  "sources": [
    {"language": "assembly", "path": "startup.asm"},
    {"language": "c", "path": "main.c"},
    {"language": "c++", "path": "device.cpp"},
    {"language": "object", "path": "runtime.s76o"}
  ],
  "includes": ["include"],
  "defines": ["DISPLAY=1"],
  "optimization": "O2",
  "libraries": ["support.s76a"],
  "memory_budgets": {"initialized": 49152, "zero_fill": 4096},
  "qualification": {"gates": ["driver"], "level": "native"},
  "layout": {"profile": "ic15-loaded-disk", "target": "os_disk", "entry": "entry"}
}
```

The abbreviated layout above must be completed with the project's contexts,
section placements, reservations and entry context. The existing native layout
contract remains authoritative; the driver does not invent a memory layout or
silently supply startup and runtime code. `ic15-rom` and explicitly
selected legacy layouts use the same layout validation as the existing builder.
Include paths, sources and libraries resolve relative to the project document.
Defines apply to C/C++; assembly uses its own `.equ` and conditional syntax.
Supported optimization modes are O0, O1, O2 and Os.

Commands:

- `preprocess`: expand C/C++ includes/defines and assembly includes/macros.
- `compile` / `assemble`: produce objects for the selected language groups.
- `archive`: produce the selected objects and a deterministic S76A library.
- `link`: resolve objects/libraries, check budgets, and emit maps.
- `build`: link and emit the exact disk or ROM container.
- `map`: verify the selected artifact set and print its human-readable map.
- `disassemble`: verify the set and decode its code sections through pypcode.
- `trace --trace trace.json`: verify and decode native observations.
- `qualify --records records.json`: evaluate identity-bound qualification
  records, using the project's gate/capability selection. Missing evidence
  returns an incomplete/nonzero result; it does not run or fabricate tests.
- `migrate`: convert an old layout/project to a new JSON document named by `-o`.
  Legacy source discovery, archives and include paths are preserved. Inspect
  entry selection before building. Migration never
  overwrites an existing document or implicitly changes a legacy board profile.

Compilation preserves original frontend diagnostics and nonzero failures.
Private `s760-project-*` work directories retain diagnostic logs. Actual resolved
C/C++ header and assembly include dependencies contribute to input identities,
including empty assembly includes; generated outputs are not source inputs. Binary tool,
sysroot, ABI and Python implementation hashes accompany the selected build.

## Reading build outputs

OUTPUT is a dedicated directory, not an image filename. Read `current.json`
once, then use `generations/<generation>/` for every artifact from that build.
The generation is the SHA-256 of `manifest.json`, which identifies every file.
`compiler.s760_artifacts.current` verifies the complete inventory and hashes.
The image, objects/archive, source map and link maps are staged before this
single atomic pointer replacement. Failed publication retains the previous
pointer; previous generations remain available. Do not edit generation files.
An interruption can leave an unselected generation, which is not a current build.
Concurrent consumers must keep the generation they originally selected.

The old `s760_os_build.build_os` API still writes separate compatibility files;
its publication limitation is tracked as BUG-255. Use this generation workflow
when consistent multi-file publication is required.

## Trace input

```json
{
  "generation": "SHA256_FROM_CURRENT_JSON",
  "image_sha256": "SHA256_FROM_MANIFEST",
  "samples": [{"pc": 32768, "fetch": [0, 16, 64, 0],
               "event": "fault", "registers": {"24": 6140, "110": 6144}}]
}
```

Fetch selectors must be observed at each sampled PC. The decoder rejects
unmapped/ambiguous PCs and mismatched identities. It returns source attribution,
symbol, physical address and CFI rules active at that PC. Before the first line
marker it explicitly reports prologue attribution within the matching frame.
Optional decimal-keyed ABI register values yield the canonical frame address.
It does not invent caller frames, missing memory, or selector state: capture
each caller/IRQ frame with its own PC and selectors. Native fixture observers
exercise C/C++ entry, exception, fault and interrupt decoding. Physical hardware
qualification remains separate.
