#!/usr/bin/env python3
"""Holds a refinement's predicate grammar, where it is written more than once,
to one copy and to `core` (review-2026-11-21 §8.8, `docs/m4-refine-wrap.md`
§WR85).

    ./harness/predicate_grammar.py     # one line a disagreement; exit 1 if any

The front end's canonicalizer, `internal/front`'s `Canonicalize/Type.geng`, has
the grammar's tables: the operators, the unqualified remainders, `Bitwise`'s
methods and the `BigInt` module's functions with their operand counts, and its
tests. A container's `member` is the one qualified function outside them. What
is written again elsewhere is held to those here:

- the front end's own parser, `internal/front`'s `Parser/Type.geng`, whose
  operators, remainders and qualified functions with their counts must be the
  canonicalizer's;
- the formatter's parser, `std/compiler`'s `Compiler/Parse/Type.geng`, whose
  operators, remainders, and qualified functions of one and of two operands
  must be too;
- `core`: `Bitwise`'s methods must be `class Bits`'s, with their arities;
  each remainder a method of `Basics`'s `class Integral` of two arguments;
  each `BigInt` function `BigInt`'s, of its count, each test answering a
  `Bool`; and `member` each container's, of two;
- the canonicalizer's `bigIntAnnotation`, the types it gives the `BigInt`
  module's own predicates, which must be `core`'s signatures.

And the parser reads a qualified function's count by its name alone, before
the module is known, so no name may have two counts in the module's tables.

The refine gate (`harness/refine.py`) runs it as its `predicate-grammar`
case.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FRONT = REPO / "internal" / "front" / "src" / "Geng" / "Front"
CANONICALIZE = FRONT / "Canonicalize" / "Type.geng"
PARSER = FRONT / "Parser" / "Type.geng"
GENG_PARSER = REPO / "std" / "compiler" / "src" / "Compiler" / "Parse" / "Type.geng"
CORE = REPO / "std" / "core" / "src"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bits_table  # noqa: E402


def value(path: Path, name: str) -> str:
    """The right-hand side of a top-level `name =`, to the next blank line."""
    m = re.search(rf"^{name} =\n((?:    .*\n)+)", path.read_text(), re.M)
    if not m:
        raise ValueError(f"no `{name} =` in {path.relative_to(REPO)}")
    return m.group(1)


def strings(text: str) -> list[str]:
    return re.findall(r'"([^"]*)"', text)


def pairs(text: str) -> list[tuple[str, int]]:
    return [(n, int(k)) for n, k in re.findall(r'name = "(\w+)", arity = (\d+)', text)]


def grammar() -> dict:
    return {
        "operators": strings(value(CANONICALIZE, "operators")),
        "remainders": strings(value(CANONICALIZE, "remainders")),
        "bits": pairs(value(CANONICALIZE, "bitsMethods")),
        "bigint": pairs(value(CANONICALIZE, "bigIntFunctions")),
        "tests": strings(value(CANONICALIZE, "bigIntTests")),
        "member": ["member"],
    }


def front_parser() -> dict:
    return {
        "operators": strings(value(PARSER, "predicateOperators")),
        "remainders": strings(value(PARSER, "remainders")),
        "qualified": pairs(value(PARSER, "qualifiedArities")),
    }


def geng_parser() -> dict:
    text = GENG_PARSER.read_text()
    ops = re.search(r'Array\.member op \[ ("\+".*?) \]', text)
    rem = re.search(r"^remainders =\n((?:    .*\n)+)", text, re.M)
    two = re.search(r"^bitOperations =\n((?:    .*\n)+)", text, re.M)
    one = re.search(r"^oneOperand =\n((?:    .*\n)+)", text, re.M)
    if not (ops and rem and two and one):
        raise ValueError(f"{GENG_PARSER.name}: the operators, `remainders`, `bitOperations` or `oneOperand` not found")
    return {
        "operators": strings(ops.group(1)),
        "remainders": strings(rem.group(1)),
        "two": strings(two.group(1)),
        "one": strings(one.group(1)),
    }


def signature(path: Path, name: str) -> list[str] | None:
    """`name`'s top-level signature in `path`, its constraints dropped, split
    at its arrows; `None` when it has none."""
    m = re.search(rf"^{name} : (.+)$", path.read_text(), re.M)
    if not m:
        return None
    sig = m.group(1)
    if "=>" in sig:
        sig = sig.split("=>", 1)[1]
    return bits_table.arrows(sig.strip())


def annotations() -> dict[str, list[str]]:
    """`bigIntAnnotation`'s types, by function, each as `core` writes it."""
    body = re.search(r"^bigIntAnnotation name =\n((?:(?:    .*)?\n)+?)\n\n", CANONICALIZE.read_text(), re.M)
    if not body:
        raise ValueError("Canonicalize/Type.geng has no `bigIntAnnotation name =`")
    words = {"big": "BigInt", "int": "Int", "bool": "Bool", 'basic "Int64"': "Int64"}
    out = {}
    for test, types in re.findall(r"if (.+) then\n +fn \[ (.+) \]\n", body.group(1)):
        for n in strings(test):
            out[n] = [words[w.strip()] for w in types.split(",")]
    return out


def problems() -> list[str]:
    out = []
    g = grammar()
    p = geng_parser()
    f = front_parser()
    if not all(g.values()) or not all(p.values()) or not all(f.values()):
        return [f"read nothing: {g}, {p}, {f}"]

    qualified = g["bits"] + g["bigint"] + [(m, 2) for m in g["member"]]
    counts: dict[str, set[int]] = {}
    for n, k in qualified:
        counts.setdefault(n, set()).add(k)
    for n, ks in sorted(counts.items()):
        if len(ks) > 1:
            out.append(f"the canonicalizer gives {n} {sorted(ks)} operands in two tables; the parser reads one count a name")

    # the front end's parser
    for name in ("operators", "remainders"):
        if sorted(f[name]) != sorted(g[name]):
            out.append(f"the front end's parser's {name} {f[name]} are not the canonicalizer's {g[name]}")
    if sorted(f["qualified"]) != sorted((n, k) for n, ks in counts.items() for k in ks):
        out.append(f"the front end's parser's qualifiedArities {sorted(f['qualified'])} are not the canonicalizer's {sorted(set(qualified))}")

    # the formatter's parser
    if sorted(p["operators"]) != sorted(g["operators"]):
        out.append(f"the formatter's parser's operators {p['operators']} are not the canonicalizer's {g['operators']}")
    if sorted(p["remainders"]) != sorted(g["remainders"]):
        out.append(f"the formatter's parser's remainders {p['remainders']} are not the canonicalizer's {g['remainders']}")
    one = sorted(n for n, ks in counts.items() if ks == {1})
    two = sorted(n for n, ks in counts.items() if ks == {2})
    if sorted(p["one"]) != one:
        out.append(f"the formatter's parser's oneOperand {sorted(p['one'])} is not the canonicalizer's {one}")
    if sorted(p["two"]) != two:
        out.append(f"the formatter's parser's two-operand functions {sorted(p['two'])} are not the canonicalizer's {two}")

    # core
    methods, _ = bits_table.core_bits()
    if dict(g["bits"]) != methods:
        out.append(f"the canonicalizer's bitsMethods {dict(g['bits'])} are not core's class Bits {methods}")
    integral = re.search(r"^class Integral a where\n((?:    .*\n)+)", (CORE / "Basics.geng").read_text(), re.M)
    integral_methods = {}
    for line in (integral.group(1) if integral else "").splitlines():
        m = re.match(r"^\s+(\w+) : (.+)$", line)
        if m:
            integral_methods[m.group(1)] = len(bits_table.arrows(m.group(2))) - 1
    for n in g["remainders"]:
        if integral_methods.get(n) != 2:
            out.append(f"the remainder {n} is not a method of two arguments of core's class Integral")
    anns = annotations()
    for n, k in g["bigint"]:
        sig = signature(CORE / "BigInt.geng", n)
        if sig is None:
            out.append(f"the canonicalizer's BigInt function {n} is not BigInt's")
            continue
        if len(sig) - 1 != k:
            out.append(f"the canonicalizer gives BigInt.{n} {k} operand(s), core {len(sig) - 1}")
        if n in g["tests"] and sig[-1] != "Bool":
            out.append(f"the canonicalizer's BigInt test {n} answers {sig[-1]} in core, not a Bool")
        if n not in anns:
            out.append(f"the canonicalizer's bigIntAnnotation has no type for BigInt.{n}")
        elif anns[n] != sig:
            out.append(f"the canonicalizer types BigInt.{n} {' -> '.join(anns[n])}, core {' -> '.join(sig)}")
    for n in g["tests"]:
        if n not in dict(g["bigint"]):
            out.append(f"the canonicalizer's BigInt test {n} is not one of its functions")
    for n in sorted(set(anns) - set(dict(g["bigint"]))):
        out.append(f"the canonicalizer's bigIntAnnotation types {n}, which a predicate may not call")
    for container in ("Array", "Set", "Dict"):
        for n in g["member"]:
            sig = signature(CORE / f"{container}.geng", n)
            if sig is None or len(sig) != 3:
                out.append(f"{container}.{n} is not a function of two arguments in core")
    return out


def main() -> int:
    found = problems()
    for p in found:
        print(p)
    if not found:
        g = grammar()
        print(
            f"{len(g['operators'])} operators, {len(g['remainders'])} remainders, "
            f"{len(g['bits'])} Bitwise methods and {len(g['bigint'])} BigInt functions agree"
        )
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
