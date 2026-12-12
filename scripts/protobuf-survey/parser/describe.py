"""`protoc`'s reading of a .proto file, written in `geng generate protobuf --describe`'s format.

`docs/m1b-protobuf.md` §Q17. `Proto.Schema.describe` in the fork's front end
prints what `Proto.Check` resolved; this prints the same lines from the
`FileDescriptorProto` that `protoc` builds, so the two can be compared with
`diff`. It is a second opinion checked once, not an expectation: the accepted
files' `expected.txt` under `corpus/proto/` are authored (D68).

    python describe.py file.proto        # needs grpcio-tools and protobuf

"""

import subprocess
import sys
import tempfile
from pathlib import Path

from google.protobuf import descriptor_pb2

F = descriptor_pb2.FieldDescriptorProto
SCALARS = {
    F.TYPE_DOUBLE: "double", F.TYPE_FLOAT: "float", F.TYPE_INT64: "int64",
    F.TYPE_UINT64: "uint64", F.TYPE_INT32: "int32", F.TYPE_FIXED64: "fixed64",
    F.TYPE_FIXED32: "fixed32", F.TYPE_BOOL: "bool", F.TYPE_STRING: "string",
    F.TYPE_BYTES: "bytes", F.TYPE_UINT32: "uint32", F.TYPE_SFIXED32: "sfixed32",
    F.TYPE_SFIXED64: "sfixed64", F.TYPE_SINT32: "sint32", F.TYPE_SINT64: "sint64",
}


def type_of(field, entries):
    if field.type in SCALARS:
        return SCALARS[field.type]
    name = field.type_name.lstrip(".")
    if field.type == F.TYPE_ENUM:
        return "enum " + name
    return "message " + name


def describe_message(msg, full, indent, out):
    out.append(f"{indent}message {full}")
    inner = indent + "  "
    entries = {f"{full}.{n.name}": n for n in msg.nested_type if n.options.map_entry}
    real = [i for i, f in enumerate(msg.field) if f.HasField("oneof_index") and not f.proto3_optional]
    real_oneofs = sorted({msg.field[i].oneof_index for i in real})
    for k, o in enumerate(real_oneofs):
        out.append(f"{inner}oneof {k} {msg.oneof_decl[o].name}")
    for f in msg.field:
        type_name = f.type_name.lstrip(".")
        if f.type == F.TYPE_MESSAGE and type_name in entries:
            entry = entries[type_name]
            key, value = entry.field[0], entry.field[1]
            out.append(f"{inner}field {f.number} {f.name} map {type_of(key, entries)} {type_of(value, entries)}")
            continue
        label = ""
        if f.label == F.LABEL_REPEATED:
            label = " repeated"
        elif f.proto3_optional:
            label = " optional"
        member = ""
        if f.HasField("oneof_index") and not f.proto3_optional:
            member = f" oneof {real_oneofs.index(f.oneof_index)}"
        out.append(f"{inner}field {f.number} {f.name}{label} {type_of(f, entries)}{member}")
    for e in msg.enum_type:
        describe_enum(e, f"{full}.{e.name}", inner, out)
    for n in msg.nested_type:
        if not n.options.map_entry:
            describe_message(n, f"{full}.{n.name}", inner, out)


def describe_enum(e, full, indent, out):
    out.append(f"{indent}enum {full}")
    for v in e.value:
        out.append(f"{indent}  value {v.number} {v.name}")


def main():
    path = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        out_file = Path(tmp) / "set.pb"
        subprocess.run(
            [sys.executable, "-m", "grpc_tools.protoc", f"-I{path.parent}",
             f"--descriptor_set_out={out_file}", path.name],
            check=True,
        )
        fds = descriptor_pb2.FileDescriptorSet.FromString(out_file.read_bytes())
    file = fds.file[0]
    prefix = file.package + "." if file.package else ""
    out = []
    if file.package:
        out.append(f"package {file.package}")
    for e in file.enum_type:
        describe_enum(e, prefix + e.name, "", out)
    for m in file.message_type:
        describe_message(m, prefix + m.name, "", out)
    print("\n".join(out))


if __name__ == "__main__":
    main()
