# Revisions

## 0.3 · 2026-11-19

- A query returns Inia text with its significant spelling, including quotes, item terminators, defaults and outer whitespace. A separate host conversion interprets that text. A literal assignment `x=Hello,  world` keeps the comma and both spaces when read as prose.
- Each assignment retains the spelling of its name. Lookup ignores outer unquoted space and tab and applies Unicode simple case folding. Internal whitespace is significant.
- A single token and a one-item column have distinct forms (`a` and `a,`). A bare pair is already a column item (`k=v` or `k=v,`). Ordinary writes concatenate the items of two loose forms in order. A whole value on either side makes the new value replace the old. An empty RHS contributes zero items when extending a column.
- Expansion replaces a reference item including its terminator. A position counts expanded array elements. Reading an element out of a defaulted aggregate carries its effective source value into the destination. Reading the source aggregate retains its prefix and holes. For `src=|S(,)` and `dst=|D(@src,,)`, the latter query returns `|D(S,,)`; `dst::2` returns `D`.
- For migration, check callers that previously trimmed or decoded values on lookup, bound a bare position to an unexpanded reference, or assumed each write replaced an entire column. The examples distinguish query results from requested host conversions.

## 0.2 corrections · 2026-11-17 (historical)

This revision corrects contradictory examples and specifies the affected
boundaries. It does not add a parser or claim implementation conformance.

- Example 004 and section 6 use position 2 after opening content has supplied
  position 1. An addressed write overwrites that position inside or outside
  a key-side block. A terminal forward position may create the next element;
  skipped positions remain errors.
- An optional final comma does not change a single RHS into a column or a
  pair. `pair = k=v` and `pair = k=v,` both write the string `k=v`. Multiple
  items still form a column; extra commas still represent empty items.
- Columns are intermediate contributions. At an ordinary addressed target,
  multiple items form an array; unwrapped pair items are invalid there.
  Implicit string joining and inference of object type are not introduced.
- Numeric object keys remain names. Array positions and numeric primary-key
  lookups are distinguished by unquoted and quoted path segments. Mapped
  element slots supply text, including numeric slots.
- Index creation applies to concrete arrays, not to selection results.
  Arrays whose positions depend on pending reference expansion cannot be
  addressed until resolved; the evaluator must not move prior writes when
  references expand. Missing primary-key lookups still fail immediately.
- The English, Traditional Chinese and Japanese editions, surface grammar,
  and examples are updated together. Examples 013–021 record the boundaries.

Consumers that implemented the old repeated-position accumulation or used
the final comma to choose RHS type need to align with these corrected rules.
