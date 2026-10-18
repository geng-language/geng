"""The comment shapes of `docs/m3-comments.md` §CM1: one module, one comment
on each of N items."""

H = "module Probe exposing (..)\n\n\n"


def body(n: int) -> str:
    return H + "run : Int\nrun =\n" + "".join(f"    -- comment {k}\n" for k in range(n)) + "    1\n"


def items(n: int, open_: str, item) -> str:
    return "".join((f"    {open_} " if k == 0 else "    , ") + item(k) + "\n" for k in range(n))


def lst(n: int) -> str:
    return H + "xs : Array Int\nxs =\n" + items(n, "[", lambda k: f"{k} -- c{k}") + "    ]\n"


def lstb(n: int) -> str:
    return H + "xs : Array Int\nxs =\n" + items(n, "[", lambda k: f"{k} {{- c{k} -}}") + "    ]\n"


def rec(n: int) -> str:
    return H + "r =\n" + items(n, "{", lambda k: f"f{k} = {k} -- c{k}") + "    }\n"


def let(n: int) -> str:
    return H + "v : Int\nv =\n    let\n" + "".join(f"        -- c{k}\n        x{k} =\n            {k}\n\n" for k in range(n)) + "    in\n    x0\n"


def decls(n: int) -> str:
    return H + "".join(f"-- above {k}\nd{k} : Int\nd{k} =\n    {k} -- beside {k}\n\n\n" for k in range(n))


def lstrec(n: int) -> str:
    return H + "xs =\n" + items(n, "[", lambda k: f"{{ a = {k} -- c{k}\n      }}") + "    ]\n"


SHAPES = {f.__name__: f for f in [body, lst, lstb, rec, let, decls, lstrec]}
