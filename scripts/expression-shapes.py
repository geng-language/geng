#!/usr/bin/env python3
"""Write `corpus/accept/expression-shapes-<form>`: each expression form at each
type shape (docs/m4-test-gaps.md §TG6.8, P2).

0.1.0's Core lowering stopped on `.f` where the field `f` held a function
(§TG1, bug 5): one form, an accessor, at one shape, a function, which no case
wrote. Each case here is one form, at every shape in `SHAPES`, used in the ways
a program uses it: point-free, applied, mapped, partially applied, piped.

The forms: an accessor, a constructor used as a value, an operator used as a
value, a record update, a partially applied function, `|>` and `<|`. The
shapes: `Int`, a function of one argument and of two, a record, an extensible
record, a type variable, `Maybe` of a function, and a nested record.

Every row carries a shape's sample value through a form and shows it, so what
each row prints is the sample's own text, which `SHAPES` states. Nothing in
`expected.txt` is captured from a run (D68). A value that is a function is
shown by applying the form's result to its arguments where it stands, which
is the call with more arguments than the form's own type has that bug 5 was.

`run` holds the cases on every target, and `core-golden` holds their Core.
They are written, not hand-edited: change this script and run it again.

    scripts/expression-shapes.py           write the cases
    scripts/expression-shapes.py --check   write nothing; say whether they are current
"""

import json
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ACCEPT = REPO / "corpus" / "accept"
PREFIX = "expression-shapes-"


@dataclass
class Shape:
    key: str  # a name's suffix in Geng
    label: str  # in the row's name
    ann: str  # the type, as the helpers' annotations write it
    sample: str  # an expression of the type, the value every row carries
    other: str  # another of the type, which no row should show
    shows: str  # the text the sample shows as
    show: str  # a format string: the expression `{}` shown as a String


SHAPES = [
    Shape("Int", "Int", "Int", "42", "7", "42", "String.fromInt ({})"),
    Shape("Fn1", "a function of one argument", "Int -> Int",
          "(\\x -> x * 2 + 1)", "(\\x -> x)", "7", "String.fromInt (({}) 3)"),
    Shape("Fn2", "a function of two", "Int -> Int -> Int",
          "(\\x y -> x * 10 + y)", "(\\x y -> x)", "34", "String.fromInt (({}) 3 4)"),
    Shape("Record", "a record", "{ a : Int, b : String }",
          "{ a = 5, b = \"five\" }", "{ a = 0, b = \"\" }", "5 five", "showRecord ({})"),
    Shape("Ext", "an extensible record", "{ r | a : Int, b : String }",
          "{ a = 6, b = \"six\", c = True }", "{ a = 0, b = \"\", c = False }", "6 six", "showExt ({})"),
    Shape("Var", "a type variable", "v", "42", "7", "42", "String.fromInt ({})"),
    Shape("MaybeFn", "Maybe of a function", "Maybe (Int -> Int)",
          "(Just (\\x -> x - 1))", "Nothing", "2", "showMaybe ({})"),
    Shape("Nested", "a nested record", "{ inner : { v : Int, w : String } }",
          "{ inner = { v = 9, w = \"nine\" } }", "{ inner = { v = 0, w = \"\" } }", "9 nine", "showNested ({})"),
]

SHOWS = """showRecord : { a : Int, b : String } -> String
showRecord r =
    String.fromInt r.a ++ " " ++ r.b


showExt : { r | a : Int, b : String } -> String
showExt r =
    String.fromInt r.a ++ " " ++ r.b


showMaybe : Maybe (Int -> Int) -> String
showMaybe m =
    when m is
        Just f ->
            String.fromInt (f 3)

        Nothing ->
            "nothing"


showNested : { inner : { v : Int, w : String } } -> String
showNested n =
    String.fromInt n.inner.v ++ " " ++ n.inner.w
"""

# The helpers each form's rows call, per shape. `{K}` is the shape's key, `{A}`
# its type; the type is parenthesized where it is an argument.

IDENTITY = """same{K} : {A} -> {A}
same{K} x =
    x
"""

PICK = """pick{K} : Int -> {A} -> {A} -> {A}
pick{K} n x y =
    if n > 0 then
        y

    else
        x
"""

BOX = """type Box a
    = Box a


unbox : Box a -> a
unbox (Box x) =
    x


type Tagged a
    = Tagged { tag : Int, item : a }


itemOf : Tagged a -> a
itemOf (Tagged t) =
    t.item
"""

HELD = "{{ held : {A}, tag : Int }}"
HELD_EXT = "{{ q | held : {A} }}"


@dataclass
class Form:
    key: str
    title: str
    helpers: list[str]  # templates, per shape
    shared: str  # declarations once per module
    rows: list[tuple[str, str]]  # (how, expression template of the shape's type)


FORMS = [
    Form(
        "accessor", "An accessor",
        [
            "held{K} : " + HELD + " -> {A}\nheld{K} =\n    .held\n",
            "heldExt{K} : " + HELD_EXT + " -> {A}\nheldExt{K} =\n    .held\n",
        ],
        "",
        [
            ("point-free", "held{K} {{ held = {S}, tag = 1 }}"),
            ("applied", ".held {{ held = {S}, tag = 1 }}"),
            ("of an extensible record", "heldExt{K} {{ held = {S}, tag = 1, more = \"more\" }}"),
            ("mapped", "Maybe.withDefault {O} (Array.first (Array.map .held [ {{ held = {S}, tag = 1 }} ]))"),
            ("piped", "{{ held = {S}, tag = 1 }} |> .held"),
        ],
    ),
    Form(
        "constructor", "A constructor used as a value",
        ["wrap{K} : {A} -> Box {AA}\nwrap{K} =\n    Box\n"],
        BOX,
        [
            ("point-free", "unbox (wrap{K} {S})"),
            ("mapped", "unbox (Maybe.withDefault (Box {O}) (Array.first (Array.map Box [ {S} ])))"),
            ("composed", "(Box >> unbox) {S}"),
            ("of a record payload", "itemOf (Tagged {{ tag = 1, item = {S} }})"),
            ("piped", "{S} |> Box |> unbox"),
            ("passed", "unbox (Array.foldl (\\x _ -> x) (Box {O}) (Array.map Box [ {S} ]))"),
        ],
    ),
    Form(
        "operator", "An operator used as a value",
        [IDENTITY, "applyBy{K} : ({A} -> ({A} -> {A}) -> {A}) -> {A} -> {A}\napplyBy{K} op x =\n    op x same{K}\n"],
        "",
        [
            ("(|>)", "(|>) {S} same{K}"),
            ("(<|)", "(<|) same{K} {S}"),
            ("(>>)", "((>>) same{K} same{K}) {S}"),
            ("(<<)", "((<<) same{K} same{K}) {S}"),
            ("(|>) passed", "applyBy{K} (|>) {S}"),
        ],
    ),
    Form(
        "update", "A record update",
        [
            "set{K} : {A} -> " + HELD + " -> " + HELD + "\nset{K} x h =\n    {{ h | held = x }}\n",
            "setExt{K} : {A} -> " + HELD_EXT + " -> " + HELD_EXT + "\nsetExt{K} x h =\n    {{ h | held = x }}\n",
        ],
        "",
        [
            ("in a function", "(set{K} {S} {{ held = {O}, tag = 1 }}).held"),
            ("in a lambda", "((\\h -> {{ h | held = {S} }}) {{ held = {O}, tag = 1 }}).held"),
            ("of an extensible record", "(setExt{K} {S} {{ held = {O}, tag = 1, more = \"more\" }}).held"),
            ("mapped", "Maybe.withDefault {O} (Array.first (Array.map (\\h -> h.held) (Array.map (set{K} {S}) [ {{ held = {O}, tag = 1 }} ])))"),
            ("piped", "({{ held = {O}, tag = 1 }} |> set{K} {S}).held"),
        ],
    ),
    # `pickOther` has no annotation: its body fixes the value it is given
    # first, so at the extensible record and the type variable the shape's own
    # annotation would be more general than it is.
    Form(
        "partial", "A partially applied function",
        [PICK, "pickOne{K} : {A} -> {A} -> {A}\npickOne{K} =\n    pick{K} 1\n", "pickOther{K} =\n    pick{K} 1 {O}\n"],
        "",
        [
            ("all at once", "pick{K} 1 {O} {S}"),
            ("one, then two", "pickOne{K} {O} {S}"),
            ("two, then one", "pickOther{K} {S}"),
            ("mapped", "Maybe.withDefault {O} (Array.first (Array.map (pick{K} 1 {O}) [ {S} ]))"),
        ],
    ),
    Form(
        "pipe-forward", "`|>`",
        [IDENTITY, PICK],
        BOX,
        [
            ("into a function", "{S} |> same{K}"),
            ("into a partial application", "{S} |> pick{K} 1 {O}"),
            ("into an accessor", "{{ held = {S}, tag = 1 }} |> .held"),
            ("into a constructor", "{S} |> Box |> unbox"),
            ("into a lambda", "{S} |> (\\x -> x)"),
        ],
    ),
    Form(
        "pipe-backward", "`<|`",
        [IDENTITY, PICK],
        BOX,
        [
            ("from a function", "same{K} <| {S}"),
            ("from a partial application", "pick{K} 1 {O} <| {S}"),
            ("from an accessor", ".held <| {{ held = {S}, tag = 1 }}"),
            ("from a constructor", "unbox <| Box <| {S}"),
            ("from a lambda", "(\\x -> x) <| {S}"),
        ],
    ),
]


def arg(ann: str) -> str:
    """A type as an argument of another: parenthesized unless it is one word or
    a record."""
    return ann if " " not in ann or ann.startswith("{") else f"({ann})"


def fill(template: str, shape: Shape) -> str:
    # A type that is an argument is parenthesized, a result is not: Core's
    # arrows flatten a result that is a function, which is bug 5's shape.
    template = template.replace("{A} ->", "{AA} ->")
    return template.format(K=shape.key, A=shape.ann, AA=arg(shape.ann), S=shape.sample, O=shape.other)


def module(form: Form) -> str:
    parts = [
        "module Case exposing (results)\n\n"
        "{-| " + form.title + ", at each type shape, written by\n"
        "`scripts/expression-shapes.py` (`docs/m4-test-gaps.md` §TG6.8). Each row\n"
        "carries a shape's sample through the form and shows it.\n-}\n"
    ]
    if form.shared:
        parts.append(form.shared)
    parts.append(SHOWS)
    for shape in SHAPES:
        for helper in form.helpers:
            parts.append(fill(helper, shape))
    rows = []
    for shape in SHAPES:
        for how, expr in form.rows:
            value = shape.show.format(fill(expr, shape))
            name = f"{shape.label}, {how}"
            rows.append(f"{{ name = {json.dumps(name)}\n      , value =\n            {value}\n      }}")
    parts.append(
        "results : Array { name : String, value : String }\nresults =\n    [ "
        + "\n    , ".join(rows)
        + "\n    ]\n"
    )
    return "\n\n".join(p.rstrip("\n") + "\n" for p in parts)


def expected(form: Form) -> str:
    return "".join(
        f"{shape.label}, {how} = {shape.shows}\n" for shape in SHAPES for how, _ in form.rows
    )


def case_json(form: Form) -> str:
    return json.dumps(
        {
            "title": f"{form.title}, at each type shape",
            "backs": "m4-test-gaps.md §TG6.8, P2; §TG1 bug 5",
            "generated-by": "scripts/expression-shapes.py",
        },
        indent=4,
    ) + "\n"


def files() -> dict[Path, str]:
    out = {}
    for form in FORMS:
        case = ACCEPT / (PREFIX + form.key)
        out[case / "case.json"] = case_json(form)
        out[case / "expected.txt"] = expected(form)
        out[case / "src" / "Case.geng"] = module(form)
    return out


def main() -> int:
    check = sys.argv[1:] == ["--check"]
    if sys.argv[1:] not in ([], ["--check"]):
        print(__doc__, file=sys.stderr)
        return 2
    want = files()
    cases = {p.parent if p.parent.name != "src" else p.parent.parent for p in want}
    stale = sorted(
        str(p.relative_to(REPO)) for p, text in want.items() if not p.is_file() or p.read_text() != text
    )
    extra = sorted(
        str(d.relative_to(REPO)) for d in ACCEPT.glob(PREFIX + "*") if d not in cases
    )
    for case in cases:
        for p in case.rglob("*"):
            if p.is_file() and p not in want:
                extra.append(str(p.relative_to(REPO)))
    if check:
        for p in stale:
            print(f"expression-shapes: {p} is not what scripts/expression-shapes.py writes")
        for p in extra:
            print(f"expression-shapes: {p} is not one scripts/expression-shapes.py writes")
        return 1 if stale or extra else 0
    for p in extra:
        target = REPO / p
        shutil.rmtree(target) if target.is_dir() else target.unlink()
    for p, text in want.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    print(f"expression-shapes: {len(cases)} cases, {sum(len(f.rows) for f in FORMS) * len(SHAPES)} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
