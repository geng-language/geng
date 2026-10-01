#!/usr/bin/env python3
"""docs/m3-bytes-access.md §BA15: what reading a stage costs, and the floor a
reader on `Bytes.get` starts from.

    ./run.py [--runs N] [--stage DIR]

The stage is `bench/native-self`'s, the C backend's own passed stage, unless
`--stage` names one. Each of `src/Walk.geng`'s columns is run N times (default
7) in a process of its own, natively under clang and on node, in a 4 GB scope; each
prints its best in milliseconds and its answer, and the answers have to agree
across targets before anything is printed. `agree` runs once and is a count,
not a time: of the mutated files, how many `canonical` and `diagnose` judge
differently.
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "bench-wire-decode"
SELF = REPO / "bench" / "native-self"
NAMES = ["read", "canonical", "decode", "strict", "diagnose", "decode-encode", "walk-decode", "walk-get", "agree"]
PACKAGES = {
    "github.com/geng-language/c-backend": run.C_PKG,
    "github.com/geng-language/core-wire": run.WIRE_PKG,
}

# `Protobuf.Decode` reads in three modes and exposes two readers over them;
# the `strict` and `diagnose` columns time the other two modes alone, through
# a copy of the package that exposes them (§BA16). Nothing else in it differs.
MODES = """

{-| `Strict` alone: unknown fields and enum numbers refused, no comparison. -}
strictOnly : Decoder a -> Bytes -> Result Error a
strictOnly decoder input =
    D.decodeWithReason (whole decoder Strict input) input
        |> Result.mapError Wire.error


{-| `Diagnose` alone: each canonical rule checked as its field is read. -}
diagnoseOnly : Decoder a -> Bytes -> Result Error a
diagnoseOnly decoder input =
    D.decodeWithReason (whole decoder (Diagnose { number = 0, tagSize = 0, kind = Explicit }) input) input
        |> Result.mapError Wire.error
"""


def protobuf_with_modes() -> Path:
    where = WORK / "protobuf"
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(REPO / "packages" / "protobuf", where, ignore=shutil.ignore_patterns(".gren", ".geng"))
    decode = where / "src" / "Protobuf" / "Decode.geng"
    text = decode.read_text()
    exposing = "    , decode\n"
    assert exposing in text
    decode.write_text(text.replace(exposing, exposing + "    , diagnoseOnly\n    , strictOnly\n", 1) + MODES)
    return where


def capped(cmd: list[str]) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done


def project(name: str, src: Path, driver: Path, target: run.Target, packages: dict[str, Path] = PACKAGES) -> Path:
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(src, where / "src")
    shutil.copyfile(driver, where / "src" / "Main.geng")
    target.write_manifest(where, packages)
    return where


def native_env() -> dict[str, str]:
    native = run.TARGETS["geng-c"]
    env = {**native.env(), "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": " ".join(run.c_boehm())}
    env.pop("GENG_MONO_STRICT")
    return env


def stage() -> Path:
    native = run.TARGETS["geng-c"]
    where = project("self", SELF / "src", SELF / "native" / "Main.geng", native)
    out = WORK / "stage"
    shutil.rmtree(out, ignore_errors=True)
    sh(native.gren() + ["make", "Main"], where, {**native_env(), "GENG_STAGE_WRITE": f"passed:{out}"})
    return out


def build() -> dict[str, list[str]]:
    packages = {**PACKAGES, "github.com/geng-language/protobuf": protobuf_with_modes()}
    native = run.TARGETS["geng-c"]
    where = project("native", HERE / "src", HERE / "native" / "Main.geng", native, packages)
    sh(native.gren() + ["make", "Main", "--output=wire"], where, native_env())
    js = run.TARGETS["geng-hs"]
    node = project("node", HERE / "src", HERE / "node" / "Main.geng", js, packages)
    sh(js.gren() + ["make", "Main", "--output=wire"], node, js.env())
    return {"native": [str(where / "wire")], "node": [str(run.devbox_bin() / "node"), str(node / "wire")]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=int, default=7)
    parser.add_argument("--stage", type=Path)
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    where = args.stage.resolve() if args.stage else stage()
    files = sorted(p for p in where.iterdir() if p.name.endswith(".corepb"))
    print(f"the stage: {len(files)} files, {sum(p.stat().st_size for p in files):,} bytes")
    cmds = build()
    table: dict[str, dict[str, tuple[int, int]]] = {}
    for name in NAMES:
        for column, cmd in cmds.items():
            env = {**os.environ, "WIRE_IN": str(where), "WIRE_COLUMN": name, "WIRE_RUNS": "1" if name == "agree" else str(args.runs)}
            done = subprocess.run(capped(cmd), env=env, capture_output=True, text=True)
            if done.returncode != 0:
                sys.exit(f"!! {name} {' '.join(cmd)}:\n{done.stdout}{done.stderr}")
            _, ms, answer = done.stdout.split()
            table.setdefault(name, {})[column] = (int(ms), int(answer))
    for name, row in table.items():
        answers = {a for _, a in row.values()}
        if len(answers) != 1:
            sys.exit(f"!! {name} answers differently: {row}")
    walks = {table[w]["native"][1] for w in ("walk-decode", "walk-get")}
    if len(walks) != 1:
        sys.exit(f"!! the walkers disagree: {walks}")
    agree = table.pop("agree")["native"][1]
    print(f"{'':<14}" + "".join(f"{c:>10}" for c in cmds) + f"   (ms, best of {args.runs})")
    for name, row in table.items():
        print(f"{name:<14}" + "".join(f"{row[c][0]:>10}" for c in cmds))
    print(f"agree: {agree // 1000000} mutations judged differently by canonical and diagnose, {agree % 1000000} accepted by canonical")
    return 0


if __name__ == "__main__":
    sys.exit(main())
