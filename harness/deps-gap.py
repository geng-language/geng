#!/usr/bin/env python3
"""Measure how far `keepDeps` moves a definition's dependency set.

`Generate.FromCore.keepDeps` unions the dependencies of the node it replaces
into the ones the Core body reaches, because a `main` of type `Program` has a
generated flags decoder hanging off its definition node and Core does not carry
the decoder. The union is a superset, so a passing corpus proves that the Core
path emits *enough* and says nothing about whether it emits exactly what Core
reaches — a dependency the Core walk failed to find would be supplied by the old
node and nothing would go wrong.

This asks the compiler for the difference instead (`GENG_DEPS_GAP`), over every
corpus accept case, and reports it. `docs/m1a-js-on-core.md` §J10.

    ./harness/deps-gap.py                # every case, one line each, then a summary
    ./harness/deps-gap.py -f record      # only cases whose id contains this
    ./harness/deps-gap.py --detail       # every differing definition, by name
    ./harness/deps-gap.py --gren-bin PATH

The number that matters is in the summary: how many definitions differ, and
whether every one of them is a root's `main`. If it is, the union is doing
exactly the job its comment claims and nothing else, and `keepDeps` can be
narrowed to the case that needs it.
"""

from __future__ import annotations

import argparse
import collections
import importlib.util
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WORK = REPO / ".harness-work" / "deps-gap"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class Report:
    """One `GENG_DEPS_GAP` file, parsed.

    The format is `Generate.FromCore.renderGap`: counted summary lines first,
    then one block per differing definition.
    """

    def __init__(self, text: str) -> None:
        self.definitions = 0
        self.replaced: dict[str, int] = {}
        self.diffs: dict[str, dict[str, list[tuple[str, str]]]] = {}
        section = None
        current = None
        for line in text.splitlines():
            if not line:
                continue
            if not line.startswith(" "):
                head, _, rest = line.partition(" ")
                if head == "definitions":
                    self.definitions = int(rest)
                    section = "replaced"
                elif head in ("differing", "only-old-by-kind", "only-core-by-kind"):
                    section = head
                else:
                    # "<global> was <kind>": the kind is the node Core replaced.
                    name, _, was = line.partition(" was ")
                    current = {"only-old": [], "only-core": [], "was": was.strip()}
                    self.diffs[name] = current
                    section = "diff"
                continue
            body = line.strip()
            if section == "replaced" and body.startswith("replaced "):
                _, kind, count = body.split()
                self.replaced[kind] = int(count)
            elif section == "diff" and current is not None:
                which, kind, name = body.split()
                current[which].append((kind, name))

    @property
    def differing(self) -> int:
        return len(self.diffs)

    def widened(self) -> dict[str, list[tuple[str, str]]]:
        """The definitions the union actually adds something to."""
        return {name: d["only-old"] for name, d in self.diffs.items() if d["only-old"]}

    def core_only(self) -> dict[str, list[tuple[str, str]]]:
        return {name: d["only-core"] for name, d in self.diffs.items() if d["only-core"]}

    def was(self, definition: str) -> str:
        """The kind of node Core replaced for this definition."""
        return self.diffs[definition]["was"]


def is_main(definition: str) -> bool:
    """A root's `main`, which is the one node `Optimize.Module` widens by design."""
    return definition.rsplit(".", 1)[-1] == "main"


# What the old pipeline records and the Core path does not, with the reason each
# one is not a hole. §J10 works each of them out; anything not on this list is
# reported as unexplained, which is what makes this a check rather than a
# printout.
EXPLAINED = {
    "gren-lang/kernel:Array.$": (
        "an array literal is a JavaScript array literal and names nothing from "
        "the kernel Array module; `Optimize.Expression` registers it anyway"
    ),
    "gren-lang/core:Basics.True": (
        "both paths compile a boolean to a JavaScript literal, so neither "
        "refers to the enum node `Optimize.Module` made for it"
    ),
    "gren-lang/core:Basics.False": (
        "both paths compile a boolean to a JavaScript literal, so neither "
        "refers to the enum node `Optimize.Module` made for it"
    ),
}


def unexplained(definition: str, dependency: str, was: str) -> bool:
    """Is this added dependency one nobody has accounted for?

    Three things are accounted for. `main`, because `Optimize.Module` hangs the
    flags decoder (or the static-`main` kernel module) off that node and Core
    does not carry it — the one thing `keepDeps` still exists for. A cycle
    member, because the old pipeline records the whole group's dependencies on
    every member of it and Core defines each member on its own, so a member is
    widened by its siblings'. And the names in `EXPLAINED`.
    """
    if is_main(definition) or was == "link" or dependency in EXPLAINED:
        return False
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-f", "--filter", help="only cases whose id contains this")
    ap.add_argument("--detail", action="store_true", help="name every differing definition")
    ap.add_argument("--gren-bin", help="backend binary to use instead of the fork's")
    args = ap.parse_args()

    harness = load("harness_run", HERE / "run.py")
    golden = load("harness_core_golden", HERE / "core-golden.py")
    golden.WORK = WORK

    why = harness.TARGETS["geng-hs"].available()
    if why and not args.gren_bin:
        print(f"geng-hs is unavailable: {why}", file=sys.stderr)
        return 2

    items = [i for i in golden.collect(harness) if i.kind == "accept"]
    if args.filter:
        items = [i for i in items if args.filter in i.id]
    if not items:
        print("no cases selected", file=sys.stderr)
        return 2

    runner = golden.Runner(harness, args.gren_bin, 0)

    widened_kinds: collections.Counter[str] = collections.Counter()
    core_only_kinds: collections.Counter[str] = collections.Counter()
    widened_defs: set[str] = set()
    core_only_defs: set[str] = set()
    added: collections.Counter[str] = collections.Counter()
    main_added: set[str] = set()
    surprises: set[tuple[str, str]] = set()
    cycles = 0
    definitions = 0
    failures = 0

    with tempfile.TemporaryDirectory() as tmp:
        for n, item in enumerate(items):
            out = Path(tmp) / f"gap{n}.txt"
            runner.stage(item)
            wrapper = runner.dir / "src" / "Harness"
            wrapper.mkdir(parents=True, exist_ok=True)
            (wrapper / "Runner.gren").write_text(harness.JS_RUNNER)
            runner.env["GENG_DEPS_GAP"] = str(out)
            try:
                runner.run("Harness.Runner", None, output="app")
            except RuntimeError as err:
                failures += 1
                print(f"[ FAIL ] {item.id}\n{err}")
                continue

            report = Report(out.read_text())
            definitions = max(definitions, report.definitions)
            widened = report.widened()
            core_only = report.core_only()
            widened_defs.update(widened)
            core_only_defs.update(core_only)
            for definition, names in widened.items():
                widened_kinds.update(kind for kind, _ in names)
                was = report.was(definition)
                for _, dep in names:
                    if is_main(definition):
                        main_added.add(dep)
                    elif was == "link":
                        cycles += 1
                        continue
                    elif unexplained(definition, dep, was):
                        surprises.add((definition, dep))
                    added[dep] += 1
            for names in core_only.values():
                core_only_kinds.update(kind for kind, _ in names)

            odd = {
                d
                for d, names in widened.items()
                for _, dep in names
                if unexplained(d, dep, report.was(d))
            }
            note = "" if not odd else f"  !! {len(odd)} unexplained"
            print(
                f"{item.id:<44} {report.definitions:>5} defs  "
                f"{len(widened):>2} widened  {len(core_only):>2} core-only{note}"
            )
            if args.detail:
                for name, extra in sorted(widened.items()):
                    print(f"    widened   {name}")
                    for kind, dep in extra:
                        print(f"      + {kind} {dep}")
                for name, extra in sorted(core_only.items()):
                    print(f"    core-only {name}")
                    for kind, dep in extra:
                        print(f"      - {kind} {dep}")

    print()
    print(f"cases                  {len(items)} ({failures} failed to compile)")
    print(f"definitions per case    up to {definitions}")
    print(f"definitions widened     {len(widened_defs)} distinct, by what the union adds:")
    odd_deps = {dep for _, dep in surprises}
    for dep, count in sorted(added.items(), key=lambda kv: -kv[1]):
        mark = "*" if dep in odd_deps else " "
        print(f"  {mark} {dep:<40} {count:>4} definitions")
    print(f"  by kind: {dict(widened_kinds)}")
    print(f"  plus {cycles} additions to cycle members, which are their siblings'")
    print(f"definitions core-only   {len(core_only_defs)} distinct")
    print(f"  by kind: {dict(core_only_kinds)}")
    print()
    for dep, why in sorted(EXPLAINED.items()):
        if dep in added:
            print(f"  {dep}: {why}")
    if main_added:
        print(f"  on `main` ({', '.join(sorted(main_added))}): the flags decoder, "
              f"which `Optimize.Module` hangs off the node and Core does not carry")

    print()
    if surprises:
        print(f"UNEXPLAINED: {len(surprises)} additions nobody has accounted for")
        for definition, dep in sorted(surprises)[:20]:
            print(f"  {definition} <- {dep}")
        return 1
    print(
        "Every dependency the union adds is either the `main` node's or one of "
        "the listed over-approximations."
    )
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
