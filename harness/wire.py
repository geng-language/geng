#!/usr/bin/env python3
"""The Core wire format's gate. `docs/m1a-wire.md` §B12.

    ./harness/wire.py                  # every check
    ./harness/wire.py -f pattern       # only cases whose name contains "pattern"
    ./harness/wire.py --reports        # print the generated reports and stop

`docs/core.md` C10 wants one thing above everything: that two independently
written frontends produce **byte-identical** Core for the same program. There is
one frontend today, so that test cannot run. What can run is the half of it that
does not need a second *frontend* — a second **codec**.

So this file is one. It parses `schema/geng/core/v7.proto` and drives a
protobuf encoder and decoder from the schema alone, in a different language,
written to a different strategy: the compiler's reader, `Geng.Core.Wire`, walks
the schema's fields in order and takes each one if it is next (which is how it
enforces rule 1 for free), while this one reads records in stream order and checks the ordering
afterwards. Two implementations that agree by construction would prove nothing;
these do not.

Seven checks, and two of them are reports rather than pass/fail:

  1. **Schema agreement.** Every `.corepb` the fork writes decodes here, using
     the schema and nothing else. A tag that drifted between `v7.proto` and
     `Core.Wire.Encode` fails here and nowhere else — there is no `protoc` in
     the toolchain and D88 says there will not be one, so this parser is what
     keeps the schema from becoming a document nothing reads.
  2. **Canonical form.** What decodes is re-encoded and byte-compared. This is
     the check structural equality cannot make: a field written at the wrong
     position round-trips through equality perfectly.
  3. **The reader refuses.** A table of authored malformed files — §B7's list,
     one entry per rule, plus the three tables' invariants — fed to this
     reader, and to the compiler's in check 6. Both must refuse, bar the ones
     the schema cannot express, marked and explained. These are **authored,
     not captured** (D68): the bytes are written out here as the specification
     of §B7, not recorded from a run.
  4. **Where the bytes go** (`harness/wire/SIZES.txt`). D89 built the flat
     encoding first precisely so that §B6's interning would be decided by a
     measurement rather than by arithmetic, and this is the measurement: bytes
     attributed to the message that owns them, split by whether they sit under
     a `Type`. It said names were 69% of the file, which is what D92 acted on,
     and it is how D92's own effect is read off.
  5. **What the corpus encoded** (`harness/wire/COVERAGE.txt`). Which of Core's
     21 expression nodes, 7 pattern forms and 8 literal constructors actually
     appear, before the passes and after them. "The round-trip passes" must
     not be read as "the codec is exercised" — this report is what stops it
     being.

Since D343 (`docs/m1a-wire.md` §B25) every case is dumped twice: the program as
the frontend lowered it, and under `passed/` the same program after
`Core.Pass`, which is what a backend reads. Checks 1, 2, 5, 6 and 7 cover both;
check 4 is the pre-pass Core alone, so D92's measurement reads as it did.

`core-golden.py`'s probes are built too, since D825 (`docs/m4-refine.md`
§RF18): `probe/refined-signatures` holds every shape the signature table has,
proved or not, and is built with `GENG_UNCHECKED_REFINEMENTS`; the corpus's
refined programs (`accept/refinements-checked`) are only those the checker
proves (D833). A probe's
module goes through checks 1, 2 and 6 to 9, and stays out of the reports, which measure the corpus.
  6. **The generated codec and Core's Geng reader** (`docs/m1b-protobuf.md` §Q6
     gate 1, §Q18, §Q19). A third codec, the one `geng generate protobuf` writes from
     `v7.proto`, and `Geng.Core.Wire.read` over it, both in
     `internal/core-wire`, compiled with `harness/wire-codec/Main.geng` on
     `geng-hs`. Every distinct module must decode, encode back to the same
     bytes, pass `canonical` and be read; each file of check 3 must get the
     three answers `GENG_SAYS` authors for it. `canonical` accepts the files
     only the Core layer can refuse, and `read` refuses every file of check 3,
     the four the Python reader cannot refuse included.
  7. **The Geng model's round trip** (`docs/m2-seam.md` §DS6.8, D381). The
     same program reads every distinct module into `Geng.Core` — a value with
     no tables in it and no span deltas — and writes it back. The bytes must
     be identical. Check 2 is a codec re-encoding what it decoded, which the
     tables survive untouched; this one throws them away and builds them again
     from the content, so what it holds is D92's order, D93's, D94's height
     ordering and hash-consing, and D95's four deltas, in a second
     implementation in another language. It is the half of C10 that does not
     need a second *frontend*, one layer above check 2.
  8. **The wrong message** (D379). Each file is asked for the message its
     header's kind does not name: `readProgram` of every distinct module and
     every authored one, `read` of the authored program and of
     `kind-says-program`, whose bytes are a module's. Each must be refused by
     name, `WantedProgram` or `WantedModule`, and a file whose header is
     broken must be refused for the header first, since the kind is read from
     it. Every other caller asks for the message the kind names, so this is
     the only thing that reaches either refusal.
  9. **`canonical` against the comparison it replaced** (D550,
     `docs/m3-bytes-access.md` §BA16). `canonical` decides by C10's rules,
     checked as each field is read, and no longer re-encodes. The same program
     takes every distinct module and every authored file, and `MUTATIONS`
     edits of each, and `canonical` must accept exactly those that `decode`
     reads and `Protobuf.Encode` writes back byte for byte, but for an unknown
     field or enum number, which `decode` keeps and `canonical` refuses.

The whole-program half of the serializer's gate is not here: it is
`harness/run.py`'s `geng-hs-wire` target (D90), which runs the corpus through
the bytes and fails on a program that computes a different answer.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import importlib.util
import json
import os
import queue
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field as dcfield
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SCHEMA = REPO / "schema" / "geng" / "core" / "v7.proto"
CODEC = HERE / "wire-codec"
OUT = HERE / "wire"
WORK = Path(tempfile.gettempdir()) / "geng-wire"

# The subdirectory of a case's dump holding its post-pass Core.
PASSED = "passed"

MAGIC = b"GENGCORE"
SCHEMA_VERSION = 7

# D379: the header says which message the file holds. Version 6 and before held
# a `Module` and nothing else.
KIND_MODULE = 0
KIND_PROGRAM = 1
KINDS = {KIND_MODULE: "Module", KIND_PROGRAM: "Program"}

# The header of a module file, which is what every fixture below but the
# header's own cases starts with.
HEADER = MAGIC + bytes([SCHEMA_VERSION, KIND_MODULE])


# --------------------------------------------------------------------------
# the schema
#
# A parser for the dialect `v7.proto` uses and no more: message, enum, oneof,
# optional, repeated, and comments. It is deliberately strict -- an unexpected
# line is an error rather than something skipped -- because a schema this file
# silently half-understood would make check 1 a check of nothing.


SCALARS = {
    "string": "bytes",
    "bool": "varint",
    "uint32": "varint",
    "uint64": "varint",
    "sint32": "varint",
    "sint64": "varint",
    "double": "fixed64",
    "float": "fixed32",
}

DEFAULTS = {
    "string": b"",
    "bool": False,
    "uint32": 0,
    "uint64": 0,
    "sint32": 0,
    "sint64": 0,
    "double": 0.0,
    "float": 0.0,
}


@dataclass
class Field:
    name: str
    tag: int
    type_name: str
    label: str  # "single" | "optional" | "repeated"
    oneof: str | None

    @property
    def is_scalar(self) -> bool:
        return self.type_name in SCALARS


@dataclass
class Message:
    name: str
    fields: list[Field] = dcfield(default_factory=list)

    def by_tag(self) -> dict[int, Field]:
        return {f.tag: f for f in self.fields}


@dataclass
class Schema:
    messages: dict[str, Message]
    enums: dict[str, dict[int, str]]

    def wire_of(self, f: Field) -> str:
        if f.is_scalar:
            return SCALARS[f.type_name]
        if f.type_name in self.enums:
            return "varint"
        return "bytes"


FIELD_RE = re.compile(
    r"^(?:(optional|repeated)\s+)?([A-Za-z_][A-Za-z0-9_.]*)\s+([a-z_][a-z0-9_]*)\s*=\s*(\d+)\s*;$"
)
ENUM_VALUE_RE = re.compile(r"^([A-Z][A-Z0-9_]*)\s*=\s*(\d+)\s*;$")


def parse_schema(path: Path) -> Schema:
    messages: dict[str, Message] = {}
    enums: dict[str, dict[int, str]] = {}

    stack: list[tuple[str, str]] = []  # ("message"|"enum"|"oneof", name)
    current: Message | None = None
    current_enum: dict[int, str] | None = None

    for n, raw in enumerate(path.read_text().splitlines(), 1):
        line = raw.split("//", 1)[0].strip()
        if not line:
            continue
        if line.startswith("syntax") or line.startswith("package"):
            continue

        if line == "}":
            if not stack:
                raise SystemExit(f"{path}:{n}: a closing brace with nothing open")
            kind, _ = stack.pop()
            if kind == "message":
                current = None
            elif kind == "enum":
                current_enum = None
            continue

        m = re.match(r"^message\s+([A-Za-z_][A-Za-z0-9_]*)\s*\{\s*\}$", line)
        if m:
            messages[m.group(1)] = Message(m.group(1))
            continue

        m = re.match(r"^message\s+([A-Za-z_][A-Za-z0-9_]*)\s*\{$", line)
        if m:
            current = Message(m.group(1))
            messages[m.group(1)] = current
            stack.append(("message", m.group(1)))
            continue

        m = re.match(r"^enum\s+([A-Za-z_][A-Za-z0-9_]*)\s*\{$", line)
        if m:
            current_enum = {}
            enums[m.group(1)] = current_enum
            stack.append(("enum", m.group(1)))
            continue

        m = re.match(r"^oneof\s+([a-z_][a-z0-9_]*)\s*\{$", line)
        if m:
            stack.append(("oneof", m.group(1)))
            continue

        # `reserved 9;` / `reserved "int_legacy";` — a tag that used to mean
        # something and must never mean anything again. It has no field and no
        # codec; reading it is how this parser knows not to expect one. D2's
        # flag day retired tag 9 of `Literal.literal` (`docs/m1b-int.md` §I20).
        if re.match(r"^reserved\s+[^;]+;$", line):
            continue

        if current_enum is not None:
            m = ENUM_VALUE_RE.match(line)
            if not m:
                raise SystemExit(f"{path}:{n}: not an enum value: {line}")
            current_enum[int(m.group(2))] = m.group(1)
            continue

        m = FIELD_RE.match(line)
        if m and current is not None:
            label, type_name, name, tag = m.groups()
            in_oneof = stack[-1][1] if stack and stack[-1][0] == "oneof" else None
            current.fields.append(
                Field(
                    name=name,
                    tag=int(tag),
                    type_name=type_name,
                    label=label or "single",
                    oneof=in_oneof,
                )
            )
            continue

        raise SystemExit(f"{path}:{n}: this parser does not understand: {line}")

    if stack:
        raise SystemExit(f"{path}: {len(stack)} unclosed block(s)")
    return Schema(messages, enums)


# --------------------------------------------------------------------------
# the wire, decoding
#
# Generic over the schema, and it enforces the whole canonical profile: rules
# 1, 2, 4, 5 and 6 each have a raise below. Rule 3 has none, and cannot: only
# numeric scalars can be packed and this schema has no repeated numeric scalar
# field at all. Rule 7 has nothing to do.


class Invalid(Exception):
    """A file that is not canonical Core. The message is the specification."""


def read_varint(data: bytes, i: int) -> tuple[int, int]:
    shift = 0
    acc = 0
    start = i
    while True:
        if i >= len(data):
            raise Invalid(f"byte {start}: the varint runs off the end")
        b = data[i]
        i += 1
        acc |= (b & 0x7F) << shift
        if b & 0x80:
            if shift >= 63:
                raise Invalid(f"byte {start}: varint is longer than ten bytes")
            shift += 7
        else:
            if shift > 0 and (b & 0x7F) == 0:
                raise Invalid(f"byte {start}: varint is not minimally encoded")
            return acc, i


def unzigzag(n: int) -> int:
    return (n >> 1) ^ -(n & 1)


@dataclass
class Census:
    """Where the bytes went, and what the corpus encoded.

    __Every byte is charged to exactly one message__, which is the only
    attribution that adds up: a message is charged its own key and length
    prefix, its scalar fields, and nothing that belongs to a submessage. Summing
    `own` over every message gives the file back, less the magic and the version
    stamp. A subtree total would double-count everything nested, and an `Expr`
    contains `Expr`s.

    The charge is split by whether the bytes sit under a `Type`, because that is
    the question D89 is waiting on and it cannot be read off the message name: a
    `QualName` is a `TCon`'s head and it is also an `EGlobal`, and those are
    different bytes for different reasons.
    """

    own: dict[str, int] = dcfield(default_factory=dict)
    own_in_type: dict[str, int] = dcfield(default_factory=dict)
    oneofs: dict[str, dict[str, int]] = dcfield(default_factory=dict)

    def add_own(self, message: str, n: int, in_type: bool) -> None:
        where = self.own_in_type if in_type else self.own
        where[message] = where.get(message, 0) + n

    def saw(self, message: str, member: str) -> None:
        seen = self.oneofs.setdefault(message, {})
        seen[member] = seen.get(member, 0) + 1

    def total(self) -> int:
        return sum(self.own.values()) + sum(self.own_in_type.values())

    def type_bytes(self) -> int:
        return sum(self.own_in_type.values())


TYPE_MESSAGES = {"Type", "TCon", "TFun", "TRecord", "TForall", "FieldType", "Constraint"}


def decode_message(
    schema: Schema,
    name: str,
    data: bytes,
    base: int,
    census: Census,
    prefix: int = 0,
    in_type: bool = False,
) -> dict:
    """One message. `base` is the absolute offset, for error text only.

    `prefix` is the key and length bytes the parent wrote for this message, so
    that they are charged here rather than lost between the two.
    """
    in_type = in_type or name in TYPE_MESSAGES
    msg = schema.messages.get(name)
    if msg is None:
        raise SystemExit(f"the schema has no message {name}")
    by_tag = msg.by_tag()

    out: dict = {}
    seen_oneof: dict[str, str] = {}
    previous = 0
    sub_bytes = 0
    i = 0

    while i < len(data):
        at = base + i
        key_at = i
        key, i = read_varint(data, i)
        key_size = i - key_at
        tag, wire_code = key >> 3, key & 7
        f = by_tag.get(tag)
        if f is None:
            raise Invalid(f"byte {at}: {name} has no field {tag}")
        if tag < previous:
            raise Invalid(f"byte {at}: {name} field {tag} is out of ascending order")
        want = schema.wire_of(f)
        packed = f.label == "repeated" and want != "bytes"
        if tag == previous and (f.label != "repeated" or packed):
            # A packed field is one run, so a second is a repetition too.
            raise Invalid(f"byte {at}: {name} field {tag} appears twice")
        previous = tag
        if packed:
            # Rule 3. Version 1 had no repeated numeric scalar and so no
            # instance of this rule; version 2 has three, because a list of
            # names became a list of indices (D92). A packed field is one
            # length-delimited run, so its wire type is `bytes` and not the
            # element's.
            if wire_code != WIRE_CODES["bytes"]:
                raise Invalid(f"byte {at}: {name} field {tag} is repeated and not packed")
        elif WIRE_CODES[want] != wire_code:
            raise Invalid(f"byte {at}: {name} field {tag} has the wrong wire type")

        if f.oneof is not None:
            if f.oneof in seen_oneof:
                raise Invalid(f"byte {at}: {name}.{f.oneof} has two members set")
            seen_oneof[f.oneof] = f.name
            census.saw(name, f.name)

        if packed:
            n, i = read_varint(data, i)
            end = i + n
            if n == 0:
                raise Invalid(f"byte {at}: {name} field {tag} is present holding its default")
            value = []
            while i < end:
                item_at = i
                item, i = read_varint(data, i)
                check_width(f, item, base + item_at, name)
                value.append(item)
            if i != end:
                raise Invalid(f"byte {at}: {name} field {tag} runs past its length")
            consumed = None
        else:
            value, i, consumed = read_value(
                schema, name, f, data, i, base, census, in_type, key_size
            )
        if f.type_name in schema.messages:
            sub_bytes += i - (at - base)

        if f.label == "single" and f.oneof is None and f.is_scalar:
            if value == DEFAULTS[f.type_name]:
                raise Invalid(
                    f"byte {at}: {name} field {tag} is present holding its default"
                )
        if f.type_name in schema.enums and f.label == "single" and f.oneof is None:
            if value == 0:
                raise Invalid(
                    f"byte {at}: {name} field {tag} is present holding its default"
                )
            if value not in schema.enums[f.type_name]:
                raise Invalid(f"byte {at}: {name} field {tag} has no such enum value")

        if packed:
            out[f.name] = value
        elif f.label == "repeated":
            out.setdefault(f.name, []).append(value)
        else:
            out[f.name] = value
        del consumed

    for f in msg.fields:
        required = (
            f.label == "single"
            and f.oneof is None
            and f.type_name in schema.messages
        )
        if required and f.name not in out:
            raise Invalid(f"byte {base}: {name} is missing field {f.name}")
    for one in {f.oneof for f in msg.fields if f.oneof}:
        if one not in seen_oneof:
            raise Invalid(f"byte {base}: {name}.{one} has no member set")

    if name == "Module":
        check_string_table(out.get("strings", []), base)
        check_qual_table(out.get("names", []), out.get("strings", []), base)
        check_type_table(out.get("types", []), schema, base)

    census.add_own(name, prefix + len(data) - sub_bytes, in_type)
    return out


def check_qual_table(names: list[dict], strings: list[bytes], base: int) -> None:
    """D93's order, checked over the content the way the schema states it.

    (package, module, name), each compared as UTF-8 bytes (D295). The entries
    hold string *indices*, and comparing those is comparing the strings — the
    string table is in byte order and its indices are handed out in that order,
    so index order is byte order. `check_string_table` has already established
    the premise, which is what makes the shortcut sound rather than convenient.
    """

    def key(entry: dict) -> tuple[int, int, int]:
        home = entry.get("home", {})
        return (
            home.get("package", 0),
            home.get("module", 0),
            entry.get("name", 0),
        )

    keys = [key(n) for n in names]
    if any(a >= b for a, b in zip(keys, keys[1:])):
        raise Invalid(
            f"byte {base}: the qualified-name table is not in ascending "
            "(package, module, name) order"
        )
    del strings


def check_type_table(types: list[dict], schema: Schema, base: int) -> None:
    """D94's two invariants: no forward reference, and the stated order.

    __By height, then by content: the constructor's tag, then the member's
    fields left to right, each list by its length and then element by element,
    and every leaf as its index in the table it points into.__

    Comparing a leaf by its index is comparing the content, for the reason
    `check_qual_table` gives: each table before this one is sorted by its own
    content, so index order is content order. This one adds the same argument
    about itself — an entry's children are entries before it, already ordered.

    __This is the one place the schema's blind spot is worked around by hand.__
    A `uint32` in the `.proto` cannot say it is a type index, so which of
    `TCon`'s fields are children is written out below rather than derived. It
    buys the check the compiler's reader gets for free from resolving as it reads:
    a forward reference here is an entry naming a type that does not exist yet.
    """
    members = {f.name: f.tag for f in schema.messages["Type"].fields}

    def children(entry: dict) -> list[int]:
        """The type indices one entry names, in the order the key wants them."""
        member, val = one_member(entry)
        if member == "var":
            return []
        if member == "con":
            return list(val.get("args", []))
        if member == "fun":
            return list(val.get("args", [])) + [val.get("result", 0)]
        if member == "record":
            return [f.get("type", 0) for f in val.get("fields", [])]
        return [c.get("type", 0) for c in val.get("constraints", [])] + [val.get("body", 0)]

    def one_member(entry: dict):
        """The oneof's member and its value -- a submessage, or an int for `var`."""
        for member in members:
            if member in entry:
                return member, entry[member]
        raise Invalid(f"byte {base}: a type table entry has no member set")

    heights: list[int] = []
    for i, entry in enumerate(types, start=1):
        for child in children(entry):
            if child == 0 or child >= i:
                raise Invalid(
                    f"byte {base}: type table entry {i} names type index {child}, "
                    "which is past the end of the table"
                )
        heights.append(1 + max((heights[c - 1] for c in children(entry)), default=0))

    def counted(items: list[list[int]]) -> list[int]:
        return [len(items)] + [n for item in items for n in item]

    def key(entry: dict) -> list[int]:
        member, val = one_member(entry)
        tag = members[member]
        if member == "var":
            return [tag, val]
        if member == "con":
            return [tag, val.get("name", 0)] + counted([[a] for a in val.get("args", [])])
        if member == "fun":
            return (
                [tag]
                + counted([[a] for a in val.get("args", [])])
                + [val.get("result", 0)]
            )
        if member == "record":
            row = [1, val["row"]] if "row" in val else [0]
            # a named record's alias (m4-refine-t1.md TO31), after what an
            # unnamed one has
            if "alias" in val:
                row = row + [1, val["alias"]]
            fields = [[f.get("field", 0), f.get("type", 0)] for f in val.get("fields", [])]
            return [tag] + counted(fields) + row
        return (
            [tag]
            + counted([[v] for v in val.get("vars", [])])
            + counted([[c.get("class_name", 0), c.get("type", 0)] for c in val.get("constraints", [])])
            + [val.get("body", 0)]
        )

    keys = [(h, key(t)) for h, t in zip(heights, types)]
    if any(a >= b for a, b in zip(keys, keys[1:])):
        raise Invalid(
            f"byte {base}: the type table is not in ascending (height, content) order"
        )


def check_string_table(strings: list[bytes], base: int) -> None:
    """D92's two invariants, checked rather than assumed.

    They are what makes the table reproducible by a second frontend, and the
    order is deliberately a property of the content: two frontends that walked
    a module differently still sort the same set the same way (C6).
    """
    if any(not s for s in strings):
        raise Invalid(f"byte {base}: the string table has an empty entry")
    if any(a >= b for a, b in zip(strings, strings[1:])):
        raise Invalid(
            f"byte {base}: the string table is not in strictly ascending UTF-8 byte order"
        )


WIRE_CODES = {"varint": 0, "fixed64": 1, "bytes": 2, "fixed32": 5}


def check_width(f: Field, n: int, at: int, owner: str) -> None:
    """A 32-bit field's varint past 32 bits is refused, not narrowed: protobuf
    would read the low 32 bits, and a narrowed value is some other value (the
    review's B5)."""
    if f.type_name in ("uint32", "sint32") and n > 0xFFFFFFFF:
        raise Invalid(f"byte {at}: {owner}.{f.name} is {n}, past 32 bits")


def read_value(
    schema: Schema,
    owner: str,
    f: Field,
    data: bytes,
    i: int,
    base: int,
    census: Census,
    in_type: bool,
    key_size: int,
):
    want = schema.wire_of(f)
    if want == "varint":
        n_at = i
        n, i = read_varint(data, i)
        check_width(f, n, base + n_at, owner)
        if f.type_name in ("sint32", "sint64"):
            return unzigzag(n), i, None
        if f.type_name == "bool":
            if n > 1:
                raise Invalid(f"byte {base + i}: {owner}.{f.name} is not a boolean")
            return bool(n), i, None
        return n, i, None
    if want == "fixed64":
        raw, i = data[i : i + 8], i + 8
        return struct.unpack("<d", raw)[0], i, None
    if want == "fixed32":
        raw, i = data[i : i + 4], i + 4
        return struct.unpack("<f", raw)[0], i, None

    length_at = i
    n, i = read_varint(data, i)
    prefix = key_size + (i - length_at)
    payload, i = data[i : i + n], i + n
    if len(payload) != n:
        raise Invalid(f"byte {base + i}: {owner}.{f.name} is truncated")
    if f.is_scalar:
        try:
            payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise Invalid(f"byte {base + i}: {owner}.{f.name} is not valid UTF-8") from exc
        return payload, i, None
    return (
        decode_message(
            schema, f.type_name, payload, base + i - n, census, prefix, in_type
        ),
        i,
        None,
    )


def decode_file(schema: Schema, data: bytes, census: Census, want: int = KIND_MODULE) -> dict:
    if not data.startswith(MAGIC):
        raise Invalid("byte 0: not a Core file: it does not start with GENGCORE")
    version, i = read_varint(data, len(MAGIC))
    if version != SCHEMA_VERSION:
        raise Invalid(f"byte {len(MAGIC)}: schema version {version}, expected {SCHEMA_VERSION}")
    kind, i = read_varint(data, i)
    if kind not in KINDS:
        raise Invalid(f"byte {len(MAGIC) + 1}: file kind {kind}, expected 0 (a module) or 1 (a program)")
    if kind != want:
        raise Invalid(
            f"byte {len(MAGIC) + 1}: this file holds a {KINDS[kind]} and a {KINDS[want]} was wanted"
        )
    return decode_message(schema, KINDS[kind], data[i:], i, census)


# --------------------------------------------------------------------------
# the wire, encoding
#
# The other half of check 2. It writes what the profile says and nothing else,
# so "the bytes came back identical" means "the fork's writer is canonical" and
# not "the two agree about a shared mistake".


def put_varint(n: int) -> bytes:
    if n < 0:
        raise SystemExit(f"a negative varint: {n}")
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def zigzag(n: int) -> int:
    return (n << 1) ^ (n >> 63) if n < 0 else n << 1


def encode_message(schema: Schema, name: str, value: dict) -> bytes:
    msg = schema.messages[name]
    out = bytearray()
    for f in msg.fields:  # the schema's order is the tag order, which is rule 1
        if f.name not in value:
            continue
        if f.label == "repeated" and schema.wire_of(f) != "bytes":
            payload = b"".join(put_varint(n) for n in value[f.name])
            out += put_varint((f.tag << 3) | WIRE_CODES["bytes"])
            out += put_varint(len(payload)) + payload
        elif f.label == "repeated":
            for item in value[f.name]:
                out += encode_field(schema, f, item)
        else:
            out += encode_field(schema, f, value[f.name])
    return bytes(out)


def encode_field(schema: Schema, f: Field, item) -> bytes:
    want = schema.wire_of(f)
    key = put_varint((f.tag << 3) | WIRE_CODES[want])
    if want == "varint":
        if f.type_name in ("sint32", "sint64"):
            return key + put_varint(zigzag(item))
        if f.type_name == "bool":
            return key + put_varint(1 if item else 0)
        return key + put_varint(item)
    if want == "fixed64":
        return key + struct.pack("<d", item)
    if want == "fixed32":
        return key + struct.pack("<f", item)
    payload = item if f.is_scalar else encode_message(schema, f.type_name, item)
    return key + put_varint(len(payload)) + payload


def encode_file(schema: Schema, module: dict, kind: int = KIND_MODULE) -> bytes:
    return (
        MAGIC
        + put_varint(SCHEMA_VERSION)
        + put_varint(kind)
        + encode_message(schema, KINDS[kind], module)
    )


# --------------------------------------------------------------------------
# check 3: what the readers must refuse
#
# Authored, never captured (D68). Each entry is bytes written here on purpose,
# and the text is what `Core.Wire.Decode` has to say about them. This table is
# the executable form of §B7.


# An extern's binder: name string 2 ("now"), type 1. Written absolutely, as a
# top-level binder is, so no span field is present.
EXTERN_BINDER = bytes([0x0A, 0x04, 0x08, 0x02, 0x10, 0x01])
# ExternImpl, js (language 0, absent), names strings 1 and 2 packed.
IMPL_JS = bytes([0x12, 0x04, 0x12, 0x02, 0x01, 0x02])
# ExternImpl, c (language 2), one name: string 1.
IMPL_C = bytes([0x12, 0x05, 0x08, 0x02, 0x12, 0x01, 0x01])
# ExternImpl, c, with two names, which is the js shape.
IMPL_C_TWO_NAMES = bytes([0x12, 0x06, 0x08, 0x02, 0x12, 0x02, 0x01, 0x02])


# Extern.has_body = true (tag 4), D222.
HAS_BODY = bytes([0x20, 0x01])
# One Module.defs (tag 9) entry: a binding with the extern binder's name, "now",
# whose value is `Expr { type = 1, lit = Literal { i32 = 0 } }`.
BIND_NOW = bytes([0x4A, 0x0E]) + EXTERN_BINDER + bytes([0x12, 0x06, 0x08, 0x01, 0x4A, 0x02, 0x08, 0x00])


def module_with_extern(extern: bytes, defs: bytes = b"") -> bytes:
    """A module whose tables hold "geng_time" and "now" and one `TVar` type,
    with one `Module.externs` (tag 15) entry (D196, m1b-extern.md §H12), and
    `defs` before it, already framed (D222)."""
    return (
        HEADER
        + strings(b"geng_time", b"now")
        + type_var(2)
        + MODULE_NAME_EMPTY
        + defs
        + bytes([0x7A, len(extern)])
        + extern
    )


# One Module.names entry (tag 2): `now` (string 1) in the module
# `ModuleName{}`, the name `MODULE_NAME_EMPTY` gives the module itself.
QUAL_NOW = bytes([0x12, 0x04, 0x0A, 0x00, 0x10, 0x01])
# One Module.defs entry: `now` (string 1, type 1) bound to the literal 0, for a
# module whose only string is "now", so that the Geng model, which writes the
# strings a module uses, writes back every byte.
BIND_NOW_ALONE = bytes([0x4A, 0x0E, 0x0A, 0x04, 0x08, 0x01, 0x10, 0x01]) + bytes([0x12, 0x06, 0x08, 0x01, 0x4A, 0x02, 0x08, 0x00])


def module_with_inline(indices: list[int], defs: bytes = b"") -> bytes:
    """A module whose tables hold "now", the name `now` and one `TVar` type,
    with `defs` and then `Module.inline` (tag 16, D545) holding `indices`,
    packed."""
    return (
        HEADER
        + strings(b"now")
        + QUAL_NOW
        + type_var(1)
        + MODULE_NAME_EMPTY
        + defs
        + bytes([0x82, 0x01, len(indices)])
        + bytes(indices)
    )


# D824: a binder named "now" (string 1) of type 1, written absolutely, as
# everything in a `Signature` is.
SIG_BINDER = bytes([0x08, 0x01, 0x10, 0x01])
# `Named.path` (tag 1) holding one step, argument 0, which is code 1.
PATH_ARG_0 = bytes([0x0A, 0x01, 0x01])
# `Named.predicate` (tag 3): `Expr { type = 1, var = "now" }`.
PREDICATE_NOW = bytes([0x1A, 0x04, 0x08, 0x01, 0x38, 0x01])
# `Named.source` (tag 4): string 1.
SOURCE_NOW = bytes([0x20, 0x01])


def named(*fields: bytes) -> bytes:
    """One `Signature.named` (tag 2) entry: `fields` and a binder (tag 2)
    between the path and the predicate, where rule 1 puts it."""
    path = fields[0] if fields and fields[0][0] == 0x0A else b""
    rest = fields[1:] if path else fields
    body = path + bytes([0x12, len(SIG_BINDER)]) + SIG_BINDER + b"".join(rest)
    return bytes([0x12, len(body)]) + body


def signature(*nameds: bytes) -> bytes:
    """One `Module.signatures` (tag 18) entry: the binder `now`, then `nameds`."""
    body = bytes([0x0A, len(SIG_BINDER)]) + SIG_BINDER + b"".join(nameds)
    return bytes([0x92, 0x01, len(body)]) + body


# D964: the same binder starting on row 1 (`span_start_row`, tag 4, zigzag 2).
SIG_BINDER_ROW_1 = SIG_BINDER + bytes([0x20, 0x02])


def typed(binder: bytes) -> bytes:
    """One `Module.typed` (tag 19) entry: a definition written with a signature."""
    return bytes([0x9A, 0x01, len(binder)]) + binder


def module_with_signatures(*sigs: bytes) -> bytes:
    """A module whose tables hold "now" and one `TVar` type, with `sigs`."""
    return HEADER + strings(b"now") + type_var(1) + MODULE_NAME_EMPTY + b"".join(sigs)


# Dnene262: `Target`'s codes, written out of their order on purpose: a mark's
# targets are in the order of their names, which is not their codes'.
TARGET_BEAM, TARGET_JS, TARGET_NATIVE, TARGET_JVM = 0, 1, 2, 4


def available(*targets: int) -> bytes:
    """One `Module.available` (tag 26) entry: the name `now`, and `targets`."""
    body = bytes([0x08, 0x01]) + (bytes([0x12, len(targets)]) + bytes(targets) if targets else b"")
    return bytes([0xD2, 0x01, len(body)]) + body


def module_with_available(*entries: bytes, defs: bytes = BIND_NOW_ALONE) -> bytes:
    """A module whose tables hold "now", the name `now` and one `TVar` type,
    with `defs` and then `entries`."""
    return HEADER + strings(b"now") + QUAL_NOW + type_var(1) + MODULE_NAME_EMPTY + defs + b"".join(entries)


def valid_minimum() -> bytes:
    """The smallest well-formed Core file: a module with an empty name and none
    of the three tables, which is legal — a table with no entries is an absent
    repeated field, not an empty one.

    `Module.name` is tag 4 in version 4: tags 1, 2 and 3 are the string, name
    and type tables, each of which has to precede anything indexing into it,
    which rule 1 arranges for free.
    """
    return HEADER + MODULE_NAME_EMPTY


MODULE_NAME_EMPTY = bytes([0x22, 0x00])  # Module.name = ModuleName{}


def valid_program() -> bytes:
    """A program file (D378): two roots, a target, a mode and a runtime, none of
    them the enums' zero codes, so every field is actually on the wire.

    A `Program` has no table — it holds a handful of names, each mentioned once
    — so its strings are written out, which is the version-1 shape of a string
    field and the only place in this schema that still has one.
    """

    def root(package: bytes, modul: bytes, name: bytes) -> bytes:
        body = (
            bytes([0x0A, len(package)])
            + package
            + bytes([0x12, len(modul)])
            + modul
            + bytes([0x1A, len(name)])
            + name
        )
        return bytes([0x0A, len(body)]) + body

    return (
        MAGIC
        + bytes([SCHEMA_VERSION, KIND_PROGRAM])
        + root(b"app", b"Main", b"main")
        + root(b"core", b"Basics", b"add")
        + bytes([0x10, 0x01])  # target = TARGET_JS
        + bytes([0x18, 0x01])  # mode = MODE_PROD
        + bytes([0x20, 0x02])  # runtime = RUNTIME_NODE
    )


def valid_files() -> list[tuple[str, bytes]]:
    return [
        ("valid", valid_minimum()),
        ("valid-extern", module_with_extern(EXTERN_BINDER + IMPL_JS)),
        # D222: an extern with a Geng body, beside its binding.
        ("valid-extern-body", module_with_extern(EXTERN_BINDER + IMPL_JS + HAS_BODY, BIND_NOW)),
        # D545: `core` marked the binding `now` `@inline`.
        ("valid-inline", module_with_inline([1], BIND_NOW_ALONE)),
        # D824: a signature naming one argument, refined, and the same again
        # unrefined.
        ("valid-signature", module_with_signatures(signature(named(PATH_ARG_0, PREDICATE_NOW, SOURCE_NOW)))),
        ("valid-signature-bare", module_with_signatures(signature(named(PATH_ARG_0)))),
        ("valid-typed", module_with_signatures(typed(SIG_BINDER), typed(SIG_BINDER_ROW_1))),
        # Dnene262: a value marked `@targets(beam, js, jvm, native)`.
        ("valid-available", module_with_available(available(TARGET_BEAM, TARGET_JS, TARGET_JVM, TARGET_NATIVE))),
    ]

# Module.name whose `package` (tag 4) is string index 1, which needs a table to
# resolve.
MODULE_NAME_INDEX_1 = bytes([0x22, 0x02, 0x20, 0x01])


def strings(*items: bytes) -> bytes:
    """Module.strings (tag 1), one record each."""
    return b"".join(bytes([0x0A, len(i)]) + i for i in items)


def qual_entry(package: int) -> bytes:
    """One Module.names entry (tag 2): a QualName whose home names one package."""
    home = bytes([0x20, package])
    body = bytes([0x0A, len(home)]) + home
    return bytes([0x12, len(body)]) + body


def rec_group(payload: bytes) -> bytes:
    """Module.defs_rec (tag 10) holding one RecGroup — the vehicle for rule 3,
    since `RecGroup.names` is a packed repeated uint32."""
    return bytes([0x52, len(payload)]) + payload


def type_var(index: int) -> bytes:
    """One Module.types entry (tag 3): a `TVar` naming one string index."""
    body = bytes([0x08, index])
    return bytes([0x1A, len(body)]) + body


def method_body(expr: bytes) -> bytes:
    """Module.instances (tag 8) holding one InstanceDecl with one MethodImpl,
    whose body is `expr`. Three messages deep is what it costs to reach an
    `Expr` at all — nothing shallower in the schema holds one — and it is the
    vehicle for anything that has to be said about a span."""
    method = bytes([0x08, 0x01]) + bytes([0x12, len(expr)]) + expr
    decl = bytes([0x08, 0x01, 0x10, 0x01]) + bytes([0x22, len(method)]) + method
    return bytes([0x42, len(decl)]) + decl


def type_fun(result: int) -> bytes:
    """One Module.types entry: a `TFun` of no arguments naming one type index,
    which is the cheapest way to write a reference from inside the table."""
    fun = bytes([0x10, result])
    body = bytes([0x1A, len(fun)]) + fun
    return bytes([0x1A, len(body)]) + body


# Each entry is (name, bytes, the rule it breaks in words, who refuses it).
# The compiler's reader refuses every one, in the words `GENG_SAYS` gives.
# Almost every one is refused by this file's too; the exceptions are marked
# CORE_ONLY and are a real limit rather than an oversight.
#
# **The schema cannot say which `uint32` is an index.** D92 made thirty fields
# indices into `Module.strings`, D93 made twenty more indices into
# `Module.names` and D94 another twelve into `Module.types`, and in the
# `.proto` they are ordinary `uint32`s — indistinguishable from `Ctor.tag`,
# `Expr.span_file` or `EPrim.op`. So a codec driven by the schema alone can
# check the framing, the ordering, the presence rules and the three tables' own
# invariants, and it cannot check that an index points at anything. That is the second layer B6 predicted interning would put
# on any generated codec, showing up in the one place it could be measured
# rather than argued about.
#
# **D95 put a fourth thing past it, and it is not an index.** A span is written
# as four `sint32` deltas, and the schema can say that a field is signed but not
# that it is a delta, nor what it is a delta from. This codec round-trips the
# number it finds and is right to; only the reader that knows what the number
# means can say that a span resolving to row −1 is not a position.
BOTH = "both"
CORE_ONLY = "core"

MALFORMED: list[tuple[str, bytes, str, str]] = [
    (
        "bad-magic",
        b"NOTACORE" + bytes([SCHEMA_VERSION]) + MODULE_NAME_EMPTY,
        "not a Core file",
        BOTH,
    ),
    (
        # D336's rule, one version on: a reader tells a schema change by the
        # version, so the predecessor is refused by name rather than read as a
        # file it may not be. A version-6 file is the sharp case — its header
        # has no kind varint, so its first message byte would be read as one.
        "version-six",
        MAGIC + bytes([6]) + MODULE_NAME_EMPTY,
        "this Core file is schema version 6 and this compiler reads version 7",
        BOTH,
    ),
    (
        "future-version",
        MAGIC + bytes([SCHEMA_VERSION + 1, KIND_MODULE]) + MODULE_NAME_EMPTY,
        f"schema version {SCHEMA_VERSION + 1}",
        BOTH,
    ),
    (
        "non-minimal-varint",
        MAGIC + bytes([0x80 | SCHEMA_VERSION, 0x00, KIND_MODULE]) + MODULE_NAME_EMPTY,
        "not minimally encoded",
        BOTH,
    ),
    (
        # D379's own three: a kind no reader knows, a kind written in more bytes
        # than it needs, and a file whose kind says program over a module's
        # bytes — which is what the varint exists to catch, since every reader
        # here reads whichever message the kind names.
        "kind-unknown",
        MAGIC + bytes([SCHEMA_VERSION, 2]) + MODULE_NAME_EMPTY,
        "this Core file says its kind is 2",
        BOTH,
    ),
    (
        "kind-non-minimal",
        MAGIC + bytes([SCHEMA_VERSION, 0x80, 0x00]) + MODULE_NAME_EMPTY,
        "the kind's varint is not minimally encoded",
        BOTH,
    ),
    (
        "kind-says-program",
        MAGIC + bytes([SCHEMA_VERSION, KIND_PROGRAM]) + MODULE_NAME_EMPTY,
        "Program.runtime: field 4 has the wrong wire type",
        BOTH,
    ),
    (
        # Field 27, whose tag takes two bytes. It was field 15 until D196 gave
        # that tag to `Module.externs` (m1b-extern.md §H12), 16 until D545
        # gave that one to `Module.inline`, 17 until D630 gave that one to
        # `Module.aliases` (m3-embed.md §EM18), 18 until D824 gave that one
        # to `Module.signatures` (m4-refine.md §RF18), 19 until D964 gave
        # that one to `Module.typed` (m4-own.md §OW28), 20 until TO14
        # gave that one to `Module.measures` (m4-refine-t1.md), 21 until
        # TO23 gave that one to `Module.marks`, 22 until §WR11 gave that
        # one to `Module.candidates` (m4-refine-wrap.md), 23 until §LM13
        # gave that one to `Module.trusted` (m4-lemmas.md), 24 until §LM20
        # gave that one to `Module.lemmas`, 25 until §LM47 gave that one to
        # `Module.proof_budgets`, and 26 until Dnene262 gave that one to
        # `Module.available` (m6-availability.md).
        "unknown-field",
        HEADER + MODULE_NAME_EMPTY + bytes([0xDA, 0x01, 0x00]),
        "unknown field 27",
        BOTH,
    ),
    (
        # name (4), then a task Main (14), then an empty RecGroup (10). All
        # three are well-formed on their own; only the order is wrong.
        #
        # The direction matters, and it is a property of the sequential reader
        # rather than an accident: a field that arrives too *late* is an
        # unexpected tag at the end of the message and says so, while one that
        # arrives too *early* is simply not there when its turn comes and is
        # reported as missing. Both are refusals, which is what B7 asks for.
        "out-of-order",
        HEADER
        + MODULE_NAME_EMPTY
        + bytes([0x72, 0x02, 0x08, 0x03])
        + bytes([0x52, 0x00]),
        "out of order",
        BOTH,
    ),
    (
        "repeated-singular",
        HEADER + MODULE_NAME_EMPTY + MODULE_NAME_EMPTY,
        "out of order or repeated",
        BOTH,
    ),
    (
        # ModuleName.package written as index 0, which is the empty string and
        # therefore the default, and therefore must be absent.
        "present-with-default",
        HEADER + bytes([0x22, 0x02, 0x20, 0x00]),
        "holding its default",
        BOTH,
    ),
    (
        "wrong-wire-type",
        HEADER + bytes([0x20, 0x00]),
        "wrong wire type",
        BOTH,
    ),
    (
        "missing-required",
        HEADER,
        "is missing",
        BOTH,
    ),
    (
        "truncated-submessage",
        HEADER + bytes([0x22, 0x04, 0x20, 0x01]),
        "bytes",
        BOTH,
    ),
    # A length of 2^63 or more is a negative `Int` once narrowed; that
    # reader narrowed it before comparing and read past the buffer, a
    # segfault from 21 bytes (review-2026-11-21 B2).
    (
        "length-past-int",
        HEADER + bytes([0x0A, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x01]),
        "bytes",
        BOTH,
    ),
    (
        "length-two-to-the-63",
        HEADER + bytes([0x0A, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0x01]),
        "bytes",
        BOTH,
    ),
    # D92's string table, and the invariants that make it reproducible.
    (
        "table-out-of-order",
        HEADER + strings(b"b", b"a") + MODULE_NAME_EMPTY,
        "ascending",
        BOTH,
    ),
    (
        "table-duplicate",
        HEADER + strings(b"a", b"a") + MODULE_NAME_EMPTY,
        "ascending",
        BOTH,
    ),
    (
        "table-empty-entry",
        HEADER + strings(b"") + MODULE_NAME_EMPTY,
        "empty entry",
        BOTH,
    ),
    (
        "index-past-the-table",
        HEADER + MODULE_NAME_INDEX_1,
        "past the end of the table",
        CORE_ONLY,
    ),
    # D93's name table. Two entries whose packages are "b" then "a", so the
    # table is descending by the first component of D93's key.
    (
        "name-table-out-of-order",
        HEADER
        + strings(b"a", b"b")
        + qual_entry(2)
        + qual_entry(1)
        + MODULE_NAME_EMPTY,
        "ascending (package, module, name)",
        BOTH,
    ),
    (
        # Module.exports is a packed list of qualified-name indices, and there
        # is no name table behind it.
        "name-index-past-the-table",
        HEADER
        + MODULE_NAME_EMPTY
        + bytes([0x5A, 0x01, 0x01]),
        "past the end of the table",
        CORE_ONLY,
    ),
    # D94's type table. Two `TVar` entries naming "b" then "a", so the table is
    # descending by the second component of D94's key.
    (
        "type-table-out-of-order",
        HEADER
        + strings(b"a", b"b")
        + type_var(2)
        + type_var(1)
        + MODULE_NAME_EMPTY,
        "ascending (height, content)",
        BOTH,
    ),
    (
        # The first entry is a `TFun` returning entry 2, which does not exist
        # yet. This is the whole cost of hash-consing to a reader, and D94's
        # ordering by height is what makes it impossible in a well-formed file:
        # a type is taller than everything inside it.
        "type-table-forward-reference",
        HEADER
        + strings(b"a")
        + type_fun(2)
        + type_var(1)
        + MODULE_NAME_EMPTY,
        "past the end of the table",
        BOTH,
    ),
    (
        # Module.instances (tag 8) holds one InstanceDecl whose head is type
        # index 1, and there is no type table behind it. An InstanceDecl is the
        # shallowest message in the schema that names a type and requires no
        # submessage of its own; its class name is what the two entries before
        # it are for.
        "type-index-past-the-table",
        HEADER
        + strings(b"a")
        + qual_entry(1)
        + MODULE_NAME_EMPTY
        + bytes([0x42, 0x04, 0x08, 0x01, 0x10, 0x01]),
        "past the end of the table",
        CORE_ONLY,
    ),
    (
        # A top-level `Expr` — one with no enclosing span, so its start is
        # written against row 0 — whose `span_start_row` delta is −1. The
        # reconstruction is row −1, which is not a position.
        #
        # `CORE_ONLY` for D95's reason rather than D92's: the delta is a
        # perfectly good `sint32` and this codec has no way to know that adding
        # it to something is the point of it.
        "span-delta-before-the-file",
        HEADER
        + strings(b"a")
        + qual_entry(1)
        + type_var(1)
        + MODULE_NAME_EMPTY
        # Expr: type = 1, span_start_row = -1 (zigzag 1), var = string 1.
        + method_body(bytes([0x08, 0x01, 0x18, 0x01, 0x38, 0x01])),
        "is not a position",
        CORE_ONLY,
    ),
    # Rule 3, which version 1 had no instance of. `RecGroup.names` is a repeated
    # uint32 and must be one packed run.
    (
        "unpacked-repeated-scalar",
        HEADER
        + MODULE_NAME_EMPTY
        + rec_group(bytes([0x08, 0x01])),
        "wrong wire type",
        BOTH,
    ),
    (
        "empty-packed-field",
        HEADER
        + MODULE_NAME_EMPTY
        + rec_group(bytes([0x0A, 0x00])),
        "holding its default",
        BOTH,
    ),
    # The Core layer's rules that the table above had no file for (§Q19), added
    # when Geng's reader of that layer was written. Each is canonical protobuf,
    # so the Python reader, which checks only protobuf and the tables, accepts
    # most of them; the compiler's reader must refuse each.
    (
        "header-ended",
        MAGIC,
        "ends before its schema version",
        BOTH,
    ),
    (
        # D379: the header is one varint longer, so it has one more way to end.
        "kind-ended",
        MAGIC + bytes([SCHEMA_VERSION]),
        "the file ends before its kind",
        BOTH,
    ),
    (
        # Rule 2's other half on the version (§Q19.2): 5, eight empty
        # continuation groups, then a 1 at bit 70. A reader adding `byte << 70`
        # into 64 bits adds nothing and reads version 5.
        "version-eleven-bytes",
        MAGIC + bytes([0x80 | SCHEMA_VERSION] + [0x80] * 9 + [0x01]) + MODULE_NAME_EMPTY,
        "longer than ten bytes",
        BOTH,
    ),
    (
        # Ten bytes whose tenth holds a 2 at bit 63, which is bit 64.
        "version-overflows",
        MAGIC + bytes([0x80 | SCHEMA_VERSION] + [0x80] * 8 + [0x02]) + MODULE_NAME_EMPTY,
        "overflows 64 bits",
        BOTH,
    ),
    (
        # One Type entry with no member of its `oneof`.
        "oneof-no-member",
        HEADER + bytes([0x1A, 0x00]) + MODULE_NAME_EMPTY,
        "has no member set",
        BOTH,
    ),
    (
        # A `TCon` whose name is absent, which is index 0.
        "name-index-zero",
        HEADER + bytes([0x1A, 0x02, 0x12, 0x00]) + MODULE_NAME_EMPTY,
        "(name) is missing",
        CORE_ONLY,
    ),
    (
        # A FileEntry with an id and no module name.
        "missing-submessage",
        HEADER + MODULE_NAME_EMPTY + bytes([0x2A, 0x02, 0x08, 0x01]),
        "(name) is missing",
        BOTH,
    ),
    (
        # Rule 4: file ids 2 then 1.
        "file-table-out-of-order",
        HEADER
        + MODULE_NAME_EMPTY
        + bytes([0x2A, 0x04, 0x08, 0x02, 0x12, 0x00])
        + bytes([0x2A, 0x04, 0x08, 0x01, 0x12, 0x00]),
        "strictly ascending key order",
        CORE_ONLY,
    ),
    (
        # C19: a main of kind 2, which was MAIN_KIND_PROGRAM until programs
        # left with `Platform` (m1b-source.md §SO19, D274). The value is
        # reserved, and C10's profile refuses an enum value the schema does not
        # name, so both codecs refuse it.
        "main-kind-reserved",
        HEADER + MODULE_NAME_EMPTY + bytes([0x72, 0x02, 0x08, 0x02]),
        "no such main kind: 2",
        BOTH,
    ),
    (
        # C19: a main with no kind, which is 0, and was MAIN_KIND_STRING. Proto3
        # will not let an enum's zero be reserved, so this is the Core layer's.
        "main-kind-unspecified",
        HEADER + MODULE_NAME_EMPTY + bytes([0x72, 0x00]),
        "no such main kind: 0",
        CORE_ONLY,
    ),
    (
        # An empty `Module.manager` (12), a tag §SO19 deleted and reserved. The
        # reader says which field it was, since otherwise its tag, below
        # `main`'s, reads as out of order.
        "manager-field-reserved",
        HEADER + MODULE_NAME_EMPTY + bytes([0x62, 0x00]),
        "field 12 (manager) was deleted from the schema and is reserved",
        BOTH,
    ),
    (
        # A ModuleName's `author` (1), the first half of the two-part package
        # name D295 made one string and reserved. A producer still writing Gren's
        # shape is told the field was deleted, not that it is out of order.
        "author-field-reserved",
        HEADER + strings(b"a") + bytes([0x22, 0x02, 0x08, 0x01]),
        "field 1 (author) was deleted from the schema and is reserved",
        BOTH,
    ),
    (
        # A method body that is a Debug.todo crash (kind 0, absent) with no
        # message. `Expr.crash` is field 27, whose tag is two bytes.
        "todo-without-message",
        HEADER
        + strings(b"a")
        + qual_entry(1)
        + type_var(1)
        + MODULE_NAME_EMPTY
        + method_body(bytes([0x08, 0x01, 0xDA, 0x01, 0x00])),
        "has no message",
        CORE_ONLY,
    ),
    (
        # An incomplete-match crash (kind 1) carrying a message, string 1.
        "message-without-todo",
        HEADER
        + strings(b"a")
        + qual_entry(1)
        + type_var(1)
        + MODULE_NAME_EMPTY
        + method_body(bytes([0x08, 0x01, 0xDA, 0x01, 0x04, 0x08, 0x01, 0x10, 0x01])),
        "only a Debug.todo crash may carry a message",
        CORE_ONLY,
    ),
    (
        # D196: an extern with a binder and no implementation.
        "extern-no-implementation",
        module_with_extern(EXTERN_BINDER),
        "an extern has no implementation",
        CORE_ONLY,
    ),
    (
        # D196: `c` before `js`, which is descending by language code.
        "extern-languages-out-of-order",
        module_with_extern(EXTERN_BINDER + IMPL_C + IMPL_JS),
        "not in strictly ascending language order",
        CORE_ONLY,
    ),
    (
        # D77's table: `c` takes one name, and this has two.
        "extern-names-for-language",
        module_with_extern(EXTERN_BINDER + IMPL_C_TWO_NAMES),
        "takes 1 names and this one has 2",
        CORE_ONLY,
    ),
    (
        # D222: `has_body` set, and no binding named `now`.
        "extern-body-without-binding",
        module_with_extern(EXTERN_BINDER + IMPL_JS + HAS_BODY),
        "the extern now has a body and no binding of its name",
        CORE_ONLY,
    ),
    (
        # D222 the other way: a binding named `now`, and `has_body` not set.
        "extern-binding-without-body",
        module_with_extern(EXTERN_BINDER + IMPL_JS, BIND_NOW),
        "the extern now has no body and a binding of its name",
        CORE_ONLY,
    ),
    (
        # D545: `inline` names `now`, which no binding of the module has.
        "inline-not-a-binding",
        module_with_inline([1]),
        "inline names .now, which is not a binding of this module",
        CORE_ONLY,
    ),
    (
        # D545: `inline` names one binding twice.
        "inline-twice",
        module_with_inline([1, 1], BIND_NOW_ALONE),
        "inline is not sorted by name, or names one binding twice",
        CORE_ONLY,
    ),
    (
        # D824: a signature with no names.
        "signature-names-nothing",
        module_with_signatures(signature()),
        "a signature names nothing",
        CORE_ONLY,
    ),
    (
        # D824: two signatures whose binders start together.
        "signatures-together",
        module_with_signatures(signature(named(PATH_ARG_0)), signature(named(PATH_ARG_0))),
        "signatures is not sorted by where each binder starts, or has two that start together",
        CORE_ONLY,
    ),
    (
        # D964: two definitions written with a signature, out of order.
        "typed-out-of-order",
        module_with_signatures(typed(SIG_BINDER_ROW_1), typed(SIG_BINDER)),
        "typed is not sorted by where each binder starts, or has two that start together",
        CORE_ONLY,
    ),
    (
        # Dnene262: a mark on a name the module does not declare.
        "available-not-a-declaration",
        module_with_available(available(TARGET_NATIVE), defs=b""),
        "available names something this module does not declare",
        CORE_ONLY,
    ),
    (
        "available-nowhere",
        module_with_available(available()),
        "a mark names no target",
        CORE_ONLY,
    ),
    (
        "available-twice",
        module_with_available(available(TARGET_NATIVE), available(TARGET_NATIVE)),
        "available is not sorted by name, or has one twice",
        CORE_ONLY,
    ),
    (
        "available-targets-out-of-order",
        module_with_available(available(TARGET_JS, TARGET_BEAM)),
        "a mark's targets are not in the order of their names",
        CORE_ONLY,
    ),
    (
        # D824: a name with no step in its path.
        "named-without-path",
        module_with_signatures(signature(named())),
        "a name has no path",
        CORE_ONLY,
    ),
    (
        # D812: source text and no predicate.
        "source-without-predicate",
        module_with_signatures(signature(named(PATH_ARG_0, SOURCE_NOW))),
        "a name has source text without a predicate, or a predicate without its source text",
        CORE_ONLY,
    ),
    (
        # D812: a predicate and no source text.
        "predicate-without-source",
        module_with_signatures(signature(named(PATH_ARG_0, PREDICATE_NOW))),
        "a name has source text without a predicate, or a predicate without its source text",
        CORE_ONLY,
    ),
    (
        # A task main (kind 3) carrying an empty `Main.flags` (2), the converter
        # a Program main's flags were decoded with, deleted and reserved (§SO19).
        "main-flags-reserved",
        HEADER + MODULE_NAME_EMPTY + bytes([0x72, 0x04, 0x08, 0x03, 0x12, 0x00]),
        "field 2 (flags) was deleted from the schema and is reserved",
        BOTH,
    ),
    (
        # A method body with no type, which is type index 0.
        "type-index-zero",
        HEADER
        + strings(b"a")
        + qual_entry(1)
        + type_var(1)
        + MODULE_NAME_EMPTY
        + method_body(bytes([0x38, 0x01])),
        "(type) is missing",
        CORE_ONLY,
    ),
    (
        # C13: `EPrim.op` 240, one past the last of `Geng.Core.Prim`'s names,
        # which `internal/passes/tests` pins. Appending a primitive makes the
        # reader accept this, which fails here.
        "no-such-prim",
        HEADER
        + strings(b"a")
        + qual_entry(1)
        + type_var(1)
        + MODULE_NAME_EMPTY
        + method_body(bytes([0x08, 0x01, 0xA2, 0x01, 0x03, 0x08, 0xF0, 0x01])),
        "no such primitive: 240",
        CORE_ONLY,
    ),
    (
        # Dgmk30: a `BigInt` literal (Literal tag 10) whose text, string 1, is
        # `007`. A number has one spelling on the wire, so a leading zero is
        # refused rather than read as seven; to the schema it is a string index.
        "big-literal-leading-zero",
        HEADER
        + strings(b"007", b"a")
        + qual_entry(2)
        + type_var(2)
        + MODULE_NAME_EMPTY
        + method_body(bytes([0x08, 0x01, 0x4A, 0x02, 0x50, 0x01])),
        "a BigInt literal is decimal digits",
        CORE_ONLY,
    ),
    (
        # A `uint32` field holding 2^32 + 1: `EPrim.op`, which the reader
        # narrowed to 32 bits like every `uint32`, so this read as primitive 1
        # and was accepted (the review's B5).
        "prim-op-past-32-bits",
        HEADER
        + strings(b"a")
        + qual_entry(1)
        + type_var(1)
        + MODULE_NAME_EMPTY
        + method_body(bytes([0x08, 0x01, 0xA2, 0x01, 0x06, 0x08, 0x81, 0x80, 0x80, 0x80, 0x10])),
        "field 1 is 4294967297, past 32 bits",
        BOTH,
    ),
    (
        # A `uint32` literal (Literal tag 3) holding 2^32, which the narrowing
        # read as 0. A literal's 32-bit forms are oneof members, not `u32`
        # fields, so they are refused by their own path.
        "literal-past-32-bits",
        HEADER
        + strings(b"a")
        + qual_entry(1)
        + type_var(1)
        + MODULE_NAME_EMPTY
        + method_body(bytes([0x08, 0x01, 0x4A, 0x06, 0x18, 0x80, 0x80, 0x80, 0x80, 0x10])),
        "is 4294967296, past 32 bits",
        BOTH,
    ),
    (
        # `Module.measures` (tag 20) written twice. The reader took 18 for
        # `Module`'s highest tag, so a field past 18 met after the module was
        # read was called unknown rather than repeated (the review's B8).
        "module-field-past-18-repeated",
        HEADER
        + strings(b"now")
        + QUAL_NOW
        + type_var(1)
        + MODULE_NAME_EMPTY
        + BIND_NOW_ALONE
        + bytes([0xA2, 0x01, 0x01, 0x01]) * 2,
        "field 20 is out of order or repeated",
        BOTH,
    ),
    (
        # A literal with two members, `i32` and then `big` (tag 10). `Literal`
        # was read with 9 for its highest tag, from before Dgmk30 added `big`,
        # so the second member was called an unknown field.
        "literal-two-members-big-second",
        HEADER
        + strings(b"a")
        + qual_entry(1)
        + type_var(1)
        + MODULE_NAME_EMPTY
        + method_body(bytes([0x08, 0x01, 0x4A, 0x04, 0x08, 0x02, 0x50, 0x01])),
        "field 10 is out of order or repeated",
        BOTH,
    ),
]


# What the Geng reader says about each of check 3's files: `PLAIN | STRICT |
# READ`, as `harness/wire-codec/Main.geng` prints them. Authored before the
# program first ran (D68).
#
# PLAIN and STRICT follow §Q2's table of which layer refuses what (§Q18): the
# header and the Core layer's rules are not protobuf's, so a file that breaks
# only those round-trips and is canonical; U and R are `canonical`'s refusals,
# and a plain decode keeps the unknown field or writes the value back
# differently; D is a refusal from both.
#
# READ is `Geng.Core.Wire.read` (§Q19), which refuses every one, with a path
# into the module for the Core layer's rules. Offsets count from the start of the
# file, header included, and paths count a repeated field's elements from 0.
# Every value was worked from the bytes above.
ACCEPTED = "round-trip | canonical | core"
CANONICAL = "round-trip | canonical"
# What `identity` prints for a file whose round trip through `Geng.Core` gave
# the bytes back (check 7, D381).
IDENTICAL = "identical"

# Check 9: how many edits of each file `canonical` and the comparison judge.
MUTATIONS = 12
GENG_SAYS = {
    "bad-magic": "header | header: NotCoreFile",
    "length-past-int": "{ offset = 11, rule = LengthOutOfRange } | { offset = 11, rule = LengthOutOfRange } | byte 11: LengthOutOfRange",
    "length-two-to-the-63": "{ offset = 11, rule = LengthOutOfRange } | { offset = 11, rule = LengthOutOfRange } | byte 11: LengthOutOfRange",
    "version-six": "header | header: SchemaVersion (6 : UInt64)",
    "kind-unknown": "header | header: NoSuchKind (2 : UInt64)",
    "kind-non-minimal": "header | header: KindNotMinimal",
    "kind-says-program": "round-trip | { offset = 10, rule = UnknownField { number = 4, wireType = 2 } } | byte 10: UnknownField { number = 4, wireType = 2 }",
    "future-version": "header | header: SchemaVersion (8 : UInt64)",
    "non-minimal-varint": "header | header: VersionNotMinimal",
    "unknown-field": "round-trip | { offset = 12, rule = UnknownField { number = 27, wireType = 2 } } | byte 12: UnknownField { number = 27, wireType = 2 }",
    "out-of-order": "re-encoding differs | { offset = 16, rule = NotCanonical (FieldOutOfOrder { after = 14, number = 10 }) } | byte 16: NotCanonical (FieldOutOfOrder { after = 14, number = 10 })",
    "repeated-singular": "re-encoding differs | { offset = 12, rule = NotCanonical (FieldRepeated 4) } | byte 12: NotCanonical (FieldRepeated 4)",
    "present-with-default": "re-encoding differs | { offset = 12, rule = NotCanonical (DefaultWritten 4) } | byte 12: NotCanonical (DefaultWritten 4)",
    "wrong-wire-type": "round-trip | { offset = 10, rule = UnknownField { number = 4, wireType = 0 } } | byte 10: UnknownField { number = 4, wireType = 0 }",
    "missing-required": f"{CANONICAL} | name: Missing",
    "truncated-submessage": "{ offset = 14, rule = InputEnded } | { offset = 14, rule = InputEnded } | byte 14: InputEnded",
    "table-out-of-order": f"{CANONICAL} | strings[1]: NotAscending",
    "table-duplicate": f"{CANONICAL} | strings[1]: NotAscending",
    "table-empty-entry": f"{CANONICAL} | strings[0]: EmptyString",
    "index-past-the-table": f"{CANONICAL} | name.package: PastTheTable {{ index = (1 : UInt32), table = Strings }}",
    "name-table-out-of-order": f"{CANONICAL} | names[1]: NotAscending",
    "name-index-past-the-table": f"{CANONICAL} | exports[0]: PastTheTable {{ index = (1 : UInt32), table = Names }}",
    "type-table-out-of-order": f"{CANONICAL} | types[1]: NotAscending",
    "type-table-forward-reference": f"{CANONICAL} | types[0].type.fun.result: PastTheTable {{ index = (2 : UInt32), table = Types }}",
    "type-index-past-the-table": f"{CANONICAL} | instances[0].head: PastTheTable {{ index = (1 : UInt32), table = Types }}",
    "span-delta-before-the-file": f"{CANONICAL} | instances[0].methods[0].body.span_start_row: NotAPosition (-1 : Int64)",
    "unpacked-repeated-scalar": "re-encoding differs | { offset = 14, rule = NotCanonical (NotPacked 1) } | byte 14: NotCanonical (NotPacked 1)",
    "empty-packed-field": "re-encoding differs | { offset = 14, rule = NotCanonical (EmptyPacked 1) } | byte 14: NotCanonical (EmptyPacked 1)",
    "header-ended": "header | header: HeaderEnded",
    "kind-ended": "header | header: HeaderEnded",
    "version-eleven-bytes": "header | header: VersionTooLong",
    "version-overflows": "header | header: VersionTooLong",
    "oneof-no-member": f"{CANONICAL} | types[0].type: NoMember",
    "name-index-zero": f"{CANONICAL} | types[0].type.con.name: NoIndex Names",
    "missing-submessage": f"{CANONICAL} | files[0].name: Missing",
    "file-table-out-of-order": f"{CANONICAL} | files[1]: NotAscending",
    "main-kind-reserved": "round-trip | { offset = 15, rule = UnrecognizedEnum 2 } | byte 15: UnrecognizedEnum 2",
    "main-kind-unspecified": f"{CANONICAL} | main: NoSuchMainKind 0",
    "manager-field-reserved": "round-trip | { offset = 12, rule = UnknownField { number = 12, wireType = 2 } } | byte 12: UnknownField { number = 12, wireType = 2 }",
    "author-field-reserved": "round-trip | { offset = 15, rule = UnknownField { number = 1, wireType = 0 } } | byte 15: UnknownField { number = 1, wireType = 0 }",
    "todo-without-message": f"{CANONICAL} | instances[0].methods[0].body.node.crash: TodoWithoutMessage",
    "message-without-todo": f"{CANONICAL} | instances[0].methods[0].body.node.crash: MessageWithoutTodo",
    "main-flags-reserved": "round-trip | { offset = 16, rule = UnknownField { number = 2, wireType = 2 } } | byte 16: UnknownField { number = 2, wireType = 2 }",
    "type-index-zero": f"{CANONICAL} | instances[0].methods[0].body.type: NoIndex Types",
    "no-such-prim": f"{CANONICAL} | instances[0].methods[0].body.node.prim.op: NoSuchPrim (240 : UInt32)",
    "big-literal-leading-zero": f"{CANONICAL} | instances[0].methods[0].body.node.lit.literal.big: NotABigInt \"007\"",
    "prim-op-past-32-bits": "re-encoding differs | { offset = 43, rule = NotCanonical (VarintOutOfRange 1) } | byte 43: NotCanonical (VarintOutOfRange 1)",
    "module-field-past-18-repeated": "re-encoding differs | { offset = 47, rule = NotCanonical (FieldRepeated 20) } | byte 47: NotCanonical (FieldRepeated 20)",
    "literal-two-members-big-second": "re-encoding differs | { offset = 43, rule = NotCanonical (TwoOneofMembers { first = 1, second = 10 }) } | byte 43: NotCanonical (TwoOneofMembers { first = 1, second = 10 })",
    "literal-past-32-bits": "re-encoding differs | { offset = 42, rule = NotCanonical (VarintOutOfRange 3) } | byte 42: NotCanonical (VarintOutOfRange 3)",
    "valid": ACCEPTED,
    "valid-extern": ACCEPTED,
    "extern-no-implementation": f"{CANONICAL} | externs[0]: NoImplementation",
    "extern-languages-out-of-order": f"{CANONICAL} | externs[0].impls[1]: NotAscending",
    "extern-names-for-language": f"{CANONICAL} | externs[0].impls[0]: ExternNames {{ got = 2, wanted = 1 }}",
    "valid-extern-body": ACCEPTED,
    "valid-program": ACCEPTED,
    "extern-body-without-binding": f"{CANONICAL} | externs[0]: BodyWithoutBinding",
    "extern-binding-without-body": f"{CANONICAL} | externs[0]: BindingWithoutBody",
    "valid-inline": ACCEPTED,
    "valid-signature": ACCEPTED,
    "valid-signature-bare": ACCEPTED,
    "valid-typed": ACCEPTED,
    "valid-available": ACCEPTED,
    "available-not-a-declaration": f"{CANONICAL} | available[0]: AvailableNotADeclaration",
    "available-nowhere": f"{CANONICAL} | available[0]: AvailableNowhere",
    "available-twice": f"{CANONICAL} | available[1]: NotAscending",
    "available-targets-out-of-order": f"{CANONICAL} | available[0].targets[1]: NotAscending",
    "typed-out-of-order": f"{CANONICAL} | typed[1]: NotAscending",
    "signature-names-nothing": f"{CANONICAL} | signatures[0]: SignatureNamesNothing",
    "signatures-together": f"{CANONICAL} | signatures[1]: NotAscending",
    "named-without-path": f"{CANONICAL} | signatures[0].named[0].path: NamedWithoutPath",
    "source-without-predicate": f"{CANONICAL} | signatures[0].named[0].source: SourceWithoutPredicate",
    "predicate-without-source": f"{CANONICAL} | signatures[0].named[0].source: PredicateWithoutSource",
    "inline-not-a-binding": f"{CANONICAL} | inline[0]: InlineNotABinding",
    "inline-twice": f"{CANONICAL} | inline[1]: NotAscending",
}


VALID = valid_files()

# The files that are not modules, and what each reader must make of them. They
# are checked the way VALID is, but read as programs (D378, D379).
VALID_PROGRAMS = [("valid-program", valid_program())]


# --------------------------------------------------------------------------
# producing the files


def load_run():
    spec = importlib.util.spec_from_file_location("run", HERE / "run.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["run"] = module
    spec.loader.exec_module(module)
    return module


PROBES = HERE / "core-golden" / "probe"


class Probe:
    """One of `core-golden.py`'s probes, compiled as a case is.

    A probe's refinements need not be proved, and the checker refuses a
    program whose goals are not (D833). So the probe that puts every shape
    of `Module.signatures` on the wire is built with
    `GENG_UNCHECKED_REFINEMENTS` (D825, `m4-refine.md` §RF18), and it goes
    through the checks that read a file and not the reports, which measure
    the corpus.
    """

    shape = "main"
    meta: dict = {}
    env = {"GENG_UNCHECKED_REFINEMENTS": "1"}
    # A probe has no `main`, so nothing is generated, as `core-golden.py`
    # builds it. Its Core is dumped all the same.
    output = None

    def __init__(self, path: Path) -> None:
        self.name = f"probe/{path.name}"
        self.path = path
        modules = sorted((path / "src").glob("*.geng"))
        self.entry_module = modules[0].stem


class Compiler:
    """One warm project shell, and a `.corepb` dump per case."""

    def __init__(self, harness, name: str = "w") -> None:
        self.harness = harness
        self.target = harness.TARGETS["geng-hs"]
        self.env = dict(self.target.env())
        self.dir = WORK / name
        shutil.rmtree(self.dir, ignore_errors=True)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.target.write_manifest(self.dir)

    def dump(self, case, out: Path, extra: dict[str, str] | None = None) -> None:
        src = self.dir / "src"
        shutil.rmtree(src, ignore_errors=True)
        shutil.copytree(case.path / "src", src)
        if case.shape != "main":
            runner = src / "Harness"
            runner.mkdir(parents=True, exist_ok=True)
            (runner / "Runner.geng").write_text(self.harness.runner_source(case.shape, case.meta))

        env = dict(self.env)
        env["GENG_DUMP_WIRE"] = str(out)
        env["GENG_DUMP_PROGRAM_IR"] = str(out)
        # The same program after `Core.Pass`, which is what a backend reads and
        # the only place join points and jumps occur (X19).
        env["GENG_DUMP_PASSED"] = str(out / PASSED)
        env.update(extra or {})
        proc = subprocess.run(
            self.target.compile_cmd(case.entry_module, getattr(case, "output", "app")),
            cwd=self.dir,
            env=env,
            capture_output=True,
            timeout=600,
        )
        if proc.returncode != 0:
            out_text = (proc.stderr + proc.stdout).decode("utf-8", "replace")
            raise RuntimeError(f"{case.name} did not compile:\n{out_text}")


def build_codec(harness) -> Path:
    """`geng generate protobuf`'s codec for `v7.proto`, compiled with the program that
    drives it. Check 6."""
    target = harness.TARGETS["geng-hs"]
    project = WORK / "codec"
    shutil.rmtree(project, ignore_errors=True)
    (project / "src").mkdir(parents=True)
    # `github.com/geng-language/core-wire` joins this shell only. In `run.py`'s `LOCAL_PACKAGES` it
    # would be compiled into every case's workspace and its two modules into
    # `core-golden.py`'s `deps.sha256`, for a package no corpus case imports.
    target.write_manifest(project, {"github.com/geng-language/core-wire": REPO / "internal" / "core-wire"})
    shutil.copyfile(CODEC / "Main.geng", project / "src" / "Main.geng")
    cmd = target.compile_cmd("Main", "app")
    proc = subprocess.run(cmd, cwd=project, env=target.env(), capture_output=True, timeout=900)
    if proc.returncode != 0:
        raise RuntimeError("the codec did not compile:\n" + (proc.stdout + proc.stderr).decode("utf-8", "replace"))
    return project / "app"


def codec_says(harness, app: Path, paths: list[Path], command: str = "check", args: tuple[str, ...] = ()) -> dict[str, str]:
    """What the generated codec prints for each file, keyed by path."""
    target = harness.TARGETS["geng-hs"]
    proc = subprocess.run(
        # On a 1 GiB stack, as `geng make` runs its backends: the reader
        # recurses once for each level of a message (m3-sweep.md D645).
        ["node", str(REPO / "harness" / "core-pass" / "worker.js"), str(app), command, *args, *map(str, paths)],
        env=target.env(),
        capture_output=True,
        text=True,
        # beelink1 passed 900 s beside the other gates (`m4-self-host.md` §SH100)
        timeout=3600,
    )
    if proc.returncode != 0 or proc.stderr:
        raise RuntimeError(f"the generated codec exited {proc.returncode}:\n{proc.stderr}")
    said = {}
    for line in proc.stdout.splitlines():
        name, _, rest = line.partition(" ")
        said[name] = rest
    return said


# --------------------------------------------------------------------------
# the reports


def write_sizes(census: Census, modules: int, text_bytes: int) -> str:
    total = census.total()
    types = census.type_bytes()
    lines = [
        "Where the bytes go in the Core wire format.",
        "",
        "Generated by harness/wire.py; do not edit. `docs/m1a-wire.md` B12 check 4 is",
        "what this is for, and D89 is the decision waiting on it: the flat encoding was",
        "built first so that B6's interning would be settled by a measurement instead of",
        "by the arithmetic in B3.",
        "",
        "Every byte is charged to exactly one message -- its own key and length prefix,",
        "its scalar fields, and nothing belonging to a submessage -- because that is the",
        "only attribution that adds up. A subtree total would double-count everything",
        "nested, and an Expr contains Exprs.",
        "",
        f"{modules} modules.",
        f"  encoded                                    {total:>12} bytes",
        f"  the same modules as Core.Pretty text,",
        f"  with types and spans elided                {text_bytes:>12} bytes",
        "",
        "-- the answer D89 is waiting for " + "-" * 36,
        "",
        f"  under a Type                               {types:>12}  {pct(types, total)}",
        f"  everything else                            {total - types:>12}  {pct(total - types, total)}",
        "",
        "-- bytes by message, under a Type " + "-" * 35,
        "",
    ]
    lines += table(census.own_in_type, total)
    lines += ["", "-- bytes by message, everywhere else " + "-" * 32, ""]
    lines += table(census.own, total)
    return "\n".join(lines) + "\n"


def pct(n: int, total: int) -> str:
    return f"{100 * n / (total or 1):5.1f}%"


def table(counts: dict[str, int], total: int) -> list[str]:
    rows = [(k, v) for k, v in sorted(counts.items(), key=lambda kv: -kv[1]) if v]
    return [f"  {name:<24} {n:>12}  {pct(n, total)}" for name, n in rows]


# What has no producer at M1a, and why. A node the corpus does not happen to
# build is a different fact from a node nothing in the compiler can emit, and a
# report that shows them the same way is worse than no report.
NO_PRODUCER = {
    "ty_lam": "the frontend emits no type abstraction and specialization copies instead",
    "ty_app": "the same",
}

# Nodes only a Core->Core pass produces, so that the pre-pass column is empty
# by construction. They are counted in the post-pass column since X19 put the
# passes' output through the wire.
ONLY_AFTER_THE_PASSES = {
    "join": "C15's producer is Core.Pass.Case or Core.Pass.TailCall",
    "jump": "the same",
}

CORE_NODES = [
    "var", "global", "lit", "lam", "app", "let", "letrec", "case", "ctor",
    "record", "update", "access", "array", "prim", "join", "jump", "ty_lam",
    "ty_app", "wit_lam", "wit_app", "crash",
]
CORE_PATTERNS = ["var", "wild", "lit", "ctor", "record", "array", "named"]
# `int_legacy` was tag 9 and is `reserved` since D2's flag day deleted the
# constructor (`docs/m1b-int.md` §I20). Eight, where there were nine, and
# Dgmk30's `big`, tag 10, makes nine again.
CORE_LITERALS = ["i32", "i64", "u32", "u64", "f64", "f32", "char", "str", "big"]


def write_coverage(census: Census, modules: int, passed: Census, passed_modules: int) -> str:
    lines = [
        "What the corpus actually encoded.",
        "",
        "Generated by harness/wire.py; do not edit. `docs/m1a-wire.md` B12 check 5.",
        "",
        "A round-trip that passes says nothing about a node the corpus never built, so",
        "this is what stops \"the round-trip passes\" being read as \"the codec is",
        "exercised\". The tags of everything below are pinned by the schema either way.",
        "",
        "Two columns: `pre` is the Core the frontend lowered, which C11 pins, and",
        "`post` is the same programs after Core.Pass, which is what a backend reads",
        "(X19). A module the passes leave unchanged is counted in both.",
        "",
        "Three different facts, kept apart:",
        "",
        "  (blank)  the corpus encoded it",
        "  ?        nothing in the compiler can emit it, and why is said",
        "  *        it has a producer and the corpus did not build one",
        "",
        f"Over {modules} distinct pre-pass modules and {passed_modules} distinct post-pass ones.",
        "",
        "Nothing round-trips what is marked below.",
        "",
    ]
    for title, message, member_list in [
        ("Expr.node", "Expr", CORE_NODES),
        ("Pattern.pattern", "Pattern", CORE_PATTERNS),
        ("Literal.literal", "Literal", CORE_LITERALS),
    ]:
        pre = census.oneofs.get(message, {})
        post = passed.oneofs.get(message, {})
        covered = sum(1 for m in member_list if pre.get(m) or post.get(m))
        absent = sum(1 for m in member_list if not (pre.get(m) or post.get(m)) and m in NO_PRODUCER)
        lines.append(
            f"-- {title}: {covered} of {len(member_list)} encoded, "
            f"{absent} the corpus cannot reach " + "-" * 6
        )
        lines.append("")
        lines.append(f"    {'':<12} {'pre':>8} {'post':>8}")
        for m in member_list:
            n, k = pre.get(m, 0), post.get(m, 0)
            why = ""
            if n or k:
                mark = " "
                if not n and m in ONLY_AFTER_THE_PASSES:
                    why = "  " + ONLY_AFTER_THE_PASSES[m]
            elif m in NO_PRODUCER:
                mark = "?"
                why = "  " + NO_PRODUCER[m]
            else:
                mark = "*"
            lines.append(f"  {mark} {m:<12} {n:>8} {k:>8}{why}")
        lines.append("")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# main


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-f", "--filter", default="")
    parser.add_argument(
        "-j",
        "--jobs",
        type=int,
        default=max(1, (os.cpu_count() or 2) // 2),
        help="cases compiled at once, each in a project shell of its own",
    )
    parser.add_argument("--reports", action="store_true", help="print the reports and stop")
    args = parser.parse_args()

    if args.reports:
        for name in ("SIZES.txt", "COVERAGE.txt"):
            path = OUT / name
            print(path.read_text() if path.exists() else f"{path} has not been generated")
        return 0

    schema = parse_schema(SCHEMA)
    print(
        f"schema: {len(schema.messages)} messages, {len(schema.enums)} enums, "
        f"{sum(len(m.fields) for m in schema.messages.values())} fields"
    )

    harness = load_run()
    problem = harness.TARGETS["geng-hs"].available()
    if problem:
        print(f"geng-hs is not available: {problem}")
        return 2

    target = harness.TARGETS["geng-hs"]
    cases = []
    skipped = []
    for c in harness.load_cases(["accept"]):
        if args.filter not in c.name:
            continue
        missing = [f for f in c.requires if f not in target.features]
        if missing:
            # `run.py`'s rule, and for the same reason: a case that names a
            # feature no compiler has yet is not a failure of this one.
            skipped.append(f"{c.name} (requires {', '.join(missing)})")
        else:
            cases.append(c)
    probes = [Probe(p) for p in sorted(PROBES.iterdir()) if args.filter in f"probe/{p.name}"]
    if not cases and not probes:
        print("no cases")
        return 2

    census = Census()
    passed_census = Census()
    failures: list[str] = []
    seen_digests: set[str] = set()
    passed_digests: set[str] = set()
    distinct: list[Path] = []
    modules = 0
    passed_modules = 0
    text_bytes = 0

    # The compiles are independent: each case dumps into a directory of its own,
    # in a project shell of its own. Decoding, the census and the reports read
    # the dumps back in case order below, so they come out as a serial run's would.
    workers = max(1, min(args.jobs, len(cases)))
    shells: queue.Queue[Compiler] = queue.Queue()
    for k in range(workers):
        shells.put(Compiler(harness, f"w{k}"))

    def dump(case) -> Path:
        out = WORK / "dump" / case.name
        shutil.rmtree(out, ignore_errors=True)
        compiler = shells.get()
        try:
            compiler.dump(case, out)
        finally:
            shells.put(compiler)
        return out

    pool = concurrent.futures.ThreadPoolExecutor(max_workers=workers)
    def check(case, path: Path, into: Census) -> bool:
        """Checks 1 and 2 on one file; whether it decoded."""
        data = path.read_bytes()
        try:
            decoded = decode_file(schema, data, into)
        except Invalid as exc:
            failures.append(f"{label(path)}: {exc}")
            return False
        again = encode_file(schema, decoded)
        if again != data:
            failures.append(
                f"{label(path)}: re-encoding changed {len(data)} bytes into {len(again)}"
            )
        return True

    for case, out in zip(cases, pool.map(dump, cases)):

        for path in sorted(out.glob("*.corepb")):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest in seen_digests:
                continue
            seen_digests.add(digest)
            distinct.append(path)
            modules += 1
            if check(case, path, census):
                text = path.with_suffix(".core")
                if text.exists():
                    text_bytes += len(text.read_bytes())

        # The post-pass files are counted apart, so that SIZES.txt stays the
        # measurement of the frontend's Core that D89 and D92 read.
        passed_files = sorted((out / PASSED).glob("*.corepb"))
        for path in passed_files:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest in passed_digests:
                continue
            passed_digests.add(digest)
            if digest not in seen_digests:
                distinct.append(path)
            passed_modules += 1
            check(case, path, passed_census)
        if not passed_files:
            failures.append(f"{case.name}: no post-pass Core was written")
        print(
            f"[  ok  ] {case.name}  ({len(list(out.glob('*.corepb')))} modules, "
            f"{len(passed_files)} after the passes)"
        )

    for why in skipped:
        print(f"[ skip ] {why}")

    probe_modules = 0
    for probe in probes:
        out = WORK / "dump" / probe.name
        shutil.rmtree(out, ignore_errors=True)
        compiler = shells.get()
        try:
            compiler.dump(probe, out, probe.env)
        except RuntimeError as exc:
            failures.append(str(exc))
            continue
        finally:
            shells.put(compiler)
        if not (out / f"app.{probe.entry_module}.corepb").exists():
            failures.append(f"{probe.name}: no Core was written")
            continue
        for path in sorted(out.glob("*.corepb")):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest in seen_digests:
                continue
            seen_digests.add(digest)
            distinct.append(path)
            probe_modules += 1
            check(probe, path, Census())
        print(f"[  ok  ] {probe.name}")

    print()
    print(
        f"{modules} distinct modules decoded and re-encoded, "
        f"and {passed_modules} distinct post-pass ones, "
        f"and {probe_modules} of core-golden's probes"
    )


    # check 3
    bad = WORK / "malformed"
    # Made again each run: the codecs read these files, and ones an earlier
    # run left would hide that this one wrote none (m4-self-host.md §SH99).
    shutil.rmtree(bad, ignore_errors=True)
    bad.mkdir(parents=True)
    for name, data, *_ in [*VALID, *VALID_PROGRAMS, *MALFORMED]:
        (bad / f"{name}.corepb").write_bytes(data)
    # Files every reader must accept: the smallest Core file, one holding an
    # extern (D196), and one holding an extern with a Geng body beside its
    # binding (D222).
    for name, data in VALID:
        try:
            decode_file(schema, data, Census())
        except Invalid as exc:
            failures.append(f"{name}: this reader refused it: {exc}")

    # The other message a file can hold (D378). Read as a program by all three,
    # and re-encoded here, which is check 2 for the message the corpus cannot
    # produce: no build writes one yet.
    for name, data in VALID_PROGRAMS:
        try:
            value = decode_file(schema, data, Census(), want=KIND_PROGRAM)
            again = encode_file(schema, value, KIND_PROGRAM)
            if again != data:
                failures.append(f"{name}: this reader re-encoded it differently")
        except Invalid as exc:
            failures.append(f"{name}: this reader refused it: {exc}")

    both = 0
    for name, data, _, who in MALFORMED:
        try:
            decode_file(schema, data, Census())
            if who == BOTH:
                failures.append(f"malformed/{name}: this reader accepted it")
        except Invalid:
            both += 1
            if who == CORE_ONLY:
                failures.append(
                    f"malformed/{name}: this reader refused it, so it is no longer "
                    "CORE_ONLY -- move it to BOTH"
                )
        except Exception as exc:  # noqa: BLE001 - a crash is a failure, not a refusal
            failures.append(f"malformed/{name}: this reader crashed rather than refusing: {exc}")
    print(
        f"{both} of {len(MALFORMED)} malformed files refused by this reader"
    )

    # check 6
    try:
        app = build_codec(harness)
        malformed = (
            [bad / f"{name}.corepb" for name, _ in VALID]
            + [bad / f"{name}.corepb" for name, _ in VALID_PROGRAMS]
            + [bad / f"{name}.corepb" for name, _, _, _ in MALFORMED]
        )
        said = codec_says(harness, app, distinct + malformed)
        for path in distinct:
            got = said.get(str(path))
            if got != ACCEPTED:
                failures.append(f"generated codec: {label(path)}: {got}")
        for path in malformed:
            want = GENG_SAYS.get(path.stem)
            got = said.get(str(path))
            if got != want:
                failures.append(f"generated codec: malformed/{path.stem}: said {got!r}, wanted {want!r}")
        strict = sum(1 for p in malformed if not said.get(str(p), "").startswith(CANONICAL))
        read = sum(1 for p in malformed if not said.get(str(p), "").endswith("| core"))
        print(
            f"the generated codec: {len(distinct)} modules round-trip, are canonical and are read; "
            f"of {len(malformed)} authored files, canonical refuses {strict} and read refuses {read}"
        )

        # check 7. The authored valid files go through it beside the corpus:
        # they are bytes written here rather than by the fork, and one of them
        # is a `Program`, which no dump holds.
        valid = [bad / f"{name}.corepb" for name, _ in VALID] + [
            bad / f"{name}.corepb" for name, _ in VALID_PROGRAMS
        ]
        wrote = codec_says(harness, app, distinct + valid, command="identity")
        for path in distinct + valid:
            got = wrote.get(str(path))
            if got != IDENTICAL:
                failures.append(f"the Geng model: {label(path)}: {got}")
        print(
            f"the Geng model: {len(distinct)} modules and {len(valid)} authored files read into "
            "Geng.Core and written back, tables and span deltas rebuilt, byte-identical"
        )

        # check 8
        header_first = ["bad-magic", "version-six", "kind-unknown", "header-ended"]
        crossed = (
            [(path, "header: WantedProgram") for path in distinct]
            + [(bad / f"{name}.corepb", "header: WantedProgram") for name, _ in VALID]
            + [(bad / f"{name}.corepb", "header: WantedModule") for name, _ in VALID_PROGRAMS]
            + [(bad / "kind-says-program.corepb", "header: WantedModule")]
            + [(bad / f"{name}.corepb", GENG_SAYS[name].rpartition(" | ")[2]) for name in header_first]
        )
        asked = codec_says(harness, app, [path for path, _ in crossed], command="crossed")
        for path, want in crossed:
            got = asked.get(str(path))
            if got != want:
                failures.append(f"the wrong message: {label(path)}: said {got!r}, wanted {want!r}")
        print(
            f"the wrong message: {len(crossed) - len(header_first)} files asked for the message their kind "
            f"does not name are refused by name, and {len(header_first)} with a broken header for the header"
        )

        # check 9
        everything = distinct + malformed
        judged = codec_says(harness, app, everything, command="agree", args=(str(MUTATIONS),))
        tried = accepted = 0
        for path in everything:
            got = judged.get(str(path), "")
            words = got.split()
            if words[:1] == ["agree"]:
                tried += int(words[1])
                accepted += int(words[2])
            elif GENG_SAYS.get(path.stem, "").startswith("header |") and got == "header":
                pass
            else:
                failures.append(f"canonical against the comparison: {label(path)}: {got}")
        print(
            f"canonical against the comparison: {tried} inputs, {len(everything)} files and "
            f"{MUTATIONS} edits of each, judged alike; canonical accepts {accepted}"
        )
    except RuntimeError as exc:
        failures.append(f"generated codec: {exc}")

    # the reports
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "SIZES.txt").write_text(write_sizes(census, modules, text_bytes))
    (OUT / "COVERAGE.txt").write_text(write_coverage(census, modules, passed_census, passed_modules))
    print("the reports are in harness/wire/")

    if failures:
        print()
        for f in failures:
            print(f"[ FAIL ] {f}")
        return 1
    return 0


def label(path: Path) -> str:
    """`case/Module.corepb`, or `case/passed/Module.corepb` after the passes."""
    if path.parent.name == PASSED:
        return f"{path.parents[1].name}/{PASSED}/{path.name}"
    return f"{path.parent.name}/{path.name}"


def on_a_deep_stack() -> int:
    """main on a thread with a stack of 1 GiB: the decoder recurses once for
    each level of a message, and accept/deep-else-if-chain is 1,200 deep
    (m3-sweep.md D645)."""
    import threading

    sys.setrecursionlimit(1_000_000)
    threading.stack_size(1 << 30)
    result = []
    thread = threading.Thread(target=lambda: result.append(main()))
    thread.start()
    thread.join()
    return result[0] if result else 1


if __name__ == "__main__":
    sys.exit(on_a_deep_stack())
