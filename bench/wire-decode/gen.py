#!/usr/bin/env python3
"""Writes src/Schema.geng from schema/geng/core/v7.proto: for each message, what
a length-delimited field of each number holds, which is all a walker needs to
know to go into every message of a `.corepb` and no further.

    ./gen.py
"""

import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROTO = HERE.parent.parent / "schema" / "geng" / "core" / "v7.proto"
SCALARS = {"uint32", "uint64", "int32", "int64", "sint32", "sint64", "bool",
           "fixed32", "fixed64", "sfixed32", "sfixed64", "double", "float"}


def main() -> None:
    text = re.sub(r"//[^\n]*", "", PROTO.read_text())
    enums = set(re.findall(r"^enum (\w+)", text, re.M))
    messages: dict[str, list[tuple[bool, str, int]]] = {}
    current = None
    for line in text.splitlines():
        if m := re.match(r"^message (\w+)", line):
            current = messages.setdefault(m.group(1), [])
        elif re.match(r"^\S", line):
            current = None if not line.startswith("}") else None
        elif current is not None and (m := re.match(r"\s+(repeated |optional )?(\w+) \w+ = (\d+);", line)):
            current.append((m.group(1) == "repeated ", m.group(2), int(m.group(3))))
    ids = {name: i + 1 for i, name in enumerate(messages)}
    out = [
        "module Schema exposing (child, module_, program)",
        "",
        "{-| Written by `gen.py` from `schema/geng/core/v7.proto`; do not edit.",
        "",
        "`child message number` is what a length-delimited field holds: a message's",
        "number, -1 for packed varints, and 0 for bytes or a string.",
        "-}",
        "",
        "",
        "module_ : Int",
        f"module_ =\n    {ids['Module']}",
        "",
        "",
        "program : Int",
        f"program =\n    {ids['Program']}",
        "",
        "",
        "child : Int -> Int -> Int",
        "child message number =",
        "    when message is",
    ]
    for name, fields in messages.items():
        arms = []
        for repeated, kind, number in fields:
            if kind in ids:
                arms.append((number, ids[kind]))
            elif repeated and (kind in SCALARS or kind in enums):
                arms.append((number, -1))
        if not arms:
            continue
        out.append(f"        {ids[name]} ->")
        out.append("            when number is")
        for number, value in arms:
            out.append(f"                {number} ->\n                    {value}\n")
        out.append("                _ ->\n                    0\n")
    out.append("        _ ->\n            0\n")
    (HERE / "src" / "Schema.geng").write_text("\n".join(out).rstrip() + "\n")


if __name__ == "__main__":
    main()
