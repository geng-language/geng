"""Each rule `Proto.Check` refuses a file for, alone, put to `protoc` once.

`docs/m1b-protobuf.md` §Q17. `corpus/proto/reject/` groups rules by theme, and
`protoc` stops at its first parse-level error, so a themed file only tells
whether `protoc` refuses the file. This writes one file per rule and prints what
`protoc` says, so that "a rule `protoc` holds" and "a thing `geng generate protobuf` does
not read yet" are each measured rather than asserted.

    python rules.py        # needs grpcio-tools

"""

import subprocess
import sys
import tempfile
from pathlib import Path

PROTOC_HOLDS = {
    "field-zero": "message M { int32 a = 0; }",
    "field-too-big": "message M { int32 a = 536870912; }",
    "field-19000": "message M { int32 a = 19000; }",
    "field-dup-oneof": "message M { int32 a = 1; oneof o { int32 b = 1; } }",
    "field-reserved-number": "message M { int32 a = 7; reserved 5 to 7; }",
    "reserved-name-twice": 'message M { reserved "g", "g"; }',
    "reserved-backwards": "message M { reserved 12 to 10; }",
    "reserved-overlap": "message M { reserved 5 to 7, 6; }",
    "required": "message M { required int32 a = 1; }",
    "extensions": "message M { extensions 100 to 199; }",
    "oneof-empty": "message M { oneof o {} }",
    "oneof-map": "message M { oneof o { map<string,int32> m = 1; } }",
    "oneof-label": "message M { oneof o { optional int32 x = 1; } }",
    "map-key-float": "message M { map<float, int32> m = 1; }",
    "map-key-enum": "enum E { E_ZERO = 0; } message M { map<E, int32> m = 1; }",
    "map-key-message": "message M { map<M, int32> m = 1; }",
    "json-name": "message M { int32 foo_bar = 1; int32 fooBar = 2; }",
    "enum-empty": "enum E {}",
    "enum-first-nonzero": "enum E { E_ONE = 1; }",
    "enum-dup-number": "enum E { E_ZERO = 0; E_ALSO = 0; }",
    "enum-prefix": "enum Color { COLOR_UNSPECIFIED = 0; UNSPECIFIED = 1; }",
    "enum-reserved-number": "enum E { E_ZERO = 0; E_OLD = 2; reserved 2; }",
    "enum-reserved-name": 'enum E { E_ZERO = 0; E_GONE = 3; reserved "E_GONE"; }',
    "enum-past-int32": "enum E { E_ZERO = 0; E_PAST = 2147483648; }",
    "enum-value-scope": "enum A { V = 0; } enum B { V = 0; }",
    "map-entry-name": "message M { map<string,int32> by_key = 1; message ByKeyEntry {} }",
    "not-a-type": "message M { int32 f = 1; M.f g = 2; }",
    "inner-scope-first": "message A { message B {} } message M { message A {} A.B x = 1; }",
    "option-unknown": "option no_such_option = true;",
    "option-twice": 'option java_package = "a"; option java_package = "b";',
    "option-wrong-kind": 'option java_multiple_files = "yes";',
    "option-custom": "option (custom) = 1;",
    "option-features": "option features.field_presence = EXPLICIT;",
    "packed-not-repeated": "message M { int32 y = 2 [packed = true]; }",
    "default": "message M { int32 x = 1 [default = 5]; }",
    "map-entry-option": "message M { option map_entry = true; }",
    "two-packages": "package a; package b;",
}

NOT_READ_YET = {
    "allow-alias": "enum E { option allow_alias = true; E_ZERO = 0; E_NOUGHT = 0; }",
    "packed-false": "message M { repeated int32 z = 3 [packed = false]; }",
    "service": "message M {} service G { rpc H (M) returns (M); }",
}


def protoc(body: str, tmp: Path, name: str) -> str:
    path = tmp / f"{name}.proto"
    path.write_text('syntax = "proto3";\n' + body + "\n")
    run = subprocess.run(
        [sys.executable, "-m", "grpc_tools.protoc", f"-I{tmp}", "--descriptor_set_out=/dev/null", path.name],
        cwd=tmp, capture_output=True, text=True,
    )
    lines = [l for l in run.stderr.splitlines() if "WARNING" not in l and not l.startswith("W0000")]
    return "accepts" if run.returncode == 0 else "refuses: " + (lines[0].split(": ", 1)[-1] if lines else "")


def main():
    wrong = 0
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for group, cases, want in (("protoc holds", PROTOC_HOLDS, "refuses"), ("not read yet", NOT_READ_YET, "accepts")):
            print(f"== {group}")
            for name, body in cases.items():
                said = protoc(body, tmp, name)
                ok = said.startswith(want)
                wrong += not ok
                print(f"  {'ok ' if ok else 'BAD'} {name:24} {said}")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
