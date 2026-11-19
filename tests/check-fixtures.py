"""Lint fixture shape and pairings, not Inia syntax or evaluation."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def check(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def host_ok(kind, x):
    if kind == "string":
        return isinstance(x, str)
    if kind == "string[]":
        return isinstance(x, list) and all(isinstance(s, str) for s in x)
    if kind == "pairs[]":
        return isinstance(x, list) and all(isinstance(p, dict) and p.keys() == {"key", "value"}
                                           and all(isinstance(s, str) for s in p.values()) for p in x)
    if kind == "object":
        return isinstance(x, dict) and all(host_ok("tree", v) for v in x.values())
    return kind == "tree" and (isinstance(x, str) or host_ok("object", x)
                               or isinstance(x, list) and all(host_ok("tree", v) for v in x))


sources = {p.stem for p in ROOT.glob("*.ini")}
covered = set()
cases = rows = 0
for p in sorted([*ROOT.glob("*.json"), *ROOT.glob("*.err")]):
    try:
        historical_error = p.name.endswith(".0.2.err")
        case = p.name.endswith(".case.json")
        stem = p.name.split(".")[0]
        check(stem in sources, "missing .ini")
        if not historical_error:
            covered.add(stem)
        if p.suffix == ".err":
            check(p.read_text().strip().startswith("E-"), "missing error code")
            if not historical_error:
                check(not list(ROOT.glob(stem + ".*json")), "also has a success expectation")
            continue
        data = json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=unique)
        if not case:
            continue
        cases += 1
        check(isinstance(data, dict) and isinstance(data.get("queries"), list) and data["queries"], "missing queries")
        seen, exact = set(), {}
        for row in data["queries"]:
            name, kind = row.get("path"), row.get("conversion")
            check(isinstance(name, str) and name, "empty path")
            check((name, kind) not in seen, f"{name}: duplicate assertion")
            seen.add((name, kind))
            if "inia" in row:
                text = row["inia"]
                check(isinstance(text, str) and exact.setdefault(name, text) == text, f"{name}: inconsistent query text")
            check(("conversion" in row) == ("host" in row), f"{name}: unpaired conversion/host")
            check("inia" in row or "host" in row, f"{name}: no expectation")
            if "host" in row:
                check(host_ok(kind, row["host"]), f"{name}: invalid {kind} result")
            rows += 1
    except (TypeError, ValueError, AttributeError) as exc:
        raise SystemExit(f"{p.name}: {exc}") from exc
check(covered == sources, f"no expectation: {sorted(sources - covered)}")
print(f"OK: {len(sources)} sources, {cases} query fixtures, {rows} query rows")
