"""Projects refused for a reason of the builder's own
(docs/m4-self-host.md §SH63), which no reject case of the corpus holds: a
case there is one module built with `make`, and these are packages, several
roots, other outputs and `docs`. `harness/reports.py` holds what each prints
to a recording.

Each is its files by path, its command line, and what is changed in it:
`versioned` makes every dependency one reached by a version, and `retarget`
replaces what the dependency's manifest says of its targets. The gate publishes the dependency
from a repository on this machine. With `cached` the command as it
was is built first, so that the refusal is of a package read from the cache.
The ones named `built-` are not refused, and hold the front to saying so.
"""

from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

MAIN = 'module {name} exposing (main)\n\nimport Console\nimport Task exposing (Task)\n\n\nmain : Task Never {{}}\nmain =\n    Console.write "hello\\n"\n'
VALUE = "module {name} exposing (one)\n\n\none : Int\none =\n    1\n"
NOTHING = "module {name} exposing (Hidden)\n\n\ntype Hidden\n    = Hidden\n"
IMPORTS = "module {name} exposing (one)\n\nimport {of}\n\n\none : Int\none =\n    {of}.one\n"
BAD_TYPE = 'module {name} exposing (one)\n\n\none : Int\none =\n    "one"\n'
BAD_SYNTAX = "module {name} exposing (one)\n\n\none : Int\none =\n    (1\n"
DEBUG = 'module {name} exposing (one)\n\n\none : Int\none =\n    Debug.log "one" 1\n'
TODO = 'module {name} exposing (one)\n\n\none : Int\none =\n    Debug.todo "later"\n'
DOCUMENTED = 'module {name} exposing (now)\n\n{{-| A clock.\n\n@docs now\n-}}\n\nimport Task exposing (Task)\n\n\n{{-| The time. -}}\n@extern(js, "Clock", "now")\nnow : Task x Float\n'
EXTERN = 'module {name} exposing (now)\n\nimport Task exposing (Task)\n\n\n@extern(js, "Clock", "now")\nnow : Task x Float\n'
EXTERN_ERLANG = 'module {name} exposing (ticks)\n\nimport Task exposing (Task)\n\n\n@extern(erlang, "clock", "ticks")\nticks : Task x Int\n'
BY_PATTERN = MAIN.replace("(main)", "(main, one)").replace("import Console\n", "import Clock\nimport Console\n") + "\n\none : Clock.Tick -> Int\none tick =\n    when tick is\n        Clock.Tick ->\n            1\n\n        Clock.Tock ->\n            2\n"
TICKS = EXTERN.replace("(now)", "(Tick(..), now)") + "\n\ntype Tick\n    = Tick\n    | Tock\n"

# A package with a value and a constructor that work natively alone, and an application over it.
MARKED = """module Lib exposing (Connection(..), describe, resize)


type Connection
    = Pipe
    | @targets(native) Terminal Int


describe : Connection -> String
describe connection =
    when connection is
        Pipe ->
            "pipe"

        Terminal columns ->
            String.fromInt (size columns)


@targets(native)
resize : Int -> Int
resize columns =
    size columns


@externPure(c, "lib_size")
size : Int -> Int
"""
LIB_C = '#include "geng.h"\n\nint32_t lib_size(int32_t columns) {\n    return columns;\n}\n'
ON_MARKED = 'module Main exposing (main)\n\nimport Console\nimport Lib exposing (Connection(..))\nimport Task exposing (Task)\n\n\nmain : Task Never {{}}\nmain =\n    Console.write (sized Pipe)\n\n\nsized : Connection -> String\nsized connection =\n'
ONLY_PIPE = ON_MARKED + '    when connection is\n        Pipe ->\n            Lib.describe connection\n'
OR_ELSE = ONLY_PIPE + '\n        _ ->\n            "another"\n'
NAMES_IT = ONLY_PIPE + '\n        Terminal columns ->\n            String.fromInt (Lib.resize columns)\n'


def over_marked(name: str, main: str, runtime: str = "node", target: str = "") -> "Refusal":
    return with_dependency(name, ("Lib",), {"Lib": MARKED}, args=("make", "Main", "--output=out"), files={"project/geng.toml": application(runtime, target, ("lib",)), "project/src/Main.geng": main.format(name="Main"), "lib/src/Ext/lib.c": LIB_C})


def marked(attribute: str, body: str = "1") -> str:
    """A module of one value under `attribute`."""
    return f"module {{name}} exposing (one)\n\n\n{attribute}\none : Int\none =\n    {body}\n\n\n@externPure(c, \"lib_two\")\ntwo : Int -> Int\n"


def application(runtime: str = "node", target: str = "", deps: tuple[str, ...] = (), beside: tuple[str, ...] = ()) -> str:
    return (
        f'[application]\ngeng = "0.1.0 <= v"\nruntime = "{runtime}"\n'
        + (f'target = "{target}"\n' if target else "")
        + dependencies(deps, beside or deps)
    )


def package(name: str, exposed: tuple[str, ...], runtime: str = "any", target: str = "", deps: tuple[str, ...] = ()) -> str:
    listed = ", ".join(f'"{m}"' for m in exposed)
    return (
        f'[package]\nname = "example.com/refused/{name}"\nversion = "1.0.0"\nsummary = "A package that is refused"\n'
        f'license = "BSD-3-Clause"\ngeng = "0.1.0 <= v"\n\n[platform]\n'
        + (f"runtime = {runtime}\n" if runtime.startswith("[") else f'runtime = "{runtime}"\n')
        + (f"target = {target}\n" if target else "")
        + f"\n[modules]\nexposed = [{listed}]\n"
        + dependencies(deps)
    )


def dependencies(names: tuple[str, ...], beside: tuple[str, ...] = ()) -> str:
    """`names` as dependencies, and where the packages `beside` are."""
    return (
        "\n[dependencies]\n"
        + "".join(f'"example.com/refused/{n}" = "1.0.0 <= v < 2.0.0"\n' for n in names)
        + "\n[sources]\n"
        + "".join(f'"example.com/refused/{n}" = {{ path = "../{n}" }}\n' for n in beside or names)
    )


@dataclass
class Refusal:
    """`files` by path below the case's directory; the project is
    `project/`, and a dependency `<name>/` beside it."""

    name: str
    files: dict[str, str]
    args: list[str]
    versioned: bool = False
    retarget: dict | None = None
    cached: bool = False
    env: dict[str, str] = field(default_factory=dict)


def app(name: str, modules: dict[str, str], args: list[str], runtime: str = "node", target: str = "", **more) -> Refusal:
    files = {"project/geng.toml": application(runtime, target)}
    files |= {f"project/src/{m.replace('.', '/')}.geng": text.format(name=m) for m, text in modules.items()}
    return Refusal(name, files, args, **more)


def own_package(name: str, exposed: tuple[str, ...], modules: dict[str, str], args: list[str], runtime: str = "any", target: str = "", **more) -> Refusal:
    files = {"project/geng.toml": package("own", exposed, runtime, target)}
    files |= {f"project/src/{m.replace('.', '/')}.geng": text.format(name=m) for m, text in modules.items()}
    return Refusal(name, files, args, **more)


def with_dependency(
    name: str, exposed: tuple[str, ...], modules: dict[str, str], imports: str = "Lib", args: tuple[str, ...] = ("make", "Main", "--output=/dev/null"),
    runtime: str = "any", target: str = "", files: dict[str, str] | None = None, **more,
) -> Refusal:
    """An application whose one dependency is `lib`."""
    all_files = {
        "project/geng.toml": application(deps=("lib",)),
        "project/src/Main.geng": MAIN.format(name="Main").replace("import Console\n", f"import Console\nimport {imports}\n"),
        "lib/geng.toml": package("lib", exposed, runtime, target),
        **{f"lib/src/{m.replace('.', '/')}.geng": text.format(name=m) for m, text in modules.items()},
        **(files or {}),
    }
    return Refusal(name, all_files, list(args), **more)


NULL = "--output=/dev/null"

REFUSALS = [
    # The modules and the roots
    app("cycle", {"Main": IMPORTS.replace("{of}", "A"), "A": IMPORTS.replace("{of}", "B"), "B": IMPORTS.replace("{of}", "A")}, ["make", "Main", NULL]),
    app("cycle-of-one", {"Main": IMPORTS.replace("{of}", "Main")}, ["make", "Main", NULL]),
    app("no-input", {"Main": MAIN}, ["make"]),
    # Errors come in the order of their lines, past the 32,768th too
    # (m4-self-host.md §SH96).
    app("late-lines", {"Main": "module {name} exposing (early, late)\n\n\nearly : Int\nearly =\n    3000000000\n" + "\n" * 40000 + "\nlate : Int\nlate =\n    4000000000\n"}, ["make", "Main", NULL]),
    own_package("nothing-exposed", (), {"Lib": VALUE}, ["make"]),
    own_package("missing-exposed", ("Lib", "Gone", "Lost"), {"Lib": VALUE}, ["make"]),
    own_package("missing-exposed-and-bad", ("Gone", "Lib"), {"Lib": BAD_TYPE}, ["make"]),
    app("import-ambiguous-default", {"Main": MAIN.replace("import Console\n", "import Console\nimport Maybe\n"), "Maybe": VALUE}, ["make", "Main", NULL]),
    with_dependency("import-ambiguous-package", ("Shared",), {"Shared": VALUE}, imports="Shared", files={"project/src/Shared.geng": VALUE.format(name="Shared")}),
    own_package("exposed-ambiguous", ("Maybe",), {"Maybe": VALUE}, ["make"]),
    with_dependency("exposed-of-a-dependency", ("Lib",), {"Lib": VALUE}, args=("make",), files={
        "project/geng.toml": package("own", ("Lib",), deps=("lib",)),
    }),
    with_dependency("exposed-of-two-dependencies", ("Lib",), {"Lib": VALUE}, args=("make",), files={
        "project/geng.toml": package("own", ("Lib",), deps=("lib", "other")),
        "other/geng.toml": package("other", ("Lib",)),
        "other/src/Lib.geng": VALUE.format(name="Lib"),
    }),
    own_package("package-bad-module", ("Lib",), {"Lib": BAD_TYPE}, ["make"]),
    own_package("package-target-drift", ("Lib",), {"Lib": EXTERN}, ["make"], target='"any"'),
    own_package("package-target-narrow", ("Lib",), {"Lib": EXTERN}, ["make"], target='["js"]'),
    own_package("package-target-undeclared", ("Lib",), {"Lib": EXTERN}, ["make"]),
    own_package("package-target-none", ("Lib", "Other"), {"Lib": EXTERN, "Other": EXTERN_ERLANG}, ["make"]),
    # What is made
    app("html-no-main", {"Main": VALUE}, ["make", "Main", "--output=out.html"], runtime="browser"),
    app("html-many", {"Main": VALUE, "Other": VALUE}, ["make", "Main", "Other", "--output=out.html"], runtime="browser"),
    app("html-for-node", {"Main": MAIN}, ["make", "Main", "--output=out.html"]),
    app("exe-for-browser", {"Main": VALUE}, ["make", "Main", "--output=out"], runtime="browser"),
    app("exe-no-main", {"Main": VALUE}, ["make", "Main", "--output=out"]),
    app("exe-many", {"Main": MAIN, "Other": MAIN}, ["make", "Main", "Other", "--output=out"]),
    app("js-no-main", {"Main": VALUE}, ["make", "Main", "--output=out.js"]),
    app("js-no-mains", {"Main": VALUE, "Other": VALUE, "Third": MAIN}, ["make", "Main", "Other", "Third", "--output=out.js"]),
    app("optimize-debug", {"Main": DEBUG, "Other": TODO}, ["make", "Main", "Other", "--optimize", NULL]),
    with_dependency("optimize-debug-in-a-path", ("Lib",), {"Lib": DEBUG}, args=("make", "Main", "--optimize", NULL)),
    # Clock is reached by a pattern alone, which limits nothing (Dnene263)
    app("built-target-by-pattern", {"Main": BY_PATTERN, "Clock": TICKS}, ["make", "Main", "--output=out"], runtime="beam", target="beam"),
    app("beam-many-mains", {"Main": MAIN, "Other": MAIN, "Third": MAIN}, ["make", "Main", "Other", "Third", "--output=out"], runtime="beam", target="beam"),
    app("beam-nothing", {"Main": NOTHING, "Other": NOTHING}, ["make", "Main", "Other", "--output=out"], runtime="beam", target="beam"),
    app("host-many", {"Main": VALUE, "Other": VALUE, "Third": VALUE}, ["make", "Main", "Other", "Third", "--output=out"], runtime="host", target="native"),
    app("wasm", {"Main": MAIN}, ["make", "Main", "--output=out"], target="wasm"),
    app("simulate-beam", {"Main": MAIN}, ["make", "Main", "--simulate", "--output=out"], runtime="beam", target="beam"),
    # A dependency
    # `@targets(…)` (docs/m6-availability.md)
    app("mark-in-application", {"Main": MAIN.replace("main : Task", "@targets(js)\nmain : Task")}, ["make", "Main", NULL]),
    own_package("mark-not-exposed", ("Lib",), {"Lib": marked("@targets(native)", "two 1").replace("@externPure(c", "@targets(native)\n@externPure(c")}, ["make"]),
    own_package("mark-in-hidden-module", ("Lib",), {"Lib": IMPORTS.replace("{of}", "Hidden"), "Hidden": marked("@targets(native)", "two 1")}, ["make"]),
    own_package("mark-constructor-not-exposed", ("Lib",), {"Lib": "module Lib exposing (T, one)\n\n\ntype T\n    = A\n    | @targets(native) B\n\n\none : T\none =\n    A\n"}, ["make"]),
    own_package("mark-every-target", ("Lib",), {"Lib": marked("@targets(beam, js, jvm, native, wasm)")}, ["make"]),
    own_package("mark-not-the-packages", ("Lib",), {"Lib": marked("@targets(js, native)")}, ["make"], runtime="node", target='["js"]'),
    own_package("mark-too-wide", ("Lib",), {"Lib": marked("@targets(jvm, native)", "two 1")}, ["make"]),
    own_package("mark-too-narrow", ("Lib",), {"Lib": marked("@targets(native)")}, ["make"]),
    own_package("mark-left-off", ("Lib",), {"Lib": MARKED.replace("@targets(native)\nresize", "resize")}, ["make"], target='"any"'),
    own_package("built-mark", ("Lib",), {"Lib": MARKED}, ["make"]),
    over_marked("mark-reached", ONLY_PIPE.replace("Lib.describe connection", "String.fromInt (Lib.resize 1)")),
    over_marked("mark-constructor-made", ONLY_PIPE.replace("sized Pipe", "sized (Terminal 80)")),
    over_marked("mark-when-native", ONLY_PIPE, runtime="os", target="native"),
    over_marked("built-mark-when", ONLY_PIPE),
    over_marked("built-mark-when-else", OR_ELSE),
    over_marked("built-mark-when-named", NAMES_IT),
    over_marked("built-mark-when-beam", NAMES_IT, runtime="beam", target="beam"),
    over_marked("built-mark-when-native", NAMES_IT, runtime="os", target="native"),
    # several runtimes (Dnene264)
    own_package("runtimes-none", ("Lib",), {"Lib": VALUE}, ["make"], runtime="[]"),
    own_package("runtimes-one", ("Lib",), {"Lib": VALUE}, ["make"], runtime='["os"]'),
    own_package("runtimes-twice", ("Lib",), {"Lib": VALUE}, ["make"], runtime='["os", "jdk", "os"]'),
    own_package("runtimes-one-above", ("Lib",), {"Lib": VALUE}, ["make"], runtime='["jdk", "os", "linux"]'),
    own_package("runtimes-target-undeclared", ("Lib",), {"Lib": "module Lib exposing (one)\n\n\n@externPure(erlang, \"lib\", \"one\")\none : Int -> Int\n"}, ["make"], runtime='["jdk", "os"]'),
    own_package("built-runtimes", ("Lib",), {"Lib": VALUE}, ["make"], runtime='["jdk", "os"]'),
    with_dependency("runtimes-not-the-projects", ("Lib",), {"Lib": VALUE}, runtime='["jdk", "os"]'),
    with_dependency("runtimes-not-all", ("Lib",), {"Lib": VALUE}, args=("make",), runtime="os", files={"project/geng.toml": package("own", ("Main",), '["jdk", "os"]', deps=("lib",)), "project/src/Main.geng": IMPORTS.format(name="Main", of="Lib")}),
    with_dependency("built-runtimes-os", ("Lib",), {"Lib": VALUE}, runtime='["jdk", "os"]', args=("make", "Main", "--output=out"), files={"project/geng.toml": application("os", "native", ("lib",))}),
    with_dependency("built-runtimes-linux", ("Lib",), {"Lib": VALUE}, runtime='["jdk", "linux"]', args=("make", "Main", "--output=out"), files={"project/geng.toml": application("os", "native", ("lib",))}),
    with_dependency("runtimes-other-platform", ("Lib",), {"Lib": VALUE}, runtime='["jdk", "windows"]', args=("make", "Main", "--output=out"), files={"project/geng.toml": application("os", "native", ("lib",))}),
    with_dependency("dependency-target-short", ("Lib",), {"Lib": EXTERN}, target='["js"]'),
    with_dependency("dependency-debug", ("Lib", "Other"), {"Lib": DEBUG, "Other": TODO, "Third": VALUE}, versioned=True),
    with_dependency("dependency-debug-cached", ("Lib", "Other"), {"Lib": DEBUG, "Other": TODO, "Third": VALUE}, versioned=True, cached=True),
    with_dependency("dependency-target-cached", ("Lib",), {"Lib": EXTERN}, target='["js", "wasm"]', retarget={"target": "any"}, cached=True),
    with_dependency("dependency-body-everywhere", ("Lib",), {"Lib": VALUE}, versioned=True),
    with_dependency("dependency-syntax", ("Lib",), {"Lib": BAD_SYNTAX}),
    with_dependency("dependency-syntax-twice", ("Lib", "Other"), {"Lib": BAD_SYNTAX, "Other": BAD_SYNTAX}),
    with_dependency("dependency-types-twice", ("Lib", "Other"), {"Lib": BAD_TYPE, "Other": BAD_TYPE}),
    with_dependency("dependency-exposes-nothing-there", ("Lib", "Gone"), {"Lib": VALUE}),
    with_dependency("dependency-import-missing", ("Lib",), {"Lib": IMPORTS.replace("{of}", "Gone")}),
    with_dependency("dependency-other-name", ("Lib",), {"Lib": VALUE.replace("{name}", "Other")}),
    with_dependency("dependency-no-header", ("Lib",), {"Lib": "one : Int\none =\n    1\n"}),
    with_dependency("dependency-target-undeclared", ("Lib", "Sub.Other"), {"Lib": EXTERN, "Sub.Other": EXTERN_ERLANG}),
    with_dependency("dependency-target-declared", ("Lib",), {"Lib": VALUE}, target='["js", "beam"]'),
    with_dependency("dependency-of-a-refused-one", ("Lib",), {"Lib": IMPORTS.replace("{of}", "Under")}, files={
        "lib/geng.toml": package("lib", ("Lib",), deps=("under",)),
        "project/geng.toml": application(deps=("lib",), beside=("lib", "under")),
        "under/geng.toml": package("under", ("Under",)),
        "under/src/Under.geng": BAD_TYPE.format(name="Under"),
    }),
    with_dependency("dependencies-clash", ("Lib",), {"Lib": IMPORTS.replace("{of}", "Under")}, files={
        "project/geng.toml": application(deps=("lib",), beside=("lib", "under", "beneath")),
        "lib/geng.toml": package("lib", ("Lib",), deps=("under", "beneath")),
        "under/geng.toml": package("under", ("Under",)),
        "under/src/Under.geng": VALUE.format(name="Under"),
        "beneath/geng.toml": package("beneath", ("Under",)),
        "beneath/src/Under.geng": VALUE.format(name="Under"),
    }),
    with_dependency("dependency-clash-with-its-own", ("Lib",), {"Lib": IMPORTS.replace("{of}", "Under"), "Under": VALUE}, files={
        "project/geng.toml": application(deps=("lib",), beside=("lib", "under")),
        "lib/geng.toml": package("lib", ("Lib",), deps=("under",)),
        "under/geng.toml": package("under", ("Under",)),
        "under/src/Under.geng": VALUE.format(name="Under"),
    }),
    # docs
    app("docs-application", {"Main": MAIN}, ["generate", "docs"]),
    own_package("docs-nothing-exposed", (), {"Lib": VALUE}, ["generate", "docs"]),
    own_package("docs-bad-module", ("Lib",), {"Lib": BAD_TYPE}, ["generate", "docs"]),
    own_package("docs-missing-exposed", ("Gone",), {"Lib": VALUE}, ["generate", "docs"]),
    own_package("docs-target-drift", ("Lib",), {"Lib": DOCUMENTED}, ["generate", "docs"], target='"any"'),
    # Built
    app("stdout-bad-module", {"Main": BAD_TYPE}, ["make", "Main", "--output=/dev/stdout"]),
    app("built-library", {"Main": VALUE, "Other": VALUE}, ["make", "Main", "Other"]),
    app("built-nowhere", {"Main": VALUE}, ["make", "Main", NULL]),
    app("built-executable", {"Main": MAIN}, ["make", "Main", "--output=out"]),
    app("built-optimized", {"Main": MAIN}, ["make", "Main", "--optimize", "--output=out"]),
    app("built-for-beam", {"Main": MAIN, "Other": VALUE, "Unnamed": VALUE}, ["make", "Main", "Other", "--output=out"], runtime="beam", target="beam"),
    app("built-host", {"Main": VALUE}, ["make", "Main", "--output=out"], runtime="host", target="native"),
    own_package("built-package", ("Lib",), {"Lib": EXTERN, "Inside": VALUE}, ["make"], target='["js", "wasm"]'),
]


def fixture(case: Path) -> Refusal:
    """One of `corpus/docs/`, refused or not, as `harness/docs.py` builds it
    (docs/m4-self-host.md §SH70)."""
    import docs

    files = {f"project/{p.relative_to(case)}": p.read_text() for p in sorted((case / "src").rglob("*.geng"))}
    return Refusal(f"docs-{case.parent.name}-{case.name}", {"project/geng.toml": docs.manifest(case), **files}, ["generate", "docs", "--output=docs.json"])


def every() -> list[Refusal]:
    return REFUSALS + [fixture(case) for kind in ("accept", "reject") for case in sorted((REPO / "corpus" / "docs" / kind).iterdir())]
