"""Offline validation of registry metadata; never imports or downloads packs."""
import argparse
import json
from pathlib import Path
import re
import sys

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
WINDOWS_RESERVED = {"con", "prn", "aux", "nul"} | {
    f"{prefix}{i}" for prefix in ("com", "lpt") for i in range(1, 10)
}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key!r}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys,
                      parse_constant=reject_constant)


def validate(data, schema):
    Draft202012Validator.check_schema(schema)
    errors = []
    for error in sorted(Draft202012Validator(schema).iter_errors(data),
                        key=lambda e: (e.json_path, e.message)):
        errors.append(f"{error.json_path}: {error.message}")
    if errors:
        return errors

    packs, repositories, nodes = set(), set(), {}
    for pack in data["packs"]:
        pid = pack["id"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", pid) or pid in WINDOWS_RESERVED:
            errors.append(f"{pid!r}: unsafe or reserved pack directory name")
        if pid in packs:
            errors.append(f"Duplicate pack ID: {pid}")
        packs.add(pid)
        repo = pack["repository"]
        if not re.fullmatch(r"https://github\.com/[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}", repo):
            errors.append(f"{pid}: invalid repository URL")
        repo_name = repo.rsplit("/", 1)[-1]
        if repo_name in {".", ".."} or repo_name.lower().endswith(".git"):
            errors.append(f"{pid}: use the canonical GitHub repository URL, without .git")
        normalized = repo.lower()
        if normalized in repositories:
            errors.append(f"Duplicate repository: {repo}")
        repositories.add(normalized)
        if not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", pack["min_spaghui_version"]):
            errors.append(f"{pid}: invalid minimum version")
        for field in ("name", "author", "description", "license"):
            check_text(pack[field], f"{pid}.{field}", errors)
        for node in pack["nodes"]:
            nid = node["id"]
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", nid):
                errors.append(f"{pid}: invalid node ID {nid!r}")
            if nid in nodes:
                errors.append(f"Duplicate node ID: {nid} ({nodes[nid]} and {pid})")
            else:
                nodes[nid] = pid
            check_text(node["name"], f"{pid}.{nid}.name", errors)
    return errors


def check_text(value, label, errors):
    if not value.strip() or value != value.strip() or any(ord(c) < 32 or ord(c) == 127 for c in value):
        errors.append(f"{label}: text must be nonempty, trimmed and single-line")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True, help="Generated catalog to validate; use build_registry.py for source manifests")
    parser.add_argument("--schema", type=Path, default=ROOT / "schema.json")
    args = parser.parse_args()
    try:
        data, schema = read_json(args.registry), read_json(args.schema)
        errors = validate(data, schema)
    except (OSError, ValueError) as exc:
        print(f"Registry validation failed: {exc}", file=sys.stderr)
        return 1
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print(f"Registry valid: {len(data['packs'])} pack(s), {sum(len(p['nodes']) for p in data['packs'])} node(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
