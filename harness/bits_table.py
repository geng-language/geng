#!/usr/bin/env python3
"""Holds the refinement checker's bit operations, and the oracle's, to
`core`'s (review-2026-11-21 §8.8, `docs/m4-refine-wrap.md` §WR82).

    ./harness/bits_table.py        # one line a disagreement; exit 1 if any

Three places say which bit operations there are and how many arguments each
takes, and two say which types they are at:

- `core`: `Bitwise`'s `class Bits` (its methods, their arities) and its
  `instance Bits` declarations (the types), and `BigInt`'s own functions;
- the checker: `Geng.Refine.Width.bitsArity`, a branch for a fixed-width
  type and one for `BigInt`, and `Width.all`'s types, each `signed` or
  `unsigned` and its bits;
- the oracle: `oracle_bits.BIT_METHODS` and `oracle_bits.TYPES`.

`core` is the authority. The checker's fixed-width branch must be `Bits`'s
methods exactly, with their arities; its `BigInt` branch must name only
`BigInt` functions of that arity whose result is a `BigInt` (an `OBits`
call keeps its operands' type), and every function `BigInt` has under a
`Bits` method's name must be there unless its result is not a `BigInt`
(`popCount`, whose result is an `Int`). `Width.all`'s fixed-width types
must be `Bits`'s instances, and the oracle's table and types the checker's.

The refine gate (`harness/refine.py`) runs it as its `bits-table` case.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WIDTH = REPO / "packages" / "refine" / "src" / "Geng" / "Refine" / "Width.geng"
CORE = REPO / "vendor" / "gren-lang" / "core" / "src"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oracle_bits  # noqa: E402

SIGNATURE = re.compile(r"^\s*(\w+) : (.+)$")


def arrows(signature: str) -> list[str]:
    """A signature's arguments and result, split at its top-level arrows."""
    parts, depth, current = [], 0, ""
    i = 0
    while i < len(signature):
        c = signature[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        if depth == 0 and signature.startswith("->", i):
            parts.append(current.strip())
            current = ""
            i += 2
            continue
        current += c
        i += 1
    parts.append(current.strip())
    return parts


def core_bits() -> tuple[dict[str, int], set[str]]:
    """`Bitwise.Bits`'s methods with their arities, and its instances."""
    text = (CORE / "Bitwise.geng").read_text()
    block = re.search(r"^class Bits a where\n((?:    .*\n)+)", text, re.M)
    if not block:
        raise ValueError("Bitwise.geng has no `class Bits a where`")
    methods = {}
    for line in block.group(1).splitlines():
        m = SIGNATURE.match(line)
        if m:
            methods[m.group(1)] = len(arrows(m.group(2))) - 1
    instances = set(re.findall(r"^instance Bits (\w+) where", text, re.M))
    return methods, instances


def core_bigint() -> dict[str, list[str]]:
    """`BigInt`'s top-level signatures, each split at its arrows."""
    out = {}
    for line in (CORE / "BigInt.geng").read_text().splitlines():
        m = re.match(r"^(\w+) : (.+)$", line)
        if m:
            out[m.group(1)] = arrows(m.group(2))
    return out


def string_list(text: str) -> list[str]:
    return re.findall(r'"(\w+)"', text)


def width_table() -> tuple[dict[str, int], dict[str, int], dict[str, tuple[int, bool]]]:
    """`bitsArity`'s two branches, and `Width.all`'s fixed-width types."""
    text = WIDTH.read_text()
    body = re.search(r"^bitsArity width name =\n((?:    .*\n|\n)+)", text, re.M)
    if not body:
        raise ValueError("Width.geng has no `bitsArity width name =`")
    branches = re.split(r"^        Nothing ->$", body.group(1), flags=re.M)
    if len(branches) != 2:
        raise ValueError("bitsArity is not two branches, `Just _` and `Nothing`")

    def arities(branch: str) -> dict[str, int]:
        out = {}
        for m in re.finditer(r'name == "(\w+)"(?: \|\| name == "(\w+)")*|Array\.member name \[([^\]]*)\]', branch):
            # each `if` names its methods, then says `Just n`
            rest = branch[m.end() :]
            n = re.search(r"Just (\d+)", rest)
            if not n:
                raise ValueError(f"bitsArity names {m.group(0)!r} with no `Just n` after it")
            names = re.findall(r'"(\w+)"', m.group(0)) if m.group(3) is None else string_list(m.group(3))
            for name in names:
                out[name] = int(n.group(1))
        return out

    fixed, big = arities(branches[0]), arities(branches[1])
    all_ = re.search(r"^all =\n((?:    .*\n)+)", text, re.M)
    if not all_:
        raise ValueError("Width.geng has no `all =`")
    types: dict[str, tuple[int, bool]] = {}
    for line in all_.group(1).splitlines():
        m = re.search(r'\b(signed|unsigned) "(\w+)" (\d+)', line)
        if m:
            types[m.group(2)] = (int(m.group(3)), m.group(1) == "signed")
        elif re.search(r"\bint\b", line):
            types["Int"] = (32, True)
    return fixed, big, types


def problems() -> list[str]:
    out = []
    methods, instances = core_bits()
    bigint = core_bigint()
    fixed, big, types = width_table()
    if not methods or not fixed or not big or not types:
        return [f"read nothing: {len(methods)} Bits methods, {len(fixed)} + {len(big)} bitsArity names, {len(types)} types"]

    for name in sorted(set(methods) | set(fixed)):
        if name not in fixed:
            out.append(f"Width.bitsArity at a fixed width does not have Bits's {name}")
        elif name not in methods:
            out.append(f"Width.bitsArity at a fixed width has {name}, which Bits does not")
        elif methods[name] != fixed[name]:
            out.append(f"Width.bitsArity gives {name} {fixed[name]} argument(s), Bits {methods[name]}")

    for name, n in sorted(big.items()):
        sig = bigint.get(name)
        if sig is None:
            out.append(f"Width.bitsArity at BigInt has {name}, which BigInt does not")
        elif len(sig) - 1 != n:
            out.append(f"Width.bitsArity gives BigInt's {name} {n} argument(s), BigInt {len(sig) - 1}")
        elif sig[-1] != "BigInt":
            out.append(f"Width.bitsArity at BigInt has {name}, whose result is {sig[-1]}, not a BigInt")
    for name in sorted(set(methods) & set(bigint)):
        if name not in big and bigint[name][-1] == "BigInt":
            out.append(f"Width.bitsArity at BigInt does not have BigInt's {name}")

    if set(types) != instances:
        out.append(f"Width.all's fixed-width types {sorted(types)} are not Bits's instances {sorted(instances)}")

    if oracle_bits.BIT_METHODS != fixed:
        out.append(f"oracle_bits.BIT_METHODS {oracle_bits.BIT_METHODS} is not Width.bitsArity's {fixed}")
    if oracle_bits.TYPES != types:
        out.append(f"oracle_bits.TYPES {oracle_bits.TYPES} is not Width.all's {types}")
    return out


def main() -> int:
    found = problems()
    for p in found:
        print(p)
    if not found:
        methods, instances = core_bits()
        print(f"{len(methods)} methods at {len(instances)} types, and BigInt's, agree with core")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
