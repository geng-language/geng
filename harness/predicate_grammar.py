#!/usr/bin/env python3
"""Holds a refinement's predicate grammar, where it is written more than once,
to one copy and to `core` (review-2026-11-21 §8.8, `docs/m4-refine-wrap.md`
§WR85).

    ./harness/predicate_grammar.py     # one line a disagreement; exit 1 if any

The compiler's parser (`Parse/Type.hs`) and canonicalizer
(`Canonicalize/Type.hs`) read the grammar's tables from one module,
`AST/Predicate.hs`: the operators, the unqualified remainders, `Bitwise`'s
methods and the `BigInt` module's functions with their operand counts, its
tests, and a container's `member`. Three things cannot read that module,
and are held to it here:

- the formatter's parser, `compiler-common`'s `Compiler/Parse/Type.geng`,
  Geng, whose operators, remainders, and qualified functions of one and of
  two operands must be the module's;
- `core`: `Bitwise`'s methods must be `class Bits`'s, with their arities;
  each remainder a method of `Basics`'s `class Integral` of two arguments;
  each `BigInt` function `BigInt`'s, of its count, each test answering a
  `Bool`; and `member` each container's, of two;
- `Canonicalize/Type.hs`'s `bigIntAnnotation`, the types it gives the
  `BigInt` module's own predicates, which must be `core`'s signatures.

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
VENDOR = REPO / "vendor" / "gren-lang"
GRAMMAR = VENDOR / "compiler" / "compiler" / "src" / "AST" / "Predicate.hs"
CANONICALIZE = VENDOR / "compiler" / "compiler" / "src" / "Canonicalize" / "Type.hs"
GENG_PARSER = VENDOR / "compiler-common" / "src" / "Compiler" / "Parse" / "Type.geng"
CORE = VENDOR / "core" / "src"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bits_table  # noqa: E402


def haskell_value(text: str, name: str) -> str:
    """The right-hand side of a top-level `name =`, to the next blank line."""
    m = re.search(rf"^{name} =\n((?:  .*\n)+)", text, re.M)
    if not m:
        raise ValueError(f"no `{name} =` in {GRAMMAR.name}")
    return m.group(1)


def strings(text: str) -> list[str]:
    return re.findall(r'"([^"]*)"', text)


def pairs(text: str) -> list[tuple[str, int]]:
    return [(n, int(k)) for n, k in re.findall(r'\("(\w+)", (\d+)\)', text)]


def grammar() -> dict:
    text = GRAMMAR.read_text()
    return {
        "operators": strings(haskell_value(text, "operators")),
        "remainders": strings(haskell_value(text, "remainders")),
        "bits": pairs(haskell_value(text, "bitsMethods")),
        "bigint": pairs(haskell_value(text, "bigIntFunctions")),
        "tests": strings(haskell_value(text, "bigIntTests")),
        "member": strings(haskell_value(text, "containerMember")),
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
    text = CANONICALIZE.read_text()
    body = re.search(r"^bigIntAnnotation name =\n((?:  .*\n)+)", text, re.M)
    if not body:
        raise ValueError("Canonicalize/Type.hs has no `bigIntAnnotation name =`")
    words = {"big": "BigInt", "int": "Int", "bool": "Bool", "int64": "Int64"}
    out = {}
    for line in body.group(1).splitlines():
        m = re.search(r'"(\w+)" -> fn \[([^\]]*)\]', line)
        if m:
            out[m.group(1)] = [words[w.strip()] for w in m.group(2).split(",")]
            continue
        m = re.search(r"n `elem` \[([^\]]*)\] -> fn \[([^\]]*)\]", line)
        if m:
            for n in strings(m.group(1)):
                out[n] = [words[w.strip()] for w in m.group(2).split(",")]
    return out


def problems() -> list[str]:
    out = []
    g = grammar()
    p = geng_parser()
    if not all(g.values()) or not all(p.values()):
        return [f"read nothing: {g}, {p}"]

    qualified = g["bits"] + g["bigint"] + [(m, 2) for m in g["member"]]
    counts: dict[str, set[int]] = {}
    for n, k in qualified:
        counts.setdefault(n, set()).add(k)
    for n, ks in sorted(counts.items()):
        if len(ks) > 1:
            out.append(f"AST.Predicate gives {n} {sorted(ks)} operands in two tables; the parser reads one count a name")

    # the formatter's parser
    if sorted(p["operators"]) != sorted(g["operators"]):
        out.append(f"the Geng parser's operators {p['operators']} are not AST.Predicate's {g['operators']}")
    if sorted(p["remainders"]) != sorted(g["remainders"]):
        out.append(f"the Geng parser's remainders {p['remainders']} are not AST.Predicate's {g['remainders']}")
    one = sorted(n for n, ks in counts.items() if ks == {1})
    two = sorted(n for n, ks in counts.items() if ks == {2})
    if sorted(p["one"]) != one:
        out.append(f"the Geng parser's oneOperand {sorted(p['one'])} is not AST.Predicate's {one}")
    if sorted(p["two"]) != two:
        out.append(f"the Geng parser's two-operand functions {sorted(p['two'])} are not AST.Predicate's {two}")

    # core
    methods, _ = bits_table.core_bits()
    if dict(g["bits"]) != methods:
        out.append(f"AST.Predicate's bitsMethods {dict(g['bits'])} are not core's class Bits {methods}")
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
            out.append(f"AST.Predicate's BigInt function {n} is not BigInt's")
            continue
        if len(sig) - 1 != k:
            out.append(f"AST.Predicate gives BigInt.{n} {k} operand(s), core {len(sig) - 1}")
        if n in g["tests"] and sig[-1] != "Bool":
            out.append(f"AST.Predicate's BigInt test {n} answers {sig[-1]} in core, not a Bool")
        if n not in anns:
            out.append(f"Canonicalize.Type's bigIntAnnotation has no type for BigInt.{n}")
        elif anns[n] != sig:
            out.append(f"Canonicalize.Type types BigInt.{n} {' -> '.join(anns[n])}, core {' -> '.join(sig)}")
    for n in g["tests"]:
        if n not in dict(g["bigint"]):
            out.append(f"AST.Predicate's BigInt test {n} is not one of its functions")
    for n in sorted(set(anns) - set(dict(g["bigint"]))):
        out.append(f"Canonicalize.Type's bigIntAnnotation types {n}, which a predicate may not call")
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
