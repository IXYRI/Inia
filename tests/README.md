# Inia 1.0 Conformance Tests

Each `NNN-slug.ini` file is an independent Inia 1.0 document paired with exactly one expectation file:

- `NNN-slug.json`: expected Canonical JSON projection of `root` upon successful evaluation (global `templates` are excluded).
- `NNN-slug.err`: expected single-line error code (`E-SYNTAX`, `E-DEPTH`, `E-TYPE`, `E-REF`, or `E-NOMATCH`).

## Canonical JSON Projection

Given an evaluated node `(value, children)`, `project(node)` produces JSON according to five rules:

1. `children == None` (`value != null`): JSON string `"<value>"`.
2. `children == List` and `value == null`: JSON array `[project(item), ...]`.
3. `children == List` and `value != null`: `{"value": "<value>", "list": [project(item), ...]}`.
4. `children == Map` and `value == null`: `{"map": [["<K>", project(child)], ...]}`.
5. `children == Map` and `value != null`: `{"value": "<value>", "map": [["<K>", project(child)], ...]}`.

`root` always has `value == null` and `children == Map` (rule 4); an empty document therefore projects to `{"map": []}`. Map entries are serialized as `[key, child]` pairs in exact order so insertion and anchor positions are tested unambiguously.

Run `python3 tests/check-fixtures.py` to validate fixture pairings, error codes, and Canonical JSON structure.
