# Inia 1.0

This is the English edition. `SPEC.zh-Hant.md` and `SPEC.ja.md` are parallel editions of the same specification with equal authority; no edition takes precedence over another.

## 1. Overview

~~~ini
@serif = { family = "Source Han Serif", size = 14 }

[ui] = modern
font = default { += @serif, size = 16 }
tags = [cjk, serif]

[ui]
tags += [opentype]
~~~

Evaluating this document produces:

- `ui`: an ordered map with primary value `"modern"` and child keys `font` and `tags`.
- `ui / font`: an ordered map mixing in `@serif` and overriding `size`, yielding primary value `"default"` with `family = "Source Han Serif"` and `size = "16"`.
- `ui / tags`: the list `["cjk", "serif", "opentype"]`.
- `@serif`: stored only in the global template table and omitted from the output tree.

Inia uses `.ini` files and `;` comments. Documents evaluate strictly top-to-bottom in a single pass with no file inclusion, no string interpolation, and no deferred evaluation. Inia does not target compatibility with the Windows profile API. Concatenating a base configuration, `[]`, and a user patch deterministically performs overrides, additions, deletions, and ordered insertions.

## 2. Data Model

### 2.1 Node

An Inia tree consists of nodes (`Node`). Every node is a pair `(value, children)`:

- `value` (primary value): `null` or a UTF-8 `String` (including `""`).
- `children` (child container): one of three mutually exclusive states:
  1. `None`: no child container. Valid nodes maintain the invariant that whenever `children` is `None`, `value` is never `null` (`(null, None)` never occurs).
  2. `Map`: an insertion-ordered map `OrderedMap<String, Node>`, possibly empty. Keys are canonical `String` keys `K`.
  3. `List`: an ordered sequence `List<Node>`, possibly empty.

All scalar values in Inia are UTF-8 strings. Inia defines no built-in boolean, number, date, or null scalar types; host applications interpret strings as needed.

### 2.2 Deep Equality

Two nodes `A` and `B` are deeply equal (`A == B`) if and only if:

1. `A.value` and `B.value` are both `null` or have identical code-point sequences; and
2. `A.children` and `B.children` have the same kind:
   - both `None`; or
   - both `List` of equal length `n`, with `A.list[i] == B.list[i]` for every `0 <= i < n`; or
   - both `Map` of equal entry count `n`, where at every ordinal position `0 <= i < n` the keys have identical code-point sequences and the child nodes are deeply equal (different key order makes two maps unequal).

### 2.3 Single-Pass Evaluation State

An evaluator maintains four state components and processes input from top to bottom in one pass:

- `root`: root of the output tree, initialized to `(value = null, children = Map([]))`. `root.value` is permanently `null`.
- `templates`: global template store, initialized to `(value = null, children = Map([]))`, isolated from `root` and excluded from output.
- `current_map`: currently active `Map` node, initially `root`.
- `cursor`: insertion position for new keys in `current_map`, either `Append` (initial) or `Index(i)` (`0 <= i <= len(current_map)`).

## 3. Text and Lexical Rules

### 3.1 Encoding, Line Endings, and Whitespace

- Input must be valid UTF-8; invalid UTF-8 byte sequences raise `E-SYNTAX`.
- A leading UTF-8 BOM (`U+FEFF`) at the start of input is ignored.
- Before scanning, every `CRLF` (`U+000D U+000A`) and standalone `CR` (`U+000D`) is normalized to `LF` (`U+000A`).
- **Whitespace** (`WSP`) means only ASCII space `SP` (`U+0020`) and horizontal tab `HTAB` (`U+0009`). Other Unicode space characters (such as `U+3000`) are ordinary content characters.

### 3.2 Comments

- Any line whose first non-`WSP` character is `;` (`U+003B`) is a comment line.
- Outside single-line quoted strings and `|` multiline literal content, a `;` immediately preceded by at least one `WSP` (`1*WSP ";"`) starts a trailing comment extending to `LF` or end of file (EOF).
- A `;` not immediately preceded by `WSP` (such as `a;b` or `https://example.com/a;v=1`) is an ordinary literal character. `#` is always an ordinary character, never a comment delimiter.

### 3.3 Single-Line Quoted Strings

- A double quote `"` (`U+0022`) opens a quoted string only at the beginning of a token; a `"` inside a bare key or bare value (such as `a"b`) is an ordinary literal character.
- Quoted strings are **single-line**: encountering `LF` or EOF before the closing `"` raises `E-SYNTAX`.
- Inside `"..."`, `""` (two consecutive double quotes) represents one literal `"`; the next single `"` closes the string.
- Backslash `\` has no escape meaning: `"\d+"` decodes to `\d+`, and `"\"` decodes to `\`.
- After the closing `"`, only `WSP`, `{` or `[` opening a valued container (in value expression positions), or a context delimiter (end of line / trailing comment, `,`, `]`, `}`, `/`, or an operator after a key) may follow; any other trailing character (such as `"a"b`) raises `E-SYNTAX`.

~~~ini
empty = ""
quote = """"
regex = "\d+"
bare  = a"b
~~~

The primary values of these four keys are `""`, `"`, `\d+`, and `a"b` respectively.

### 3.4 Keys and Template Names

**Keys** (`Key`) follow identical lexical and canonicalization rules across section path segments, section statement left-hand sides, and `{...}` map entries:

- **Quoted key `"..."`**: the decoded string verbatim is the canonical key `K` (preserving letter case, leading/trailing whitespace, and empty `""`; `"@foo"` is the ordinary key `@foo`, not a template).
- **Bare key**:
  - Must not be empty after stripping leading and trailing `WSP`.
  - First character must not be `"`, `@`, `!`, `<`, `>`, `[`, `]`, `{`, `}`, `/`, `,`, `=`, or `;`.
  - Remaining characters must not contain `[`, `]`, `{`, `}`, `/`, `,`, or `=` (any `1*WSP ";"` starts a trailing comment and terminates the token; `a;b` without preceding `WSP` is valid).
  - **Left-hand operator boundary**: when scanning a bare key before an operator in a statement or map entry, the first occurrence of `+=`, `^=`, `-=`, or `=` terminates the bare key. Thus `c+= [1]` parses as key `c` and operator `+=`; `c+ = 1` (with `WSP` before `=`) parses as key `c+` and operator `=`; `- = fullwidth` parses as key `-` and operator `=`.
  - **Canonicalization**: strip leading and trailing `WSP`, preserve internal `WSP` verbatim, and fold ASCII uppercase `A–Z` (`0x41..0x5A`) to ASCII lowercase `a–z` (`0x61..0x7A`). Non-ASCII characters are not case-folded, and no Unicode normalization (NFC/NFD) is applied.

**Template names** (`@name`):

- Written as `@` followed immediately (with no intervening `WSP`) by one or more `tpl-char` characters, where `tpl-char` is any Unicode scalar value except C0 control characters and DEL (`U+0000..U+001F`, `U+007F`), `WSP`, `"`, `;`, `,`, `=`, `/`, `[`, `]`, `{`, `}`, `!`, `<`, `>`, and `@`.
- Canonicalization folds ASCII `A–Z` to `a–z`. A bare `@`, `@"..."`, or `@` followed by an invalid character raises `E-SYNTAX`.

## 4. Values and Containers

### 4.1 Multiline Pipe Block (`|`)

A multiline pipe block is checked **only** when `=` on an assignment statement (`target =`) or valued section header (`[P] =`) has an empty right-hand side (only `0*WSP` and an optional comment before `LF`). It is never triggered by `+=`, `^=`, `-=`, or `=` inside `{...}`:

1. Inspect the **immediately following line** (without skipping blank lines or comment lines):
   - If that line (after `0*WSP`) does not begin with `|` (`U+007C`), or input is at EOF, the empty right-hand side evaluates to the empty string scalar `(value = "", children = None)`.
   - If that line (after `0*WSP`) begins with `|`, collect all consecutive lines whose first non-`WSP` character is `|`, stopping before the first line whose first non-`WSP` character is not `|` (including blank lines, comment lines, headers, or statements) or at EOF.
2. Every `|` line must match one of two forms, otherwise raise `E-SYNTAX` (for example `|text` or `|` followed immediately by `HTAB`):
   - `*WSP "|"` followed immediately by `LF` or EOF: contributes `""`.
   - `*WSP "|" %x20 *rest`: strips leading `*WSP`, `|`, and **exactly one** ASCII space (`U+0020`), taking `*rest` verbatim up to `LF` or EOF (preserving additional leading spaces, trailing spaces, `;`, `"`, `[]`, and `{}`, with no trailing comment recognition).
3. Join the collected line strings with `"\n"` (`LF`), without appending a trailing `LF`.

~~~ini
poem =
  | 關關雎鳩 ; semicolon here is literal
  |
  |   在河之洲
~~~

The primary value of `poem` is `"關關雎鳩 ; semicolon here is literal\n\n  在河之洲"`.

### 4.2 Value Expressions

Value expressions appear as a **line RHS** (after statement `=`, `+=`, `^=`, or `-=`) or an **inline item** (an element of `[...]` or the right-hand side of `=` / `+=` inside `{...}`):

1. **Template reference `@name`**:
   - Looks up canonical `name` in `templates` (raising `E-REF` if absent) and returns a **deep-copied snapshot** of that node as a single `Node` (referencing a list template inside `[...]` never implicitly flattens elements: `[@row1, @row2]` yields a 2-element list of sublists).
   - Must not be followed by `{` or `[` (`@name { ... }` raises `E-SYNTAX`; write `{ += @name, ... }` instead).
2. **Quoted start `"..."`**:
   - Decode the single-line quoted string `S` and skip `0*WSP` on the same line:
     - If followed by `{` or `[`: parse container literal `C` and return `(value = S, children = C)`.
     - If at the end of the current value expression context: return `(value = S, children = None)`.
     - If followed by any other character: raise `E-SYNTAX`.
3. **Container start `{ ... }` or `[ ... ]`**:
   - Parse container literal `C` and return `(value = null, children = C)`.
4. **Bare value start** (first non-`WSP` character is not `"`, `@`, `{`, `[`, `}`, `]`, or `;`, and in an inline item is not `,`):
   - Scan characters on the current line (stopping before any `1*WSP ";"` trailing comment) until encountering `{`, `[`, `}`, `]`, `LF`/EOF, or (in an inline item only) `,`:
     - If stopped at `}` or `]` that does not close an enclosing inline container: raise `E-SYNTAX` (bare values never contain unquoted `[`, `]`, `{`, or `}`).
     - Strip leading and trailing `WSP` from the scanned span to obtain non-empty string `S`.
     - If stopped at `{` or `[`: parse container literal `C` and return `(value = S, children = C)`.
     - Otherwise: return `(value = S, children = None)`.
   - In a line RHS, `,`, `=`, `/`, `:`, `!`, `<`, and `>` are ordinary bare-value characters (for example `greeting = Hello, world!` and `url = https://a.com?x=1&y=2`); a string value beginning with `;` must be quoted as `";foo"` (`a =;foo` and `[;foo]` raise `E-SYNTAX`).
5. **Trailing check after a closing container bracket**:
   - In a line RHS, only `0*WSP` and an optional trailing comment may follow the outermost closing `}` or `]` before `LF`/EOF; trailing characters (such as `[1, 2] extra`) raise `E-SYNTAX`.
   - In an inline item, only `0*WSP` followed by an item separator (`,` or newline/comment) or an enclosing closing bracket may follow.

~~~ini
mode = 0 { labels = [中文, English] }
pair = quote [「, 」]
~~~

`mode` evaluates to `(value = "0", children = Map([("labels", List(["中文", "English"]))]))`, and `pair` evaluates to `(value = "quote", children = List(["「", "」"]))`.

### 4.3 Container Literals and Bracket Nesting Limit

- **Separators and empty-item prohibition**:
  - `[...]` and `{...}` may span multiple lines; blank lines and `;` comment lines between tokens are ignored.
  - Items are separated by `,` or `LF` (a `,` followed by newline, blank lines, or comment lines counts as one separator). A single trailing `,` before the closing `]` or `}` is permitted.
  - Empty list items (`[,]`, `[, a]`, `[a, , b]`) and empty inline right-hand sides (`{ k = }`, `{ k = , b = 1 }`, `{ k = \n b = 1 }`) raise `E-SYNTAX`; write `""` explicitly inside brackets.
- **Allowed entries inside `{ ... }`**:
  - Evaluated left-to-right on a newly created empty `Map`:
    1. `key = inline_val`: inserts or overwrites canonical key `K` in place. Repeated keys within the same `{...}` overwrite the earlier entry in place.
    2. `+= inline_val` (keyless mixin): `inline_val.children` must be `Map` (otherwise raise `E-TYPE`). Its entries are shallow-merged in order into the map under construction (existing keys overwritten in place, new keys appended). If the outer literal has no explicit head value (such as `{ += @tpl }`) and the constructed node's `value` is still `null`, it inherits `inline_val.value`; if the outer literal has an explicit head value (such as `head { += @tpl }`), `head` is preserved.
  - Operators `k +=`, `k ^=`, `k -=`, and `!k` are forbidden inside `{ ... }` and raise `E-SYNTAX`.
- **Bracket nesting depth limit (3 levels)**:
  - Outside value literals, bracket depth `d = 0` (section headers `[...]` and `![...]` do not count toward `d`).
  - Each `{` or `[` opening a container literal increments `d` by `1`; its matching `}` or `]` decrements `d` by `1`.
  - The maximum depth is **3**: opening any literal `{` or `[` that would set `d == 4` immediately raises `E-DEPTH`. This limit applies strictly to literal syntax nesting, not to section path length or runtime tree depth after `@name` template expansion.

## 5. Sections and Cursors

Any line whose first non-`WSP` characters are `[` or `![` is a section header directive.

### 5.1 Root Header `[]`

- Syntax: `*WSP "[" *WSP "]" opt-trail` (`opt-trail` is `*WSP` plus an optional trailing comment).
- Effect: resets `current_map = root` and `cursor = Append`.
- Both `[] = ...` and `![]` raise `E-SYNTAX`.

### 5.2 Section Path Syntax

A non-empty header path consists of one or more segments separated by `/` (`seg_1 / ... / seg_n`, `n >= 1`), ignoring `WSP` around `/`. Empty path segments (`[/a]`, `[a/]`, `[a//b]`) raise `E-SYNTAX`.

Permitted segment forms:

- First segment `seg_1`: `@name`, `Key`, or (only when `n == 1` inside `[...]`) an anchor segment `<Key` / `>Key`.
- Middle segments (`1 < i < n`): `Key` only (`@name`, `<`, or `>` raises `E-SYNTAX`).
- Final segment `seg_n` (when `n >= 2`): `Key`, or (inside `[...]` only, forbidden inside `![...]`) an anchor segment `<Key` / `>Key`.
- In an anchor segment `<Key` or `>Key`, `0*WSP` may follow `<` or `>`, followed by a `Key` (bare or quoted; `@name` after `<` or `>` raises `E-SYNTAX`).

### 5.3 Standard Section Header `[P]` and Valued Section Header `[P] = head`

For a non-anchor path `P = seg_1 / ... / seg_n`:

1. **Starting root**: if `seg_1` is `@tpl`, start at `templates` with canonical template name `tpl` as the first lookup key; otherwise start at `root` with canonical key `seg_1` as the first lookup key.
2. **Segment navigation and upgrade**: for each key `k` along `P`:
   - If `k` is absent in the parent map: append a new node `(value = null, children = Map([]))` at the **end** of the parent map and advance to it.
   - If `k` is present as node `N`:
     - `N.children == Map`: advance to `N`.
     - `N.children == None`: **upgrade** `N.children` in place to `Map([])`, preserving `N.value`, and advance to `N`.
     - `N.children == List`: raise `E-TYPE`.
3. Set `current_map = target` and `cursor = Append`.
4. **Valued section header**: if the closing `]` is followed by `*WSP "="`:
   - Four primary-value forms are permitted after `=`: an empty RHS (checking the immediately following line for a `|` pipe block per §4.1, else `""`), a single-line quoted string `"..."`, a single-line bare scalar obeying §4.2 item 4's start and character rules and **containing no `{` or `[`** (`[P] =;foo`, `[P] = {...}`, `[P] = [...]`, `[P] = h {...}`, and `[P] = h [...]` all raise `E-SYNTAX`), or a template reference `@ref`.
   - If `@ref`: look up `templates[ref]` (missing raises `E-REF`); if `templates[ref].children != None`, raise `E-TYPE`; otherwise take its `value` string.
   - Set `target.value` to the resulting string, **preserving all existing child entries in `target`**.

### 5.4 Anchor Cursor Header `[P / <anchor]` and `[P / >anchor]`

- No `=` is allowed after the closing `]` (`[<a] = x` raises `E-SYNTAX`).
- Navigate prefix `P` per §5.3 steps 1–2 to reach parent map `M` (when there is no prefix `P`, i.e. `[<anchor]` or `[>anchor]`, `M` is `root`).
- Look up canonical key `anchor` in `M`:
  - If `anchor` is absent from `M`: raise `E-NOMATCH`.
  - Let `idx` be `anchor`'s current 0-based index in `M`. Set `current_map = M`, and set `cursor = Index(idx)` for `<anchor` or `cursor = Index(idx + 1)` for `>anchor`.
- **Cursor maintenance in `current_map`**:
  - **Updating an existing key `k`**: modifies `k` in place; `cursor` is **unchanged**.
  - **Inserting a new key `k`**:
    - `cursor == Append`: appends at the end of `current_map`.
    - `cursor == Index(c)`: inserts at index `c`, then sets `cursor = Index(c + 1)` (preserving top-to-bottom order across consecutive new keys).
  - **Deleting a key `!k`**: if `k` exists at index `d`, remove entry `d`; if `cursor == Index(c)` and `d < c`, set `cursor = Index(c - 1)`.

### 5.5 Path Deletion Header `![P]`

- Syntax: `*WSP "![" *WSP path *WSP "]" opt-trail` (`path` must be non-empty, contain no `<` or `>`, and not be followed by `=`).
- Execution: start at `templates` (if `seg_1` is `@tpl`) or `root`, and traverse `seg_1 .. seg_{n-1}`:
  - If any intermediate segment is absent or has `children == None`: perform no modification (idempotent no-op).
  - If any intermediate segment (an ancestor of `seg_n`) has `children == List`: raise `E-TYPE`.
  - Upon reaching the parent `Map` of `seg_n`, remove `seg_n` if present (regardless of whether `seg_n` is a scalar, list, or map); if absent, no-op.
- **State reset**: after executing `![P]` (whether or not a node was removed), **always reset `current_map = root` and `cursor = Append`**.

## 6. Statements and Patch Operators

Every non-blank, non-comment, non-header line is a section statement of one of three kinds:

### 6.1 Key and Template Deletion (`!target`)

- Syntax: `*WSP "!" *WSP (@name / Key) opt-trail` (`!` must not be followed immediately by `[`, and no `= rhs` is allowed; `!k = v` raises `E-SYNTAX`).
- `!@tpl`: removes `tpl` from `templates` if present (no-op if absent); `current_map` and `cursor` are unchanged.
- `!key`: removes canonical `K` from `current_map` if present (adjusting `cursor` per §5.4; no-op if absent).

### 6.2 Keyless Table Mixin (`+= rhs`)

- Syntax: `*WSP "+=" *WSP value_expr opt-trail` (non-empty RHS; does not trigger a `|` pipe block).
- Evaluate `value_expr` to `rhs`. `rhs.children` must be `Map`, otherwise raise `E-TYPE`.
- **Primary value handling**:
  - If `current_map` is `root` and `rhs.value != null`: raise `E-TYPE` (`root` cannot carry a primary value).
  - If `current_map` is not `root`, `current_map.value == null`, and `rhs.value != null`: set `current_map.value = rhs.value` (an existing non-`null` `current_map.value` is preserved).
- **Shallow entry merge**: iterate `(k, v)` in `rhs.map` in order, deep-copying `v`: if `k` exists in `current_map`, replace it in place; if `k` is new, insert it at `current_map`'s `cursor` and advance `cursor`.

### 6.3 Targeted Statements (`target <op> rhs`)

**Target container resolution**:

- If `target` is `@tpl`: operate on `templates` with canonical key `tpl` and insertion mode `Append`, **leaving `current_map` and `cursor` unchanged** (defining `@tpl = ...` inside an ordinary section `[S]` writes directly to global `templates` without polluting `[S]`).
- If `target` is `Key`: operate on `current_map` with canonical key `K` and `current_map`'s `cursor` (§5.4).

The four operators evaluate as follows:

1. **Replace `=`**:
   - Evaluate `rhs` (supporting empty RHS `""` and next-line `|` pipe blocks per §4.1).
   - Replace an existing entry in place, or insert a new entry at the target insertion position.
2. **Append / Shallow-Merge `+=`**:
   - Evaluate non-empty `rhs` (no `|` pipe block). `rhs.children` must be `List` or `Map` (`None` raises `E-TYPE`).
   - **When `rhs.children == List`**:
     - Target absent: insert `(value = rhs.value, children = clone(rhs.list))` at the insertion position.
     - Target present as node `T`:
       - `T.children == Map`: raise `E-TYPE`.
       - `T.children == None`: upgrade `T.children` in place to `List([])` (preserving `T.value`).
       - Append `clone(rhs.list)` to `T.list`; if `rhs.value != null`, set `T.value = rhs.value` (otherwise keep `T.value`).
   - **When `rhs.children == Map`**:
     - Target absent: insert `(value = rhs.value, children = clone(rhs.map))` at the insertion position.
     - Target present as node `T`:
       - `T.children == List`: raise `E-TYPE`.
       - `T.children == None`: upgrade `T.children` in place to `Map([])` (preserving `T.value`).
       - If `rhs.value != null`, set `T.value = rhs.value` (otherwise keep `T.value`).
       - Shallow-merge `rhs.map` into `T.map` in order (existing keys replaced in place, new keys appended to `T.map`).
3. **Prepend List `^=`**:
   - Evaluate non-empty `rhs` (no `|` pipe block). `rhs.children` must be `List` (otherwise raise `E-TYPE`).
   - Target absent: insert `(value = rhs.value, children = clone(rhs.list))` at the insertion position.
   - Target present as node `T`:
     - `T.children == Map`: raise `E-TYPE`.
     - `T.children == None`: upgrade `T.children` in place to `List([])` (preserving `T.value`).
     - Insert `clone(rhs.list)` at index `0` of `T.list` preserving `rhs.list`'s own element order (for example `[c]` after `^= [a, b]` becomes `[a, b, c]`); if `rhs.value != null`, set `T.value = rhs.value`.
4. **Remove List Elements `-=`**:
   - Evaluate non-empty `rhs` (no `|` pipe block). `rhs.children` must be `List` (otherwise raise `E-TYPE`; `rhs.value` is ignored).
   - Target absent: **no-op** (idempotent; creates no entry).
   - Target present as node `T`:
     - `T.children == Map` or `T.children == None`: raise `E-TYPE`.
     - `T.children == List`: remove every element `x` in `T.list` that is deeply equal (§2.2) to any element in `rhs.list`, preserving the relative order of remaining elements and keeping `T.value` unchanged.

## 7. Templates

Templates provide pure in-document structural reuse under four rules:

1. **Isolated global scope**: all statements targeting `@tpl` (`@tpl = ...`, `@tpl += ...`, `@tpl ^= ...`, `@tpl -= ...`, `!@tpl`) and all headers starting with `@tpl` (`[@tpl]`, `[@tpl / sub]`, `![@tpl / sub]`) read and write the global `templates` store directly regardless of the active data section, and `templates` is never emitted in `root`.
2. **Define before use**: referencing `@tpl` in a value expression or valued section header requires `tpl` to exist in `templates` at that point; referencing an undefined or previously deleted (`!@tpl` / `![@tpl]`) template raises `E-REF`.
3. **Deep-copy snapshot semantics**: evaluating `@tpl` produces a full deep copy of the template node at that moment. Subsequent mutations, replacements, or deletions of `@tpl` never affect previously evaluated nodes.
4. **No implicit splicing**: `@tpl` always evaluates to a single `Node`. Referencing list templates inside `[ @a, @b ]` produces nested sublists; to concatenate elements of a list template into a target list, use `list += @a` or `list ^= @a`.

## 8. Errors

Implementations must reject any input violating the syntax or evaluation rules of this specification and distinguish the following five error codes:

| Code | Meaning |
|---|---|
| `E-SYNTAX` | Invalid UTF-8; unclosed or multiline quote; trailing junk after a quote or container; bare `[]{}` inside a bare scalar; invalid header (`[]=x`, `![]`, `[<a]=x`, `[P]={...}`); `!k=v`; empty path segment; empty inline item or RHS (`[,]`, `{k=}`); disallowed operator inside `{}`; malformed `|` pipe line; invalid `@` template name. |
| `E-DEPTH` | Container literal (`{` or `[`) nesting depth exceeds 3. |
| `E-TYPE` | Section or deletion path traverses or opens a `List`; `[P] = @tpl` references a non-scalar template; keyless mixin of a valued map into `root`; incompatible operator and target/RHS container kind (`Map` vs `List`, `-=` on a scalar, scalar RHS for `+=` / `^=` / `-=`). |
| `E-REF` | Reference to an undefined or deleted template `@name`. |
| `E-NOMATCH` | Anchor key in `[P / <anchor]` or `[P / >anchor]` does not exist in the target map. |

## 9. Complete Example

The following input concatenates a base configuration and a user patch separated by `[]`:

~~~ini
@nav_keys = [
  { accept = [Tab, Down], send = Next },
  { accept = [Up], send = Prev },
]

[schema] = imfia
name = 預設方案
switches = [
  ascii { states = [中, En] },
  full_shape { states = [半, 全] },
]

[engine]
processors = [key_binder, speller, punctuator, selector]
bindings = @nav_keys

[punct]
"/" = [／, ÷]

; --- User patch ---
[]
[schema]
name = 自訂方案

[engine / <bindings]
translator = table_translator

[engine]
processors ^= [lua_processor]
processors -= [punctuator]
bindings += [{ accept = [Return], send = Commit }]

![punct]
~~~

After evaluation, `root` contains two top-level keys, `schema` and `engine` (`punct` was removed by `![punct]`, and `@nav_keys` is omitted from output):

- `schema`: retains primary value `"imfia"`, with ordered child keys `name = "自訂方案"` and `switches` (containing two valued map nodes `"ascii"` and `"full_shape"`).
- `engine`: has primary value `null` and ordered child keys:
  1. `processors`: `["lua_processor", "key_binder", "speller", "selector"]`.
  2. `translator`: `"table_translator"` (inserted before `bindings` via `[engine / <bindings]`).
  3. `bindings`: 3 key-binding maps, where each inner `accept` list sits at literal bracket depth 3.
