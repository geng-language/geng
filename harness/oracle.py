#!/usr/bin/env python3
"""Every question the refinement checker puts to its solver, put to Z3 as well. `docs/m4-refine.md` §RF25, D803.

    ./harness/oracle.py                # every program
    ./harness/oracle.py -f loops -v    # the programs whose name contains "loops", each disagreement shown
    ./harness/oracle.py --keep         # leave each program's queries and Z3 script in the work directory

The checker decides its goals with a procedure written in Geng (D802,
`internal/refine`), and this gate holds that procedure to Z3 over the
questions real Core raises, as `wire.py` holds the Core codec to a second one.
Each program is built with the fork's `geng make` on node with
`GENG_REFINE_QUERIES`, which has the CLI write every question the checker
asked, as SMT-LIB with the verdict it got (`Geng.Refine.Check.renderQueries`).
Every one is then put to one Z3 process, each in its own `push`/`pop`:

  - **proved**: the hypotheses with the goal's negation must be `unsat`;
  - **refuted**: they must be `sat`, and still `sat` with every atom fixed to
    the model's value, so the counterexample an error will show is one;
  - **undecided**: the checker refuses the call, which is safe, so nothing is
    owed; what Z3 says of them is counted.

A disagreement, a Z3 `unknown` on a question the checker decided, or a program
whose build asks nothing fails the gate, except a semver case that has no
refinement in either version, or whose docs alone make it MAJOR.

A question that holds a `Bitwise` call between values is put as bit vectors
(`oracle_bits.py`, `m4-refine-wrap.md` §WR26): the checker answers those with
its bit-blaster, which reads each call exactly, and its `; define` lines say
what each call and product is, so Z3 holds the call's meaning too and not its
range alone. A refutation's model must then be values the program can have.

The programs are every `corpus/refine/` case, the accept and reject cases
with a refinement, and `core`: the accept case built with
`GENG_REFINE_EVERY_MODULE`, which walks every module of the program, so that
the invariant candidates `core`'s loops raise are put to Z3 too (§RF23's D806
measurement asked for that run). A `corpus/refine/` case with a `checks-core`
file is built with `GENG_REFINE_CORE`, as `refine.py` builds it, so its
questions are the ones `core`'s own goals put (§RF27, D845). Each
`corpus/refine/semver/` case is run as `refine.py` runs it, its `geng package
diff` with `GENG_REFINE_QUERIES`, so the questions comparing two versions'
refinements are put to Z3 too (§RF29, D856), and each `corpus/refine/package/`
case's `geng make` in the package, so the questions a package's own goals put
are (§RF30, D859).

Z3 is a development dependency only (D803), from nixpkgs through
`devbox.json`. Builds go to `.harness-work/oracle/<program>/`, with a
`GENG_HOME` of the gate's own, shared by the programs so `core` is built once.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import importlib.util

_spec = importlib.util.spec_from_file_location("refine_gate", Path(__file__).resolve().parent / "refine.py")
refine_gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(refine_gate)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import oracle_bits  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CORPUS = REPO / "corpus"
FORK = REPO / "compiler"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"
WORK = REPO / ".harness-work" / "oracle"

# A Z3 question that takes longer than this is answered `unknown`, which fails
# a decided one. The slowest in the corpus is far under it.
Z3_TIMEOUT_MS = 20000

MANIFEST = """[application]
geng = "0.1.0 <= v"
runtime = "node"
source-directories = ["{src}"]

[dependencies]
"""


@dataclass
class Program:
    name: str
    src: Path
    root: str
    every_module: bool = False
    with_core: bool = False
    semver: bool = False
    package: bool = False


def programs() -> list[Program]:
    found = [
        Program(f"refine/{p.name}", p / "src", "Main", with_core=(p / "checks-core").exists())
        for p in sorted((CORPUS / "refine").iterdir())
        if (p / "src").is_dir()
    ]
    found.append(Program("accept/refinements-checked", CORPUS / "accept" / "refinements-checked" / "src", "Case"))
    found.append(Program("reject/refinement-not-proved", CORPUS / "reject" / "refinement-not-proved" / "src", "Main"))
    found.append(Program("core", CORPUS / "accept" / "refinements-checked" / "src", "Case", every_module=True))
    found += [Program(f"refine/semver/{p.name}", p, "", semver=True) for p in refine_gate.semver_cases()]
    # a package case whose package does not compile (package/does-not-compile,
    # workspaces.md Dnene126) asks the solver nothing
    found += [
        Program(f"refine/package/{p.name}", p, "", package=True)
        for p in refine_gate.package_cases()
        if "Detected problems" not in (p / "expected.txt").read_text().split("\n== ")[0]
    ]
    return found


@dataclass
class Query:
    index: int
    where: str
    kind: str
    verdict: str
    body: list[str]
    model: list[str] = field(default_factory=list)
    defines: list[str] = field(default_factory=list)


HEADER = re.compile(r"^; query (\d+) (\S+) (\S+) (\S+) (proved|refuted|undecided)$")


def parse(text: str) -> list[Query]:
    queries: list[Query] = []
    current: Query | None = None
    in_model = False
    for line in text.splitlines():
        m = HEADER.match(line)
        if m:
            current = Query(int(m[1]), f"{m[2]}.{m[3]}", m[4], m[5], [])
            in_model = False
        elif current is None:
            raise ValueError(f"a line outside a query: {line!r}")
        elif line == "; model":
            in_model = True
        elif line.startswith("; define "):
            current.defines.append(line[len("; define ") :])
        elif line == "; end":
            queries.append(current)
            current = None
        elif in_model:
            current.model.append(line)
        else:
            current.body.append(line)
    if current is not None:
        raise ValueError("the last query has no end")
    # Two files' queries each count from their own start: number them afresh.
    for i, q in enumerate(queries):
        q.index = i
    return queries


def env(work: Path, program: Program, std: Path = REPO / "std") -> dict[str, str]:
    e = dict(os.environ)
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GENG_BIN"] = str(FORK / "geng")
    e["GENG_STD"] = str(std)
    e["GENG_HOME"] = str(WORK / "home")
    e["NO_COLOR"] = "1"
    e["GENG_UNCHECKED_REFINEMENTS"] = "1"
    e["GENG_REFINE_QUERIES"] = str(work / "queries.smt2")
    if program.every_module:
        e["GENG_REFINE_EVERY_MODULE"] = "1"
    if program.with_core:
        e["GENG_REFINE_CORE"] = "1"
    return e


def build(program: Program) -> tuple[str | None, str, float]:
    """The program's queries, or None and why there are none, and the build's seconds."""
    work = WORK / program.name.replace("/", "-")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    if program.semver or program.package:
        started = time.monotonic()
        out = work / "queries.smt2"
        run = refine_gate.semver if program.semver else refine_gate.package
        diff, why = run(program.src, queries=out, root=work)
        seconds = time.monotonic() - started
        if diff is None:
            return None, why, seconds
        # A package case asks in the package's make and in the application's.
        # A checker that ran and asked nothing leaves its file empty.
        parts = [f for f in (out, out.with_name(out.stem + "-app.smt2")) if f.exists() and f.stat().st_size > 0]
        if not parts and program.package and "REFINED TYPE NEEDED" in diff:
            # The application is refused by the type checker before the
            # refinement checker runs (m4-refine-t1.md Dnene68,
            # `package/boundary`): nothing is asked, so Z3 has nothing to
            # agree with. The refine gate holds the refusal itself.
            return "", "refused by the type checker", seconds
        if not parts and program.semver and not any(
            " where " in (program.src / v).read_text() for v in ("old.geng", "new.geng")
        ):
            # Neither version has a refinement, so there is none to compare:
            # the case is about the docs' other parts, a context
            # (`semver/context-renamed`, geng-doc.md §DC11) or a module's
            # targets (`semver/target-gained`, §DC14). The refine gate holds
            # the verdict.
            return "", "neither version has a refinement", seconds
        if not parts and program.semver and "This is a MAJOR change." in diff:
            # The docs alone make it MAJOR: a constructor's contract or a
            # measure's declaration changed (m4-refine-wrap.md §WR93,
            # `semver/contract`, `semver/measure`), so no signature is
            # compared and nothing is asked. The refine gate holds the verdict.
            return "", "the docs alone make it MAJOR", seconds
        if not parts:
            return None, "the diff wrote no queries" if program.semver else "the package's make wrote no queries", seconds
        return "".join(f.read_text() for f in parts), "", seconds
    src = os.path.relpath(program.src, work)
    (work / "geng.toml").write_text(MANIFEST.format(src=src))
    # a case with a `std` of its own is built with it beside the
    # repository's, as the refine gate builds it: only a standard package
    # may write `@trusted` (corpus/refine/trusted, m4-lemmas.md §LM13)
    std = refine_gate.standard_library(program.src.parent, work)
    started = time.monotonic()
    proc = subprocess.run(
        [
            "systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=6G", "-p", "MemorySwapMax=0",
            str(FORK / "app"), "make", program.root, "--output=/dev/null",
        ],
        cwd=work,
        env=env(work, program, std),
        capture_output=True,
        timeout=900,
    )
    seconds = time.monotonic() - started
    if proc.returncode != 0:
        return None, (proc.stdout + proc.stderr).decode("utf-8", "replace"), seconds
    out = work / "queries.smt2"
    if not out.exists():
        return None, "the build wrote no queries", seconds
    return out.read_text(), "", seconds


def script(queries: list[Query]) -> str:
    """One Z3 session: each question in its own scope, a refutation's model in
    one inside it, every answer after an echo naming it."""
    lines = ["(set-option :print-success false)", f"(set-option :timeout {Z3_TIMEOUT_MS})"]
    for q in queries:
        # a `BigInt` has no width to blast at (§WR36): its questions stay
        # linear arithmetic, as the checker's blaster leaves them undecided
        unbounded = any("^BigInt|" in line for line in q.body)
        bits = oracle_bits.Question(q.body, q.defines) if oracle_bits.has_bits(q.defines) and not unbounded else None
        # Z3's incremental solver, which `push` gives, takes `clearLowest`
        # past the timeout after other questions; bit-blasted, 0.07 s
        check = "(check-sat-using (then simplify bit-blast sat))" if bits else "(check-sat)"
        lines.append(f'(echo "q {q.index}")')
        lines.append("(push 1)")
        lines.extend(bits.lines() if bits else q.body)
        lines.append(check)
        if q.verdict == "refuted":
            lines.append(f'(echo "m {q.index}")')
            lines.append("(push 1)")
            lines.extend(bits.model(q.model) if bits else q.model)
            lines.append(check)
            lines.append("(pop 1)")
        lines.append("(pop 1)")
    return "\n".join(lines) + "\n"


def answers(output: str) -> dict[str, str]:
    """Each echo's answer: `q N` the question's, `m N` its model's."""
    found: dict[str, str] = {}
    tag = None
    for line in output.splitlines():
        line = line.strip()
        if line.startswith(("q ", "m ")):
            tag = line
        elif line in ("sat", "unsat", "unknown") and tag is not None:
            found[tag] = line
            tag = None
        elif line:
            raise ValueError(f"Z3 said {line!r}")
    return found


@dataclass
class Result:
    asked: int = 0
    by: dict[str, int] = field(default_factory=dict)
    undecided: dict[str, int] = field(default_factory=dict)
    wrong: list[str] = field(default_factory=list)
    z3_seconds: float = 0.0


def hold(z3: str, queries: list[Query], work: Path) -> Result:
    result = Result(asked=len(queries))
    smt = work / "oracle.smt2"
    try:
        smt.write_text(script(queries))
    except ValueError as e:
        result.wrong.append(f"the questions could not be written for Z3: {e}")
        return result
    started = time.monotonic()
    proc = subprocess.run(
        ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=6G", "-p", "MemorySwapMax=0", z3, str(smt)],
        capture_output=True,
        text=True,
        timeout=1800,
    )
    result.z3_seconds = time.monotonic() - started
    try:
        got = answers(proc.stdout)
    except ValueError as e:
        result.wrong.append(f"Z3 could not read the questions: {e}; {proc.stderr.strip()}")
        return result
    for q in queries:
        key = f"{q.kind} {q.verdict}"
        result.by[key] = result.by.get(key, 0) + 1
        z = got.get(f"q {q.index}")
        name = f"query {q.index} ({q.where}, {q.kind})"
        if z is None:
            result.wrong.append(f"{name}: Z3 gave no answer")
        elif q.verdict == "undecided":
            result.undecided[z] = result.undecided.get(z, 0) + 1
        elif z == "unknown":
            result.wrong.append(f"{name}: the checker says {q.verdict}, Z3 could not decide")
        elif q.verdict == "proved" and z != "unsat":
            result.wrong.append(f"{name}: the checker says proved, Z3 finds a counterexample")
        elif q.verdict == "refuted" and z != "sat":
            result.wrong.append(f"{name}: the checker says refuted, Z3 says it holds")
        elif q.verdict == "refuted" and got.get(f"m {q.index}") != "sat":
            result.wrong.append(f"{name}: the checker's model does not break the goal ({got.get(f'm {q.index}')})")
    return result


def find_z3() -> str | None:
    local = DEVBOX_BIN / "z3"
    if local.exists():
        return str(local)
    return shutil.which("z3")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-f", "--filter", action="append", default=[], help="only programs whose name contains this")
    parser.add_argument("-v", "--verbose", action="store_true", help="print each disagreement and each failed build")
    parser.add_argument("--keep", action="store_true", help="keep the work directories")
    args = parser.parse_args()

    z3 = find_z3()
    if z3 is None:
        print("[ FAIL ] no z3: `devbox install` puts it in .devbox/nix/profile/default/bin (D803)")
        return 1
    version = subprocess.run([z3, "--version"], capture_output=True, text=True).stdout.strip()
    print(f"{version}")

    chosen = programs()
    if args.filter:
        chosen = [p for p in chosen if any(f in p.name for f in args.filter)]
    failed = []
    total = Result()
    for program in chosen:
        work = WORK / program.name.replace("/", "-")
        text, why, build_seconds = build(program)
        if text is None:
            print(f"[ FAIL ] {program.name}: does not build")
            if args.verbose:
                print(why)
            failed.append(program.name)
            continue
        if text == "" and why:
            print(f"[  ok  ] {program.name}: asks nothing, {why}")
            continue
        queries = parse(text)
        if not queries:
            print(f"[ FAIL ] {program.name}: the checker asked nothing")
            failed.append(program.name)
            continue
        result = hold(z3, queries, work)
        undecided = sum(result.undecided.values())
        decided = result.asked - undecided
        shown = f"{result.asked} questions, {decided} decided, Z3 agrees on {decided - len(result.wrong)}"
        if undecided:
            shown += f"; {undecided} undecided (Z3: " + ", ".join(f"{v} {k}" for k, v in sorted(result.undecided.items())) + ")"
        shown += f"; build {build_seconds:.1f} s, Z3 {result.z3_seconds:.2f} s"
        if result.wrong:
            print(f"[ FAIL ] {program.name}: {shown}")
            for w in result.wrong if args.verbose else result.wrong[:5]:
                print(f"         {w}")
            failed.append(program.name)
        else:
            print(f"[  ok  ] {program.name}: {shown}")
        if args.verbose:
            for key, n in sorted(result.by.items()):
                print(f"         {n:6} {key}")
        total.asked += result.asked
        for key, n in result.by.items():
            total.by[key] = total.by.get(key, 0) + n
        if not args.keep:
            shutil.rmtree(work, ignore_errors=True)
    print()
    for key, n in sorted(total.by.items()):
        print(f"  {n:6} {key}")
    print(f"\n{len(chosen) - len(failed)}/{len(chosen)} programs pass, {total.asked} questions")
    if failed:
        print("failed: " + " ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
