#!/usr/bin/env python3
"""Write a program whose state is a record of N refined fields and whose
step function binds several names for each (geng-lang `m4-refine-wrap.md`
§WR16):

    gen.py SHAPE N DIR

writes `DIR/geng.toml` and `DIR/src/{Main,Wide}.geng`. The shapes:

- `queues`: N/2 bounded queues side by side. Each has a count
  `c<i>` (0 to 8) and a mark `u<i>` held at or under its count, so each
  field's refinement reads at most one other. A step takes a put and a take
  flag for each, adds them as 0 or 1 (`if … then 1 else 0`), and clamps the
  mark: four bindings a queue.
- `stages`: N bytes `v<i>` (0 to 255) passed down a line, each stage taking
  the one before it plus its index modulo 256 unless the line is held; the
  first takes the step's refined input. One binding a field.
- `chains`: no record, one function whose `let` binds N names, each the one
  before it unless the line is held, when it is the refined input
  (`n<i> = if held then n<i-1> else x`), and whose refined result is the
  last (§WR18). Every name is read by the next, so the one goal's question
  holds them all.
- `layers`: N bytes `v<i>`, each through ten bindings of its own
  (`t<i>_<j> = if op.f<i> then modBy 256 (t<i>_<j-1> + j) else
  t<i>_<j-1>`), so a step of a few hundred fields binds thousands of names
  (§WR19).

Every field of the record the step builds owes its refinement, so a step
owes N goals, and every sum its own.
"""
import sys
from pathlib import Path

MANIFEST = """[application]
geng = "0.6.0 <= v < 0.7.0"
runtime = "node"
source-directories = ["src"]

[dependencies]
"""


def queues(n: int) -> tuple[str, str]:
    k = max(1, n // 2)
    fields = []
    for i in range(k):
        fields.append(f"c{i} : Int where 0 <= c{i} && c{i} <= 8")
        fields.append(f"u{i} : Int where 0 <= u{i} && u{i} <= c{i}")
    ops = ", ".join(f"p{i} : Bool, q{i} : Bool" for i in range(k))
    lets = []
    for i in range(k):
        lets += [
            f"a{i} =\n            if op.p{i} && s.c{i} < 8 then 1 else 0",
            f"r{i} =\n            if op.q{i} && s.c{i} > 0 then 1 else 0",
            f"n{i} =\n            s.c{i} + a{i} - r{i}",
            f"m{i} =\n            if s.u{i} > n{i} then n{i} else s.u{i}",
        ]
    built = ", ".join(f"c{i} = n{i}, u{i} = m{i}" for i in range(k))
    empty = ", ".join(f"c{i} = 0, u{i} = 0" for i in range(k))
    op = ", ".join(f"p{i} = True, q{i} = False" for i in range(k))
    wide = f"""module Wide exposing (State, Op, empty, step)

{{-| {2 * k} refined fields: {k} bounded queues (bench/refine/wide-records, `queues`). -}}


type alias State =
    {{ {chr(10).join(['    , ' + f for f in fields])[6:]}
    }}


type alias Op =
    {{ {ops} }}


empty : State
empty =
    {{ {empty} }}


step : State -> Op -> State
step s op =
    let
        {(chr(10) + chr(10) + '        ').join(lets)}
    in
    {{ {built} }}
"""
    main = f"""module Main exposing (main)

import Task exposing (Task)
import Wide


main : Task Never {{}}
main =
    let
        s =
            Wide.step Wide.empty {{ {op} }}
    in
    Task.succeed {{}}
"""
    return wide, main


def stages(n: int) -> tuple[str, str]:
    fields = [f"v{i} : Int where 0 <= v{i} && v{i} < 256" for i in range(n)]
    lets = ["n0 =\n            if held then s.v0 else x"]
    for i in range(1, n):
        lets.append(f"n{i} =\n            if held then s.v{i} else modBy 256 (s.v{i - 1} + {i})")
    built = ", ".join(f"v{i} = n{i}" for i in range(n))
    empty = ", ".join(f"v{i} = 0" for i in range(n))
    wide = f"""module Wide exposing (State, empty, step)

{{-| {n} refined fields passed down a line (bench/refine/wide-records, `stages`). -}}


type alias State =
    {{ {chr(10).join(['    , ' + f for f in fields])[6:]}
    }}


empty : State
empty =
    {{ {empty} }}


step : State -> (x : Int where 0 <= x && x < 256) -> Bool -> State
step s x held =
    let
        {(chr(10) + chr(10) + '        ').join(lets)}
    in
    {{ {built} }}
"""
    main = """module Main exposing (main)

import Task exposing (Task)
import Wide


main : Task Never {}
main =
    let
        s =
            Wide.step Wide.empty 3 False
    in
    Task.succeed {}
"""
    return wide, main


def chains(n: int) -> tuple[str, str]:
    lets = ["n0 =\n            x"]
    for i in range(1, n):
        lets.append(f"n{i} =\n            if held then n{i - 1} else x")
    wide = f"""module Wide exposing (pass)

{{-| {n} names, each read by the next (bench/refine/wide-records, `chains`). -}}


pass : (x : Int where 0 <= x && x < 256) -> Bool -> (r : Int where 0 <= r && r < 256)
pass x held =
    let
        {(chr(10) + chr(10) + '        ').join(lets)}
    in
    n{n - 1}
"""
    main = """module Main exposing (main)

import Task exposing (Task)
import Wide


main : Task Never {}
main =
    let
        r =
            Wide.pass 3 False
    in
    Task.succeed {}
"""
    return wide, main


LAYERS = 10


def layers(n: int) -> tuple[str, str]:
    fields = [f"v{i} : Int where 0 <= v{i} && v{i} < 256" for i in range(n)]
    lets = []
    for i in range(n):
        lets.append(f"t{i}_0 =\n            s.v{i}")
        for j in range(1, LAYERS):
            lets.append(f"t{i}_{j} =\n            if op.f{i} then modBy 256 (t{i}_{j - 1} + {j}) else t{i}_{j - 1}")
    ops = ", ".join(f"f{i} : Bool" for i in range(n))
    built = ", ".join(f"v{i} = t{i}_{LAYERS - 1}" for i in range(n))
    empty = ", ".join(f"v{i} = 0" for i in range(n))
    op = ", ".join(f"f{i} = True" for i in range(n))
    wide = f"""module Wide exposing (State, Op, empty, step)

{{-| {n} refined fields, each through {LAYERS} bindings (bench/refine/wide-records, `layers`). -}}


type alias State =
    {{ {chr(10).join(['    , ' + f for f in fields])[6:]}
    }}


type alias Op =
    {{ {ops} }}


empty : State
empty =
    {{ {empty} }}


step : State -> Op -> State
step s op =
    let
        {(chr(10) + chr(10) + '        ').join(lets)}
    in
    {{ {built} }}
"""
    main = f"""module Main exposing (main)

import Task exposing (Task)
import Wide


main : Task Never {{}}
main =
    let
        s =
            Wide.step Wide.empty {{ {op} }}
    in
    Task.succeed {{}}
"""
    return wide, main


SHAPES = {"queues": queues, "stages": stages, "chains": chains, "layers": layers}


def write(shape: str, n: int, out: Path) -> None:
    wide, main = SHAPES[shape](n)
    (out / "src").mkdir(parents=True, exist_ok=True)
    (out / "geng.toml").write_text(MANIFEST)
    (out / "src" / "Wide.geng").write_text(wide)
    (out / "src" / "Main.geng").write_text(main)


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in SHAPES:
        sys.exit(f"usage: gen.py {{{'|'.join(SHAPES)}}} N DIR")
    write(sys.argv[1], int(sys.argv[2]), Path(sys.argv[3]))
