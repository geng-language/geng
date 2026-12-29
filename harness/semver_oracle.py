#!/usr/bin/env python3
"""A semver oracle made of the compiler (`docs/m4-test-gaps.md` §TG6.13, P9's
survey; a tool, not a gate).

    harness/semver_oracle.py [FILTER...]

One package at 1.0.0, a consumer that lists it by path and uses everything it
exposes every way this tool knows, and a list of changes to the package. For
each change the package is published at 1.0.0, changed, and then the consumer
is built again and `geng package diff 1.0.0` asked. The consumer is the
judge: the change is MAJOR exactly when it stops building, MINOR when the
change only adds and it builds, and PATCH otherwise. A line is `ok` when
`diff` agrees, `HOLE` when the consumer broke and `diff` said less than
MAJOR, and `OVER` when `diff` said MAJOR and this consumer still built (a use
the consumer does not make, or `diff` cautious). It exits 1 on a HOLE. The
workspaces are `.harness-work/semver-oracle/`."""
import json, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "harness"))
import refine  # noqa: E402

NAME = "github.com/geng-language/refined"


def toml(exposed):
    return f"""[package]
name = "{NAME}"
version = "1.0.0"
summary = "A semver oracle case"
license = "BSD-3-Clause"
geng = "0.1.0 <= v"

[platform]
runtime = "any"

[modules]
exposed = {json.dumps(exposed)}
"""


APP = f"""[application]
geng = "0.1.0 <= v"
runtime = "node"

[dependencies]
"{NAME}" = "1.0.0 <= v < 2.0.0"

[sources]
"{NAME}" = {{ path = "../repo" }}
"""


def run(work: Path, exposed, old: dict, new: dict, consumer: str, new_exposed=None):
    shutil.rmtree(work, ignore_errors=True)
    repo, app = work / "repo", work / "app"
    (repo / "src").mkdir(parents=True)
    (app / "src").mkdir(parents=True)
    e = refine.semver_env(work)
    (work / "gitconfig").write_text(
        f'[url "file://{work / "published.git"}"]\n\tinsteadOf = https://{NAME}\n'
        "[user]\n\tname = p9\n\temail = p9@example.com\n"
    )

    def put(files, exp):
        for f in (repo / "src").glob("*.geng"):
            f.unlink()
        for name, text in files.items():
            (repo / "src" / f"{name}.geng").write_text(text)
        (repo / "geng.toml").write_text(toml(exp))

    put(old, exposed)
    (repo / ".gitignore").write_text(".geng/\ngeng.lock\n")
    (repo / "README.md").write_text("# Refined\n\n" + "A semver oracle case. " * 8 + "\n")
    (repo / "LICENSE").write_text("BSD-3-Clause\n")
    for git in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "1.0.0"], ["tag", "v1.0.0"]):
        subprocess.run(["git", *git], cwd=repo, env=e, check=True, capture_output=True)
    subprocess.run(["git", "clone", "-q", "--bare", str(repo), str(work / "published.git")], env=e, check=True, capture_output=True)
    (app / "geng.toml").write_text(APP)
    (app / "src" / "Main.geng").write_text(consumer)

    def geng(where, *cmd):
        p = subprocess.run(["node", str(refine.FORK / "app"), *cmd], cwd=where, env=e,
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=600)
        return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")

    before = geng(app, "make", "Main", "--output=/dev/null")
    put(new, new_exposed or exposed)
    shutil.rmtree(app / ".geng", ignore_errors=True)
    after = geng(app, "make", "Main", "--output=/dev/null")
    d = geng(repo, "package", "diff", "1.0.0")
    m = re.search(r"[Tt]his is a (\w+) change", d[1])
    return {
        "before": before[0], "before_text": before[1],
        "after": after[0], "after_text": after[1],
        "diff": m.group(1) if m else None, "diff_text": d[1],
    }


REFINED = '''module Refined exposing (Color(..), Opaque, Point, Box(..), count, both, getX, makeOpaque, origin, make, describe)

{-| The exposed module.

@docs Color, Opaque, Point, Box, count, both, getX, makeOpaque, origin, make, describe

-}

import Classes
import Hidden


{-| A color. -}
type Color
    = Red
    | Green


{-| An opaque one. -}
type Opaque
    = Opaque Int


{-| Its equality. -}
instance Eq Opaque where
    eq (Opaque a) (Opaque b) =
        a == b


{-| A point. -}
type alias Point =
    { x : Int, y : Int }


{-| A box. -}
type Box a
    = Box a


{-| Its area. -}
instance Classes.Area Color where
    area _ =
        1


{-| Count. -}
count : Array a -> Int
count a =
    Array.length a


{-| Both. -}
both : a -> b -> a
both a _ =
    a


{-| The x. -}
getX : { r | x : Int } -> Int
getX r =
    r.x


{-| Make an opaque one. -}
makeOpaque : Int -> Opaque
makeOpaque n =
    Opaque n


{-| The origin. -}
origin : Point
origin =
    { x = 0, y = 0 }


{-| Make a shape. -}
make : Int -> Hidden.Shape
make n =
    Hidden.Shape n


{-| Describe. -}
describe : Int -> String
describe n =
    String.fromInt n
'''

CLASSES = '''module Classes exposing (Area)

{-| A class.

@docs Area

-}


{-| An area. -}
class Area a where
    area : a -> Int
'''

HIDDEN = '''module Hidden exposing (Shape(..))

{-| Not exposed by the package.

@docs Shape

-}

import Classes


{-| A shape. -}
type Shape
    = Shape Int


{-| Its area. -}
instance Classes.Area Shape where
    area (Shape n) =
        n
'''

MAIN = '''module Main exposing (results)

import Classes
import Dict
import Refined


twice : Classes.Area a => a -> Int
twice a =
    Classes.area a + Classes.area a


name : Refined.Color -> String
name c =
    when c is
        Refined.Red ->
            "red"

        Refined.Green ->
            "green"


counted : Array Int -> Int
counted =
    Refined.count


bothed : a -> b -> a
bothed =
    Refined.both


point : Refined.Point
point =
    { x = 1, y = 2 }


opaque : Refined.Opaque
opaque =
    Refined.makeOpaque 1


described : Int -> String
described =
    Refined.describe


results : Array String
results =
    [ name Refined.Red
    , name Refined.Green
    , if Refined.Red == Refined.Green then "eq" else "ne"
    , String.fromInt (Dict.count (Dict.singleton Refined.Red 1))
    , String.fromInt (Array.length (Array.map Refined.Box [ 1, 2 ]))
    , String.fromInt (counted [ 1, 2 ])
    , String.fromInt (bothed 1 "a")
    , String.fromInt (Refined.getX { x = 1, y = 2, z = 3 })
    , String.fromInt (point.x + point.y + Refined.origin.x)
    , if opaque == Refined.makeOpaque 2 then "eq" else "ne"
    , String.fromInt (Classes.area Refined.Red + twice Refined.Green)
    , if Refined.make 1 == Refined.make 1 then "eq" else "ne"
    , String.fromInt (Dict.count (Dict.singleton (Refined.make 1) 0))
    , String.fromInt (Classes.area (Refined.make 3))
    , when Refined.Box 1 is
        Refined.Box n ->
            String.fromInt n
    , described 3
    ]
'''

BASE = {"Refined": REFINED, "Classes": CLASSES, "Hidden": HIDDEN}
EXPOSED = ["Classes", "Refined"]

# (name, what it adds: True if only adds, {module: [(old, new), ...]}, new exposed or None, extra modules)
CHANGES = [
    ("nothing", False, {}, None),
    ("a doc comment", False, {"Refined": [("{-| Count. -}", "{-| Count them. -}")]}, None),
    ("a value added", True, {"Refined": [("describe)\n", "describe, fresh)\n"), ("make, describe\n", "make, describe, fresh\n"), ("{-| Describe. -}", "{-| Fresh. -}\nfresh : Int\nfresh =\n    1\n\n\n{-| Describe. -}")]}, None),
    ("a value removed", False, {"Refined": [(", describe)\n", ")\n"), (", describe\n", "\n"), ("{-| Describe. -}\ndescribe : Int -> String\ndescribe n =\n    String.fromInt n\n", "")]}, None),
    ("an argument's type changed", False, {"Refined": [("describe : Int -> String", "describe : Float -> String"), ("    String.fromInt n\n", "    String.fromFloat n\n")]}, None),
    ("a result's type changed", False, {"Refined": [("describe : Int -> String\ndescribe n =\n    String.fromInt n", "describe : Int -> Int\ndescribe n =\n    n")]}, None),
    ("a value generalized", False, {"Refined": [("count : Array a -> Int", "count : b -> Int"), ("count a =\n    Array.length a", "count _ =\n    0")]}, None),
    ("a value made less general", False, {"Refined": [("both : a -> b -> a", "both : a -> a -> a")]}, None),
    ("a type variable renamed", False, {"Refined": [("both : a -> b -> a\nboth a _ =\n    a", "both : x -> y -> x\nboth x _ =\n    x")]}, None),
    ("a constraint added", False, {"Refined": [("count : Array a -> Int", "count : Ord a => Array a -> Int")]}, None),
    ("an extensible record closed", False, {"Refined": [("getX : { r | x : Int } -> Int", "getX : { x : Int, y : Int } -> Int")]}, None),
    ("an alias written out", False, {"Refined": [("origin : Point", "origin : { x : Int, y : Int }")]}, None),
    ("a constructor added", False, {"Refined": [("    | Green\n", "    | Green\n    | Blue\n")]}, None),
    ("a constructor removed", False, {"Refined": [("    = Red\n    | Green\n", "    = Red\n")]}, None),
    ("a type made opaque", False, {"Refined": [("exposing (Color(..),", "exposing (Color,")]}, None),
    ("an opaque type's inside changed", False, {"Refined": [("    = Opaque Int\n", "    = Opaque String\n"), ("Opaque n\n", "Opaque (String.fromInt n)\n")]}, None),
    ("an opaque type's inside gains a function", False, {"Refined": [("    = Opaque Int\n", "    = Opaque { n : Int, f : Int -> Int }\n"), ("Opaque n\n", "Opaque { n = n, f = \\x -> x }\n"), ("eq (Opaque a) (Opaque b) =\n        a == b", "eq (Opaque a) (Opaque b) =\n        a.n == b.n")]}, None),
    ("an opaque type's instance removed", False, {"Refined": [("{-| Its equality. -}\ninstance Eq Opaque where\n    eq (Opaque a) (Opaque b) =\n        a == b\n", "")]}, None),
    ("a field added to an alias", False, {"Refined": [("{ x : Int, y : Int }\n\n\n{-| A box", "{ x : Int, y : Int, z : Int }\n\n\n{-| A box"), ("{ x = 0, y = 0 }", "{ x = 0, y = 0, z = 0 }")]}, None),
    ("a field's type changed", False, {"Refined": [("{ x : Int, y : Int }\n\n\n{-| A box", "{ x : Int, y : Float }\n\n\n{-| A box"), ("{ x = 0, y = 0 }", "{ x = 0, y = 0.5 }")]}, None),
    ("a type parameter renamed", False, {"Refined": [("type Box a\n    = Box a", "type Box z\n    = Box z")]}, None),
    ("a type parameter added", False, {"Refined": [("type Opaque\n    = Opaque Int", "type Opaque p\n    = Opaque Int"), ("instance Eq Opaque", "instance Eq (Opaque p)"), ("makeOpaque : Int -> Opaque", "makeOpaque : Int -> Opaque p")]}, None),
    ("a class method added", False, {"Classes": [("    area : a -> Int\n", "    area : a -> Int\n    edge : a -> Int\n")], "Refined": [("    area _ =\n        1\n", "    area _ =\n        1\n\n    edge _ =\n        1\n")], "Hidden": [("    area (Shape n) =\n        n\n", "    area (Shape n) =\n        n\n\n    edge _ =\n        0\n")]}, None),
    ("a class method's type changed", False, {"Classes": [("area : a -> Int", "area : a -> Float")], "Refined": [("    area _ =\n        1\n", "    area _ =\n        1.0\n")], "Hidden": [("    area (Shape n) =\n        n\n", "    area (Shape n) =\n        toFloat n\n")]}, None),
    ("an instance removed", False, {"Refined": [("{-| Its area. -}\ninstance Classes.Area Color where\n    area _ =\n        1\n", "")]}, None),
    ("an instance added", True, {"Refined": [("{-| Count. -}", "{-| A box's area. -}\ninstance Classes.Area (Box a) where\n    area _ =\n        3\n\n\n{-| Count. -}")]}, None),
    ("a module added", True, {"Added": [("", "module Added exposing (one)\n\n{-| New.\n\n@docs one\n\n-}\n\n\n{-| One. -}\none : Int\none =\n    1\n")]}, ["Added", "Classes", "Refined"]),
    ("a hidden type gains a function", False, {"Hidden": [("    = Shape Int\n", "    = Shape { n : Int, f : Int -> Int }\n"), ("    area (Shape n) =\n        n\n", "    area (Shape s) =\n        s.n\n")], "Refined": [("    Hidden.Shape n\n", "    Hidden.Shape { n = n, f = \\x -> x }\n")]}, None),
    ("a hidden type's inside changed", False, {"Hidden": [("    = Shape Int\n", "    = Shape String\n"), ("    area (Shape n) =\n        n\n", "    area (Shape s) =\n        String.count s\n")], "Refined": [("    Hidden.Shape n\n", "    Hidden.Shape (String.fromInt n)\n")]}, None),
    ("a hidden type's constructors hidden", False, {"Hidden": [("exposing (Shape(..))", "exposing (Shape, shape)"), ("@docs Shape\n", "@docs Shape, shape\n"), ("{-| Its area. -}", "{-| Make one. -}\nshape : Int -> Shape\nshape n =\n    Shape n\n\n\n{-| Its area. -}")], "Refined": [("    Hidden.Shape n\n", "    Hidden.shape n\n")]}, None),
    ("a hidden module's instance removed", False, {"Hidden": [("{-| Its area. -}\ninstance Classes.Area Shape where\n    area (Shape n) =\n        n\n", "")]}, None),
    ("a hidden type gains a Float", False, {"Hidden": [("    = Shape Int\n", "    = Shape { n : Int, w : Float }\n"), ("    area (Shape n) =\n        n\n", "    area (Shape s) =\n        s.n\n")], "Refined": [("    Hidden.Shape n\n", "    Hidden.Shape { n = n, w = 0.5 }\n")]}, None),
]


def apply(changes):
    files = dict(BASE)
    for module, edits in changes.items():
        text = files.get(module, "")
        for old, new in edits:
            if old == "":
                text = new
                continue
            if text.count(old) != 1:
                raise ValueError(f"{module}: {old!r} occurs {text.count(old)} times")
            text = text.replace(old, new)
        files[module] = text
    return files


def judge(r, adds):
    breaks = r["after"] != 0
    want = "MAJOR" if breaks else ("MINOR" if adds else "PATCH")
    return want


def main():
    root = REPO / ".harness-work" / "semver-oracle"
    only = sys.argv[1:]
    todo = [c for c in CHANGES if not only or any(o in c[0] for o in only)]

    def one(c):
        name, adds, edits, exposed = c
        return c, run(root / re.sub(r"[^a-z0-9]+", "-", name), EXPOSED, BASE, apply(edits), MAIN, exposed)

    holes = 0
    with ThreadPoolExecutor(4) as pool:
        for (name, adds, _, _), r in pool.map(one, todo):
            if r["before"] != 0:
                print(f"[ SETUP ] {name}: the consumer does not build on 1.0.0\n{r['before_text']}")
                holes += 1
                continue
            want = judge(r, adds)
            said = r["diff"]
            mark = "ok" if said == want else ("HOLE" if want == "MAJOR" else "OVER")
            holes += mark == "HOLE" or said is None
            print(f"[ {mark:^4} ] {name}: the consumer {'breaks' if r['after'] else 'builds'}, diff says {said}")
            if said is None:
                print(r["diff_text"][-1500:])
    print(f"semver-oracle: {len(todo)} changes, {holes} where diff falls short of the consumer")
    return 1 if holes else 0


if __name__ == "__main__":
    sys.exit(main())
