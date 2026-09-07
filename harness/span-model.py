#!/usr/bin/env python3
"""What spans cost, and what each candidate would save. `docs/m1a-wire.md` §B22.

    ./harness/span-model.py             # measure, and write harness/wire/SPANS.txt
    ./harness/span-model.py --print     # print the last report and stop

**This is a model, not a gate.** Nothing here passes or fails, and
`./harness/run.py`'s criterion does not include it. It exists because §B21 left
spans at 43.4% of the Core wire format with nothing proposed for them, and
because the one thing this format's history says loudly is that a proposal about
where the bytes are should be a measurement: §B6 argued that hash-consing would
buy little and it bought 4.4x, and §B19 and §B20 each reranked the candidate list
that the version before them had written down.

So this reads what the fork writes today, and prices five encodings of the same
spans against it. Each is priced by counting the bytes it would emit, field by
field, under C10's profile — the same rules `Core.Wire.Encode` follows, so the
numbers are comparable to `harness/wire/SIZES.txt` and not to an estimate.

**A model is not a build.** §B21 predicted 481,967 bytes for the type table and
the build came in 4,018 under it, because shrinking a message's payload also
shrinks the varint length prefix around it, everywhere, and a model that prices
one message does not see that. Read every number here as a floor on the saving
rather than the saving.

Delete this file when the decision it informs is taken.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SCHEMA = REPO / "schema" / "geng" / "core" / "v4.proto"
OUT = HERE / "wire" / "SPANS.txt"
WORK = Path(tempfile.gettempdir()) / "geng-wire"

# The five fields of `Span`, in tag order.
FIELDS = ("file", "start_row", "start_col", "end_row", "end_col")


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


wire = load("wire", HERE / "wire.py")


def varint_size(n: int) -> int:
    size = 1
    while n >= 0x80:
        n >>= 7
        size += 1
    return size


def zigzag(n: int) -> int:
    return (n << 1) if n >= 0 else ((-n << 1) - 1)


def span_of(value: dict) -> tuple:
    return tuple(value["span"].get(f, 0) for f in FIELDS)


def walk(schema, name: str, value: dict, enclosing, out: list) -> None:
    """Every span in the module, paired with the nearest enclosing one.

    "Nearest enclosing" is a property of the message tree and not of a
    traversal, which is what a delta scheme needs it to be (C6): only `Expr` and
    `Binder` carry a span, so the parent of a span is the span of the innermost
    `Expr` or `Binder` it sits inside, and a module's outermost spans have none.
    """
    message = schema.messages[name]
    here = enclosing
    if "span" in value and any(f.name == "span" for f in message.fields):
        here = span_of(value)
        out.append((here, enclosing))
    for f in message.fields:
        if f.name not in value or f.is_scalar or f.type_name == "Span":
            continue
        if f.type_name not in schema.messages:
            continue
        items = value[f.name] if f.label == "repeated" else [value[f.name]]
        for item in items:
            walk(schema, f.type_name, item, here, out)


# --------------------------------------------------------------------------
# the five prices
#
# Every one of them pays, per field written, one key byte plus the varint, and
# per span written, one key byte plus one length byte for the `Span` submessage
# -- except (E), which is what removing that submessage is worth. Rule 5 is why
# a zero is free: an implicit-presence field holding its default is omitted.


def message_cost(values: list[int]) -> int:
    body = sum(1 + varint_size(v) for v in values if v)
    return 1 + varint_size(body) + body


def as_written(span: tuple) -> int:
    """(0) What the fork writes today: five absolute numbers."""
    return message_cost(list(span))


def within(span: tuple) -> list[int]:
    """(A) The end of a span, relative to its start.

    91.6% of spans start and end on the same row, so `end_row - start_row` is
    usually zero and rule 5 drops the field; when it is zero the column delta is
    small too. Nothing outside the span is consulted, so a reader stays
    stateless.
    """
    f, sr, sc, er, ec = span
    return [f, sr, sc, zigzag(er - sr), zigzag(ec - sc) if er == sr else ec]


def against_parent(span: tuple, enclosing) -> list[int]:
    """(B) A's end deltas, and the start relative to the enclosing span."""
    f, sr, sc, er, ec = span
    if enclosing is None:
        return within(span)
    return [
        zigzag(f - enclosing[0]),
        zigzag(sr - enclosing[1]),
        zigzag(sc - enclosing[2]),
        zigzag(er - sr),
        zigzag(ec - sc) if er == sr else ec,
    ]


def price(records: list, mode: str) -> int:
    total = 0
    for span, enclosing in records:
        if mode in ("C", "E") and enclosing is not None and span == enclosing:
            continue  # the field is absent, and absent means "the same"
        if mode == "0":
            total += as_written(span)
        elif mode == "A":
            total += message_cost(within(span))
        else:
            values = against_parent(span, enclosing)
            total += message_cost(values) - (2 if mode == "E" else 0)
    return total


def span_table(per_module: list) -> tuple[int, int]:
    """(D) Interning them, the way strings, names and types are interned."""
    table = occurrences = 0
    for module in per_module:
        order = sorted({span for span, _ in module})
        index = {span: i + 1 for i, span in enumerate(order)}
        for span in order:
            table += as_written(span)
        occurrences += sum(1 + varint_size(index[span]) for span, _ in module)
    return table, occurrences


# --------------------------------------------------------------------------


def collect(schema) -> tuple[list, list, int]:
    """Every span the corpus encodes, from the same dump `wire.py` reads."""
    harness = wire.load_run()
    problem = harness.TARGETS["geng-hs"].available()
    if problem:
        raise SystemExit(f"geng-hs is not available: {problem}")
    target = harness.TARGETS["geng-hs"]
    compiler = wire.Compiler(harness)

    seen: set[str] = set()
    records: list = []
    per_module: list = []
    # One census across every module, so that "the file" here is the number
    # `harness/wire/SIZES.txt` prints -- bytes charged to a message, which is
    # every byte except each file's magic and version stamp.
    census = wire.Census()
    for case in harness.load_cases(["accept"]):
        if any(f not in target.features for f in case.requires):
            continue
        out = WORK / "dump" / case.name
        shutil.rmtree(out, ignore_errors=True)
        compiler.dump(case, out)
        for path in sorted(out.glob("*.corepb")):
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)
            module = wire.decode_file(schema, data, census)
            found: list = []
            walk(schema, "Module", module, None, found)
            records += found
            per_module.append(found)
    return records, per_module, census.total()


def report(records: list, per_module: list, file_bytes: int) -> str:
    n = len(records)
    now = price(records, "0")
    lines = [
        "What spans cost in the Core wire format, and what each candidate saves.",
        "",
        "Generated by harness/span-model.py; do not edit. `docs/m1a-wire.md` §B22 is",
        "what this is for. It is a MODEL and not a gate: no encoder writes these bytes,",
        "and each number is a floor on the saving rather than the saving, because a",
        "smaller payload also shrinks the varint length prefixes around it and pricing",
        "one message cannot see that.",
        "",
        f"{len(per_module)} modules, {n} spans, {file_bytes} bytes encoded.",
        "",
        "-- what a span is today ---------------------------------------------",
        "",
        f"  spans                                    {now:>9}   {now / file_bytes:>6.1%} of the file",
        f"  per span                                 {now / n:>9.2f} bytes",
        "",
    ]

    by_field: Counter = Counter()
    for span, _ in records:
        for name, value in zip(FIELDS, span):
            if value:
                by_field[name] += 1 + varint_size(value)
    for name in FIELDS:
        got = by_field[name]
        lines.append(f"  {name:<12} {got:>9}   {got / now:>6.1%}")
    framing = 2 * n
    lines += [
        f"  {'framing':<12} {framing:>9}   {framing / now:>6.1%}   (the Span submessage's key and length)",
        "",
        "`file` is index 0 in every span the corpus produces -- one file per module --",
        "so rule 5 already omits it, and it is free whatever else happens.",
        "",
        "-- what is actually repeated ----------------------------------------",
        "",
    ]

    distinct = sum(len({s for s, _ in m}) for m in per_module)
    same = sum(1 for s, p in records if p is not None and s == p)
    one_line = sum(1 for s, _ in records if s[1] == s[3])
    kids = sum(1 for _, p in records if p is not None)
    zero_row = sum(1 for s, p in records if p is not None and s[1] == p[1])
    zero_col = sum(1 for s, p in records if p is not None and s[2] == p[2])
    back = sum(1 for s, p in records if p is not None and s[1] < p[1])
    lines += [
        f"  distinct, per module and summed          {distinct:>9}   {distinct / n:>6.1%}",
        f"  identical to the enclosing span          {same:>9}   {same / n:>6.1%}",
        f"  starting and ending on one row           {one_line:>9}   {one_line / n:>6.1%}",
        "",
        f"of the {kids} spans that have an enclosing span:",
        f"  same start_row as it                     {zero_row:>9}   {zero_row / kids:>6.1%}",
        f"  same start_col as it                     {zero_col:>9}   {zero_col / kids:>6.1%}",
        f"  starting on an EARLIER row than it       {back:>9}   {back / kids:>6.1%}",
        "",
        "-- the candidates ---------------------------------------------------",
        "",
    ]

    table, occurrences = span_table(per_module)
    candidates = [
        ("0", "as written today", now),
        ("A", "the end relative to the start", price(records, "A")),
        ("B", "A, and the start relative to the parent", price(records, "B")),
        ("C", "B, and absent when it equals the parent", price(records, "C")),
        ("D", "a span table, the way names are interned", table + occurrences),
        ("E", "C, with Span's fields inlined into Expr and Binder", price(records, "E")),
    ]
    for tag, what, cost in candidates:
        delta = "" if tag == "0" else f"{(now - cost) / now:>+7.1%} of spans"
        after = file_bytes - now + cost
        whole = "" if tag == "0" else f"   file {after:>7}  {(file_bytes - after) / file_bytes:>+6.1%}"
        lines.append(f"  {tag}  {what:<50} {cost:>9}  {delta}{whole}")
    lines += [
        "",
        f"D is the only candidate that costs more than it saves: the table is {table}",
        f"bytes and the indices are {occurrences}, against {now} for writing them out.",
        f"That is what {distinct / n:.1%} distinct means -- interning pays when a value repeats,",
        "and a span is very nearly a unique identifier for its node.",
        "",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--print", action="store_true", dest="show")
    args = parser.parse_args()

    if args.show:
        print(OUT.read_text() if OUT.exists() else f"{OUT} has not been generated")
        return 0

    schema = wire.parse_schema(SCHEMA)
    records, per_module, file_bytes = collect(schema)
    text = report(records, per_module, file_bytes)
    OUT.write_text(text)
    print(text)
    print(f"written to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
