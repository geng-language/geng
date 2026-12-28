"""The warning policy: what counts as a warning in a build or a run, for every
harness and for the release gate (`docs/m4-test-gaps.md` §TG3 P4, §TG6.4).

A warning is a finding, never noise. Geng's compiler gives none
(`no-compiler-warnings`). So a warning in a build's output is a defect in what
Geng emitted or in the backend, and one in a run's is a defect in what the
program does to its runtime:

- **A build**: a line with `Warning: ` or `warning: `. `erlc` writes the
  first, the C compiler (clang, gcc) the second, and the backend neither.
- **A run**: a line of standard error that starts `(node:PID) `, which is how
  Node.js writes every process warning (deprecations, experimental features,
  `MaxListenersExceededWarning`).

`run.py`, `suites.py` and `release/session.sh` apply these, and `run.py`
refuses to start if `session.sh`'s copy of the three patterns is not this one:
`session.sh` runs inside the release images with nothing else of this tree.

A warning in `ALLOWED` is not a finding: an engine gives it for a reason of
its own, and Gilbert accepts it there (§TG6.9). It is one pattern, so
that `session.sh` can hold the same, and the release notes say a program
gives each one:

- Node.js 20.0 to 20.19.2 and 22.0 to 22.12 call Ed25519 experimental the
  first time a program uses it, from `crypto`'s Ed25519 functions. Later
  releases do not.

A case of `run.py` may record what it is known to give: `erlc-warnings` for
`geng-beam`'s build, and a run's lines in `stderr` or `stderr-js`. A warning
that is recorded is the case's to explain; one that is not fails it.
"""

import re
from pathlib import Path

# Extended regular expressions, which Python's `re` and `grep -E` read alike.
BUILD = r"[Ww]arning: "
RUN = r"^\(node:[0-9]+\) "
ALLOWED = r"^\(node:[0-9]+\) ExperimentalWarning: The Ed25519 Web Crypto API algorithm is an experimental feature"

SESSION = Path(__file__).resolve().parent.parent / "release" / "session.sh"


def in_build(text: str) -> list[str]:
    """The lines of a build's output that are warnings."""
    return [line.strip() for line in text.splitlines() if re.search(BUILD, line)]


def in_run(stderr: str) -> list[str]:
    """The lines of a run's standard error that are Node.js's warnings, but
    those `ALLOWED`."""
    return [line.strip() for line in stderr.splitlines() if re.search(RUN, line) and not re.search(ALLOWED, line)]


def session_differs() -> str | None:
    """None when `release/session.sh` holds the same two patterns, or what
    differs. Its lines are `WARN_BUILD='...'`, `WARN_RUN='...'` and
    `WARN_ALLOWED='...'`."""
    text = SESSION.read_text()
    found = {}
    for name in ("WARN_BUILD", "WARN_RUN", "WARN_ALLOWED"):
        m = re.search(rf"^{name}='([^']*)'$", text, re.M)
        found[name] = m.group(1) if m else None
    want = {"WARN_BUILD": BUILD, "WARN_RUN": RUN, "WARN_ALLOWED": ALLOWED}
    wrong = [f"{name} is {found[name]!r}, harness/warning_policy.py's is {want[name]!r}" for name in want if found[name] != want[name]]
    return "release/session.sh: " + "; ".join(wrong) if wrong else None


if __name__ == "__main__":
    import sys

    differs = session_differs()
    print(differs or "release/session.sh holds harness/warning_policy.py's patterns")
    sys.exit(1 if differs else 0)
