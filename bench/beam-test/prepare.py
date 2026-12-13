#!/usr/bin/env python3
"""m2-beam-toptier.md §TT30: the projects the survey builds, as they were before
releasing.md §RL17, which replaced the elm-style framework and took
gren-effectful-tests out of the tree: it builds them from a checkout of that
time, and not from today's. The projects the survey builds, derived into
.harness-work/beam-test from the vendored packages, with nothing vendored
copied into the repository.

  test/        gren-lang/test, with an `erlang` row for `runThunkWith`, its
               one extern (ext/geng_test.erl)
  url/         packages/url, with `erlang` rows for its two externs
               (ext/geng_url.erl)
  effectful/   blaix/gren-effectful-tests on `beam`: `run` takes no
               `Node.Environment`, writes with `Console` and sets the status
               with `Beam`, and has no colour, since `beam` has no `Terminal`
  suites/NAME  a suite's own tests, its manifest's runtime `beam`, `node`
               dropped, `test` and `test-runner-node` pointed at the above and
               at runner/, this directory's stand-in for `Test.Runner.Node`
  probe/       probe/src, the process-aware probe, as an application
"""
import os
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
WORK = REPO / ".harness-work" / "beam-test"

SUITES = {
    "core": "vendor/gren-lang/core/tests",
    "test": "vendor/gren-lang/test/tests",
    "compiler-common": "vendor/gren-lang/compiler-common/tests",
    "url": "packages/url/tests",
    "diff": "vendor/gilramir/gren-diff/tests",
}

# What a suite's [sources] entry becomes: the derived copies, and the stand-in.
REPLACED = {
    "github.com/geng-language/test": WORK / "test",
    "github.com/geng-language/url": WORK / "url",
    "github.com/geng-language/test-runner-node": HERE / "runner",
    "github.com/blaix/gren-effectful-tests": WORK / "effectful",
}


def copy_package(source: Path, name: str) -> Path:
    out = WORK / name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    shutil.copy(source / "geng.toml", out)
    shutil.copytree(source / "src", out / "src")
    return out


def edit(path: Path, pairs: list[tuple[str, str]]) -> None:
    text = path.read_text()
    for old, new in pairs:
        if old not in text:
            raise SystemExit(f"{path}: {old!r} is not there")
        text = text.replace(old, new)
    path.write_text(text)


def test_package() -> None:
    out = copy_package(REPO / "vendor/gren-lang/test", "test")
    # Since D459 the package has the row; the survey's implementation, which
    # can also run a test in the runner's process, replaces its file.
    if '@externPure(erlang, "geng_test"' not in (out / "src/Test/Runner.geng").read_text():
        edit(out / "src/Test/Runner.geng", [(
            '@externPure(js, "Test", "runThunkWith")\n',
            '@externPure(js, "Test", "runThunkWith")\n@externPure(erlang, "geng_test", "run_thunk_with")\n',
        )])
    shutil.copy(HERE / "ext/geng_test.erl", out / "src/Ext")


def url_package() -> None:
    out = copy_package(REPO / "packages/url", "url")
    if "@externPure(erlang" in (out / "src/Url.geng").read_text():
        return  # its own rows, since D459
    edit(out / "src/Url.geng", [
        ('@externPure(js, "Url", "percentEncode")\n',
         '@externPure(js, "Url", "percentEncode")\n@externPure(erlang, "geng_url", "percent_encode")\n'),
        ('@externPure(js, "Url", "percentDecode")\n',
         '@externPure(js, "Url", "percentDecode")\n@externPure(erlang, "geng_url", "percent_decode")\n'),
    ])
    shutil.copy(HERE / "ext/geng_url.erl", out / "src/Ext")


def effectful_package() -> None:
    out = copy_package(REPO / "vendor/blaix/gren-effectful-tests", "effectful")
    manifest = (out / "geng.toml").read_text()
    manifest = manifest.replace('runtime = "node"', 'runtime = "beam"')
    manifest = re.sub(r'"github.com/geng-language/node".*\n',
                      '"github.com/geng-language/beam" = "0.1.0 <= v < 0.2.0"\n', manifest)
    (out / "geng.toml").write_text(manifest)
    effectful = out / "src/Test/Runner/Effectful.geng"
    edit(effectful, [
        ("import Node \n", ""),
        ("import Terminal\n", ""),
        ("run : Node.Environment -> Test -> Task Never {}\nrun env t =",
         "run : Test -> Task Never {}\nrun t ="),
        ("runWithOptions env\n", "runWithOptions\n"),
        ("runWithOptions : Node.Environment -> Options -> Test -> Task Never {}\nrunWithOptions env options test_ =",
         "runWithOptions : Options -> Test -> Task Never {}\nrunWithOptions options test_ ="),
        ("""    -- `describe`, not `initialize`: a package may not mint a capability (D258),
    -- and reading the terminal's description needs none.
    Terminal.describe
        |> Task.andThen
            (\\termConfig ->
                test_
                    |> Task.andThen
                        (\\t ->
                            Log.run
                                { test = unwrap t
                                , runs = options.runs
                                , passStream = env.stdout
                                , failStream = env.stderr
                                , colorDepth = getColorDepth termConfig
                                , seed = options.seed
                                }
                        )
            )""", """    test_
        |> Task.andThen
            (\\t ->
                Log.run
                    { test = unwrap t
                    , runs = options.runs
                    , colorDepth = 1
                    , seed = options.seed
                    }
            )"""),
    ])
    text = effectful.read_text()
    effectful.write_text(text[: text.index("getColorDepth :")].rstrip() + "\n")
    edit(out / "src/Test/Runner/Log.geng", [
        ("import Stream\nimport Node\n", "import Beam\nimport Console\n"),
        ("    { passStream : Stream.Writable Bytes\n    , failStream : Stream.Writable Bytes\n    , colorDepth",
         "    { colorDepth"),
        ("run { passStream, failStream, colorDepth,", "run { colorDepth,"),
        ("""        { stream, exitCode } =
            if summary.failed > 0 || summary.autoFail /= Nothing then
                { stream = failStream
                , exitCode = 1
                }

            else
                { stream = passStream
                , exitCode = 0
                }
    in
    Stream.writeLineAsBytes output stream
        |> Task.andThen (\\_ -> Node.setExitCode exitCode)
        |> Task.onError (\\_ -> Node.setExitCode 1)""", """    in
    if summary.failed > 0 || summary.autoFail /= Nothing then
        Console.writeErr (output ++ "\\n")
            |> Task.andThen (\\_ -> Beam.setExitCode 1)

    else
        Console.write (output ++ "\\n")"""),
    ])


def suite(name: str, project: str) -> None:
    proj = REPO / project
    out = WORK / "suites" / name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    text = (proj / "geng.toml").read_text()
    dirs = ["src"]
    found = re.search(r"source-directories = \[(.*?)\]", text)
    if found:
        dirs = [d.strip().strip('"') for d in found.group(1).split(",") if d.strip()]
    if name == "test":
        # PerformanceRegressionTests does not parse on the fork and its suite
        # leaves it out (its Tests.geng comments it out); copy the rest.
        (out / "src").mkdir()
        for f in (proj / "src").glob("*.geng"):
            if f.name != "PerformanceRegressionTests.geng":
                shutil.copy(f, out / "src")
        dirs = [os.path.relpath(out / "src", proj)]
    lines, section = [], None
    for line in text.splitlines():
        if line.startswith("["):
            section = line.strip()
        if line.startswith("runtime ="):
            lines += ['runtime = "beam"', 'target = "beam"']
            continue
        if line.startswith("source-directories") or '"github.com/geng-language/node"' in line:
            continue
        if section == "[sources]" and "path =" in line:
            key = line.partition("=")[0].strip().strip('"')
            path = REPLACED.get(key) or (proj / re.search(r'path = "(.*?)"', line).group(1)).resolve()
            line = f'"{key}" = {{ path = "{path}" }}'
        lines.append(line)
        if line.startswith("geng ="):
            relative = [os.path.relpath((proj / d).resolve(), out) for d in dirs]
            lines.append("source-directories = [" + ", ".join(f'"{d}"' for d in relative) + "]")
    text = "\n".join(lines) + "\n"
    if '"github.com/geng-language/beam"' not in text:
        text = text.replace("[dependencies]\n", '[dependencies]\n"github.com/geng-language/beam" = "0.1.0 <= v < 0.2.0"\n', 1)
        text = text.replace("[sources]\n", f'[sources]\n"github.com/geng-language/beam" = {{ path = "{REPO}/packages/beam" }}\n', 1)
    (out / "geng.toml").write_text(text)


def probe() -> None:
    out = WORK / "probe"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    (out / "geng.toml").write_text(f"""[application]
geng = "0.6.0 <= v < 0.7.0"
source-directories = ["{os.path.relpath(HERE / 'probe/src', out)}"]
runtime = "beam"
target = "beam"
name = "probe"
version = "0.1.0"
supervisor = "Tree"

[dependencies]
"github.com/geng-language/beam" = "0.1.0 <= v < 0.2.0"
"github.com/geng-language/test" = "5.0.0 <= v < 6.0.0"
"github.com/blaix/gren-effectful-tests" = "6.0.0 <= v < 7.0.0"
"github.com/geng-language/web-streams" = "0.1.0 <= v < 0.2.0"

[sources]
"github.com/geng-language/beam" = {{ path = "{REPO}/packages/beam" }}
"github.com/geng-language/test" = {{ path = "{WORK}/test" }}
"github.com/blaix/gren-effectful-tests" = {{ path = "{WORK}/effectful" }}
"github.com/geng-language/web-streams" = {{ path = "{REPO}/packages/web-streams" }}
""")


if __name__ == "__main__":
    test_package()
    url_package()
    effectful_package()
    for name, project in SUITES.items():
        suite(name, project)
    probe()
    print(WORK)
