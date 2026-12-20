"""Validate Inia 1.0 conformance fixture pairings, error codes, and Canonical JSON shape."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VALID_ERRORS = {"E-SYNTAX", "E-DEPTH", "E-TYPE", "E-REF", "E-NOMATCH"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "duplicate JSON object key")
    return obj


def validate_node(node, is_root=False):
    if is_root:
        check(isinstance(node, dict) and set(node.keys()) == {"map"}, "root must be {\"map\": [...]}")
    if isinstance(node, str):
        return
    if isinstance(node, list):
        for item in node:
            validate_node(item)
        return
    check(isinstance(node, dict), f"invalid JSON value type: {type(node).__name__}")
    keys = set(node.keys())
    if keys == {"value", "list"}:
        check(isinstance(node["value"], str), "\"value\" must be a string")
        check(isinstance(node["list"], list), "\"list\" must be an array")
        for item in node["list"]:
            validate_node(item)
    elif keys in ({"map"}, {"value", "map"}):
        if "value" in node:
            check(isinstance(node["value"], str), "\"value\" must be a string")
        entries = node["map"]
        check(isinstance(entries, list), "\"map\" must be an array of [key, node] pairs")
        seen_keys = set()
        for pair in entries:
            check(
                isinstance(pair, list) and len(pair) == 2 and isinstance(pair[0], str),
                "each map entry must be [string_key, projected_node]",
            )
            k, child = pair
            check(k not in seen_keys, f"duplicate canonical map key: {k!r}")
            seen_keys.add(k)
            validate_node(child)
    else:
        raise ValueError(f"invalid projected node keys: {sorted(keys)}")


def check_lf(path: Path):
    raw = path.read_bytes()
    check(b"\r" not in raw, "contains CR byte (expected LF only)")


def main():
    for doc in [ROOT / "README.md", ROOT / "check-fixtures.py"]:
        check_lf(doc)

    ini_files = sorted(ROOT.glob("*.ini"))
    check(len(ini_files) > 0, "no .ini fixtures found")
    stems = set()
    for p in ini_files:
        check_lf(p)
        stems.add(p.stem)

    json_count = 0
    err_count = 0
    all_expectations = sorted([*ROOT.glob("*.json"), *ROOT.glob("*.err")])

    covered = set()
    for p in all_expectations:
        try:
            check_lf(p)
            check("." not in p.stem, f"unexpected multi-dot fixture name: {p.name}")
            stem = p.stem
            check(stem in stems, "missing matching .ini file")
            check(stem not in covered, "both .json and .err exist for the same .ini")
            covered.add(stem)

            if p.suffix == ".err":
                text = p.read_text(encoding="utf-8")
                check(text.endswith("\n"), ".err file must end with LF")
                lines = text.splitlines()
                check(len(lines) == 1 and lines[0] in VALID_ERRORS, f"invalid error code: {text!r}")
                err_count += 1
            else:
                text = p.read_text(encoding="utf-8")
                check(text.endswith("\n"), ".json file must end with LF")
                data = json.loads(text, object_pairs_hook=unique_object)
                validate_node(data, is_root=True)
                json_count += 1
        except (ValueError, json.JSONDecodeError) as exc:
            raise SystemExit(f"{p.name}: {exc}") from exc

    missing = sorted(stems - covered)
    check(not missing, f"missing .json or .err expectation for: {missing}")
    print(f"OK: {len(stems)} fixtures ({json_count} .json, {err_count} .err)")


if __name__ == "__main__":
    main()
