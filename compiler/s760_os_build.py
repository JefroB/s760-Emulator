#!/usr/bin/env python3
"""S-760 project parsing, separate linking, exact-size images and CLI.

Native profiles validate the audited selector/loader/ownership model. The default
legacy-flat-preload profile preserves old project and export reconstruction APIs;
its runtime+2780 relation is not the native board map. Original firmware inputs
are immutable. Images and source-aware human/JSON maps publish after validation.
"""

from __future__ import annotations

# Resolve repository packages for direct file invocation as well as python -m.
if not __package__:
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))


import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# Linker data models (single source of truth for the placement shape). The parse
# here is independent of the linker, but importing keeps the attribute contract
# visible and lets callers pass a LayoutSpec straight into Linker.link. Follow
# the project import-fallback convention (script vs. package import).
from compiler.mcs96_linker import (  # noqa: F401  (used by tasks 6.2/6.3)
    RESIDENT_TO_FILE_DELTA,
    RESIDENT_WINDOW,
    LinkError,
    Linker,
    LocatedImage,
    PlacedSection,
    build_map_text,
    build_map_json,
)
from compiler.mcs96_assembler import (  # noqa: F401  (orchestration, task 6.3)
    Assembler,
    ObjectModule,
)


# =============================================================================
# Constants (Requirements 7.1, 7.2, 8.1, 8.7)
# =============================================================================
# The two valid build targets and their exact container sizes.
TARGET_OS_DISK = "os_disk"
TARGET_IC15_ROM = "ic15_rom"
VALID_TARGETS = (TARGET_OS_DISK, TARGET_IC15_ROM)

# Size-exact container sizes keyed by target (Req 7.1 / 7.2).
OS_DISK_SIZE = 0x168000       # 1,474,560 bytes (2880 x 512 sectors)
IC15_ROM_SIZE = 0x8000        # 32,768 bytes (AM27C256)
TARGET_IMAGE_SIZE = {
    TARGET_OS_DISK: OS_DISK_SIZE,
    TARGET_IC15_ROM: IC15_ROM_SIZE,
}

# A section-count cap keeps a malformed project from declaring an unbounded list
# (Requirement 8.1: "a section list of zero to 256 sections").
MAX_SECTIONS = 256
MAX_NATIVE_SECTIONS = 4096 # C++ RTTI/template objects require many small sections.

# Recognized section kinds (design Section.kind domain).
VALID_SECTION_KINDS = ("code", "data", "fill", "reserved", "header")

# Recognized checksum algorithms (ChecksumSpec.algorithm domain). The default
# mirrors the RE plan's loader-checksum milestone (M2); more can be added as the
# loader checksum is decoded. Kept permissive but closed so an unknown algorithm
# is a named validation error rather than a silent emit-time surprise.
VALID_CHECKSUM_ALGORITHMS = ("sum8", "sum16_le", "sum16_be", "xor8")


# =============================================================================
# Errors
# =============================================================================
class LayoutValidationError(Exception):
    """Raised when a ``project.json`` fails to parse into a valid LayoutSpec.

    Covers schema failures (Req 8.2), an unreadable/malformed JSON file
    (Req 8.3), and an invalid ``target`` (Req 8.7). The message ALWAYS names the
    failing field (or the unreadable/malformed file) so the author can locate the
    problem, and the Project_Builder writes NO output when this is raised.
    """

    def __init__(self, message: str, *, field: str | None = None) -> None:
        self.field = field
        super().__init__(message)


# =============================================================================
# Data models (design.md Data Models; attribute names match the linker)
# =============================================================================
@dataclass
class ChecksumSpec:
    """A loader checksum: the span to checksum over + where to store the result.

    Fields (design "ChecksumSpec | None"):
      * ``start`` / ``end`` - inclusive-start, exclusive-end FILE offsets of the
        span the checksum is computed over.
      * ``store_offset`` - FILE offset at which the computed value is written.
      * ``algorithm`` - one of :data:`VALID_CHECKSUM_ALGORITHMS`.

    The emitter (task 6.2) consumes this to compute/write the checksum over the
    declared span (Requirement 7.9). Parsing/validating the fields here keeps the
    emitter free of schema concerns.
    """

    start: int
    end: int
    store_offset: int
    algorithm: str = "sum16_le"


@dataclass
class Section:
    """One layout section (design ``Section``; linker ``PlacementSection`` shape).

    Attribute names are deliberately identical to the linker's
    :class:`~mcs96_linker.PlacementSection` so a parsed :class:`LayoutSpec` can be
    passed straight into ``Linker.link``:

      * ``name`` - unique section name.
      * ``kind`` - one of :data:`VALID_SECTION_KINDS`
        (``code``/``data``/``fill``/``reserved``/``header``).
      * ``runtime_addr`` - absolute runtime base (e.g. ``0x2080``); ``None`` means
        "no placement declaration" (the linker names it per Req 6.2; valid for a
        ``header`` span the emitter composes by ``file_offset``).
      * ``bank`` - ``0`` = resident; ``>0`` = overlay/banked window id.
      * ``file_offset`` - explicit physical placement; else derived.
      * ``fill_byte`` - fill value for ``fill``/``reserved`` spans (``0x00-0xFF``).
      * ``max_size`` - hard byte cap enforced by the linker (Req 6.7).
      * ``size`` - byte length of a composed ``fill``/``reserved``/``header``
        span (Req 7.5). ``None`` means "run to the end of the image" (used by a
        trailing free-fill span such as the example project's ``.freefill``).
        Ignored for ``code``/``data`` sections (their length is their bytes).
      * ``header_bytes`` - literal bytes a ``header`` (or any composed) span
        writes at ``file_offset`` + the byte's index (Req 7.5): the
        volume/boot banner. ``None`` means the span carries no literal bytes
        (a pure fill/reserved span).
    """

    name: str
    kind: str = "code"
    runtime_addr: int | None = None
    bank: int = 0
    file_offset: int | None = None
    fill_byte: int | None = None
    max_size: int | None = None
    size: int | None = None
    header_bytes: bytes | None = None
    bank_context: str | None = None
    physical_addr: int | None = None
    selector: int | None = None
    callable_entry: bool = False
    load_addr: int | None = None


@dataclass
class LayoutSpec:
    """The parsed, validated ``project.json`` layout (design ``LayoutSpec``).

    Exposes the exact attribute names ``Linker.link`` duck-types so an instance
    is accepted straight by the linker:

      * ``target`` - ``'os_disk'`` | ``'ic15_rom'`` (Req 8.7).
      * ``image_size`` - ``0x168000`` (disk) or ``0x8000`` (rom), size-exact.
      * ``resident_window`` - ``(start, end)`` inclusive runtime range.
      * ``runtime_to_file_delta`` - ``0x2780`` for the resident window.
      * ``sections`` - ``list[Section]`` (0..256).
      * ``windows`` - bank id -> ``(start, end)`` runtime window; bank 0 defaults
        to ``resident_window`` (the linker fills this in when absent).
      * ``checksum`` - optional :class:`ChecksumSpec`.

    ``project_dir`` carries the directory the project was loaded from (for the
    orchestrator to resolve ``src``/``include`` paths in task 6.3); it is not part
    of the linker contract.
    """

    target: str
    image_size: int
    resident_window: tuple[int, int]
    runtime_to_file_delta: int
    sections: list[Section] = field(default_factory=list)
    windows: dict[int, tuple[int, int]] = field(default_factory=dict)
    checksum: ChecksumSpec | None = None
    project_dir: Path | None = None
    profile: str = 'legacy-flat-preload'
    contexts: dict = field(default_factory=dict)
    reservations: list = field(default_factory=list)
    entry: str | None = None
    entry_context: str | None = None


# =============================================================================
# Parse + validate (task 6.1; Requirements 8.1, 8.2, 8.3, 8.7)
# =============================================================================
def _require(condition: bool, message: str, *, field: str) -> None:
    """Raise :class:`LayoutValidationError` (naming ``field``) unless ``condition``."""
    if not condition:
        raise LayoutValidationError(message, field=field)


def _as_int(value: Any, *, field: str) -> int:
    """Coerce a JSON value to an int, accepting ``0x``-prefixed strings.

    ``project.json`` may spell addresses either as JSON numbers (``8320``) or as
    hex strings (``"0x2080"``) for readability. Booleans are rejected (``bool`` is
    an ``int`` subclass in Python but is never a valid address/size).
    """
    if isinstance(value, bool):
        raise LayoutValidationError(
            f"field '{field}' must be an integer, got a boolean", field=field
        )
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        try:
            return int(text, 0)  # honors 0x / 0o / 0b prefixes, else base 10
        except ValueError as exc:
            raise LayoutValidationError(
                f"field '{field}' is not a valid integer: {value!r}", field=field
            ) from exc
    raise LayoutValidationError(
        f"field '{field}' must be an integer or integer string, got "
        f"{type(value).__name__}",
        field=field,
    )


def _as_window(value: Any, *, field: str) -> tuple[int, int]:
    """Coerce a ``[start, end]`` pair into an ``(int, int)`` runtime window."""
    _require(
        isinstance(value, (list, tuple)) and len(value) == 2,
        f"field '{field}' must be a two-element [start, end] array",
        field=field,
    )
    start = _as_int(value[0], field=f"{field}[0]")
    end = _as_int(value[1], field=f"{field}[1]")
    _require(
        start <= end,
        f"field '{field}' start 0x{start:X} must be <= end 0x{end:X}",
        field=field,
    )
    return (start, end)


def _parse_section(raw: Any, index: int) -> Section:
    """Parse and validate one section object, naming ``sections[index].<field>``."""
    prefix = f"sections[{index}]"
    _require(
        isinstance(raw, dict),
        f"field '{prefix}' must be an object, got {type(raw).__name__}",
        field=prefix,
    )

    name = raw.get("name")
    _require(
        isinstance(name, str) and name != "",
        f"field '{prefix}.name' must be a non-empty string",
        field=f"{prefix}.name",
    )

    kind = raw.get("kind", "code")
    _require(
        kind in VALID_SECTION_KINDS,
        f"field '{prefix}.kind' must be one of {VALID_SECTION_KINDS}, got "
        f"{kind!r}",
        field=f"{prefix}.kind",
    )

    runtime_addr = raw.get("runtime_addr")
    if runtime_addr is not None:
        runtime_addr = _as_int(runtime_addr, field=f"{prefix}.runtime_addr")
        _require(
            0x0000 <= runtime_addr <= 0xFFFF,
            f"field '{prefix}.runtime_addr' 0x{runtime_addr:X} is outside the "
            f"16-bit runtime range 0x0000..0xFFFF",
            field=f"{prefix}.runtime_addr",
        )

    bank = raw.get("bank", 0)
    bank = _as_int(bank, field=f"{prefix}.bank")
    _require(
        bank >= 0,
        f"field '{prefix}.bank' must be >= 0, got {bank}",
        field=f"{prefix}.bank",
    )

    file_offset = raw.get("file_offset")
    if file_offset is not None:
        file_offset = _as_int(file_offset, field=f"{prefix}.file_offset")
        _require(
            file_offset >= 0,
            f"field '{prefix}.file_offset' must be >= 0, got {file_offset}",
            field=f"{prefix}.file_offset",
        )

    fill_byte = raw.get("fill_byte")
    if fill_byte is not None:
        fill_byte = _as_int(fill_byte, field=f"{prefix}.fill_byte")
        _require(
            0x00 <= fill_byte <= 0xFF,
            f"field '{prefix}.fill_byte' 0x{fill_byte:X} must be a byte "
            f"(0x00..0xFF)",
            field=f"{prefix}.fill_byte",
        )

    max_size = raw.get("max_size")
    if max_size is not None:
        max_size = _as_int(max_size, field=f"{prefix}.max_size")
        _require(
            max_size >= 0,
            f"field '{prefix}.max_size' must be >= 0, got {max_size}",
            field=f"{prefix}.max_size",
        )

    size = raw.get("size")
    if size is not None:
        size = _as_int(size, field=f"{prefix}.size")
        _require(
            size >= 0,
            f"field '{prefix}.size' must be >= 0, got {size}",
            field=f"{prefix}.size",
        )

    header_bytes = raw.get("header_bytes")
    if header_bytes is not None:
        header_bytes = _parse_header_bytes(header_bytes, field=f"{prefix}.header_bytes")

    context=raw.get('bank_context')
    _require(context is None or isinstance(context,str) and bool(context),f"field '{prefix}.bank_context' must be a nonempty string",field=f'{prefix}.bank_context')
    address_fields={}
    for key,limit in [('physical_addr',0xffffffff),('selector',0xffff),('load_addr',0xffffffff)]:
        value=raw.get(key)
        if value is not None:
            value=_as_int(value,field=f'{prefix}.{key}')
            _require(0<=value<=limit,f"field '{prefix}.{key}' is outside 0..{limit}",field=f'{prefix}.{key}')
        address_fields[key]=value
    callable_entry=raw.get('callable_entry',False)
    _require(type(callable_entry) is bool,f"field '{prefix}.callable_entry' must be boolean",field=f'{prefix}.callable_entry')

    return Section(
        name=name,
        kind=kind,
        runtime_addr=runtime_addr,
        bank=bank,
        file_offset=file_offset,
        fill_byte=fill_byte,
        max_size=max_size,
        size=size,
        header_bytes=header_bytes,
        bank_context=context,callable_entry=callable_entry,**address_fields,
    )


def _parse_header_bytes(value: Any, *, field: str) -> bytes:
    """Coerce a JSON ``header_bytes`` declaration into a ``bytes`` object.

    Accepts two spellings for readability in ``project.json``:
      * a list/array of byte integers (each ``0x00..0xFF``), e.g.
        ``[83, 55, 55, 48]``; or
      * a hex string, e.g. ``"53373730"`` or ``"53 37 37 30"`` (whitespace is
        ignored). An odd number of hex digits, a non-byte list element, or a
        non-hex character is a named validation error (the caller writes no
        output).
    """
    if isinstance(value, (list, tuple)):
        out = bytearray()
        for i, item in enumerate(value):
            b = _as_int(item, field=f"{field}[{i}]")
            _require(
                0x00 <= b <= 0xFF,
                f"field '{field}[{i}]' 0x{b:X} must be a byte (0x00..0xFF)",
                field=f"{field}[{i}]",
            )
            out.append(b)
        return bytes(out)
    if isinstance(value, str):
        text = "".join(value.split())  # drop all whitespace
        _require(
            len(text) % 2 == 0,
            f"field '{field}' hex string must have an even number of digits, "
            f"got {len(text)}",
            field=field,
        )
        try:
            return bytes.fromhex(text)
        except ValueError as exc:
            raise LayoutValidationError(
                f"field '{field}' is not valid hex: {value!r}", field=field
            ) from exc
    raise LayoutValidationError(
        f"field '{field}' must be a byte array or a hex string, got "
        f"{type(value).__name__}",
        field=field,
    )


def _parse_checksum(raw: Any) -> ChecksumSpec:
    """Parse and validate an optional ``checksum`` object (Req 7.9 shape)."""
    _require(
        isinstance(raw, dict),
        f"field 'checksum' must be an object, got {type(raw).__name__}",
        field="checksum",
    )
    for required in ("start", "end", "store_offset"):
        _require(
            required in raw,
            f"field 'checksum.{required}' is required",
            field=f"checksum.{required}",
        )
    start = _as_int(raw["start"], field="checksum.start")
    end = _as_int(raw["end"], field="checksum.end")
    store_offset = _as_int(raw["store_offset"], field="checksum.store_offset")
    _require(
        start >= 0,
        f"field 'checksum.start' must be >= 0, got {start}",
        field="checksum.start",
    )
    _require(
        end >= start,
        f"field 'checksum.end' 0x{end:X} must be >= start 0x{start:X}",
        field="checksum.end",
    )
    _require(
        store_offset >= 0,
        f"field 'checksum.store_offset' must be >= 0, got {store_offset}",
        field="checksum.store_offset",
    )
    algorithm = raw.get("algorithm", "sum16_le")
    _require(
        algorithm in VALID_CHECKSUM_ALGORITHMS,
        f"field 'checksum.algorithm' must be one of {VALID_CHECKSUM_ALGORITHMS}, "
        f"got {algorithm!r}",
        field="checksum.algorithm",
    )
    return ChecksumSpec(
        start=start, end=end, store_offset=store_offset, algorithm=algorithm
    )


def parse_layout(data: Any, *, project_dir: Path | None = None) -> LayoutSpec:
    """Parse a ``project.json`` dict into a validated :class:`LayoutSpec`.

    Requirements:
      * 8.1 - parse ``target``, ``image_size``, resident window start/end,
        runtime-to-file delta, and a section list of 0..256 sections.
      * 8.2 - a schema failure raises :class:`LayoutValidationError` NAMING the
        failing field (the caller writes no output).
      * 8.7 - a ``target`` not in ``{os_disk, ic15_rom}`` is a validation error.

    The returned :class:`LayoutSpec` exposes the exact attribute names the linker
    duck-types, so it can be passed straight to ``Linker.link``.
    """
    _require(
        isinstance(data, dict),
        f"project layout must be a JSON object, got {type(data).__name__}",
        field="<root>",
    )

    # ---- target (Req 8.7) ----------------------------------------------------
    _require("target" in data, "field 'target' is required", field="target")
    target = data["target"]
    _require(
        isinstance(target, str) and target in VALID_TARGETS,
        f"field 'target' must be one of {VALID_TARGETS}, got {target!r}",
        field="target",
    )

    # ---- image_size (Req 8.1; size-exact per target, Req 7.1/7.2) -----------
    expected_size = TARGET_IMAGE_SIZE[target]
    if "image_size" in data:
        image_size = _as_int(data["image_size"], field="image_size")
        _require(
            image_size == expected_size,
            f"field 'image_size' must be 0x{expected_size:X} "
            f"({expected_size}) for target '{target}', got 0x{image_size:X} "
            f"({image_size})",
            field="image_size",
        )
    else:
        # image_size is derivable from the target; default it rather than fail.
        image_size = expected_size

    # ---- resident_window (Req 8.1) ------------------------------------------
    if "resident_window" in data:
        resident_window = _as_window(data["resident_window"], field="resident_window")
    else:
        resident_window = tuple(RESIDENT_WINDOW)

    # ---- runtime_to_file_delta (Req 8.1) ------------------------------------
    if "runtime_to_file_delta" in data:
        runtime_to_file_delta = _as_int(
            data["runtime_to_file_delta"], field="runtime_to_file_delta"
        )
    else:
        runtime_to_file_delta = RESIDENT_TO_FILE_DELTA

    # Legacy schema retains its 256-section limit; native C++ metadata may use4096.
    raw_sections = data.get("sections", [])
    _require(
        isinstance(raw_sections, list),
        f"field 'sections' must be an array, got {type(raw_sections).__name__}",
        field="sections",
    )
    section_limit=MAX_SECTIONS if data.get('profile','legacy-flat-preload')=='legacy-flat-preload' else MAX_NATIVE_SECTIONS
    _require(
        len(raw_sections) <= section_limit,
        f"field 'sections' declares {len(raw_sections)} sections, exceeding the "
        f"maximum of {section_limit}",
        field="sections",
    )
    sections: list[Section] = []
    seen_names: set[str] = set()
    for i, raw in enumerate(raw_sections):
        section = _parse_section(raw, i)
        _require(
            section.name not in seen_names,
            f"field 'sections[{i}].name' duplicates an earlier section name "
            f"{section.name!r}",
            field=f"sections[{i}].name",
        )
        seen_names.add(section.name)
        sections.append(section)

    # ---- windows (optional bank -> (start,end) map) -------------------------
    windows: dict[int, tuple[int, int]] = {}
    if "windows" in data:
        raw_windows = data["windows"]
        _require(
            isinstance(raw_windows, dict),
            f"field 'windows' must be an object, got {type(raw_windows).__name__}",
            field="windows",
        )
        for key, win in raw_windows.items():
            bank = _as_int(key, field=f"windows['{key}']")
            windows[bank] = _as_window(win, field=f"windows['{key}']")

    # ---- checksum (optional; Req 7.9 shape) ---------------------------------
    checksum: ChecksumSpec | None = None
    if data.get("checksum") is not None:
        checksum = _parse_checksum(data["checksum"])

    layout = LayoutSpec(
        target=target,
        image_size=image_size,
        resident_window=resident_window,
        runtime_to_file_delta=runtime_to_file_delta,
        sections=sections,
        windows=windows,
        checksum=checksum,
        project_dir=project_dir,
    )
    from compiler.mcs96_board import configure
    try:return configure(layout,data)
    except LinkError as exc:raise LayoutValidationError(str(exc),field='profile') from exc


def load_layout(project_dir_or_path: str | Path) -> LayoutSpec:
    """Load + parse a ``project.json`` from a directory OR a file path.

    Accepts either a project directory (its ``project.json`` is read) or a direct
    path to a ``project.json`` file, returning a validated :class:`LayoutSpec`.

    Requirement 8.3: if the file cannot be read or is not parseable JSON, raise
    :class:`LayoutValidationError` indicating the file is unreadable or malformed;
    no output is written. Requirement 8.2/8.7: schema/target failures propagate
    from :func:`parse_layout`.
    """
    path = Path(project_dir_or_path)
    if path.is_dir():
        project_dir = path
        project_file = path / "project.json"
    else:
        project_dir = path.parent
        project_file = path

    try:
        text = project_file.read_text(encoding="utf-8")
    except OSError as exc:
        raise LayoutValidationError(
            f"project file is unreadable: {project_file} ({exc})",
            field="<file>",
        ) from exc

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise LayoutValidationError(
            f"project file is malformed JSON: {project_file} "
            f"(line {exc.lineno}, column {exc.colno}: {exc.msg})",
            field="<json>",
        ) from exc

    return parse_layout(data, project_dir=project_dir)


# =============================================================================
# Emitter (task 6.2 - seam) + orchestration (task 6.3) + CLI (task 6.4)
# =============================================================================
@dataclass
class BuildResult:
    """Result of a successful :func:`build_os` (design ``BuildResult``).

    Carries the emitted ``output`` path and the ``image_size`` so callers can
    assert size-exactness without re-reading the file. Task 6.3 populates it.
    """

    output: Path
    image_size: int
    build_map_path: Path | None = None
    build_manifest_path: Path | None = None


class EmitError(Exception):
    """Raised for any emit-time failure (mapping, bounds, or ownership).

    Carries a human-readable diagnostic naming the offending section(s) and, for
    an ownership conflict, the contested physical offset. The emitter builds and
    validates the whole image in a local buffer BEFORE returning, so an
    ``EmitError`` is raised with NO partial output produced and any prior state
    left unmodified (Requirements 7.6, 7.7, 7.8).
    """


# The physical sector geometry of the os_disk container (Requirement 7.4).
SECTOR_SIZE = 512
OS_DISK_SECTORS = 2880  # 2880 x 512 == 0x168000


class Emitter:
    """Container/boot emitter (design Component 4; task 6.2).

    ``emit_os_disk`` returns exactly ``0x168000`` bytes (2880 x 512 sectors);
    ``emit_boot_rom`` returns exactly ``0x8000`` bytes. Both map located runtime
    bytes to physical file offsets (resident sections at ``file = runtime -
    0x2780``), compose declared fill/reserved/header spans, enforce bounds +
    physical-byte ownership, and write the optional loader checksum.

    The composition is **atomic**: the image is built and every check runs
    against a LOCAL ``bytearray`` of exactly ``image_size`` bytes; any failure
    raises :class:`EmitError` BEFORE the method returns, so a caller never
    receives a partially composed image and no prior state is mutated
    (Requirements 7.6, 7.7, 7.8).
    """

    # -- public API ---------------------------------------------------------
    def emit_os_disk(self, located: LocatedImage, layout: LayoutSpec) -> bytes:
        """Emit the size-exact ``os_disk`` image (Requirements 7.1, 7.3-7.9).

        Postconditions (on success):
          * ``len(result) == 0x168000`` exactly (Req 7.1) and the image is an
            integral ``2880 x 512`` sectors (Req 7.4);
          * every placed section's bytes appear starting at its declared file
            offset (resident sections at ``runtime + 0x2780``; Req 7.3/7.4);
          * every declared fill/reserved/header span carries its declared fill
            byte and literal header bytes (Req 7.5);
          * any declared loader checksum is computed over its span and stored at
            the declared offset (Req 7.9).

        On a mapping (Req 7.6), bounds (Req 7.7), or ownership (Req 7.8) error
        this raises :class:`EmitError` producing NO image and leaving prior state
        unmodified. ``S760224.IMG`` is never read or written.
        """
        if layout.target != TARGET_OS_DISK:
            raise EmitError(
                f"emit_os_disk requires target '{TARGET_OS_DISK}', got "
                f"'{layout.target}'"
            )
        return self._compose(located, layout, image_size=OS_DISK_SIZE)

    def emit_boot_rom(self, located: LocatedImage, layout: LayoutSpec) -> bytes:
        """Emit the size-exact ``ic15_rom`` image (Requirements 7.2, 7.3-7.9).

        Identical composition contract to :meth:`emit_os_disk` but for the 32KB
        IC15 boot ROM: ``len(result) == 0x8000`` exactly (Req 7.2). The resident
        runtime->file mapping and fill/header/checksum composition are the same.
        """
        if layout.target != TARGET_IC15_ROM:
            raise EmitError(
                f"emit_boot_rom requires target '{TARGET_IC15_ROM}', got "
                f"'{layout.target}'"
            )
        return self._compose(located, layout, image_size=IC15_ROM_SIZE)

    # -- composition core (atomic: build + validate, then return) -----------
    def _compose(
        self, located: LocatedImage, layout: LayoutSpec, *, image_size: int
    ) -> bytes:
        """Build the whole image in a local buffer, validating before returning.

        Order of operations (so later writes can detect conflicts with earlier
        ones, and so NOTHING is returned on any error):
          1. allocate a zero-initialized ``bytearray`` of exactly ``image_size``;
          2. map/validate every placed section's file offset against the resident
             window + bounds; detect ownership conflicts among them (Req 7.3,
             7.6-7.8);
          3. compose declared fill/reserved/header spans (fill byte + header
             bytes), bounds- and ownership-checked against the sections and each
             other (Req 7.5, 7.7, 7.8);
          4. compute + store the optional loader checksum (Req 7.9);
          5. assert the size invariant and return the bytes (Req 7.1/7.2/7.4).
        """
        buf = bytearray(image_size)
        # Physical-byte ownership map: (lo, hi) half-open file range -> owner
        # name. Range-keyed (not per-byte) so a multi-megabyte trailing fill
        # span costs O(#items) to check, not O(bytes).
        owner: dict[tuple[int, int], str] = {}
        from compiler.mcs96_board import DISK,ROM,HEADER,finish_image
        if layout.profile==DISK:self._write_bytes(buf,owner,image_size,name='native system header',file_offset=0,data=HEADER)
        elif layout.profile==ROM:self._write_bytes(buf,owner,image_size,name='native CCR',file_offset=0x2018,data=b'\xff')

        # ---- 2. place located sections (resident mapping + bounds + owner) --
        # The linker already computed each PlacedSection.file_offset (resident =
        # runtime + delta, overlay = explicit). Re-validate the resident-window
        # mapping here against the LAYOUT so an out-of-window section is named
        # (Req 7.6), independent of the linker's own checks.
        decls = {s.name: s for s in layout.sections}
        for ps in located.placed:
            if layout.profile=='legacy-flat-preload':self._check_resident_mapping(ps, layout, decls)
            self._write_bytes(
                buf, owner, image_size,
                name=ps.name, file_offset=ps.file_offset, data=ps.bytes,
            )

        # ---- 3. compose fill/reserved/header spans from the layout ---------
        for span in self._composed_spans(layout, image_size):
            self._write_span(buf, owner, image_size, span)

        # ---- 4. optional loader checksum (Req 7.9) -------------------------
        if layout.checksum is not None:
            self._apply_checksum(buf, layout.checksum, image_size)

        # ---- 5. size-exactness invariant (Req 7.1/7.2/7.4) -----------------
        if len(buf) != image_size:  # pragma: no cover - bytearray len is fixed
            raise EmitError(
                f"internal: composed image is {len(buf)} bytes, expected "
                f"0x{image_size:X}"
            )
        if image_size == OS_DISK_SIZE and image_size != OS_DISK_SECTORS * SECTOR_SIZE:
            raise EmitError(  # pragma: no cover - constant sanity
                "internal: os_disk size is not 2880 x 512 sectors"
            )
        try:finish_image(bytes(buf),layout)
        except LinkError as exc:raise EmitError(str(exc)) from exc
        return bytes(buf)

    # -- resident-window mapping check (Req 7.3, 7.6) -----------------------
    @staticmethod
    def _check_resident_mapping(
        ps: "PlacedSection",
        layout: LayoutSpec,
        decls: dict[str, Section],
    ) -> None:
        """Validate a placed section's runtime->file mapping (Req 7.3/7.6).

        A resident (bank 0) section's runtime address MUST lie inside the
        resident window ``[lo, hi]``; its file offset MUST equal ``runtime +
        runtime_to_file_delta`` (Req 7.3; runtime 0x2080 -> file 0x4800). A
        bank-0 section whose runtime address
        falls OUTSIDE the resident window is a mapping error naming the section
        (Req 7.6). Overlay (bank > 0) sections are staged at an explicit file
        offset and are exempt from the resident-window rule (their window is
        validated by the linker).
        """
        decl = decls.get(ps.input_section or ps.name)
        # Overlay sections (bank > 0) are not subject to the resident-window map.
        if ps.bank != 0:
            return
        lo, hi = layout.resident_window
        if not (lo <= ps.runtime_base <= hi):
            raise EmitError(
                f"section '{ps.name}' runtime address 0x{ps.runtime_base:04X} "
                f"falls outside the resident window 0x{lo:04X}..0x{hi:04X}; "
                f"no image produced"
            )
        # When no explicit file_offset was declared, the file offset MUST be the
        # runtime-delta mapping (Req 7.3). If an explicit offset was declared it
        # already wins in the linker; only enforce the formula for the derived
        # case so the layout's intent is honored.
        declared_offset = getattr(decl, "file_offset", None) if decl else None
        if declared_offset is None:
            expected = ps.runtime_base + layout.runtime_to_file_delta
            if ps.file_offset != expected:
                raise EmitError(
                    f"section '{ps.name}' resident mapping is inconsistent: "
                    f"runtime 0x{ps.runtime_base:04X} should map to file offset "
                    f"0x{expected:X} (runtime + 0x{layout.runtime_to_file_delta:X}), "
                    f"got 0x{ps.file_offset:X}"
                )

    # -- fill/reserved/header span enumeration (Req 7.5) --------------------
    @staticmethod
    def _composed_spans(layout: LayoutSpec, image_size: int) -> list["_Span"]:
        """Resolve each ``fill``/``reserved``/``header`` section into a ``_Span``.

        A composed span has a physical ``start`` file offset, a ``length``, a
        ``fill_byte`` (defaulting to ``0x00`` when the section declares none),
        and optional literal ``header_bytes``:

          * ``start`` = the section's explicit ``file_offset`` if given, else
            (for a resident runtime address inside the window) ``runtime +
            delta``.
          * ``length`` = the declared ``size`` if given, else "to the end of the
            image" from ``start`` (a trailing free-fill span).

        ``code``/``data`` sections are NOT composed here (they come from
        ``located.placed``). A composed span with neither a file offset nor a
        resident-mapped runtime address is a mapping error naming it (Req 7.6).
        """
        spans: list[_Span] = []
        lo, hi = layout.resident_window
        for sec in layout.sections:
            if sec.kind not in ("fill", "reserved", "header"):
                continue
            # Resolve the physical start offset.
            if sec.file_offset is not None:
                start = sec.file_offset
            elif sec.runtime_addr is not None and lo <= sec.runtime_addr <= hi:
                start = sec.runtime_addr + layout.runtime_to_file_delta
            elif sec.runtime_addr is not None:
                # A runtime address outside the resident window cannot be mapped.
                raise EmitError(
                    f"span section '{sec.name}' runtime address "
                    f"0x{sec.runtime_addr:04X} falls outside the resident window "
                    f"0x{lo:04X}..0x{hi:04X}; no image produced"
                )
            else:
                raise EmitError(
                    f"span section '{sec.name}' declares neither a file_offset "
                    f"nor a resident runtime address; cannot place it"
                )
            # Resolve the length: explicit size, else to end of image.
            if sec.size is not None:
                length = sec.size
            else:
                length = max(0, image_size - start)
            spans.append(
                _Span(
                    name=sec.name,
                    start=start,
                    length=length,
                    fill_byte=(sec.fill_byte if sec.fill_byte is not None else 0x00),
                    header_bytes=sec.header_bytes,
                )
            )
        return spans

    # -- primitive writers (bounds + ownership) -----------------------------
    @staticmethod
    def _write_bytes(
        buf: bytearray,
        owner: dict[int, str],
        image_size: int,
        *,
        name: str,
        file_offset: int,
        data: bytes,
    ) -> None:
        """Write ``data`` at ``file_offset`` with bounds + ownership checks.

        Every target offset must be in ``[0, image_size)`` (Req 7.7) and unowned
        by a DIFFERENT item (Req 7.8); a violation raises :class:`EmitError`
        naming the section (and, for ownership, the contesting section + the
        first contested offset). The range is validated as a whole BEFORE any
        mutation, then written with a single slice assignment, so a failed write
        never leaves partial bytes and the whole compose is discarded on error
        (no partial output).
        """
        length = len(data)
        if length == 0:
            return
        start = file_offset
        end = file_offset + length  # exclusive

        # ---- bounds (Req 7.7): the whole range must lie inside the image ----
        if start < 0 or end > image_size:
            # Report the first offending offset for a precise diagnostic.
            bad = start if start < 0 else (image_size if end > image_size else start)
            raise EmitError(
                f"section '{name}' would write bytes at file offset 0x{bad:X} "
                f"(range 0x{start:X}..0x{end - 1:X}), outside the image bounds "
                f"[0x0, 0x{image_size:X}); no image produced"
            )

        # ---- ownership (Req 7.8): no byte in the range may belong to another --
        # ``owner`` records ranges, not per-byte entries, so the check is cheap
        # even for a multi-megabyte trailing fill span. Compare against every
        # previously recorded [lo, hi) range for a DIFFERENT owner.
        for (o_lo, o_hi), o_name in owner.items():
            if o_name == name:
                continue
            lo = max(start, o_lo)
            hi = min(end, o_hi)
            if lo < hi:  # non-empty intersection
                raise EmitError(
                    f"physical-byte ownership conflict: sections '{o_name}' and "
                    f"'{name}' both claim file offset 0x{lo:X}; no image "
                    f"produced"
                )

        # ---- validated: write the range and record ownership ----------------
        buf[start:end] = data
        owner[(start, end)] = name

    @classmethod
    def _write_span(
        cls,
        buf: bytearray,
        owner: dict[int, str],
        image_size: int,
        span: "_Span",
    ) -> None:
        """Compose one fill/reserved/header span (Req 7.5, 7.7, 7.8).

        Writes the span's ``fill_byte`` across its whole ``[start, start+length)``
        range, then overlays any declared ``header_bytes`` at ``start + index``.
        Both the fill run and the header overlay are bounds- and ownership-checked
        against previously placed sections and other spans, so overlapping a
        code section or another span is a named conflict (Req 7.8). The span's
        own header bytes are allowed to overwrite its own fill (same owner).
        """
        if span.length < 0:
            raise EmitError(
                f"span '{span.name}' has negative length {span.length}"
            )
        # Fill run.
        fill = bytes([span.fill_byte]) * span.length
        cls._write_bytes(
            buf, owner, image_size,
            name=span.name, file_offset=span.start, data=fill,
        )
        # Header overlay (literal bytes) on top of the fill, same owner.
        if span.header_bytes:
            if len(span.header_bytes) > span.length and span.length != 0:
                # Header longer than its declared span is a layout error.
                raise EmitError(
                    f"span '{span.name}' header is {len(span.header_bytes)} "
                    f"bytes but the span is only {span.length} bytes"
                )
            cls._write_bytes(
                buf, owner, image_size,
                name=span.name, file_offset=span.start, data=span.header_bytes,
            )

    # -- loader checksum (Req 7.9) ------------------------------------------
    @staticmethod
    def _apply_checksum(
        buf: bytearray, spec: ChecksumSpec, image_size: int
    ) -> None:
        """Compute the loader checksum over ``[start, end)`` and store it (Req 7.9).

        The span is ``[spec.start, spec.end)`` (inclusive start, exclusive end)
        and the result is written at ``spec.store_offset`` little-endian for the
        16-bit algorithms. The span and store location must lie within the image.
        Supported algorithms: ``sum8``, ``sum16_le``, ``sum16_be``, ``xor8``.
        """
        if not (0 <= spec.start <= spec.end <= image_size):
            raise EmitError(
                f"checksum span [0x{spec.start:X}, 0x{spec.end:X}) is outside "
                f"the image [0x0, 0x{image_size:X})"
            )
        width = 1 if spec.algorithm in ("sum8", "xor8") else 2
        if spec.store_offset < 0 or spec.store_offset + width > image_size:
            raise EmitError(
                f"checksum store offset 0x{spec.store_offset:X} (+{width}) is "
                f"outside the image [0x0, 0x{image_size:X})"
            )
        value = compute_checksum(bytes(buf[spec.start : spec.end]), spec.algorithm)
        if spec.algorithm == "sum8":
            buf[spec.store_offset] = value & 0xFF
        elif spec.algorithm == "xor8":
            buf[spec.store_offset] = value & 0xFF
        elif spec.algorithm == "sum16_le":
            buf[spec.store_offset : spec.store_offset + 2] = (
                (value & 0xFFFF).to_bytes(2, "little")
            )
        elif spec.algorithm == "sum16_be":
            buf[spec.store_offset : spec.store_offset + 2] = (
                (value & 0xFFFF).to_bytes(2, "big")
            )
        else:  # pragma: no cover - parse validates the algorithm domain
            raise EmitError(f"unknown checksum algorithm '{spec.algorithm}'")


@dataclass
class _Span:
    """A resolved fill/reserved/header span the emitter composes (Req 7.5)."""

    name: str
    start: int
    length: int
    fill_byte: int = 0x00
    header_bytes: bytes | None = None


def compute_checksum(data: bytes, algorithm: str) -> int:
    """Compute a loader checksum over ``data`` using ``algorithm`` (Req 7.9).

    Algorithms (all reduce to an 8- or 16-bit unsigned integer):
      * ``sum8``     - sum of every byte, modulo 256.
      * ``sum16_le`` - sum of every byte, modulo 65536 (stored little-endian).
      * ``sum16_be`` - sum of every byte, modulo 65536 (stored big-endian).
      * ``xor8``     - XOR of every byte (8-bit).

    The endianness suffix on the 16-bit algorithms selects the STORE byte order
    (handled by the caller); the accumulated value itself is a plain integer sum.
    """
    if algorithm == "sum8":
        return sum(data) & 0xFF
    if algorithm in ("sum16_le", "sum16_be"):
        return sum(data) & 0xFFFF
    if algorithm == "xor8":
        acc = 0
        for b in data:
            acc ^= b
        return acc & 0xFF
    raise ValueError(f"unknown checksum algorithm '{algorithm}'")


# =============================================================================
# Orchestration: build_os (task 6.3; Requirements 8.4, 8.5, 8.6, 9.1-9.4)
# =============================================================================
# The ground-truth artifact filename. The guard below locates every copy of this
# name reachable from the project root and refuses to let a build write to any of
# them (Requirement 9.1/9.2), independent of how the output path was spelled.
GROUND_TRUTH_NAME = "S760224.IMG"


class BuildError(Exception):
    """Raised for any orchestration failure in :func:`build_os`.

    Carries a human-readable diagnostic that NAMES the failing stage
    (``assemble`` / ``link`` / ``emit``) or the rejected output path. The
    orchestrator composes the whole image in memory and only touches the
    filesystem after every stage succeeds, so a ``BuildError`` is always raised
    with NO partial output written and any pre-existing output left unchanged
    (Requirement 8.6). Output-path rejections (Requirement 9.2/9.4) write zero
    bytes.
    """

    def __init__(self, message: str, *, stage: str | None = None) -> None:
        self.stage = stage
        super().__init__(message)


def _project_root() -> Path:
    """Return the repository root (the parent of this ``compiler/`` directory)."""
    return Path(__file__).resolve().parent.parent


def _ground_truth_paths(project_dir: Path | None) -> set[Path]:
    """Collect every resolved path that denotes the ground-truth image.

    The ground-truth ``S760224.IMG`` must never be written (Requirement 9.1/9.2).
    A requested output path is compared (after normalization) against every
    reachable copy of that filename so the guard fires regardless of which copy
    the author happened to point at. Searched locations, each normalized with
    :meth:`Path.resolve` (which collapses ``..`` segments, resolves symlinks, and
    — on Windows — normalizes case):

      * ``<project_root>/S760224.IMG`` (the canonical ground-truth artifact);
      * ``<project_dir>/S760224.IMG`` when a project dir is known.

    Resolution failures for individual candidates are ignored (a path that cannot
    be resolved simply is not a ground-truth match); the canonical root copy is
    always included.
    """
    root = _project_root()
    out: set[Path] = set()

    # The canonical ground-truth copies: the one at the project root (the
    # immutable artifact per the product steering) and, defensively, a copy
    # inside the project directory. A full recursive scan of the repo is
    # deliberately avoided — it is both slow (mame-source/node_modules/temp are
    # large) and unnecessary: Requirement 9.2 protects THE ground-truth image,
    # whose canonical location is the project root.
    candidates: list[Path] = [root / GROUND_TRUTH_NAME]
    if project_dir is not None:
        candidates.append(Path(project_dir) / GROUND_TRUTH_NAME)

    for cand in candidates:
        try:
            out.add(cand.resolve())
        except OSError:
            # An unresolvable candidate cannot be the target we are writing to.
            continue

    return out


def _normalize_output_path(
    output: str | Path | None, project_dir: Path | None
) -> Path:
    """Normalize + validate the requested output path (Requirement 9.2/9.3/9.4).

    Returns the resolved absolute output path on success. Raises
    :class:`BuildError` (writing zero bytes) when:

      * the path is empty/unset/unresolvable (Req 9.4);
      * the path resolves to the ground-truth ``S760224.IMG`` (Req 9.2);
      * the parent directory cannot exist / the location is otherwise invalid
        (Req 9.4).

    Normalization resolves relative segments, symlinks, and case via
    :meth:`Path.resolve`; ``..`` and a ``./`` prefix are collapsed before the
    ground-truth comparison so no spelling of the ground-truth path slips past.
    """
    # ---- empty / unset (Req 9.4) --------------------------------------------
    if output is None:
        raise BuildError(
            "output path is unset; refusing to build (writes zero bytes)",
            stage="output-path",
        )
    text = str(output).strip()
    if text == "":
        raise BuildError(
            "output path is empty; refusing to build (writes zero bytes)",
            stage="output-path",
        )

    raw = Path(text)

    # ---- resolvability (Req 9.4) --------------------------------------------
    # resolve(strict=False) collapses '..'/'.'/symlinks/case without requiring
    # the file to exist yet (the output file is created by the build).
    try:
        resolved = raw.resolve()
    except (OSError, RuntimeError) as exc:  # RuntimeError: symlink loop
        raise BuildError(
            f"output path '{text}' cannot be resolved: {exc}; writes zero bytes",
            stage="output-path",
        ) from exc

    # A directory is not a valid image destination.
    if resolved.exists() and resolved.is_dir():
        raise BuildError(
            f"output path '{resolved}' is a directory, not a file; "
            f"writes zero bytes",
            stage="output-path",
        )

    # The parent directory must be creatable/usable; an empty parent means the
    # path could not be resolved to a real location (Req 9.4).
    parent = resolved.parent
    if str(parent) == "" or parent == resolved:
        raise BuildError(
            f"output path '{text}' does not resolve to a valid location; "
            f"writes zero bytes",
            stage="output-path",
        )

    # ---- ground-truth immutability (Req 9.2) --------------------------------
    gt_paths = _ground_truth_paths(project_dir)
    if resolved in gt_paths:
        raise BuildError(
            f"output path '{resolved}' targets the ground-truth image "
            f"{GROUND_TRUTH_NAME!r}; refusing to build (writes zero bytes, "
            f"ground-truth left byte-for-byte unchanged)",
            stage="output-path",
        )

    return resolved


def _source_files(project_dir: Path) -> list[Path]:
    """Discover the assembly sources for a project (convention, task 6.3).

    Convention: a project's sources are every ``*.asm`` under ``<project>/src``
    (sorted by name for a deterministic link order). If no ``src/`` directory
    exists, fall back to every ``*.asm`` directly under the project directory.
    An empty source set is reported by the caller as an assemble-stage error.
    """
    src_dir = project_dir / "src"
    source_dir=src_dir if src_dir.is_dir() else project_dir
    return sorted(p for p in source_dir.iterdir() if p.is_file() and p.suffix.lower() in ('.asm','.s76o','.s76a'))


def _include_dirs(project_dir: Path) -> list[Path]:
    """Include search path for the assembler (convention, task 6.3).

    Uses ``<project>/include`` (when present) and the project directory itself so
    ``.include "s760_registers.inc"`` resolves against either. The repo-level
    ``include/`` directory (the canonical equates file) is appended when present.
    """
    dirs: list[Path] = []
    inc = project_dir / "include"
    if inc.is_dir():
        dirs.append(inc)
    dirs.append(project_dir)
    repo_inc = _project_root() / "include"
    if repo_inc.is_dir() and repo_inc not in dirs:
        dirs.append(repo_inc)
    return dirs


def build_os(project_dir: str | Path, target: str, output: str | Path) -> BuildResult:
    """Orchestrate assemble -> link -> emit for a from-scratch project.

    Pipeline (Requirement 8.4: each stage only begins after the prior one fully
    succeeds):

      1. **load** the project layout via :func:`load_layout` (schema/target
         failures surface as :class:`LayoutValidationError`);
      2. **assemble** every ``*.asm`` under ``<project>/src`` (see
         :func:`_source_files`) into an :class:`~mcs96_assembler.ObjectModule`;
      3. **link** the modules against the layout into a
         :class:`~mcs96_linker.LocatedImage` (+ ``build.map`` text);
      4. **emit** the size-exact container bytes
         (:meth:`Emitter.emit_os_disk` / :meth:`Emitter.emit_boot_rom`).

    Only after ALL stages succeed and produce the full image + map text IN MEMORY
    does the function touch the filesystem. It then writes the image and the
    ``build.map`` atomically (temp file in the output directory + ``os.replace``)
    so a caller never observes a partially written image, and any pre-existing
    output from a prior build is left unchanged on any error (Requirement
    8.5/8.6).

    Ground-truth immutability (Requirement 9.1-9.4): the requested ``output`` is
    normalized and rejected (writing zero bytes) if it is empty/unresolvable or
    resolves to ``S760224.IMG``; the ground-truth image is only ever opened
    read-only by the toolchain and is never written, truncated, or deleted here.

    Returns a :class:`BuildResult` naming the written image, its exact size, and
    the ``build.map`` path. Raises :class:`BuildError` (naming the failing stage)
    or :class:`LayoutValidationError` / :class:`EmitError` on failure, in every
    case having written no partial output.
    """
    import os
    import tempfile

    project_path = Path(project_dir)

    # ---- validate the requested target against the valid set (fail fast) ----
    if target not in VALID_TARGETS:
        raise BuildError(
            f"target {target!r} is not one of {VALID_TARGETS}; writes zero bytes",
            stage="output-path",
        )

    # ---- normalize + guard the output path BEFORE any work (Req 9.2/9.4) ----
    # Doing this first guarantees a bad/ground-truth path writes zero bytes and
    # performs no build work at all.
    out_path = _normalize_output_path(output, project_path)

    # ---- 0. load the layout (schema/target validation) ----------------------
    imported = not (project_path / "project.json").exists() and (project_path / "layout.json").exists()
    if imported:
        try:
            from compiler.mcs96_firmware_source import load_exported_project, verify_export_aliases
            modules, layout = load_exported_project(project_path)
        except (ValueError, OSError) as exc:
            raise BuildError(f"export import failed: {exc}", stage="assemble") from exc
    else:
        layout = load_layout(project_path)
    if layout.target != target:
        raise BuildError(
            f"requested target {target!r} does not match the project's declared "
            f"target {layout.target!r}",
            stage="load",
        )

    # ---- 1. assemble each source (Req 8.4: stage gates the next) ------------
    if not imported:
        sources = _source_files(project_path)
        if not sources:
            raise BuildError(
                f"no assembly sources (*.asm) found for project '{project_path}' "
                f"(looked under src/ then the project directory)",
                stage="assemble",
            )
        include_dirs = _include_dirs(project_path)
        modules = []
        assembler = Assembler()
        for src in sources:
            try:
                if src.suffix.lower()=='.s76o':
                    from compiler.mcs96_objects import read_object
                    modules.append(read_object(src))
                elif src.suffix.lower()=='.s76a':
                    from compiler.mcs96_archives import read_archive
                    modules.append(read_archive(src))
                else:modules.append(assembler.assemble(src, include_dirs))
            except Exception as exc:  # assembler raises ValueError/AssemblerError
                raise BuildError(
                    f"assemble stage failed for {src}: {exc}", stage="assemble"
                ) from exc

    # ---- 2. link (only after every source assembled) -----------------------
    try:
        located = Linker().link(modules, layout)
    except LinkError as exc:
        raise BuildError(f"link stage failed: {exc}", stage="link") from exc
    try:
        build_map = build_map_text(located)
        build_manifest = build_map_json(located)
    except Exception as exc:  # pragma: no cover - map rendering is total
        raise BuildError(
            f"link stage failed rendering build.map: {exc}", stage="link"
        ) from exc

    # ---- 3. emit the size-exact container (only after link succeeds) --------
    emitter = Emitter()
    try:
        if layout.target == TARGET_OS_DISK:
            image = emitter.emit_os_disk(located, layout)
        else:
            image = emitter.emit_boot_rom(located, layout)
    except EmitError as exc:
        raise BuildError(f"emit stage failed: {exc}", stage="emit") from exc

    if imported:
        try:
            verify_export_aliases(project_path, image)
        except ValueError as exc:
            raise BuildError(f"export alias validation failed: {exc}", stage="emit") from exc

    # Everything above is in-memory; nothing on disk has been touched yet. Any
    # failure to this point left any prior output unchanged (Req 8.6).

    # ---- 4. atomic write of the image + build.map (Req 8.5) -----------------
    out_dir = out_path.parent
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise BuildError(
            f"output directory '{out_dir}' cannot be created: {exc}; "
            f"writes zero bytes",
            stage="output-path",
        ) from exc

    # The build.map sits BESIDE the image with the predictable name 'build.map'
    # (design: "write the output image + build.map" — Req 8.5).
    map_path = out_dir / "build.map"
    manifest_path = out_dir / "build.map.json"
    prior_state = {
        dest: (dest.read_bytes() if dest.exists() else None)
        for dest in (out_path, map_path, manifest_path)
    }
    staged: list[tuple[str, Path, str]] = []
    try:
        for dest, payload, label in (
            (out_path, image, f"output image '{out_path}'"),
            (map_path, build_map.encode("utf-8"), f"build.map '{map_path}'"),
            (manifest_path, build_manifest.encode("utf-8"), f"build.map '{map_path}'"),
        ):
            try:
                tmp_fd, tmp_name = tempfile.mkstemp(
                    prefix=dest.name + ".", suffix=".tmp", dir=str(out_dir)
                )
                staged.append((tmp_name, dest, label))
                with os.fdopen(tmp_fd, "wb") as fh:
                    fh.write(payload)
                    fh.flush()
                    os.fsync(fh.fileno())
            except OSError as exc:
                raise BuildError(f"failed to write {label}: {exc}", stage="emit") from exc
        for tmp_name, dest, label in staged:
            try:
                os.replace(tmp_name, dest)
            except OSError as exc:
                raise BuildError(f"failed to write {label}: {exc}", stage="emit") from exc
    except BuildError:
        for tmp_name, _, _ in staged:
            try:
                if os.path.exists(tmp_name):
                    os.remove(tmp_name)
            except OSError:  # pragma: no cover - best-effort cleanup
                pass
        for dest, old_bytes in prior_state.items():
            try:
                if old_bytes is None:
                    if dest.exists():
                        os.remove(dest)
                elif not dest.exists() or dest.read_bytes() != old_bytes:
                    dest.write_bytes(old_bytes)
            except OSError:  # pragma: no cover - best-effort rollback
                pass
        raise

    return BuildResult(
        output=out_path,
        image_size=len(image),
        build_map_path=map_path,
        build_manifest_path=manifest_path,
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entry point (task 6.4; Requirements 8.4, 8.5).

    Usage::

        python compiler/s760_os_build.py --project <dir> \
            --target <os_disk|ic15_rom> --output <path>

    Parses the three required flags and dispatches into :func:`build_os`
    (assemble -> link -> emit). On success it prints a concise one-block summary
    (the written image path, its exact size, and the ``build.map`` path) and
    returns ``0``. On an EXPECTED failure — a :class:`LayoutValidationError`
    (schema/target), a :class:`BuildError` (a failing assemble/link/emit stage or
    a rejected output path), or an :class:`EmitError` — it prints a clear,
    single-line error to ``stderr`` naming the failing stage/field and returns a
    non-zero exit code (``1``); it never lets a traceback escape for these.

    ``--target`` is constrained to :data:`VALID_TARGETS` by argparse itself, so an
    invalid target is reported by argparse (exit code ``2``) before any build
    work runs.
    """
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        prog="s760_os_build",
        description=(
            "Build a byte/size-exact Roland S-760 OS disk image or IC15 boot "
            "ROM from a from-scratch project. S760224.IMG is never written."
        ),
    )
    parser.add_argument(
        "--project",
        required=True,
        metavar="<dir>",
        help="project directory containing project.json (and src/ *.asm).",
    )
    parser.add_argument(
        "--target",
        required=True,
        choices=VALID_TARGETS,
        metavar="<os_disk|ic15_rom>",
        help="build target: 'os_disk' (0x168000) or 'ic15_rom' (0x8000).",
    )
    parser.add_argument(
        "--output",
        required=True,
        metavar="<path>",
        help="output image path (must NOT be the ground-truth S760224.IMG).",
    )

    args = parser.parse_args(argv)

    try:
        result = build_os(args.project, args.target, args.output)
    except (BuildError, LayoutValidationError, EmitError) as exc:
        # Expected, author-actionable failures: name the stage/field and exit
        # non-zero WITHOUT letting a traceback escape (task 6.4 contract).
        stage = getattr(exc, "stage", None)
        field = getattr(exc, "field", None)
        locus = stage or field
        prefix = f"error [{locus}]" if locus else "error"
        print(f"{prefix}: {exc}", file=sys.stderr)
        return 1

    # ---- success summary (concise, one block) -------------------------------
    print("build ok")
    print(f"  target:    {args.target}")
    print(f"  output:    {result.output} ({result.image_size} bytes, "
          f"0x{result.image_size:X})")
    if result.build_map_path is not None:
        print(f"  build.map: {result.build_map_path}")
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main(sys.argv[1:]))
