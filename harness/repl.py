#!/usr/bin/env python3
"""The differential harness for the REPL: one session, every target.

`harness/run.py` compares what a *program* prints; this compares what a REPL
session prints, which is a different code path in the same compiler. The REPL
generates a script per entry rather than a program per build — no module
wrapper, no `_Platform_export`, and a value printed by the kernel's untyped
walker instead of a runtime handed a `main` — so nothing in the corpus reaches
it. That walker is the one `inspect` did not replace (`m1b-classes.md` §G45):
the REPL prints an entry of any type, so there is no instance for it to pick.

    ./harness/repl.py                      # every target the machine can run
    ./harness/repl.py -t geng-hs -t geng-hs-nopasses
    ./harness/repl.py -f errors
    ./harness/repl.py --list

There is no `expected.txt` here, and deliberately: a REPL session's output is
mostly the compiler's own reports and prompts, which `DESIGN.md` §8 says are not
the specification. What is compared is targets against each other, against a
reference target that defaults to the pre-fork baseline. A session layout is a
directory under `harness/repl/`:

    harness/repl/<name>/session.repl   the lines fed to the REPL, one per line
    harness/repl/<name>/src/           optional project modules the session imports
    harness/repl/<name>/divergence.txt optional: the transcript of targets that
                                       are known not to match the reference,
                                       in `corpus/**/divergence.txt`'s shape

`:exit` is appended, so a session file does not write it.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from run import (  # noqa: E402
    DIVERGES,
    FAIL,
    PASS,
    SKIP,
    TARGETS,
    diff_text,
    divergence_headers,
    divergence_reason,
    normalize,
    strip_comments,
)

import json  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
SESSIONS = REPO / "harness" / "repl"
WORK = REPO / ".harness-work" / "repl"

# The reference every other target is compared against. The baseline predates
# the fork (`DESIGN.md` §9 item 2), so a difference from it is the fork's.
DEFAULT_REFERENCE = "stock-gren"


@dataclass
class Session:
    name: str
    path: Path

    def lines(self) -> str:
        return (self.path / "session.repl").read_text()

    def stdin(self) -> str:
        # A session file does not write `:exit`, because forgetting it is a
        # three-minute timeout rather than a failed case.
        return self.lines().rstrip("\n") + "\n:exit\n"

    def src(self) -> Path | None:
        d = self.path / "src"
        return d if d.is_dir() else None

    def divergence(self, target: str) -> str | None:
        """The recorded transcript of targets known not to match the reference.

        The same thing `run.py`'s `Case.divergence` is and for the same reason:
        the reference is the pre-fork baseline, and from M1b on the fork means
        to differ from it (`DESIGN.md` §9, `docs/m1b-classes.md` §G10). A
        session had nowhere to say so until `compare` stopped being a value and
        three sessions started printing a different near-name list (§G29.8).

        Its `# targets:` header names the targets it excuses, one file for all
        of them, and a target that is not named is not excused.
        """
        f = self.path / "divergence.txt"
        if not f.exists():
            return None
        text = f.read_text()
        listed = divergence_headers(text).get("targets", "")
        if target not in [t.strip() for t in listed.split(",")]:
            return None
        return text


def load_sessions() -> list[Session]:
    return [
        Session(name=d.name, path=d)
        for d in sorted(SESSIONS.iterdir())
        if d.is_dir() and (d / "session.repl").is_file()
    ]


@dataclass
class Result:
    session: str
    target: str
    status: str
    note: str = ""
    detail: str = ""


def warm(target, work: Path, timeout: int) -> None:
    """Compile once, so the session never sees the download chatter.

    The banner is the compiler reporting on itself, which §8 says is not the
    specification, and it stopped cancelling out between targets when the
    `geng-*` shells took `core` from `vendor/` (`docs/m1b-bracket.md` §E4):
    stock downloads a `gren-lang/core` that a `local:` path does not. This is
    `run.py`'s `Workspace.warm` for the same reason it has one.
    """
    warm_module = work / "src" / f"Warm.{target.extension}"
    warm_module.write_text("module Warm exposing (x)\n\n\nx : Int\nx =\n    0\n")
    try:
        subprocess.run(
            target.compile_cmd("Warm", None),
            cwd=work,
            env=target.repl_env(),
            capture_output=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        pass
    warm_module.unlink()


def transcript(target, session: Session, timeout: int) -> str:
    """The session's output, normalized, or a marker of why there is none."""
    work = WORK / target.name
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    target.write_manifest(work)
    src = work / "src"
    if session.src():
        shutil.copytree(session.src(), src)
        # The session's modules are `.geng` on disk; each target reads its own
        # extension (D301).
        for path in list(src.rglob("*.geng")):
            path.rename(path.with_suffix("." + target.extension))
    else:
        src.mkdir()

    warm(target, work, timeout)

    proc = subprocess.run(
        target.repl_cmd(),
        cwd=work,
        env=target.repl_env(),
        input=session.stdin().encode("utf-8"),
        capture_output=True,
        timeout=timeout,
    )
    out = proc.stdout.decode("utf-8", "replace")
    err = proc.stderr.decode("utf-8", "replace")
    return normalize(out + "\n" + err)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-t", "--target", action="append", help="target(s) to run")
    ap.add_argument("-f", "--filter", help="substring of the session name")
    ap.add_argument(
        "-r",
        "--reference",
        default=DEFAULT_REFERENCE,
        help=f"target every other is compared against (default {DEFAULT_REFERENCE})",
    )
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("-v", "--verbose", action="store_true", help="show every diff")
    ap.add_argument("--list", action="store_true", help="list sessions and exit")
    args = ap.parse_args()

    sessions = load_sessions()
    if args.filter:
        sessions = [s for s in sessions if args.filter in s.name]

    if args.list:
        for s in sessions:
            own = " (+src)" if s.src() else ""
            print(f"{s.name}{own}")
        return 0

    if not sessions:
        print("no sessions matched", file=sys.stderr)
        return 1

    # `repl_ok` leaves out a target whose difference from `geng-hs` a REPL
    # session cannot show — `geng-hs-staged`, whose stages `Generate.repl` does
    # not have. Naming it with `-t` still runs it.
    names = args.target or [n for n, t in TARGETS.items() if t.repl_ok()]
    if args.reference not in names:
        names = [args.reference] + names

    targets = []
    for n in names:
        if n not in TARGETS:
            print(f"unknown target {n!r}", file=sys.stderr)
            return 2
        t = TARGETS[n]
        why = t.available()
        if why:
            if n == args.reference:
                print(f"reference {n!r} is unavailable: {why}", file=sys.stderr)
                return 2
            if args.target:
                print(f"target {n!r} is unavailable: {why}", file=sys.stderr)
                return 2
            print(f"skipping target {n!r}: {why}")
            continue
        targets.append(t)

    if len(targets) < 2:
        print("a differential run needs at least two targets", file=sys.stderr)
        return 2

    results: list[Result] = []
    for session in sessions:
        print(f"\n=== {session.name}")
        want = None
        # Every target works in a directory of its own (`transcript`), so one
        # session's targets run at once; the verdicts are read in target order,
        # the reference first, as a serial run would have printed them.
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(targets)) as ex:
            pending = [ex.submit(transcript, t, session, args.timeout) for t in targets]
        for target, future in zip(targets, pending):
            try:
                got = future.result()
            except subprocess.TimeoutExpired:
                results.append(Result(session.name, target.name, FAIL, "timed out"))
                print(f"  {FAIL} {target.name:24} timed out")
                continue

            if target.name == args.reference:
                want = got
                results.append(Result(session.name, target.name, SKIP, "reference"))
                print(f"  {'--':4} {target.name:24} reference")
                continue

            recorded = session.divergence(target.name)

            if got == want:
                if recorded is not None:
                    results.append(
                        Result(
                            session.name,
                            target.name,
                            FAIL,
                            "matches the reference — drop it from divergence.txt",
                        )
                    )
                    print(
                        f"  {FAIL} {target.name:24} agrees now; the record is stale"
                    )
                    continue
                results.append(Result(session.name, target.name, PASS))
                print(f"  {PASS} {target.name:24}")
            elif recorded is not None and got == normalize(strip_comments(recorded)):
                why = divergence_reason(recorded)
                results.append(Result(session.name, target.name, DIVERGES, why))
                print(f"  {DIVERGES} {target.name:20} {why}")
            else:
                label = args.reference if recorded is None else "divergence.txt"
                base = want if recorded is None else normalize(strip_comments(recorded))
                detail = diff_text(base + "\n", got + "\n", label, target.name)
                note = (
                    "transcript differs from the reference"
                    if recorded is None
                    else "matches neither the reference nor the recorded divergence"
                )
                results.append(Result(session.name, target.name, FAIL, note, detail))
                print(f"  {FAIL} {target.name:24} {note}")
                if args.verbose:
                    print("".join("      " + l for l in detail.splitlines(True)))

    failed = [r for r in results if r.status == FAIL]
    diverged = [r for r in results if r.status == DIVERGES]
    ran = [r for r in results if r.status != SKIP]
    agree = len(ran) - len(failed) - len(diverged)
    print(f"\n{agree}/{len(ran)} comparisons agree, {len(diverged)} known to diverge")
    if failed and not args.verbose:
        print("\nre-run with -v for the diffs")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
