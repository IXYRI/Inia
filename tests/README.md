# Inia examples

Each `.ini` file is an independent document. The basename identifies its expectations:

- `.case.json`: 0.3 queries. `path` starts at the root. `inia`, when present, is the **exact** Inia text returned, not a decoded host string. `conversion` and `host` together specify an independent assertion. A conversion-only row does not prescribe a spelling (for example, at the join between two writes).
- `.err`: an expected error. The two `.0.2.err` files are historical errors only: 0.3 accepts the pair column in 017 and addresses an expanded element in 021.
- A plain `.json` is the historical 0.2 projection of the whole document. It is not the result of an implicit 0.3 query.

For example, `025-default-expansion.ini` includes both `src=|S(,)` and `dst=|D(@src,,)`. One row in `025-default-expansion.case.json` checks the entire destination:

```json
{"path": "dst", "inia": "|D(S,,)", "conversion": "string[]", "host": ["S", "D"]}
```

Conversion names are fixture notation, not required API names: `string` reads text; `string[]` reads each item as text; `pairs[]` reads ordered string key/value pairs; `object` reads named fields; `tree` requests nested arrays, objects and text. When two rows query the same path with different conversions, they read the same Inia text.

Cases 010 and 025 cover defaults; 016, 017 and 022 cover spelling, terminators and pair items. 023 distinguishes names with zero, one and two internal spaces. 024 covers splicing and repeated writes. 019, 021 and 026 check what an addressed write changes, including when a reference expands later.

`python tests/check-fixtures.py` validates the fixture files and their pairings. It does not parse or evaluate Inia.
