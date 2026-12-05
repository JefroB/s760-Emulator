"""S-760 target legality, separate from generic MCS-96 byte encoding.

The explicit raw family profile is for reconstruction/encoder research. It does
not qualify an instruction for the S80C196KB or select a different emulator CPU.
"""
from functools import lru_cache
import json
from pathlib import Path

KB_PROFILE = "s80c196kb"
RAW_PROFILE = "mcs96-family-raw"


def validate_profile(profile: str) -> None:
    if profile not in (KB_PROFILE, RAW_PROFILE):
        raise ValueError(f"Unknown target profile: {profile!r}")


@lru_cache(maxsize=1)
def instruction_manifest() -> dict:
    path = Path(__file__).resolve().parent / "targets/s760/isa-manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest["target_id"] != "roland-s760-s80c196kb-v1":
        raise ValueError("Instruction manifest has an incompatible target identity")
    return manifest


@lru_cache(maxsize=1)
def prohibited_instructions() -> dict[str, str]:
    manifest = instruction_manifest()
    return {
        entry["mnemonic"]: entry["policy"]
        for entry in manifest["instructions"] + manifest["excluded_instructions"]
        if entry["policy"] != "allowed"
    }


def validate_instruction(mnemonic: str, profile: str) -> None:
    validate_profile(profile)
    if profile == RAW_PROFILE:
        return
    reason = prohibited_instructions().get(mnemonic.upper())
    if reason:
        raise ValueError(f"S80C196KB target prohibits {mnemonic.upper()}: {reason}")


def validate_register_operands(mnemonic, form, operands, profile):
    """Validate known direct-register addresses against the primary inventory.

    Symbolic register constraints still require the typed final fixups planned
    in task 3; this check deliberately does not pretend unresolved values are 0.
    Memory pointer selectors are checked by the underlying family encoder.
    """
    if profile == RAW_PROFILE:
        return
    entry = next((e for e in instruction_manifest()["instructions"] if e["mnemonic"] == mnemonic), None)
    if entry is None:
        return
    forms = {f["id"]: f for f in entry["forms"]}
    mode = {"DIRECT": "direct", "IMMEDIATE": "immediate", "INDIRECT": "indirect",
            "INDIRECT_AUTOINC": "autoincrement", "INDEXED_SHORT": "indexed-short",
            "INDEXED_LONG": "indexed-long"}[form.name]
    if "2-" + mode in forms:
        arity = len(operands) - (1 if mode.startswith("indexed-") else 0)
        selected = forms.get(f"{arity}-{mode}")
    elif mode in forms:
        selected = forms[mode]
    elif "immediate-count" in forms:
        selected = forms["immediate-count" if operands[-1].is_immediate else "register-count"]
    elif len(forms) == 1:
        selected = next(iter(forms.values()))
    else:
        return
    if selected is None:
        return  # The family encoder emits the unsupported-form/arity diagnostic.
    position = 0
    for role in selected["operands"]:
        if position >= len(operands):
            return
        op = operands[position]
        domain = role["domain"]
        if domain == "shift-count-register" and op.kind.name != "SYMBOL":
            if op.value is None or not 0x18 <= op.value <= 0xff:
                raise ValueError(f"S80C196KB {mnemonic} shift count register must be 0x18..0xff; SFR counts are illegal")
        if domain in ("register-byte-address", "direct") and op.kind.name != "SYMBOL":
            alignment = role.get("alignment", 1)
            if op.is_immediate or op.value is None or not 0 <= op.value <= 255 or op.value % alignment:
                raise ValueError(f"S80C196KB {mnemonic} {role['role']} register must be an aligned "
                                 f"byte address 0..255 (alignment {alignment})")
        position += 2 if domain.startswith("indexed-") else 1
