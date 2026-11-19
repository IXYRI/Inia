# Inia 0.3

Inia is an `.ini`-shaped configuration format. Each assignment retains its spelling. Queries resolve addresses and references and return Inia text. The caller can then convert the result to a host string, array or object.

~~~ini
src=|S(,)
dst=|D(@src,,)
~~~

Querying `src` returns `|S(,)`. Querying `dst` returns `|D(S,,)`, which converts to the array `["S","D"]`.

The three specification editions have equal authority.

- [English](SPEC.md)
- [繁體中文](SPEC.zh-Hant.md)
- [日本語](SPEC.ja.md)

[Surface grammar](grammar.abnf) · [Conformance examples](tests/) · [Revisions](REVISIONS.md) · [0BSD license](LICENSE)
