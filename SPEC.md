# Inia 0.3

This is the English edition. `SPEC.zh-Hant.md` and `SPEC.ja.md` are parallel
editions of the same specification; no edition is declared controlling.

## 1. Writes, queries and conversion

```ini
a=|N/A(, "  x  ")
```

A query for `a` returns the Inia string `|N/A(, "  x  ")`. Conversion to a host array of strings yields `["N/A","  x  "]`: the first slot takes its default; the two spaces on either side of `x` in the second slot are content. Querying the first slot directly and converting to text likewise yields `N/A`.

An Inia document records the spelling of each assignment in document order. A query resolves the addressed value and returns Inia text that can itself be read as a value. References, selections and insertions read what their operation requires. Host conversion is separate. For the assignments `a=(x,y)` and `a="(x,y)"`, querying `a` yields `(x,y)` and `"(x,y)"` respectively: one is an array, the other is quoted text.

Inia uses `.ini` files and `;` comments. It is not the Windows profile API.

## 2. Text

Input is UTF-8. A leading BOM is ignored. CRLF and CR become LF. An LF inside
a quoted span remains part of that span.

Whitespace means SP and HTAB; other Unicode whitespace is content. Preserve each name and RHS as written, including outer whitespace. Comments and the line ending that closes the assignment are document syntax.

A comment line begins with `;` after optional whitespace. An end-of-line
comment begins at a `;` outside quotes when a whitespace character precedes
it. `a;b` therefore contains a literal semicolon. `#` is not a comment mark.

Quoting is the only escape mechanism. A `"` at the start of a token opens a
quoted span; inside it, `""` is one literal quote and the next single `"`
closes the span. Everything else is literal. A quote elsewhere is literal.

```ini
empty = ""
quote = """"
text = """a, b"
literal = a"b
```

After conversion to host text the results are respectively empty, `"`, `"a, b`, and `a"b`. Quoted text
does not become a path separator, index, operator, reference, or delimiter.

Names compare with Unicode simple case folding (CaseFolding status C and S).
Leading and trailing unquoted whitespace is ignored, and whitespace between
the characters of a name is compared as written. No Unicode normalization is
applied. `User Name` and `user name` address the same key; `User  Name` (two
spaces) and `UserName` are distinct keys. The key keeps its first spelling; each assignment still retains its own.

For `k=  x`, the query result has three characters: two spaces and `x`. Converting it to text removes the outer spaces. In `k="  x"` the spaces are quoted and remain in the converted text.

## 3. Value forms and column items

- A **single value** is one bare or quoted token, such as `east` or `"east"`.
- **Aggregates** are enclosed in `(...)` (array, including mapped object arrays) or `[...]` (object). Single values and aggregates are **whole values**.
- A **column** consists of items. `east,` is a column of one anonymous item. A bare pair `k=v` is already a one-pair column; `k=v,` terminates that same item. `"k=v"` is a single value. Pair items can supply object fields or section entries.
- A blank RHS is a **no-value**. `k=` has an RHS of length zero; `k=""` has an RHS of two quotes. No-values and columns are **loose forms**.

An unquoted ASCII comma (U+002C) terminates the preceding item. A logical line end closes an assignment and can terminate an item inside an open column. `(a,)`, `(a,,)`, `(,)` and `()` have one, two, one and zero items respectively. Recognize a complete aggregate with its mapping and default prefix before looking for top-level terminators. The fullwidth comma `，` is text.

For `part=k=v,`, querying `part` returns `k=v,` with its terminator intact. For `greeting=Hello,  world`, the queried text is `Hello,  world`; read as prose it keeps the comma and both spaces, and read as column items it gives `Hello` and `world`. Neither conversion changes the source.

When both sides of an ordinary write are loose forms, concatenate their items in document order; a no-value contributes none. If either value is whole, the new value replaces the old in full, with its own form; there is no implicit deep merge. The result of concatenation must read back as the same items in the same order; only the spelling of a new join is unspecified, not the spelling of the items being joined.

```ini
route=east,
route=
route=west,
```

A blank RHS contributes zero items when continuing a column: the result contains `east` and `west`. If the middle write is `route=""`, its whole value replaces `east`, then the final column replaces the whole value. Only `west` remains. In contrast, `(east,,west)` has three slots; the middle slot takes its applicable default (section 7).

## 4. Documents and sections

A document contains blank lines, comments, headers, key-value lines, and the
standalone `###` line. Use `###` mainly to leave a section and open the top
level again; lines before the first header already write to the root object.

```ini
[S]
a = 1
###
b = 2
```

These headers are defined:

```ini
[P]                 object section
[P()]               array section
[P(=)]              object-array section without a primary key
[P(k1=k2)]          object-array section with a mapping
[P::element]        addressed element section
[P::(condition)]    selector section
```

`P` is a path. A header opens the addressed node and gives a newly created
node the declared type. Reopening a node with another type is an error.

A section lasts until the next header, `###`, or end of document. `###` ends
the current section and returns to the root; it does not close an explicit
key-side block.

An object section contains ordinary key-value and operation lines. An array
section addresses positions or appends through columns and operations. An
object-array section contains element lines of the form `slot = value`; with
a mapping, `slot` and the first item of `value` fill the declared first-pair
fields. A selector section applies each body line to every hit in document
order.

## 5. Paths

A path joins segments with `::`, without whitespace touching the separator.

| Segment | Meaning |
|---|---|
| `name` | object key, or primary-key lookup on an object array |
| `"name"` | always a name |
| `123` | position on an array or selection; name on an object |
| `~123` | position counted from the end; `~1` is last |
| `(k=v, ...)` | condition selector |
| `(name)` | selector containing a path |
| `()` | all-elements selector |
| `((sel))` | immediate selector |
| `::name` | hidden name |

Positions start at 1. On an array or selection, position 0 and an
out-of-range reverse position are missing. On an ordinary object, numeric
segments are names: `O::0` and `O::"0"` address the same key. On an object
array, an unquoted numeric segment is a position; a numeric primary-key
value requires a quoted segment. A failed position lookup never falls back
to a primary-key lookup. For example, `P::1` is the first element, while
`P::"123"` finds the element whose primary-key value is `123`.
After an empty segment, the next segment is always a name, so `P::::1` is
the hidden name `1`.

`(k=v, ...)` selects every element satisfying all conditions. A condition
value is a string or a reference yielding a string. Missing fields do not
match; object and array fields are invalid condition values.

`(name)` is the selector form of a path. Thus `path::(sub::name)` first
resolves `path`, then applies the selector `sub::name`. A failed selector may
be deferred. `((sel))` makes the complete selector immediate.

Operations are prefixes on the address, before its first segment:

```text
!x       delete x
<x       insert before x
>x       insert after x
<        insert at the beginning
>        insert at the end
?P::x    skip a missing target
```

Write `?` before the address, as in `?P::x = 1`. It must be the first prefix.
It suppresses an applicable missing-target error immediately; it never creates
a deferred selector.

## 6. Blocks and repeated writes

Sections are implicit blocks. An explicit key-side block uses markers on the addressed key: `::(` and `::)` open and close an array, `::[` and `::]` an object. Both boundary lines can carry content.

```ini
[S]
list::( = a,
list::2 = b
list::) = c,
```

Unaddressed array items append. The opening line supplies position 1, the addressed write supplies position 2, and the closing line appends the third item. The host array is `["a","b","c"]`. With `list::1 = b` instead, the single value `b` replaces `a` and the array is `["b","c"]`.

An addressed write affects just its target, using the rule in section 3 inside and outside a block. A multi-item RHS at one position is a value at that position, not writes to successive positions. A terminal forward index may create exactly the next position of a concrete array, never skip a position. Indices on selections and reverse indices address existing hits only. Indices count expanded elements (section 8).

Duplicate pair items within one column or aggregate are distinct from successive addressed writes: if no column accumulation rule applies, report `E-DUPKEY`.

`<` and `>` insert; they do not merge objects. Operations on the same target in the same direction form one operation column applied once, or once per selected target.

## 7. Mappings and defaults

A mapping before an aggregate declares the first-pair slots of an object
array:

```text
(name=key)   slot -> name, first value -> key
(=key)       discard slot, first value -> key
(name=)      slot -> name
(=)          discard both
```

A default prefix applies to the following aggregate, as in `|default,k=v,k2=v2(...)`. `|v` supplies a value for empty slots; nested aggregates inherit it, replace it with `|w`, or reset it to the empty string with `|`. Default pairs fill only missing pairs at the current level. Explicit values (including `""`) and tombstones take precedence. An existing empty slot with no applicable default reads as an empty string.

Querying a whole aggregate retains its prefix and slots. An item taken out of it takes its default from the **source**:

```ini
src=|S(,)
dst=|D(@src,,)
```

Querying `src` returns `|S(,)`; querying `src::1` returns `S`. Querying `dst` returns `|D(S,,)`, which converts to `["S","D"]`. The source slot supplied `S`; the whole destination retains its own empty slot. Querying `dst::2` returns `D`. The extracted `S` is indistinguishable from an explicit `S`. With `(,)` and no applicable source default, the extracted value is the empty string; spell it `""` in the destination so that `D` does not replace it.

## 8. References

`@path` reads the final value. One hit returns that value; multiple hits yield an array. Expansion consumes one level, leaving each element intact rather than recursively flattening it. An index or reverse index selects a hit, another selector filters the hits, and a name projects the field from each element that has it. `(@ref)` and `[@ref]` use ordinary array and object syntax.

Replace the reference item including its terminator. Given `a=x,`, `b=(@a,b)` and `c=(@a,,b)`, querying `b` yields `(x,b)` and querying `c` yields `(x,,b)`. The second comma in `c` ends a separate empty item. Querying `a` still returns `x,`. A reference takes a value with its form; it does not replay the writes that created it.

```ini
a=(@src,z)
a::2=X
src=(p,q)
```

`a::2` addresses the second **expanded element**. The query results are `(p,X,z)` for `a` and `(p,q)` for `src`. A write whose position depends on a reference uses the expanded position. Missing references and dependency cycles are errors (section 11).

File references have distinct forms:

```ini
whole = @[file]
part = @[file]::section
text = @["file"]
```

The first two parse the file as Inia; the last reads its contents as a single text value. The parser determines the base for relative paths. Missing or invalid files and cycles are errors.

## 9. Selectors and evaluation

Resolve every address from left to right. Terminal object keys may be created
by an assignment, named fields of objects by their section or block opening, and the
next terminal forward position by section 6. Apart from these creation
rules, a missing ordinary name, index, or primary-key lookup fails
as soon as the absence is known. For an index that depends on a reference, check after expansion (section 8). A section or block declaration never creates a missing primary-key
target, an out-of-range selection hit, or a skipped array position.
When a selector has no hit, defer the
entire addressed write instead of applying it. Retry deferred writes in
document order after later writes have been applied. If a selector still has
no hit after the final retry, report E-NOMATCH. `((sel))` requires its selector
to succeed immediately. A `?` address skips its applicable missing-target
failure immediately and never enters the deferred queue. Multiple selector
hits receive the write in document order.

## 10. Primary keys

The first name in `(k1=k2)` is the primary-key field of the array. All
declarations for one array must use the same `k1`. Primary-key values are
unique in the final array.

In a mapped object-array element line, the left-hand `slot` supplies text to
the mapping; a numeric slot such as `123 = value` supplies the string `123`.
This construction form is distinct from a numeric segment in an address.
Later lookup of that numeric primary-key value uses quotes as in section 5.

Compare selector conditions using the applicable field defaults. References read the final value after deferred selections; handle defaults according to what is read (section 7). Externally returned members omit hidden keys and tombstones.

## 11. Errors

An implementation must reject input with undefined syntax or semantics. The
following names describe the main failures:

| Code | Meaning |
|---|---|
| E-SYNTAX | malformed text, value, header, quote, or block |
| E-TYPE | incompatible node type or operation |
| E-INDEX | missing left-hand position |
| E-NOMATCH | missing ordinary or selector target |
| E-NOPK | name lookup on an array without a primary key |
| E-PKDECL / E-PKDUP | inconsistent primary-key declaration / duplicate primary-key value |
| E-CYCLE / E-DANGLING | reference or deferred-address cycle / missing target |
| E-DUPKEY | duplicate item with no legal column aggregation |
| E-DELVAL | deletion written with a value |

## 12. Small complete example

```ini
title = demo

[services(name=id)]
A = url-a, env=prod
B = url-b, env=dev
C = url-c, env=prod

[services::(env=prod)]
enabled = yes

[result]
names = (@services::()::name)
```

The selector edits `A` and `C`. Querying `result::names` and converting the result to an array of strings yields `["A","B","C"]`.
