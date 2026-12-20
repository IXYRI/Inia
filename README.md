# Inia 1.0

Inia is an `.ini`-shaped configuration format evaluated in a single top-to-bottom pass. Every node in an Inia tree is a `(value, children)` pair—combining an optional UTF-8 primary value with an optional ordered map or list—equipped with global `@templates`, ordered anchor insertions, and deterministic patch operators (`+=`, `^=`, `-=`, `!`).

~~~ini
@serif = { family = "Source Han Serif", size = 14 }

[ui] = modern
font = default { += @serif, size = 16 }
tags = [cjk, serif]

[ui]
tags += [opentype]
~~~

Evaluating this document produces an ordered map `ui` with primary value `"modern"`, where `ui / font` carries primary value `"default"` and child entries `family = "Source Han Serif"` and `size = "16"`, `ui / tags` becomes `["cjk", "serif", "opentype"]`, and `@serif` is omitted from the output tree.

The three specification editions have equal authority:

- [English](SPEC.md)
- [繁體中文](SPEC.zh-Hant.md)
- [日本語](SPEC.ja.md)

[Surface grammar](grammar.abnf) · [Conformance tests](tests/) · [0BSD license](LICENSE)
