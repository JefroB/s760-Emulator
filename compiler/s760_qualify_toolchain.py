#!/usr/bin/env python3
"""Evaluate identified S-760 spec evidence; never infer a pass from a checkbox.

This initial implementation evaluates records, not compiler/native execution.
Only configured gate contracts can pass. Future observer integrations extend
those contracts without changing the selected C/C++ scope.
"""
from __future__ import annotations

# Resolve repository packages for direct file invocation as well as python -m.
if not __package__:
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))


import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
import sys
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
TARGET_DIR = Path("compiler/targets/s760")
STATES = {"pending", "blocked", "failed", "passed"}


class QualificationError(ValueError):
    """Malformed contract/record or unsafe identity path."""


def read_json(path: Path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise QualificationError(f"duplicate JSON key {key!r} in {path}")
            result[key] = value
        return result
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs)
    except (OSError, ValueError) as exc:
        raise QualificationError(f"{path}: {exc}") from exc


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def timestamp(value: str) -> datetime:
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if result.tzinfo is None:
            raise ValueError("timezone required")
        return result.astimezone(timezone.utc)
    except (ValueError, TypeError) as exc:
        raise QualificationError(f"invalid timezone-aware timestamp {value!r}") from exc


def validate_schema(value, schema: dict, document: dict | None = None, path="$"):
    """Validate the JSON Schema subset used by qualification-record.schema.json."""
    supported = {"$schema", "$id", "$defs", "$ref", "title", "type", "required", "additionalProperties", "minProperties", "properties", "const", "enum", "items", "minItems", "uniqueItems", "minLength", "pattern", "format", "minimum"}
    if set(schema) - supported:
        raise QualificationError(f"unsupported schema keywords at {path}: {sorted(set(schema) - supported)}")
    document = document or schema
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/"):
            raise QualificationError(f"external schema reference is not supported: {ref}")
        target = document
        for part in ref[2:].split("/"):
            target = target[part.replace("~1", "/").replace("~0", "~")]
        return validate_schema(value, target, document, path)
    types = {"object": dict, "array": list, "string": str, "integer": int, "boolean": bool}
    if "type" in schema and type(value) is not types[schema["type"]]:
        raise QualificationError(f"{path}: expected {schema['type']}")
    if "const" in schema and (value != schema["const"] or type(value) is not type(schema["const"])):
        raise QualificationError(f"{path}: expected constant {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        raise QualificationError(f"{path}: expected one of {schema['enum']}")
    if isinstance(value, dict):
        missing = set(schema.get("required", [])) - value.keys()
        if missing:
            raise QualificationError(f"{path}: missing fields {sorted(missing)}")
        if len(value) < schema.get("minProperties", 0):
            raise QualificationError(f"{path}: too few properties")
        properties = schema.get("properties", {})
        for key, child in value.items():
            if key in properties:
                child_schema = properties[key]
            else:
                child_schema = schema.get("additionalProperties", True)
                if child_schema is False:
                    raise QualificationError(f"{path}: unexpected field {key!r}")
            if isinstance(child_schema, dict):
                validate_schema(child, child_schema, document, f"{path}.{key}")
    elif isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            raise QualificationError(f"{path}: too few items")
        if schema.get("uniqueItems") and len({json.dumps(v, sort_keys=True) for v in value}) != len(value):
            raise QualificationError(f"{path}: duplicate items")
        for index, child in enumerate(value):
            validate_schema(child, schema.get("items", {}), document, f"{path}[{index}]")
    elif isinstance(value, str):
        if len(value.strip()) < schema.get("minLength", 0):
            raise QualificationError(f"{path}: empty string")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            raise QualificationError(f"{path}: invalid value {value!r}")
        if schema.get("format") == "date-time":
            timestamp(value)
    elif type(value) is int and value < schema.get("minimum", value):
        raise QualificationError(f"{path}: below minimum")


def identity_path(root: Path, relative: str) -> Path:
    path = Path(relative)
    if "\\" in relative or path.is_absolute() or PureWindowsPath(relative).drive or ".." in path.parts:
        raise QualificationError(f"identity path must be repository-relative with forward slashes: {relative}")
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise QualificationError(f"identity path escapes repository: {relative}")
    if relative != path.as_posix() or not resolved.is_file():
        raise QualificationError(f"missing or noncanonical identity file: {relative}")
    return resolved


def file_identity(root: Path, relative: str) -> dict:
    return {"path": relative, "sha256": sha256_file(identity_path(root, relative))}


def _verify_files(root, entries, label):
    seen = set()
    reasons = []
    for entry in entries:
        relative = entry["path"]
        if relative in seen:
            raise QualificationError(f"duplicate {label} identity: {relative}")
        seen.add(relative)
        try:
            actual = sha256_file(identity_path(root, relative))
        except (OSError, QualificationError) as exc:
            reasons.append(str(exc))
            continue
        if actual != entry["sha256"]:
            reasons.append(f"stale {label} identity: {relative}")
    return seen, reasons


def junit_results(path: Path):
    try:
        xml = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as exc:
        raise QualificationError(f"invalid JUnit evidence {path}: {exc}") from exc
    counts = dict.fromkeys(("passed", "failed", "skipped", "xfailed"), 0)
    cases = set()
    for case in xml.iter("testcase"):
        key = case.get("name")
        if not key:
            raise QualificationError(f"JUnit case missing name: {path}")
        cases.add(key)
        # A registry may require a whole test function or an exact parameter
        # boundary. Preserve the exact ID and also expose the function family.
        cases.add(key.split("[", 1)[0])
        skipped = case.find("skipped")
        if case.find("failure") is not None or case.find("error") is not None:
            counts["failed"] += 1
        elif skipped is not None:
            kind = "xfailed" if "xfail" in skipped.get("type", "").lower() else "skipped"
            counts[kind] += 1
        else:
            counts["passed"] += 1
    # Setup/collection errors may appear outside testcase elements.
    if any(int(suite.get("errors", "0")) for suite in xml.iter("testsuite")) and not counts["failed"]:
        counts["failed"] += 1
    return counts, cases


def evaluate_record(record, gate, target, schema, root, now=None):
    validate_schema(record, schema)
    now = now or datetime.now(timezone.utc)
    reasons = []
    if timestamp(record["timestamp"]) > now:
        raise QualificationError(f"future-dated record: {record['gate_id']}")
    for key, expected in (("gate_id", gate["id"]), ("target_id", target["target_id"]), ("abi_id", target["abi"]["id"]), ("layer", gate["layer"])):
        if record[key] != expected:
            reasons.append(f"{key}: expected {expected}, received {record[key]}")
    for key in ("requirement_ids", "task_ids"):
        missing = set(gate[key]) - set(record[key])
        if missing:
            reasons.append(f"missing {key}: {sorted(missing)}")
    if record["build_mode"] not in gate["accepted_build_modes"]:
        reasons.append(f"build mode {record['build_mode']} cannot qualify {gate['id']}")
    missing_features = set(gate["required_features"]) - set(record["features"])
    if missing_features:
        reasons.append(f"missing required features: {sorted(missing_features)}")
    for prerequisite in record["prerequisites"]:
        if not prerequisite["available"]:
            reasons.append(f"missing prerequisite {prerequisite['id']}: {prerequisite['detail']}")
    inputs, input_reasons = _verify_files(root, record["identities"]["files"], "input")
    _, evidence_reasons = _verify_files(root, record["evidence"], "evidence")
    reasons.extend(input_reasons + evidence_reasons)
    missing_inputs = set(gate["identity_paths"]) - inputs
    if missing_inputs:
        reasons.append(f"missing required input identities: {sorted(missing_inputs)}")
    counts = record["counts"]
    if counts["failed"] or counts["skipped"] or counts["xfailed"] or not counts["passed"]:
        reasons.append(f"required checks are not all passed: {counts}")
    if gate["contract_status"] != "configured":
        reasons.append(f"acceptance contract pending: {gate['next_action']}")
    reports = [e for e in record["evidence"] if e["kind"] == "junit"]
    if (record["layer"] == "host" or gate["required_test_cases"] or reports) and not evidence_reasons:
        if len(reports) != 1:
            reasons.append(f"{record['layer']} gate requires exactly one identified JUnit report")
        else:
            actual_counts, cases = junit_results(identity_path(root, reports[0]["path"]))
            if actual_counts != counts:
                reasons.append(f"JUnit counts differ: observed {actual_counts}, claimed {counts}")
            missing_cases = set(gate["required_test_cases"]) - cases
            if missing_cases:
                reasons.append(f"missing required test cases: {sorted(missing_cases)}")
    if record["layer"] != "host":
        kind = f"{record['layer']}-observation"
        if not any(e["kind"] == kind for e in record["evidence"]):
            reasons.append(f"missing {kind} evidence")
    if record["result"] != "passed":
        reasons.append(f"record result is {record['result']}")
    if not reasons:
        state = "passed"
    elif record["result"] == "failed" or counts["failed"]:
        state = "failed"
    else:
        state = "blocked"
    return {"status": state, "reasons": reasons}


def load_contract(root=ROOT):
    directory = root / TARGET_DIR
    target = read_json(directory / "target.json")
    registry = read_json(directory / "gates.json")
    capabilities = read_json(directory / "capabilities.json")
    schema = read_json(directory / "qualification-record.schema.json")
    if any(doc.get("schema_version") != 1 for doc in (target, registry, capabilities)):
        raise QualificationError("unsupported target/registry/capability schema version")
    if any(doc.get("target_id") != target["target_id"] for doc in (registry, capabilities)):
        raise QualificationError("target identity differs across manifests")
    cpp = target["language_profiles"]["cxx17-freestanding-full"]
    if not cpp["required"] or not cpp["exceptions"] or not cpp["rtti"] or cpp["restricted_modes_satisfy_full_profile"]:
        raise QualificationError("full C++17 contract requires exceptions and RTTI")
    gates = {g["id"]: g for g in registry["gates"]}
    if len(gates) != len(registry["gates"]):
        raise QualificationError("duplicate gate id")
    visited, active = set(), set()
    def visit(key):
        if key not in gates:
            raise QualificationError(f"unknown prerequisite gate {key}")
        if key in active:
            raise QualificationError(f"cyclic gate dependencies at {key}")
        if key not in visited:
            active.add(key)
            gate = gates[key]
            if gate["layer"] not in ("host", "native", "hardware"):
                raise QualificationError(f"invalid layer for {key}")
            for dependency in gate["depends_on"]:
                visit(dependency)
            active.remove(key)
            visited.add(key)
    for key in gates:
        visit(key)
    ids = set()
    for capability in capabilities["capabilities"]:
        if capability["id"] in ids:
            raise QualificationError("duplicate capability id")
        ids.add(capability["id"])
        for required in capability["gates"].values():
            if not required or set(required) - gates.keys():
                raise QualificationError(f"unknown/empty capability gates for {capability['id']}")
    return target, gates, capabilities["capabilities"], schema


def qualify(records, root=ROOT, now=None):
    target, gates, capabilities, schema = load_contract(root)
    selected = {}
    for record in records:
        validate_schema(record, schema)
        gate_id = record["gate_id"]
        if gate_id not in gates:
            raise QualificationError(f"unknown gate {gate_id}")
        instant = timestamp(record["timestamp"])
        if instant > (now or datetime.now(timezone.utc)):
            raise QualificationError(f"future-dated record: {gate_id}")
        previous = selected.get(gate_id)
        if previous and timestamp(previous["timestamp"]) == instant:
            raise QualificationError(f"ambiguous records with equal timestamp for {gate_id}")
        if previous is None or timestamp(previous["timestamp"]) < instant:
            selected[gate_id] = record
    results = {}
    def evaluate(key):
        if key in results:
            return results[key]
        gate = gates[key]
        if key in selected:
            result = evaluate_record(selected[key], gate, target, schema, root, now)
        else:
            result = {"status": "pending", "reasons": [f"no evidence; next action: {gate['next_action']}"]}
        for dependency in gate["depends_on"]:
            if evaluate(dependency)["status"] != "passed":
                result["reasons"].append(f"prerequisite gate {dependency} is {results[dependency]['status']}")
                if result["status"] == "passed":
                    result["status"] = "blocked"
        results[key] = result
        return result
    for key in gates:
        evaluate(key)
    summary = {}
    for capability in capabilities:
        states = {}
        for layer, required in capability["gates"].items():
            incomplete = [key for key in required if results[key]["status"] != "passed"]
            gate_states = {results[key]["status"] for key in required}
            state = next((state for state in ("failed", "blocked", "pending") if state in gate_states), "passed")
            states[layer] = {"status": state, "incomplete_gates": incomplete}
        summary[capability["id"]] = {"required": capability["required"], **states}
    return {"target_id": target["target_id"], "abi_id": target["abi"]["id"], "gates": results, "capabilities": summary}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--records", type=Path, nargs="*", default=[])
    parser.add_argument("--gate", action="append", default=[])
    parser.add_argument("--require", action="append", default=[], dest="capabilities")
    parser.add_argument("--level", choices=("buildable", "native", "hardware"), default="buildable")
    args = parser.parse_args(argv)
    try:
        records = []
        for path in args.records:
            value = read_json(path)
            records.extend(value if isinstance(value, list) else [value])
        report = qualify(records, args.root)
        states = []
        for key in args.gate:
            if key not in report["gates"]:
                raise QualificationError(f"unknown selected gate {key}")
            states.append(report["gates"][key]["status"])
        requested = args.capabilities
        if not requested and not args.gate:
            requested = [key for key, cap in report["capabilities"].items() if cap["required"]]
        for key in requested:
            if key not in report["capabilities"]:
                raise QualificationError(f"unknown required capability {key}")
            states.append(report["capabilities"][key][args.level]["status"])
        print(json.dumps(report, indent=2, sort_keys=True))
        return 1 if "failed" in states else (0 if states and all(s == "passed" for s in states) else 2)
    except (QualificationError, KeyError, TypeError) as exc:
        print(f"qualification error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
