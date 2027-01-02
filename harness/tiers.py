"""Which gates a change needs: the commit tier (harness/README.md, "Three
tiers", Dgmk143).

The whole gate set is about 37 core-hours, a floor of 2 h 20 min on gmktec7's
16 cores however it is scheduled, so a commit cannot wait for it. A commit
runs what its paths can move; the nightly machine runs everything
(the repository geng-nightly), and a release adds the release set.

`select(paths)` reads each changed path against `RULES`, the first rule that
matches it, and gives each job it names with the reasons:

- A **family** is a backend and what holds it. A change inside one backend
  (its code, its runtime, a package's externs for it) runs that family's
  whole set. A change to code every backend reads (the front end, Core and
  its passes, a package's Geng source, the harness's shared code) runs each
  family's main target, with and without `--optimize`, and the Core goldens:
  every platform, not every variant of each. The variants (`geng-c-gc`, the
  `without-*` passes, Node.js 20, ...) are named by the paths they exist for,
  and the nightly run has all of them.
- A **corpus case** runs only itself, on each family's main target, through
  the gates that read every case (`core-golden`, `outputs`, `fmt`).
- Anything no rule names is treated as common code.

A fourth backend is a row in `FAMILIES` and its paths in `RULES`.
"""

from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass, field

# Each family: its main target, and the gates that hold only it. `run:T` and
# `optimize:T` name one target of a split gate.
FAMILIES: dict[str, dict[str, list[str]]] = {
    "js": {"main": ["run:geng-hs", "optimize:geng-hs"], "own": ["browser", "js", "run:geng-hs-node20"]},
    "beam": {"main": ["run:geng-beam", "optimize:geng-beam"], "own": ["beam"]},
    "c": {"main": ["run:geng-c", "optimize:geng-c"], "own": ["native", "embed", "run:geng-c-windows"]},
}

# The targets that hold one Core pass each, or the passes as a set.
PASS_TARGETS = [
    "run:geng-hs-nopasses", "run:geng-hs-spec", "run:geng-hs-mono", "run:geng-hs-arraytr",
    "run:geng-hs-without-foldspec", "run:geng-hs-without-transient", "run:geng-hs-without-arraypop",
    "run:geng-hs-without-inlinematch", "run:geng-hs-without-float", "run:geng-hs-without-floatin",
    "run:geng-hs-without-case", "run:geng-hs-without-inplace",
]  # fmt: skip

# What a word in a rule stands for. A family's name is its whole set; `common`
# is every family's main target and the Core goldens; `all` is the nightly set.
COMMON = [*(j for f in FAMILIES.values() for j in f["main"]), "core-golden", "outputs"]
WORDS: dict[str, list[str]] = {
    **{name: [*f["main"], *f["own"]] for name, f in FAMILIES.items()},
    "common": COMMON,
    "passes": [*COMMON, *PASS_TARGETS],
    # The compiler is a Geng program that builds itself, natively: its own
    # sources, and what it is built through, are held to the bootstrap too.
    "compiler": [*COMMON, "suites", "reports", "stage0", "self"],
}

# (patterns, what they need, why). The first rule a path matches is the one
# read; a pattern's `*` crosses `/`. An empty need is a path no gate reads.
RULES: list[tuple[list[str], list[str], str]] = [
    # What everything is built with: the nightly set.
    (["devbox.json", "devbox.lock", "compiler/devbox.json", "compiler/devbox.lock"], ["all"],
     "the toolchain every gate builds with"),
    # Writing no gate reads.
    (["CLAUDE.md", "README.md", "CHANGELOG.md", "INSTALL.md", "THIRD-PARTY-NOTICES.md", "LICENSE",
      "LICENSES/*", "corpus/README.md", "harness/README.md", "docs/*"], [], "a document no gate reads"),
    (["bench/*", "tools/vim/*", "tools/textmate/*", "tools/check-keywords.py"], [], "no gate reads it"),
    (["harness/pinned.py", "harness/pinned.tsv", "harness/test_pinned.py"], ["suites", "tiers"], "the other repositories' projects the suites build"),
    (["scripts/windows-toolchain.sh"], ["run:geng-c-windows"], "the Windows cross toolchain"),
    (["scripts/*"], [], "a script no gate runs"),
    (["release/*"], ["rehearse"], "what a release writes"),
    # The corpus: a case of accept/ or reject/ is read by `case_of`, before these.
    (["corpus/interop/*"], ["common"], "interop modules the accept cases import"),
    (["corpus/refine/*"], ["refine", "oracle"], "the refinement checker's cases"),
    (["corpus/own/*"], ["own"], "the ownership checker's cases"),
    (["corpus/quad/*"], ["quad"], "the quadratic shapes report's cases"),
    (["corpus/proto/*"], ["proto"], "geng generate protobuf's cases"),
    (["corpus/resolve/*"], ["resolve"], "the resolver's cases"),
    (["corpus/browser/*"], ["browser"], "the browser cases"),
    (["corpus/doc/*", "corpus/docs/*", "corpus/ast/*"], ["docs"], "the documentation cases"),
    # The harness: a gate's own script or data is that gate.
    (["harness/core-golden/*"], ["core-golden"], "the Core goldens"),
    (["harness/simulation/*"], ["simulation"], "the simulation gate's checks"),
    (["harness/wire/*"], ["wire"], "the wire gate's second codec"),
    (["harness/self/*"], ["self"], "the compiler's own proofs list and limits"),
    (["harness/browser-runner/*"], ["browser"], "the browser runner"),
    (["harness/gates.py", "harness/jobsched.py", "harness/jobwrap.py", "harness/tiers.py",
      "harness/test_tiers.py", "harness/test_jobsched.py"], ["tiers"], "the gate runner itself"),
    (["harness/fuzz_data.py", "harness/fuzz_layout.py", "harness/fuzz_promises.py", "harness/fuzz_widths.py", "harness/fuzz_predicates.py", "harness/fuzz_recursion.py", "harness/fuzz_shapes.py", "harness/fuzz_elements.py", "harness/fuzz_mutants.py", "harness/fuzz_programs.py", "harness/fuzz_rewrites.py"], ["fuzz"], "what the fuzz gate makes"),
    ([".githooks/*", "harness/test_fmt_staged.py"], ["fmt"], "the commit hook, which fmt runs"),
    (["harness/run.py"], ["common"], "the corpus runner"),
    # The backends.
    (["internal/c-backend/runtime/*"], ["c", "stage0", "self", "self-faults", "run:geng-c-gc", "run:geng-c-gcc"],
     "the C runtime, the compiler's own too"),
    (["internal/c-backend/*"], ["c", "stage0", "self"], "the C backend, which builds the compiler"),
    (["internal/beam-backend/*"], ["beam", "suites"], "the BEAM backend"),
    (["internal/js-backend/*"], ["js"], "the JavaScript backend"),
    (["internal/core-wire/*", "schema/*"],
     ["compiler", "wire", "run:geng-hs-wire", "run:geng-hs-staged", "cache"],
     "the Core wire format every Geng backend reads"),
    (["internal/refine/*", "internal/sat/*"], ["refine", "oracle", "reports", "suites", "self"], "the refinement checker"),
    (["internal/own/*"], ["own", "reports", "suites", "self"], "the ownership checker"),
    # The compiler.
    (["internal/passes/*"], ["passes", "compiler", "js"], "a Core pass"),
    (["compiler/browse-tests/*"], ["suites"], "geng doc --browse's suites"),
    (["compiler/help/*", "compiler/src/Help/*", "compiler/src/Docs/*", "compiler/browse*",
      "internal/front/src/Geng/Front/Doc*"],
     ["docs", "compiler"], "geng help and the documentation commands"),
    (["internal/front/src/Geng/Front/Parser/*"], ["compiler", "fmt", "fmt-fuzz"],
     "the parser, whose syntax the formatter's fuzzers hold"),
    (["internal/front/*", "internal/solve/*"], ["compiler"], "the front end"),
    (["compiler/simulate/*"], ["simulation", "run:geng-hs-sim"], "the simulator"),
    (["compiler/host-tests/*"], ["native"], "the native host's modules against node's"),
    (["compiler/native/*"], ["compiler", "native"], "the native host"),
    (["compiler/*"], ["compiler"], "the compiler"),
    # The standard packages: a package's externs are its backend's.
    (["std/*.js"], ["js", "suites"], "JavaScript externs"),
    (["std/*.erl"], ["beam", "suites"], "BEAM externs"),
    (["std/*/windows/*"], ["c", "suites"], "Windows externs"),
    (["std/*.c", "std/*.h"], ["c", "suites"], "C externs"),
    (["std/beam/*", "std/*-beam/*"], ["beam", "suites"], "a BEAM package"),
    (["std/node/*", "std/*-node/*", "std/browser/*", "std/web-streams/*"], ["js", "suites"], "a JavaScript package"),
    (["std/os/*", "std/*-os/*"], ["c", "suites"], "a native package"),
    (["std/simulation/*"], ["simulation", "run:geng-hs-sim", "suites"], "the simulation package"),
    (["std/protobuf/*"], ["proto", "suites"], "the protobuf package"),
    (["std/format/*", "tools/format/*"], ["fmt", "suites"], "the formatter"),
    (["std/core/*"], ["compiler", "docs"], "core, which every backend and the compiler compile"),
    (["std/*"], ["common", "suites", "docs"], "a standard package every backend compiles"),
    (["tools/coverage/*"], ["suites"], "the coverage tool"),
]  # fmt: skip

CASE = re.compile(r"^corpus/(accept|reject)/([^/]+)/")


@dataclass
class Selection:
    """The jobs a change needs. `jobs` maps a job to its reasons; `filters`
    maps a job to the cases it is narrowed to, and a job missing from it runs
    whole. `all` says the nightly set is needed."""

    jobs: dict[str, list[str]] = field(default_factory=dict)
    filters: dict[str, set[str]] = field(default_factory=dict)
    whole: set[str] = field(default_factory=set)
    all: list[str] = field(default_factory=list)  # why the nightly set is needed, if it is
    quiet: list[str] = field(default_factory=list)  # paths no gate reads

    def add(self, job: str, why: str, case: str | None = None) -> None:
        self.jobs.setdefault(job, [])
        if why not in self.jobs[job]:
            self.jobs[job].append(why)
        if case is None:
            self.whole.add(job)
            self.filters.pop(job, None)
        elif job not in self.whole:
            self.filters.setdefault(job, set()).add(case)


def rule_for(path: str) -> tuple[list[str], str]:
    for patterns, needs, why in RULES:
        if any(fnmatch.fnmatchcase(path, p) for p in patterns):
            return needs, why
    return ["common"], "no rule names it, so it is read as common code"


def expand(word: str) -> list[str]:
    return WORDS.get(word, [word])


def select(paths: list[str], gate_scripts: dict[str, str] | None = None) -> Selection:
    """The jobs PATHS need. GATE_SCRIPTS maps a gate's script under harness/ to
    the gate, so that a change to `harness/refine.py` is the `refine` gate."""
    sel = Selection()
    scripts = gate_scripts or {}
    for path in paths:
        m = CASE.match(path)
        if m:
            kind, name = m[1], m[2]
            why = f"{path}: the {kind} case {name}"
            for job in COMMON:
                if job.startswith("optimize:") and kind != "accept":
                    continue
                sel.add(job, why, f"{kind}/{name}")
            sel.add("fmt", why, f"{kind}/{name}")
            continue
        if path.startswith("harness/") and path.count("/") == 1 and path[len("harness/"):] in scripts:
            gate = scripts[path[len("harness/"):]]
            sel.add(gate, f"{path}: the {gate} gate's own script")
            continue
        if path.endswith(".geng") and not path.startswith("corpus/"):
            # the whole of `fmt` is the nightly's, and it reads this one too
            sel.add("fmt", f"{path}: its own formatting", path)
        needs, why = rule_for(path)
        if not needs:
            sel.quiet.append(path)
        for word in needs:
            if word == "all":
                sel.all.append(f"{path}: {why}")
                continue
            for job in expand(word):
                sel.add(job, f"{path}: {why}")
    return sel
