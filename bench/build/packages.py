#!/usr/bin/env python3
"""`geng package diff`, `bump` and `validate`, and the file `geng doc` reads,
in Geng, against the binary's (docs/m4-self-host.md §SH71).

    ./packages.py [--native] [--jobs N] [--keep] [--show N]

1. **Capture.** Each semver case of `harness/refine.py` and `harness/own.py`
   is run by the command line as its gate runs it, with `capture.sh` for the
   binary, which keeps each command and what the checkers said; and `geng
   doc` is asked in the packages of `corpus/doc/` and in an application of
   each runtime.
2. **More commands** are made from those, for what no gate reaches: a
   version none may follow, one that is not the next, an answer typed, a
   `geng.toml` with no version, a module or a dependency that does not
   compile, nothing exposed, a kept documentation that is damaged.
3. The binary is given each command, plain and in color, and so are the
   drivers, whose dependencies' cache starts empty.
4. **Compare** what each prints on both outputs, the `geng.toml` it leaves,
   and `geng doc`'s file, byte for byte.

`--keep` reuses the commands and the binary's answers of an earlier run.
Everything is below `.harness-work/bench-build/packages`.
"""

import argparse
import concurrent.futures
import copy
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
# by another name than its own, which is `harness/run.py`'s there
spec = importlib.util.spec_from_file_location("bench_run", HERE / "run.py")
bench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)
import own  # noqa: E402

docs = bench.docs
refine = own.refine_module()
WORK = bench.WORK / "packages"
CAPTURES = WORK / "captures"
ITEMS = WORK / "items"
MODES = {"plain": {"FORCE_COLOR": "0", "NO_COLOR": ""}, "ansi": {"FORCE_COLOR": "1", "NO_COLOR": ""}}
KINDS = {"packageDiff": "diff", "packageBump": "bump", "packageValidate": "validate", "docs": "doc"}
TOML = '[package]\nname = "example.com/refined"\nversion = "1.0.0"  # the version\n\n[modules]\nexposed = ["Refined"]\n'


def capture(jobs: int) -> None:
    shutil.rmtree(bench.inside_work(WORK), ignore_errors=True)
    bench.run.geng_home(WORK / "home")  # once, before the threads
    cases = [("refine", c) for c in refine.semver_cases()] + [("own", c) for c in sorted(own.SEMVER.iterdir()) if c.is_dir()]

    def semver(which: str, case: Path) -> str:
        where = CAPTURES / f"{which}-{case.name}"
        diff, said = refine.semver(case, root=WORK / "projects" / which, inherited=environment(where))
        return "" if diff is not None else f"{where.name}: {said[-600:]}"

    def asked(name: str, make) -> str:
        project, where = WORK / "projects" / "doc" / name, CAPTURES / f"doc-{name}"
        make(project)
        env = {**docs.env(), **environment(where)}
        done = subprocess.run(["node", str(docs.FORK / "app"), "doc"], cwd=project, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=900)
        return "" if done.returncode == 0 else f"{where.name}: {(done.stdout + done.stderr)[-600:]}"

    works = [lambda w=w, c=c: semver(w, c) for w, c in cases]
    works += [lambda p=p: asked(p.name, lambda to: shutil.copytree(p, to)) for p in sorted((docs.DOC / "packages").iterdir()) if p.name != "outer"]  # it depends on `inner`
    every = sorted(p.name for p in (docs.DOC / "packages").iterdir() if p.name != "inner")
    works += [lambda r=r: asked(f"app-{r}", lambda to: docs.doc_project(to, every if r == "node" else [], r)) for r in ("node", "browser", "beam", "os")]
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        problems = [p for p in pool.map(lambda work: work(), works) if p]
    if problems:
        sys.exit("!! not captured:\n" + "\n".join(problems))


def environment(where: Path) -> dict[str, str]:
    where.mkdir(parents=True)
    env = {**bench.capture_env(where, WORK / "home"), "GENG_HOME": str(bench.run.geng_home(WORK / "home"))}
    env.pop("GENG_DUMP_INTERFACE")
    return env


def item(name: str, command: dict, given: dict[str, str]) -> None:
    where = ITEMS / name
    (where / "project").mkdir(parents=True)
    command = {**command, "project-path": str(where / "project")}
    if command["command"] == "docs":
        command["output"] = {"type": "lookup", "path": str(where / "lookup.json")}
    (where / "command.json").write_text(json.dumps(command, ensure_ascii=False))
    (where / "home.txt").write_text(str(WORK / "home"))
    for file, text in {"verdicts.txt": "", "old.tsv": "", "new.tsv": "", "geng.toml": TOML, "answers.txt": "", "damage.txt": "", **given}.items():
        (where / file).write_text(text)


def items() -> None:
    """The last command of each kind of each capture, which is the command
    line's second run unless the first refused, and the ones made."""
    found: dict[str, tuple[dict, dict[str, str]]] = {}
    for where in sorted(CAPTURES.iterdir()):
        for path in sorted(where.glob("command-*.json"), key=lambda p: p.stat().st_mtime):
            command = json.loads(path.read_text().split("\n", 1)[0])
            pid = path.stem.split("-")[1]
            kept = {"verdicts.txt": where / f"verdicts-{pid}.txt", "old.tsv": where / f"old-{pid}.tsv", "new.tsv": where / f"new-{pid}.tsv"}
            found[f"{where.name}.{KINDS[command['command']]}"] = (command, {n: p.read_text() for n, p in kept.items() if p.exists()})
    for name, (command, given) in found.items():
        item(name, command, given)
    for name, (command, given) in made(found):
        item(f"made-{name}", command, given)


def made(found: dict):
    def of(name: str, given: dict[str, str] | None = None, **changes):
        command, kept = copy.deepcopy(found[name])
        command.update(changes)
        return command, {**kept, **(given or {})}

    def state(command: dict, version: str) -> None:
        command["current-version"]["project-outline"]["version"] = version

    def broken(version: dict, how: str) -> None:
        outline, sources = version["project-outline"], version["sources"]
        module = sources[sorted(sources)[0]] if sources else {}
        if how == "type":
            module["data"] += "\n\nwrong : Int\nwrong =\n    \"one\"\n"
        elif how == "syntax":
            module["data"] += "\n\nwrong =\n    (1\n"
        elif how == "words":
            module["data"] = module["data"].replace(" exposing (", " exposing (unwritten, ", 1) + "\n\nunwritten : Int\nunwritten =\n    1\n"
        elif how == "nothing":
            outline["exposed-modules"] = []
        elif how == "gone":
            outline["exposed-modules"] = ["Gone"]
        elif how == "target":
            outline["target"] = ["js"]
        elif how == "debug":
            module["data"] += "\n\nsaid : Int\nsaid =\n    Debug.log \"one\" 1\n"
        elif how == "dependency":
            bad = copy.deepcopy(version["dependencies"]["core"])
            bad["outline"].update({"name": "example.com/bad", "version": "1.0.0", "exposed-modules": ["Bad"], "dependencies": {}})
            bad["sources"] = {"Bad": "module Bad exposing (one)\n\n\none : Int\none =\n    \"one\"\n"}
            version["dependencies"]["example.com/bad"] = bad
            if outline["type"] == "application":
                outline["dependencies"]["direct"]["example.com/bad"] = "1.0.0"
            else:
                outline["dependencies"]["example.com/bad"] = "1.0.0 <= v < 2.0.0"

    hows = ("type", "syntax", "words", "nothing", "gone", "target", "debug", "dependency")
    both = {"diff": ("first-package", "second-package"), "bump": ("current-version", "published-version"), "validate": ("current-version", "previous-version")}
    for kind, versions in both.items():
        for which, version in zip(("new", "old"), versions):
            for how in hows:
                command, given = of(f"refine-patch.{kind}")
                broken(command[version], how)
                yield f"{kind}-{which}-{how}", (command, given)
    # what a version may follow
    known = ["1.0.0", "1.1.0", "1.1.1", "1.1.2", "1.2.0", "2.0.0", "2.0.1"]
    for base in ("refine-patch", "refine-minor", "refine-major"):
        size = base.split("-")[1]
        for stated in known + ["1.1.3", "3.0.0"]:
            command, given = of(f"{base}.bump", **{"known-versions": known})
            state(command, stated)
            yield f"bump-{size}-from-{stated}", (command, given)
        for stated in ("1.0.0", "1.0.1", "1.1.0", "1.1.3", "1.2.1", "1.3.0", "2.0.1", "2.0.2", "2.1.0", "3.0.0", "2.1.1", "4.0.0", "1.1.4"):
            command, given = of(f"{base}.validate", **{"known-versions": known})
            state(command, stated)
            yield f"validate-{size}-{stated}", (command, given)
    command, given = of("refine-patch.bump")
    state(command, "1.5.0")
    yield "bump-from-another", (command, given)
    yield "validate-first", of("refine-patch.validate", **{"previous-version": None})
    # a question, and what is typed
    for name, typed in {"enter": "\n", "yes": "y\n", "capital": "Y\n", "no": "n\n", "again": "yes\nN\n\nno\nn\n", "again-yes": "what\ny\n"}.items():
        yield f"bump-asked-{name}", of("refine-major.bump", {"answers.txt": typed}, interactive=True)
    # the manifest it is written to
    line = 'version = "1.0.0"  # the version\n'
    for name, toml in {
        "indented": TOML.replace(line, '  version="1.0.0"\n'),
        "no-end": TOML.rstrip("\n"),
        "missing": TOML.replace(line, ""),
        "elsewhere": "[other]\n" + line + "\n" + TOML,
        "only-elsewhere": TOML.replace(line, "") + "\n[other]\n" + line,
        "versioned": TOML.replace(line, "versioned = true\n" + line),
        "spaced": TOML.replace("[package]", "  [package]  # about").replace(line, 'version   = "1.0.0"\n'),
        "returns": TOML.replace("\n", "\r\n"),
        "unquoted": TOML.replace(line, "version = 1\n"),
        "blank-end": TOML + "\n\n",
    }.items():
        yield f"bump-toml-{name}", of("refine-minor.bump", {"geng.toml": toml})
    # what geng doc is given
    for how in ("type", "syntax", "words", "nothing", "gone", "dependency"):
        command, given = of("doc-shapes.doc")
        broken(command, how)
        yield f"doc-{how}", (command, given)
    command, given = of("doc-app-node.doc")
    broken(command, "dependency")
    yield "doc-app-dependency", (command, given)
    packages = sorted(found["doc-app-node.doc"][0]["dependencies"])
    damage = dict(zip(packages, ("not json", "[]", '{"A":{}}', '{"A":1', "", "{}", "null")))
    yield "doc-damaged", of("doc-app-node.doc", {"damage.txt": "".join(f"{n}\t{t}\n" for n, t in damage.items())})
    command, given = of("doc-shapes.doc")
    command["project-outline"]["summary"] = 'A "quoted" \\ summary, é and 漢字'
    yield "doc-summary", (command, given)


# THE BINARY


def answers(where: Path) -> str:
    """What the binary prints and leaves, in each mode."""
    command = json.loads((where / "command.json").read_text())
    home = WORK / "home"
    damage = [line.split("\t") for line in (where / "damage.txt").read_text().splitlines()]
    clean = {k: v for k, v in os.environ.items() if not k.startswith("GENG_")}
    facts = {"GENG_REFINE_VERDICTS": str(where / "verdicts.txt"), "GENG_OWN_FACTS": str(where), "GENG_REFINE_CHECKED": "1"}
    if damage:
        home = where / "home"
        env = {**clean, "GENG_HOME": str(bench.run.geng_home(home))}
        once(where, command, env)
        for package, text in damage:
            for side in (bench.artifacts(home) / package).glob("*/*.docs"):
                data = side.read_bytes()
                after = data[8 + int.from_bytes(data[:8], "big") :]
                side.write_bytes(len(text.encode()).to_bytes(8, "big") + text.encode() + after)
    (where / "binary").mkdir()
    for mode, colors in MODES.items():
        env = {**clean, **facts, **colors, "GENG_HOME": str(bench.run.geng_home(home))}
        done = once(where, command, env)
        (where / "binary" / f"stdout.{mode}.txt").write_bytes(done.stdout)
        (where / "binary" / f"stderr.{mode}.txt").write_bytes(done.stderr)
        if done.returncode not in (0, 1):
            return f"{where.name}: the binary exited {done.returncode}: {done.stderr[-400:]!r}"
    shutil.copyfile(where / "project" / "geng.toml", where / "binary" / "geng.toml")
    lookup = where / "lookup.json"
    (where / "binary" / "lookup.json").write_bytes(lookup.read_bytes() if lookup.exists() else b"")
    return ""


def once(where: Path, command: dict, env: dict[str, str]) -> subprocess.CompletedProcess:
    project = where / "project"
    shutil.rmtree(bench.inside_work(project / ".geng"), ignore_errors=True)
    (where / "lookup.json").unlink(missing_ok=True)
    shutil.copyfile(where / "geng.toml", project / "geng.toml")
    return subprocess.run(
        bench.capped([str(docs.FORK / "geng")]), cwd=project, env=env,
        input=(json.dumps(command, ensure_ascii=False) + "\n" + (where / "answers.txt").read_text()).encode(), capture_output=True, timeout=900,
    )


# THE DRIVERS


def drive(kind: str, driver: Path, names: list[str], jobs: int) -> None:
    def one(part: int) -> str:
        shard = names[part::jobs]
        cache = WORK / "caches" / kind / str(part)
        shutil.rmtree(bench.inside_work(cache), ignore_errors=True)
        cache.mkdir(parents=True)
        for name in shard:
            shutil.rmtree(bench.inside_work(ITEMS / name / kind), ignore_errors=True)
            (ITEMS / name / kind / "geng-cache").mkdir(parents=True)
        listing = cache / "list.txt"
        listing.write_text("".join(f"{ITEMS / n}\t{kind}\t{cache / 'artifacts'}\n" for n in shard))
        done = subprocess.run(
            bench.capped(bench.driver_cmd(kind, driver)), env={**os.environ, "BUILD_LIST": str(listing), "BUILD_MODE": "package"},
            capture_output=True, text=True,
        )
        return "" if done.returncode == 0 else f"!! the {kind} driver: {(done.stdout + done.stderr)[-2000:]}"

    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        problems = [p for p in pool.map(one, range(jobs)) if p]
    if problems:
        sys.exit("\n".join(problems))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--native", action="store_true")
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--show", type=int, default=20)
    args = parser.parse_args()
    if not args.keep:
        capture(args.jobs)
        items()
        with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
            problems = [p for p in pool.map(answers, sorted(ITEMS.iterdir())) if p]
        if problems:
            sys.exit("\n".join(problems))
    names = sorted(p.name for p in ITEMS.iterdir())
    failed = False
    drivers = bench.build(args.native)
    # at once, since each has directories of its own
    with concurrent.futures.ThreadPoolExecutor(len(drivers)) as pool:
        list(pool.map(lambda kind: drive(kind, drivers[kind], names, max(1, args.jobs // len(drivers))), drivers))
    for kind in drivers:
        differ, counts = [], Counter()
        for name in names:
            where = ITEMS / name
            wrong = [f.name for f in sorted((where / "binary").iterdir()) if not (where / kind / f.name).exists() or f.read_bytes() != (where / kind / f.name).read_bytes()]
            if wrong:
                differ.append(f"{name}: {', '.join(wrong)}")
            what = KINDS[json.loads((where / "command.json").read_text())["command"]]
            counts[f"{what} {'refused' if (where / 'binary' / 'stderr.plain.txt').read_bytes() else 'answered'}"] += 1
        print(f"{kind}: {len(names) - len(differ)} of {len(names)} commands print and leave what the binary does: " + ", ".join(f"{n} {k}" for k, n in sorted(counts.items())))
        for line in differ[: args.show]:
            print(f"   {line}")
        failed = failed or bool(differ)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
