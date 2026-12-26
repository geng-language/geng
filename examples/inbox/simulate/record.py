"""Sessions recorded by util-linux's `script`, as a Geng module (geng-lang
docs/m4-terminal.md §TU35, Dgmk127).

    python3 record.py           # writes src/Recorded.geng from recordings/
    python3 record.py --check   # fails if src/Recorded.geng is not what it writes

A recording is two files in recordings/, made by

    script -m advanced -I NAME.in -T NAME.timing -c 'node inbox-node'

NAME.timing has a line `I <seconds since the last read> <bytes>` for each
read and `H ... COLUMNS` and `LINES` lines for the size; NAME.in has a header
line, the bytes read, and a footer. Each becomes `NAME : Recording`, its
reads in milliseconds. A read that is not whole UTF-8 is refused, since a
read is given to the program as a String.
"""

import pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent


def recording(name):
    timing = (HERE / "recordings" / (name + ".timing")).read_text().splitlines()
    data = (HERE / "recordings" / (name + ".in")).read_bytes()
    data = data[data.index(b"\n") + 1:]
    size = {}
    reads = []
    at = 0
    for line in timing:
        parts = line.split(" ", 2)
        if parts[0] == "H" and parts[2].split(" ")[0] in ("COLUMNS", "LINES"):
            key, value = parts[2].split(" ")
            size[key] = int(value)
        elif parts[0] == "I":
            count = int(parts[2])
            chunk = data[at:at + count]
            at += count
            try:
                text = chunk.decode("utf-8")
            except UnicodeDecodeError:
                sys.exit(f"{name}: the read at byte {at - count} is not whole UTF-8")
            reads.append((round(float(parts[1]) * 1000, 3), text))
    if not data[at:].startswith(b"\nScript done"):
        sys.exit(f"{name}: the input log holds {len(data) - at} bytes the timing log does not count")
    return size, reads


def literal(text):
    out = []
    for c in text:
        if c == '"' or c == "\\":
            out.append("\\" + c)
        elif ord(c) < 0x20 or ord(c) == 0x7F:
            out.append("\\u{%04X}" % ord(c))
        else:
            out.append(c)
    return '"' + "".join(out) + '"'


def module():
    names = sorted(p.stem for p in (HERE / "recordings").glob("*.timing"))
    lines = [
        "module Recorded exposing (" + ", ".join(["Recording"] + names) + ")",
        "",
        "{-| Sessions recorded with `script`, written by `record.py` from",
        "`recordings/`: do not edit. -}",
        "",
        "",
        "{-| A terminal's size, and what was read from it, each read with the",
        "milliseconds since the one before. -}",
        "type alias Recording =",
        "    { size : { columns : Int, rows : Int }, reads : Array { after : Float, bytes : String } }",
    ]
    for name in names:
        size, reads = recording(name)
        lines += ["", "", f"{name} : Recording", f"{name} =",
                  f"    {{ size = {{ columns = {size['COLUMNS']}, rows = {size['LINES']} }}",
                  "    , reads ="]
        for i, (after, text) in enumerate(reads):
            lines.append(("        [ " if i == 0 else "        , ") + f"{{ after = {after}, bytes = {literal(text)} }}")
        lines += ["        ]", "    }"]
    return "\n".join(lines) + "\n"


target = HERE / "src" / "Recorded.geng"
if sys.argv[1:] == ["--check"]:
    if not target.exists() or target.read_text() != module():
        sys.exit("src/Recorded.geng is not what record.py writes from recordings/; run python3 record.py")
else:
    target.write_text(module())
