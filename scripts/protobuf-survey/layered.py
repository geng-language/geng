#!/usr/bin/env python3
"""`docs/m1b-protobuf.md` §Q2. Run `./harness/wire.py` first: this reads the modules it dumps
to /tmp/geng-wire/dump.

Can C10's canonical profile be a check layered on a *conforming* proto3 codec?

A conforming decoder (proto3 semantics: any field order, last-one-wins for
singular scalars, merge for singular messages, packed or unpacked repeated
scalars, unknown fields preserved, open enums, non-minimal varints accepted),
then three checks that know nothing of Core:

  U  no unknown field anywhere, and no unrecognized enum value
  R  canonical_encode(decode(bytes)) == bytes

Everything else is left to the Core layer (S): the file header, required
submessages, a oneof with no member, the tables' order and invariants, indices.
"""

import hashlib
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "harness"))
import wire  # noqa: E402

schema = wire.parse_schema(wire.SCHEMA)


class Malformed(Exception):
    pass


def varint(data, i):
    n = shift = 0
    while True:
        if i >= len(data):
            raise Malformed("truncated varint")
        b = data[i]
        i += 1
        n |= (b & 0x7F) << shift
        shift += 7
        if not b & 0x80:
            return n & ((1 << 64) - 1), i
        if shift >= 70:
            raise Malformed("varint too long")


def skip(data, i, wt):
    if wt == 0:
        return varint(data, i)[1]
    if wt == 1:
        return i + 8
    if wt == 5:
        return i + 4
    if wt == 2:
        n, i = varint(data, i)
        if i + n > len(data):
            raise Malformed("truncated")
        return i + n
    raise Malformed(f"wire type {wt}")


def merge(a, b):
    for k, v in b.items():
        if k == "__unknown":
            a.setdefault(k, []).extend(v)
        elif isinstance(v, dict) and isinstance(a.get(k), dict):
            merge(a[k], v)
        elif isinstance(v, list) and isinstance(a.get(k), list):
            a[k].extend(v)
        else:
            a[k] = v
    return a


def decode(name, data, flags):
    msg = schema.messages[name]
    by_tag = msg.by_tag()
    out = {}
    i = 0
    while i < len(data):
        start = i
        key, i = varint(data, i)
        tag, wt = key >> 3, key & 7
        f = by_tag.get(tag)
        want = schema.wire_of(f) if f else None
        packable = f is not None and f.label == "repeated" and f.is_scalar and want != "bytes"
        ok = f is not None and (wire.WIRE_CODES[want] == wt or (packable and wt == 2))
        if not ok:
            # unknown tag, or a known tag with a wire type it cannot have:
            # both are unknown fields to a conforming parser
            i = skip(data, i, wt)
            out.setdefault("__unknown", []).append(data[start:i])
            flags["unknown"] += 1
            continue
        if packable and wt == 2:
            n, i = varint(data, i)
            end = i + n
            vals = []
            while i < end:
                v, i = varint(data, i)
                vals.append(v)
            out.setdefault(f.name, []).extend(vals)
            continue
        if want == "varint":
            v, i = varint(data, i)
            if f.type_name in ("sint32", "sint64"):
                v = wire.unzigzag(v)
            elif f.type_name == "bool":
                v = v != 0
            elif f.type_name == "uint32":
                v &= 0xFFFFFFFF
            if f.type_name in schema.enums and v not in schema.enums[f.type_name]:
                flags["enum"] += 1
        elif want == "fixed64":
            v = struct.unpack("<d", data[i:i + 8])[0]
            i += 8
        elif want == "fixed32":
            v = struct.unpack("<f", data[i:i + 4])[0]
            i += 4
        else:
            n, i = varint(data, i)
            if i + n > len(data):
                raise Malformed("truncated")
            payload = data[i:i + n]
            i += n
            v = payload if f.is_scalar else decode(f.type_name, payload, flags)
        if f.label == "repeated":
            out.setdefault(f.name, []).append(v)
        else:
            if f.oneof:
                for g in msg.fields:
                    if g.oneof == f.oneof and g.name != f.name:
                        out.pop(g.name, None)
            if f.type_name in schema.messages and isinstance(out.get(f.name), dict):
                merge(out[f.name], v)
            else:
                out[f.name] = v
    return out


def canonical(name, value):
    """Encode the way the profile says, from a value a conforming decoder built:
    implicit-presence defaults are dropped, which the strict decoder never had
    to worry about because it never let one in."""
    msg = schema.messages[name]
    kept = {}
    for f in msg.fields:
        if f.name not in value:
            continue
        v = value[f.name]
        implicit = f.label == "single" and f.oneof is None
        if f.label == "repeated" and not v:
            continue
        if implicit and f.is_scalar and v == wire.DEFAULTS[f.type_name]:
            continue
        if implicit and f.type_name in schema.enums and v == 0:
            continue
        if f.type_name in schema.messages:
            v = [canonical(f.type_name, x) for x in v] if f.label == "repeated" else canonical(f.type_name, v)
        kept[f.name] = v
    return kept


def encode(name, value):
    return wire.encode_message(schema, name, value)


def classify(data):
    """Returns (layer, detail): who refuses it, or 'accepted'."""
    if not data.startswith(wire.MAGIC):
        return "S", "header"
    try:
        version, i = wire.read_varint(data, len(wire.MAGIC))
    except Exception as exc:  # the strict header reader
        return "S", f"header: {exc}"
    if version != wire.SCHEMA_VERSION:
        return "S", "header version"
    body = data[i:]
    flags = {"unknown": 0, "enum": 0}
    try:
        value = decode("Module", body, flags)
    except Malformed as exc:
        return "D", f"conforming decode fails: {exc}"
    if flags["unknown"] or flags["enum"]:
        return "U", f"{flags}"
    if encode("Module", canonical("Module", value)) != body:
        return "R", "re-encoding differs"
    try:
        wire.decode_file(schema, data, wire.Census())
    except wire.Invalid as exc:
        return "S", f"Core layer: {exc}"
    return "accepted", ""


def main():
    seen = set()
    n = bad = 0
    for p in sorted(Path("/tmp/geng-wire/dump").rglob("*.corepb")):
        data = p.read_bytes()
        d = hashlib.sha256(data).digest()
        if d in seen:
            continue
        seen.add(d)
        n += 1
        layer, why = classify(data)
        if layer != "accepted":
            bad += 1
            print(f"corpus {p}: {layer} {why}")
    print(f"corpus: {n} distinct modules, {bad} not accepted by conforming-decode + checks")
    print(f"valid_minimum: {classify(wire.valid_minimum())}")
    print()
    counts = {}
    for name, data, _, who in wire.MALFORMED:
        layer, why = classify(data)
        counts[layer] = counts.get(layer, 0) + 1
        print(f"{name:32} {who:8} {layer:9} {why}")
    print(counts)



M, V = wire.MAGIC, bytes([wire.SCHEMA_VERSION])
EXTRA = [
    ("nonminimal-varint-in-body", M + V + wire.strings(b"a") + bytes([0x22, 0x03, 0x08, 0x81, 0x00])),
    ("minimal-control", M + V + wire.strings(b"a") + bytes([0x22, 0x02, 0x08, 0x01])),
    ("enum-unrecognized", M + V + wire.MODULE_NAME_EMPTY + bytes([0x72, 0x02, 0x08, 0x63])),
    ("oneof-two-members", M + V + wire.strings(b"a") + bytes([0x1A, 0x04, 0x08, 0x01, 0x1A, 0x00]) + wire.MODULE_NAME_EMPTY),
]

def extra():
    print()
    for name, data in EXTRA:
        strict = "accepts"
        try:
            wire.decode_file(schema, data, wire.Census())
        except wire.Invalid as exc:
            strict = f"refuses: {exc}"
        print(f"{name:28} layered={classify(data)}  strict {strict}")


main()
extra()
