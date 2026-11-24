#!/usr/bin/env python3
"""Holds the refinement checker's table of what `core`'s functions do with
elements to `core`'s signatures (review-2026-11-21 R21,
`docs/m4-refine-wrap.md` §WR78).

    ./harness/element_table.py        # one line a disagreement; exit 1 if any

Each row of `packages/refine/src/Geng/Refine/Check/Table.geng` is one line,
`row "Module" "name" [ roles ] result`, naming a function of `core`, the
role of each of its arguments (`Container`, `Callback`, `Value`) and of its
result. The function's signature is read from `vendor/gren-lang/core/src`,
its arguments' types split at the top-level arrows, each refinement's binder
and `where` dropped, and each type given its role: a function type is a
`Callback`; one whose head is `Array`, `Builder`, `Set`, `Dict`, `Maybe`,
`Result` or `String` a `Container`; any other a `Value`. A row whose
function is missing, takes another number of arguments, or has an argument
or result in another role fails: a reordered argument or a renamed function
in `core` is caught here, not believed. The refine suite's `Test.Table`
holds each row's effect to its roles.

The refine gate (`harness/refine.py`) runs it as its `element-table` case.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TABLE = REPO / "packages" / "refine" / "src" / "Geng" / "Refine" / "Check" / "Table.geng"
CORE = REPO / "vendor" / "gren-lang" / "core" / "src"

CONTAINERS = {"Array", "Builder", "Set", "Dict", "Maybe", "Result", "String"}

ROW = re.compile(r'^\s*(?:, )?row "([\w.]+)" "(\w+)" \[([^\]]*)\] (\w+)')


def rows() -> list[tuple[str, str, list[str], str]]:
    out = []
    for line in TABLE.read_text().splitlines():
        m = ROW.search(line)
        if m and not line.lstrip().startswith("row :"):
            roles = [r.strip() for r in m.group(3).split(",") if r.strip()]
            out.append((m.group(1), m.group(2), roles, m.group(4)))
    return out


def signature(module: str, name: str) -> str | None:
    path = CORE / (module.replace(".", "/") + ".geng")
    if not path.exists():
        return None
    lines = path.read_text().splitlines()
    for i, line in enumerate(lines):
        if line.startswith(name + " :"):
            text = line[len(name) + 2 :]
            j = i + 1
            while j < len(lines) and lines[j].startswith(" "):
                text += " " + lines[j].strip()
                j += 1
            return text.strip()
    return None


def split_top(text: str, sep: str) -> list[str]:
    """`text` split at each `sep` outside brackets."""
    parts, depth, start, i = [], 0, 0, 0
    while i < len(text):
        c = text[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif depth == 0 and text.startswith(sep, i):
            parts.append(text[start:i])
            i += len(sep)
            start = i
            continue
        i += 1
    parts.append(text[start:])
    return [p.strip() for p in parts]


def enclosed(text: str) -> bool:
    """Whether `text` is one parenthesized group."""
    if not text.startswith("("):
        return False
    depth = 0
    for i, c in enumerate(text):
        depth += c in "([{"
        depth -= c in ")]}"
        if depth == 0:
            return i == len(text) - 1
    return False


def role(text: str) -> str:
    text = text.strip()
    while enclosed(text):
        inner = text[1:-1].strip()
        binder = re.match(r"(?:taken\s+)?[a-z_]\w*\s*:\s*", inner)
        if binder and len(split_top(inner, ":")) == 2:
            inner = split_top(inner[binder.end() :], " where ")[0]
        text = inner
    if len(split_top(text, "->")) > 1:
        return "Callback"
    head = text.split()[0] if text.split() else ""
    return "Container" if head in CONTAINERS else "Value"


def roles_of(sig: str) -> tuple[list[str], str]:
    parts = split_top(sig, "=>")
    sig = parts[-1]
    pieces = split_top(sig, "->")
    return [role(p) for p in pieces[:-1]], role(pieces[-1])


def problems() -> list[str]:
    out = []
    table = rows()
    if not table:
        return [f"no rows read from {TABLE.relative_to(REPO)}"]
    for module, name, want_args, want_result in table:
        sig = signature(module, name)
        where = f"{module}.{name}"
        if sig is None:
            out.append(f"{where}: no such function in core")
            continue
        args, result = roles_of(sig)
        if len(args) != len(want_args):
            out.append(f"{where}: takes {len(args)} arguments, the row says {len(want_args)}: {sig}")
            continue
        for i, (got, want) in enumerate(zip(args, want_args)):
            if got != want:
                out.append(f"{where}: argument {i} is a {got}, the row says {want}: {sig}")
        if result != want_result:
            out.append(f"{where}: its result is a {result}, the row says {want_result}: {sig}")
    return out


def main() -> int:
    found = problems()
    for p in found:
        print(p)
    print(f"{len(rows())} rows, {len(found)} disagree with core")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
