"""Family B's generators (docs/m3-sweep.md §SW5): legal source whose shape is
ordinary but which is large in one dimension.

Each generator takes the size and the series' variant values and answers the
program's modules, `{name: text}`, `Probe` among them. `Probe.run` answers a
`String` computed from everything the dimension declares, so that no pass can
drop it unread and the targets' answers can be held to one another. Every
generator writes the subset of the language that stock Gren 0.6.6 parses too,
except the ones a probe marks fork-only by leaving `stock` out of its targets.

Nested shapes are written so that the source grows linearly in the depth: one
line for parentheses, lambdas and records, and `let`s one after another at the
same indentation, as `geng fmt` writes them.
"""

SOURCE_GENERATORS = {}


def source(fn):
    SOURCE_GENERATORS[fn.__name__.replace("_", "-")] = fn
    return fn


def module(name: str, body: str, imports: list[str] = (), exposing: str = "(run)") -> str:
    head = f"module {name} exposing{'' if exposing.startswith(chr(10)) else ' '}{exposing}\n\n"
    if imports:
        head += "".join(f"import {i}\n" for i in imports) + "\n"
    return head + "\n" + body.rstrip("\n") + "\n"


def probe(body: str, imports: list[str] = ()) -> dict[str, str]:
    return {"Probe": module("Probe", body, imports)}


RUN = "run : (String -> String) -> Int -> String\nrun _ _ =\n"


def lines(items, first: str, rest: str, close: str, indent: str) -> str:
    """An array or record literal one item a line, as `geng fmt` writes it."""
    out = [f"{indent}{first} {items[0]}"] + [f"{indent}{rest} {item}" for item in items[1:]]
    return "\n".join(out) + f"\n{indent}{close}"


# --------------------------------------------------------------------------
# declarations


@source
def declarations(n: int, series: dict[str, str]) -> dict[str, str]:
    """N top-level declarations: `independent`, unannotated, summed through
    an array of them; or a `chain` of annotated ones, each the last plus one."""
    if series["SHAPE"] == "chain":
        decls = "x0 : Int\nx0 =\n    0\n\n\n" + "\n\n\n".join(f"x{k} : Int\nx{k} =\n    x{k - 1} + 1" for k in range(1, n))
        return probe(f"{RUN}    String.fromInt x{n - 1}\n\n\n{decls}\n")
    decls = "\n\n\n".join(f"x{k} =\n    {k}" for k in range(n))
    every = lines([f"x{k}" for k in range(n)], "[", ",", "]", "    ")
    return probe(f"{RUN}    String.fromInt (Array.foldl (+) 0 every)\n\n\nevery : Array Int\nevery =\n{every}\n\n\n{decls}\n")


# --------------------------------------------------------------------------
# literals


@source
def literal_items(n: int, series: dict[str, str]) -> dict[str, str]:
    """One array literal of N items, one a line: integers, strings, or
    records."""
    item = series["ITEM"]
    if item == "int":
        items, fold, ty = [str(k) for k in range(n)], "Array.foldl (+) 0 items", "Int"
    elif item == "string":
        items, fold, ty = [f'"s{k}"' for k in range(n)], "Array.foldl (\\s acc -> acc + Array.length (String.split \"1\" s)) 0 items", "String"
    else:
        items, fold, ty = [f"{{ a = {k}, b = \"{k}\" }}" for k in range(n)], "Array.foldl (\\r acc -> acc + r.a + Array.length (String.split \"1\" r.b)) 0 items", "{ a : Int, b : String }"
    body = lines(items, "[", ",", "]", "    ")
    return probe(f"{RUN}    String.fromInt ({fold})\n\n\nitems : Array ({ty})\nitems =\n{body}\n")


@source
def nested_literals(n: int, series: dict[str, str]) -> dict[str, str]:
    """Literals inside literals, N leaves in all, rows of eight
    (`docs/m4-test-gaps.md` §TG6.15, P6): an array of arrays of integers or of
    strings, an array of records each holding an array, an array of arrays
    of records, an array of `Maybe` arrays, a record of two arrays, and an
    array three deep. `std/unicode`'s tables are the first two."""
    shape = series["SHAPE"]
    rows = max(1, n // 8)
    width = range(8)
    if shape == "ints":
        items = ["[ " + ", ".join(str(r * 8 + c) for c in width) + " ]" for r in range(rows)]
        ty, fold = "Array (Array Int)", "Array.foldl (\\row acc -> Array.foldl (+) acc row) 0 items"
    elif shape == "strings":
        items = ["[ " + ", ".join(f'"s{r * 8 + c}"' for c in width) + " ]" for r in range(rows)]
        ty, fold = "Array (Array String)", "Array.foldl (\\row acc -> Array.foldl (\\s a -> a + String.count s) acc row) 0 items"
    elif shape == "records-holding-arrays":
        items = [f"{{ key = {r}, values = [ " + ", ".join(str(r * 8 + c) for c in width) + " ] }" for r in range(rows)]
        ty, fold = "Array { key : Int, values : Array Int }", "Array.foldl (\\row acc -> Array.foldl (+) (acc + row.key) row.values) 0 items"
    elif shape == "arrays-of-records":
        items = ["[ " + ", ".join(f'{{ a = {r * 8 + c}, b = "{c}" }}' for c in width) + " ]" for r in range(rows)]
        ty, fold = "Array (Array { a : Int, b : String })", "Array.foldl (\\row acc -> Array.foldl (\\x a -> a + x.a + String.count x.b) acc row) 0 items"
    elif shape == "maybe-arrays":
        items = ["Nothing" if r % 5 == 0 else "Just [ " + ", ".join(str(r * 8 + c) for c in width) + " ]" for r in range(rows)]
        ty, fold = "Array (Maybe (Array Int))", "Array.foldl (\\row acc -> acc + Maybe.withDefault 0 (Maybe.map (Array.foldl (+) 0) row)) 0 items"
    elif shape == "record-of-arrays":
        half = max(1, n // 2)
        a = lines([str(k) for k in range(half)], "[", ",", "]", "        ")
        b = lines([f'"s{k}"' for k in range(half)], "[", ",", "]", "        ")
        return probe(
            f"{RUN}    String.fromInt (Array.foldl (+) 0 tables.a + Array.foldl (\\s acc -> acc + String.count s) 0 tables.b)\n\n\n"
            f"tables : {{ a : Array Int, b : Array String }}\ntables =\n    {{ a =\n{a}\n    , b =\n{b}\n    }}\n"
        )
    else:
        cubes = max(1, n // 64)
        items = ["[ " + ", ".join("[ " + ", ".join(str(q * 64 + r * 8 + c) for c in width) + " ]" for r in width) + " ]" for q in range(cubes)]
        ty, fold = "Array (Array (Array Int))", "Array.foldl (\\plane acc -> Array.foldl (\\row a -> Array.foldl (+) a row) acc plane) 0 items"
    body = lines(items, "[", ",", "]", "    ")
    return probe(f"{RUN}    String.fromInt ({fold})\n\n\nitems : {ty}\nitems =\n{body}\n")


@source
def long_lines(n: int, series: dict[str, str]) -> dict[str, str]:
    """Each of the other shapes on one line: an array literal, a record
    literal, a sum, and a call with N arguments."""
    kind = series["KIND"]
    if kind == "array":
        return probe(f"{RUN}    String.fromInt (Array.foldl (+) 0 items)\n\n\nitems : Array Int\nitems =\n    [ {', '.join(str(k) for k in range(n))} ]\n")
    if kind == "record":
        return probe(f"{RUN}    String.fromInt (r.f0 + r.f{n - 1})\n\n\nr =\n    {{ {', '.join(f'f{k} = {k}' for k in range(n))} }}\n")
    if kind == "sum":
        return probe(f"{RUN}    String.fromInt (total 1)\n\n\ntotal : Int -> Int\ntotal x =\n    {' + '.join(['x'] + [str(k) for k in range(1, n)])}\n")
    params = " ".join(f"a{k}" for k in range(n))
    return probe(f"{RUN}    String.fromInt (f {' '.join(str(k) for k in range(n))})\n\n\nf {params} =\n    a0 + a{n - 1}\n")


# --------------------------------------------------------------------------
# records


@source
def records(n: int, series: dict[str, str]) -> dict[str, str]:
    """A record type of N fields, and a `literal` of it, an `update` of every
    field, or a `pattern` naming every field."""
    alias = "type alias R =\n" + lines([f"f{k} : Int" for k in range(n)], "{", ",", "}", "    ")
    literal = "r : R\nr =\n" + lines([f"f{k} = {k}" for k in range(n)], "{", ",", "}", "    ")
    shape = series["SHAPE"]
    if shape == "literal":
        use = f"String.fromInt (r.f0 + r.f{n - 1})"
        extra = ""
    elif shape == "update":
        use = f"String.fromInt ((bump r).f0 + (bump r).f{n - 1})"
        extra = "\n\n\nbump : R -> R\nbump x =\n" + lines([f"f{k} = x.f{k} + 1" for k in range(n)], "{ x |", ",", "}", "    ")
    else:
        use = "String.fromInt (ends r)"
        extra = f"\n\n\nends : R -> Int\nends {{ {', '.join(f'f{k}' for k in range(n))} }} =\n    f0 + f{n - 1}"
    return probe(f"{RUN}    {use}\n\n\n{alias}\n\n\n{literal}{extra}\n")


# --------------------------------------------------------------------------
# custom types and `when`


def custom_type(n: int, derive: str) -> str:
    variants = "\n".join(("    = " if k == 0 else "    | ") + f"C{k}" for k in range(n))
    to_int = "\n\n".join(f"        C{k} ->\n            {k}" for k in range(n))
    from_int = "\n\n".join(f"        {k} ->\n            C{k}" for k in range(n))
    return (
        f"{derive}type T\n{variants}\n\n\n"
        f"toInt : T -> Int\ntoInt t =\n    when t is\n{to_int}\n\n\n"
        f"fromInt : Int -> T\nfromInt k =\n    when k is\n{from_int}\n\n        _ ->\n            C0\n"
    )


@source
def custom_type_variants(n: int, series: dict[str, str]) -> dict[str, str]:
    """A custom type of N variants, a `when` over all of them, and a `when`
    over N integers making them."""
    return probe(f"{RUN}    String.fromInt (Array.foldl (\\k acc -> acc + toInt (fromInt k)) 0 (Array.range 0 {n - 1}))\n\n\n{custom_type(n, '')}")


@source
def derive_variants(n: int, series: dict[str, str]) -> dict[str, str]:
    """The same type sorted and compared, which derives `Eq` and `Ord` from
    its structure (a type its module does not expose is transparent to
    derivation): the fork's only, since stock's `Array.sort` takes only a
    `comparable`."""
    body = (
        f"{RUN}    let\n        sorted =\n            Array.range 0 {n - 1}\n                |> Array.reverse\n                |> Array.map fromInt\n                |> Array.sort\n    in\n"
        f"    String.fromInt (Array.foldl (\\t acc -> acc * 31 + toInt t) 0 sorted)\n"
        f"        ++ (if Array.get 0 sorted == Just C0 then \" eq\" else \" ne\")\n\n\n"
    )
    return probe(body + custom_type(n, ""))


@source
def derive_types(n: int, series: dict[str, str]) -> dict[str, str]:
    """N types, each compared, so each derives `Eq` and `Ord`: N instances of
    a class. The fork's only."""
    types = "\n\n\n".join(f"type T{k}\n    = T{k} {{ v : Int }}" for k in range(n))
    uses = lines([f"if compare (T{k} {{ v = {k} }}) (T{k} {{ v = 1 }}) == GT then 1 else 0" for k in range(n)], "[", ",", "]", "        ")
    return probe(f"{RUN}    String.fromInt (Array.foldl (+) 0 every)\n\n\nevery : Array Int\nevery =\n{uses}\n\n\n{types}\n")


@source
def constraint_chain(n: int, series: dict[str, str]) -> dict[str, str]:
    """N functions with an `Ord a` constraint, each calling the last: the
    specializer's chain. The fork's only, since stock's `comparable` is not a
    class."""
    decls = "c0 : Ord a => a -> a -> Bool\nc0 x y =\n    x < y\n\n\n" + "\n\n\n".join(
        f"c{k} : Ord a => a -> a -> Bool\nc{k} x y =\n    c{k - 1} y x" for k in range(1, n)
    )
    return probe(f'{RUN}    (if c{n - 1} 1 2 then "lt" else "ge") ++ (if c{n - 1} "a" "b" then " lt" else " ge")\n\n\n{decls}\n')


@source
def when_branches(n: int, series: dict[str, str]) -> dict[str, str]:
    """A `when` of N branches over `Int` literals, `String` literals, or a
    nested pattern."""
    on = series["ON"]
    if on == "int":
        branches = "\n\n".join(f"        {k} ->\n            {k + 3}" for k in range(n))
        f = f"f : Int -> Int\nf k =\n    when k is\n{branches}\n\n        _ ->\n            0"
        arg = "k"
    elif on == "string":
        branches = "\n\n".join(f'        "s{k}" ->\n            {k + 3}' for k in range(n))
        f = f"f : String -> Int\nf k =\n    when k is\n{branches}\n\n        _ ->\n            0"
        arg = '("s" ++ String.fromInt k)'
    else:
        branches = "\n\n".join(f"        Just (Ok {k}) ->\n            {k + 3}\n\n        Just (Err {k}) ->\n            {k}" for k in range(n))
        f = f"f : Maybe (Result Int Int) -> Int\nf k =\n    when k is\n{branches}\n\n        _ ->\n            0"
        arg = "(Just (Ok k))"
    return probe(f"{RUN}    String.fromInt (Array.foldl (\\k acc -> acc + f {arg}) 0 (Array.range 0 {n}))\n\n\n{f}\n")


@source
def if_chain(n: int, series: dict[str, str]) -> dict[str, str]:
    """An `if` and N - 1 `else if`s."""
    chain = "    if k == 0 then\n        3\n\n" + "".join(f"    else if k == {k} then\n        {k + 3}\n\n" for k in range(1, n)) + "    else\n        0"
    return probe(f"{RUN}    String.fromInt (Array.foldl (\\k acc -> acc + f k) 0 (Array.range 0 {n}))\n\n\nf : Int -> Int\nf k =\n{chain}\n")


# --------------------------------------------------------------------------
# `let`


@source
def let_block(n: int, series: dict[str, str]) -> dict[str, str]:
    """N definitions in one `let`, each the last plus one, or N `let`s one
    after another, each with one."""
    if series["SHAPE"] == "wide":
        defs = "\n\n".join(f"        v{k} =\n            v{k - 1} + 1" for k in range(1, n))
        body = f"f : Int -> Int\nf v0 =\n    let\n{defs}\n    in\n    v{n - 1}"
    else:
        lets = "".join(f"    let\n        v{k} =\n            v{k - 1} + 1\n    in\n" for k in range(1, n))
        body = f"f : Int -> Int\nf v0 =\n{lets}    v{n - 1}"
    return probe(f"{RUN}    String.fromInt (f 1)\n\n\n{body}\n")


# --------------------------------------------------------------------------
# local functions nested


@source
def local_functions(n: int, series: dict[str, str]) -> dict[str, str]:
    """A local function N deep on one line, each one's body a `let` binding
    the next: the ownership walk's shape that doubled per level
    (review-2026-11-21 O8). One line, so that the source grows by N and not
    by its indentation."""
    expr = "y1 + 1"
    for k in range(1, n + 1):
        arg = "x" if k == n else f"y{k + 1}"
        expr = f"let f{k} y{k} = {expr} in f{k} ({arg} + 1)"
    return probe(f"{RUN}    String.fromInt (f 1)\n\n\nf : Int -> Int\nf x =\n    {expr}\n")


# --------------------------------------------------------------------------
# helpers a `let` walks at each call


@source
def let_helpers(n: int, series: dict[str, str]) -> dict[str, str]:
    """N functions in one `let`, each calling the last twice, the first a
    read the refinement checker proves: each is walked at each call
    (Dnene56), and walked so the N-th would walk the first 2^N times
    (review-2026-11-21 RP3)."""
    defs = "".join(f"        h{k} i =\n            h{k - 1} i + h{k - 1} i\n\n" for k in range(1, n))
    body = (
        "f : Array Int -> Int -> Int\nf a x =\n    let\n"
        "        h0 i =\n            if 0 <= i && i < Array.length a then\n                Array.getProven i a\n\n            else\n                0\n\n"
        f"{defs.rstrip()}\n    in\n    h{n - 1} x"
    )
    return probe(f"{RUN}    String.fromInt (f [ 1 ] 0)\n\n\n{body}\n")


# --------------------------------------------------------------------------
# nesting, one line


@source
def nesting(n: int, series: dict[str, str]) -> dict[str, str]:
    """An expression N deep on one line: parentheses, lambdas applied where
    they are written, records, or arrays."""
    kind = series["KIND"]
    if kind == "parens":
        expr, use = "(" * n + "1" + ")" * n, "String.fromInt (x + 1)"
        ty = "Int"
    elif kind == "lambda":
        # (\x1 -> (\x2 -> ... xN) (x1 + 1)) (x0 + 1)
        inner = f"x{n}"
        for k in range(n, 0, -1):
            inner = f"(\\x{k} -> {inner}) (x{k - 1} + 1)"
        return probe(f"{RUN}    String.fromInt (f 0)\n\n\nf : Int -> Int\nf x0 =\n    {inner}\n")
    elif kind == "record":
        expr = "{ a = " * n + "1" + " }" * n
        return probe(f"{RUN}    String.fromInt (x{'.a' * n} + 1)\n\n\nx =\n    {expr}\n")
    else:
        expr = "[ " * n + "1" + " ]" * n
        return probe(f"{RUN}    String.fromInt (depth 0 x)\n\n\nx =\n    {expr}\n\n\ndepth : Int -> a -> Int\ndepth k _ =\n    k + {n}\n")
    return probe(f"{RUN}    {use}\n\n\nx : {ty}\nx =\n    {expr}\n")


# --------------------------------------------------------------------------
# operators


@source
def operators(n: int, series: dict[str, str]) -> dict[str, str]:
    """An expression of N operators, one a line: `+`, `|>` through a
    function, or `+`, `-` and `*` mixed, which precedence regroups."""
    op = series["OP"]
    if op == "plus":
        chain = "\n".join(f"        + {k}" for k in range(1, n))
        return probe(f"{RUN}    String.fromInt (total 1)\n\n\ntotal : Int -> Int\ntotal x =\n    x\n{chain}\n")
    if op == "pipe":
        chain = "\n".join(f"        |> add {k % 7}" for k in range(1, n))
        return probe(f"{RUN}    String.fromInt (total 1)\n\n\nadd : Int -> Int -> Int\nadd a b =\n    a + b\n\n\ntotal : Int -> Int\ntotal x =\n    x\n{chain}\n")
    ops = ["+", "-", "*"]
    chain = "\n".join(f"        {ops[k % 3]} {k % 5 + 1}" for k in range(1, n))
    return probe(f"{RUN}    String.fromInt (total 1)\n\n\ntotal : Int -> Int\ntotal x =\n    x\n{chain}\n")


# --------------------------------------------------------------------------
# strings and comments


@source
def strings(n: int, series: dict[str, str]) -> dict[str, str]:
    """One literal of N bytes, a multiline literal of N lines, or a literal of
    N escapes."""
    kind = series["KIND"]
    if kind == "long":
        text = ("abcdefghij" * (n // 10 + 1))[:n]
        lit = f'"{text}"'
    elif kind == "multiline":
        lit = '"""\n' + "\n".join(f"    line {k}" for k in range(n)) + '\n    """'
    else:
        escapes = ["\\n", "\\t", '\\"', "\\\\", "\\u{263A}"]
        lit = '"' + "".join(escapes[k % 5] for k in range(n)) + '"'
    return probe(f"{RUN}    String.fromInt (Array.length (String.split \"e\" s))\n\n\ns : String\ns =\n    {lit}\n")


@source
def comments(n: int, series: dict[str, str]) -> dict[str, str]:
    """N line comments in a body, a doc comment N lines long, or block
    comments nested N deep."""
    kind = series["KIND"]
    if kind == "line":
        body = "\n".join(f"    -- comment {k}" for k in range(n))
        return probe(f"{RUN}{body}\n    \"{n}\"\n")
    if kind == "doc":
        doc = "{-| A doc comment.\n\n" + "\n".join(f"Line {k} of it." for k in range(n)) + "\n-}\n"
        return probe(f"{doc}{RUN}    \"{n}\"\n")
    nested = "{- " * n + "deep" + " -}" * n
    return probe(f"{nested}\n\n\n{RUN}    \"{n}\"\n")


# --------------------------------------------------------------------------
# arity and types


@source
def arity(n: int, series: dict[str, str]) -> dict[str, str]:
    """A function of N parameters and a call of it with N arguments,
    `annotated` with a type N arrows long or not."""
    params = " ".join(f"a{k}" for k in range(n))
    ann = "f : " + " -> ".join(["Int"] * (n + 1)) + "\n" if series["TYPE"] == "annotated" else ""
    args = "\n".join(f"        {k}" for k in range(n))
    return probe(f"{RUN}    String.fromInt\n        (f\n{args}\n        )\n\n\n{ann}f {params} =\n    a0 + a{n - 1}\n")


@source
def type_depth(n: int, series: dict[str, str]) -> dict[str, str]:
    """A value of type `Maybe (Maybe (... Int))`, N deep, annotated."""
    ty = "Maybe (" * (n - 1) + "Maybe Int" + ")" * (n - 1)
    value = "Just (" * (n - 1) + "Just 1" + ")" * (n - 1)
    return probe(f"{RUN}    if x == x then\n        \"{n}\"\n\n    else\n        \"\"\n\n\nx : {ty}\nx =\n    {value}\n")


# --------------------------------------------------------------------------
# modules


@source
def modules(n: int, series: dict[str, str]) -> dict[str, str]:
    """N modules: a `chain`, each importing the last; a `star`, `Probe`
    importing all of them; or a `mesh`, each importing every one before it."""
    shape = series["SHAPE"]
    out = {}
    for k in range(n):
        if shape == "chain" and k > 0:
            out[f"M{k}"] = module(f"M{k}", f"v : Int\nv =\n    M{k - 1}.v + 1", [f"M{k - 1}"], "(v)")
        elif shape == "mesh" and k > 0:
            sum_ = "\n".join(f"        + M{j}.v" for j in range(k))
            out[f"M{k}"] = module(f"M{k}", f"v : Int\nv =\n    1\n{sum_}", [f"M{j}" for j in range(k)], "(v)")
        else:
            out[f"M{k}"] = module(f"M{k}", f"v : Int\nv =\n    {k}", [], "(v)")
    if shape == "star":
        total = "\n".join(f"            + M{k}.v" for k in range(n))
        out["Probe"] = module("Probe", f"{RUN}    String.fromInt\n        (0\n{total}\n        )", [f"M{k}" for k in range(n)])
    else:
        out["Probe"] = module("Probe", f"{RUN}    String.fromInt M{n - 1}.v", [f"M{n - 1}"])
    return out


@source
def exposing(n: int, series: dict[str, str]) -> dict[str, str]:
    """One module exposing N names, imported with all N listed. It was
    `exposing (..)` on both sides until Dnene121 refused that (`releasing.md`
    §RL18.5): the lists are what the same program says now."""
    decls = "\n\n\n".join(f"v{k} : Int\nv{k} =\n    {k}" for k in range(n))
    every = lines([f"v{k}" for k in range(n)], "[", ",", "]", "    ")
    # One name a line, as `geng fmt` lays a long list out: a line of 16,000
    # names is past the columns the parser counts.
    names = [f"v{k}" for k in range(n)]
    return {
        "Many": module("Many", decls, [], "\n" + lines(names, "(", ",", ")", "    ").rstrip("\n")),
        "Probe": module("Probe", f"{RUN}    String.fromInt (Array.foldl (+) 0 every)\n\n\nevery : Array Int\nevery =\n{every}", ["Many\n    exposing\n" + lines(names, "(", ",", ")", "        ").rstrip("\n")]),
    }
