#!/usr/bin/env python3
"""Build every ported package's own test suite with the fork and hold it to its count.

    ./harness/suites.py                  # every suite, three at a time
    ./harness/suites.py -s core -s toml-conformance
    ./harness/suites.py -j 1 -v          # one at a time, printing each run's output

A library's own suite is its check, and none of them is a corpus case
(`m1b-test.md` §TS5). What this gate adds is that they are run at all: `core`'s
suite had not built since D131 and nothing said so (`open-items.md`), which is
the failure a suite nobody runs has. Each suite is built from this tree, or, for
a package with a repository of its own, from the commit `pinned.tsv` names
(§TS12), run on node, and must report exactly the
count recorded here, with nothing failing, so a suite that loses tests is
noticed as surely as one that fails them. The counts and where they came from
are `m1b-test.md` §TS6.1 and §TS7.

Builds go to `.harness-work/suites/`, so a checkout's own `app` is never
overwritten. Each project's cache is its own, and the dependencies' artifacts
in `~/.cache/geng` are written by rename (D101), so suites in different
projects build at the same time; two modules of one project are built one after
the other.

Each program is also held to what the specializer gave up on in it
(`m1b-classes.md` §G54.6, D356). The fork writes the reachable bindings that
still carry a witness node to `GENG_SPECIALIZE_REPORT`, and the list must be
exactly the one recorded here, so a pass that newly gives up on a site is as
visible as a suite that loses a test, and one that stops giving up asks for the
record to be brought down. Every list is empty since D357 (§G55), which
specializes a constrained definition local to a `let`, the one reason any suite
had a name on it; a program built first for a suite to run must have none too.
The corpus is held to the same thing by `run.py`'s `geng-hs-spec`, which
refuses such a program outright.

A suite marked `beam` is also built for the BEAM and run there, as
`NAME-beam`, held to the same count (`m2-beam-toptier.md` D459). Its project is
derived into `.harness-work/suites/NAME-beam/`: the suite's manifest with
`runtime` and `target` `beam`, `node` and `test-runner-node` dropped for `beam`
and `test-runner-beam`, and `harness/beam-runner/` added to its source
directories, whose `Test.Runner.Node` hands the suite to `Test.Runner.Beam`, so
the suite's own `main` builds unchanged. A `beam` build reads every module of
its project, where a node build reads only what `main` imports (D414's callback
modules and D436's trees are found that way), so a suite with a module that
does not parse names it in `beam_skip` and its sources are copied without it.
A `beam` build that `erlc` warns about fails: the emitter turns off the
warnings it means to, so one it did not is a defect in what Geng emits (§TT37).
Each run is in a `systemd-run` scope capped at 4 GB, since a BEAM process that
recurses without end grows until the machine has no memory (§TT30.2). A
`NAME-beam` run is not held to a specializer report: a `beam` build is linked by
the Geng backend, which writes none, and the passes that specialize are the
same Core passes the suite's node run already holds to its record.

A suite marked `native` is also built as a native executable and run as
`NAME-native`, held to the same count (`m3-closeout.md` D759, §CL13): its
project is derived the same way with runtime `os`, `os` and `test-runner-os`
for `node` and `test-runner-node`, and `harness/os-runner/` handing the suite
to `Test.Runner.Os`. It is compiled as `run.py`'s `geng-c` compiles the corpus,
clang under UBSan with every warning an error and `GENG_MONO_STRICT=1`, run in
the same 4 GB scope, and not held to a specializer report, which a native
build does not write either.

`toml-conformance` runs toml-test v2.2.0 against `toml`'s two interfaces.
Its binary is `std/toml/toml-test/.bin/toml-test`, which
`toml-test/conformance.sh` installs with `go install` the first time, under
that directory's own devbox, which has Go (`devbox run test` there); the gate
fails, saying so, when it is not there.

A `compile` suite is an application's programs, built and not run (§TS12): the
Story Point Saloon's page and its BEAM server, and Oh No! Type!'s game. What a
JavaScript build writes must be something node reads.
"""

from __future__ import annotations

import argparse
import json
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import pinned
import warning_policy

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
FORK = REPO / "compiler"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"
WORK = REPO / ".harness-work" / "suites"
# `--optimize`'s set adds the flag to every build (Dgmk142), into a work
# directory of its own.
OPTIMIZE: list[str] = []
# The kinds a `make` builds and a count holds, which `--optimize`'s set takes.
OPTIMIZABLE = ("test-runner-node", "beam", "native", "unit-node", "unit-node-native", "compile")
TOML_TEST = REPO / "std" / "toml" / "toml-test" / ".bin" / "toml-test"


@dataclass
class Run:
    """One module of a project, built and run, and what it must report."""

    module: str
    expected: dict[str, int]
    args: list[str] = field(default_factory=list)
    # Where the build goes, relative to the project, when a `node-test` script
    # runs the program from there; otherwise `.harness-work/suites/`.
    output: str | None = None
    # The `node --test` script a `node-test` run runs.
    script: str | None = None
    # The reachable bindings the specializer leaves a witness node in, as
    # `GENG_SPECIALIZE_REPORT` writes them (§G54.6).
    unspecialized: list[str] = field(default_factory=list)
    # For a `geng-test` run with `--list`: the names it must write, in order,
    # and nothing else, where `expected` is empty.
    listed: list[str] | None = None


@dataclass
class Suite:
    name: str
    project: str
    runs: list[Run]
    kind: str = "test-runner-node"
    # Other programs to build first, each (project, module, output) relative to
    # the repository, for a suite that runs them as child processes.
    prebuild: list[tuple[str, str, str]] = field(default_factory=list)
    # Also built for the BEAM and run there as NAME-beam (D459).
    beam: bool = False
    # Also built as a native executable and run as NAME-native (D759).
    native: bool = False
    # Source files a `beam` build must not see: they do not parse, and only a
    # node build, which reads what `main` imports, never meets them.
    beam_skip: list[str] = field(default_factory=list)
    # A `beam` derivation of only the modules its runs reach by imports, as a
    # native build reads them, for a suite whose directories hold node-only
    # modules nothing it runs imports (m4-test-gaps.md §TG6.18, Dgmk142).
    beam_reachable: bool = False
    # Built with `--optimize` too, in `--optimize`'s set (Dgmk142); `test`'s
    # suite calls `Debug`, which `--optimize` refuses.
    optimize: bool = True
    # A suite outside this repository, under `$GENG_PURITTY` (default
    # ~/prj/puritty): skipped, saying so, where it is not checked out.
    outside: bool = False
    # The projects of `pinned.tsv` it reads, fetched before anything is built.
    pinned: list[str] = field(default_factory=list)
    # For a `compile` suite: a command run first in the project, and the
    # Erlang libraries compiled into the project's directory of that name.
    first: list[str] = field(default_factory=list)
    erlang: tuple[str, list[str]] | None = None
    # Lines a `geng-test` run's output must have, each before the first result.
    announced: list[str] = field(default_factory=list)
    # Text a `geng-test` run's output must have anywhere.
    said: list[str] = field(default_factory=list)


def pin(name: str, project: str) -> str:
    """A project of a repository `pinned.tsv` names."""
    return str((pinned.where(name) / project).relative_to(REPO))


# A `test` runner, on any platform, ends with "OK — N passed" or "FAILED — N
# passed, N failed, N errored" (releasing.md §RL17), an error counted as a
# failure; toml-test with a line per kind; `node --test` with "# pass N" and
# "# fail N".
SUITES = [
    # 806 since 2026-09-24: `Dict.update` in one descent brought a test that
    # runs it over many keys against `get` with `set` and `remove`
    # (m2-beam-toptier.md §TT15.2). 851 since 2026-10-12: core 7.6.0's three
    # `Bytes.toHexString` tests and its `indices` that does not overlap (§SW39).
    # 863 since 2026-10-14: D720's `String.Parser.many` and `Result.sequenceMap`
    # (m3-pushlast.md §PL22). 897 since 2026-10-16: D752's insert and remove at
    # either end, diff in both orders and == of two sizes, startsWith and
    # endsWith at their edges, and inspect of nested constructors (m3-cost.md).
    # 908 since: D753's Array.Builder set, get and length. 910 since
    # 2026-10-19: core 7.6.1's chompUntil and chompUntilEndOr after a token,
    # core#175 (scripts/upstream-seen.tsv, 3fe20b3). 915 since 2026-10-24:
    # D903's older builders, which read what they held (m4-puritty.md §VA10).
    # 929 since: D904's setMany, fill and copyWithin with a fuzz of every
    # version of a chain of writes, and D905's initialize, repeat, flatten and
    # Bytes.fromCodePoints against what they were (§VA11). 948 since: D906's
    # Unicode.Grapheme, its walk over each rule that reads what came before and
    # across a printable ASCII character, and a walk carried from one piece of
    # a text to the next against String.graphemes (§VA13). 961 since: D913's
    # Array.Builder update, swap and moveWithin, and the three in the fuzz of
    # every version of a chain of writes (m4-unique.md §UQ14). 971 since:
    # D931's Builder.slice and Builder.copy, and the two in the same fuzz
    # (m4-own.md §OW13). 981 since: D991's Builder.rotate, which the same
    # fuzz also writes with (m4-puritty.md §VA20). 991 since: D996's
    # Builder.appendSlice, also in the same fuzz (§VA24). 992 since: D1015's
    # rotate of 8-byte items by one either way, held in a word (§VA36). 995
    # since: D1018's Bytes.fromUInt8s, against Bytes.Encode one byte at a time,
    # of a builder's array and a slice of one, and at its edges (§VA48). 1000
    # since: D1025's Builder.repeat, written into, pushed onto, of 0 and of a
    # negative count, and past a hint's cap against Array.repeat (§VA58).
    # 1009 since: D1031's Bytes.Owned, nine held to Bytes and Array: made from
    # a builder pushed onto and from one an array made, read, a range pushed
    # onto a builder, shortened, empty, and copied out (m4-owned-pages.md §OP13).
    # 1021 since 2026-11-13: Array.findIndex, none, the last and the first of
    # many, at each of the four sizes (m4-refine-t1.md TO22). 1054 since
    # 2026-11-23: `Test.Contracts`, the 50 refined `@prim`/`@externPure`
    # signatures core trusts, each called through the public function that
    # reaches it at the ends of what it asks, and its promise held to what it
    # answers (review-2026-11-21 §8.4, m4-refine-wrap.md §WR77). 1055 since
    # 2026-12-03: the 51st, primEnd's, through popFirst and popLast
    # (stdlib-refinements.md §SR7). 1056 since 2026-12-04: the 52nd,
    # Builder's primSlice's length, through slice and copy (§SR13).
    # 1058 since Dgmk96 (releasing.md §RL22.19): Unicode.Grapheme is core's
    # own, so its 19 tests are 18 through String.graphemes, and Geng's 3.
    # 1060 since Dgmk108 (unicode.md U3): Unicode 18.0.0's GB9c, a linker
    # with no consonant before it, and a linker that is not an Extend.
    # 1062 since Dgmk149 (m4-lemmas.md §LM55): the lengths of flatten and
    # slice, which their refinements promise.
    Suite("core", "std/core/tests", [Run("Main", {"passed": 1063, "failed": 0})], beam=True, native=True),
    Suite(
        "test",
        "std/test/tests",
        [
            # 393 since 2026-10-16: D755's Test.Scaling.expect (m3-cost.md §CO13).
            # 394 since 2026-10-17: a test reaching Debug.todo is a failure,
            # beside the one running out of stack (m3-closeout.md D764).
            # 397 since 2026-10-20: Fuzz.frequency over weights that sum past
            # the largest Int, three tests (m4-refine.md §RF15).
            # 428 since 2026-12-05 (releasing.md §RL17, Dnene111): elm-test's
            # runner went, and with it 26 tests of what it did (describe's and
            # test's names, only, skip, todo, its seeds) and SeedTestsMain's
            # one; the engine's 371 are kept, and 57 are of the runner that
            # replaced it, gren-unit-node's 35 and 22 of groups, names, crashes,
            # seeds, deadlines and arguments.
            Run("TestsMain", {"passed": 428, "failed": 0}),
        ],
        beam=True,
        native=True,
        # Elm's syntax, which its Tests.geng leaves out: "intentionally uncaught
        # failing tests".
        beam_skip=["src/PerformanceRegressionTests.geng"],
        optimize=False,
    ),
    # 428 since 2026-10-06: a literal keeps its text (D602, m1a-fmt.md §F22),
    # which three tests pin for a char, a string and a multi-line string, and a
    # raw line break is refused in a char as in a string, which a fourth does.
    # 436 the same day: a direction control written as itself is refused in a
    # string, a multi-line string, a char and two kinds of comment, and its
    # escape, a right-to-left mark and Hebrew letters are not (D604).
    # 437 since 2026-10-08: `host` is a platform, compatible with `common` and
    # not with `node` (D621, m3-embed.md §EM15).
    # 443 since 2026-10-12: a declaration, and an attribute above one, start at
    # column 1, which four of upstream 4d2d37f's tests pin, and two more for
    # an attribute (D681, m3-sweep.md §SW38).
    # 452 the same day: an import starts at column 1 and a definition in its
    # annotation's column, which seven tests pin, upstream 4d2d37f's fifth
    # among them, with two beside them that still parse (D685, §SW39).
    # 469 since 2026-10-16: upstream's parser fixes of 10-09 to 10-15 are
    # carried, each with its tests, and a type's arguments are terms, a
    # body is to the right of its definition and a function's arguments take
    # no bare `as` (D738, m3-sweep.md §SW42).
    # 470 since 2026-10-20: SemanticVersion.fromString refuses a part that is
    # not a number (m4-refine.md §RF15).
    # 475 since 2026-10-22: upstream 7e7211b's five module names, each refused
    # under D171 (D862, m4-refine.md §RF31.4).
    # 482 since 2026-10-25: `moved` before a name, alone, with a predicate and
    # `(moved : Int)` as a name, and `@affine` on a custom type, not on one,
    # and refused on an alias and a value (D942, D944, m4-own.md §OW21).
    # 484 since 2026-11-07: a record field's predicate after its type, and one
    # on each field of an extensible record (Dnene15, m4-refine-t1.md TO8).
    # 486 since 2026-11-07: `moved` is `taken` (Dnene18), its three tests
    # say `taken`, and two more: `moved` before a name is refused, and
    # `(moved : Int)` is still a name (m4-own.md §OW38).
    # 491 since 2026-11-08: `@measure` on an annotated value, refused without
    # an annotation and on a custom type, and a bare name applied to a name
    # in a predicate a call, a name before an operator still a name
    # (m4-refine-t1.md TO14). 498 since 2026-11-13: `meant` in a branch's
    # body and a parenthesized default, a qualified reason, comments around
    # it, and `meant` no longer a name (TO23). 502 since: a variant's doc
    # comment, on the first variant and a later one, on its own line and
    # beside the separator, beside a variant without one (TO24). 508 since
    # 2026-11-15: `@candidate` on an annotated value, refused without an
    # annotation and on a custom type (m4-refine-wrap.md §WR11), a remainder
    # of two operands in a predicate (§WR5), `Bitwise`'s methods in one, and
    # a field's predicate ending at the comma after a shift (§WR12). 510
    # since §WR27: `Bitwise.popCount` of a remainder's operand, and of a
    # measure unparenthesized refused. 511 since §WR37: `^` in a predicate.
    # 514 since §WR43: `BigInt`'s functions in one. 515 since §WR47: a
    # container's `member` in a callback's predicate. 516 since §WR52:
    # `BigInt`'s `abs`, `min` and `max` in one. 518 since review-2026-11-21
    # T4: `a-b` is subtraction and `a -b` a negated argument. 525 since
    # releasing.md §RL13.2: a range with no upper bound (`0.1.0 <= v`),
    # bounds out of order refused, and `intersect` taking the higher lower
    # bound whichever range ends later. 536 since releasing.md §RL15.5: a
    # standard package's bare name accepted, six malformed or reserved bare
    # names refused, and `isStandard`. 541 since m1a-fmt.md §F24: where a
    # constraint context's `)` is recorded, on one row, after a comment,
    # around one constraint, and not at all without parentheses or a context.
    # 542 since §F24 too: a lambda ends where its body does. 546 since
    # geng-doc.md Dnene128: a class method's doc comment, read above it, and
    # refused beside its name or above a name out of the methods' column.
    # 547 since syntax.md Dnene139: a pattern reads a negative number, and a
    # minus sign with a space after it is no pattern. Four tests changed with
    # it: three had an operator at a row's start, which since the Haskell
    # parser's indent check (D86) ends the expression, so they indent it.
    # "operators over multiple lines without indent" now holds that ending.
    # 549 since releasing.md §RL22.18: Runtime.built is every runtime isBuilt
    # says yes to, linux and windows included, and builtNames says so.
    # 552 since releasing.md Dnene176: a name may hold ~, a host may not, and
    # escapePath gives ~ as _t. 555 since m4-lemmas.md §LM13: `@trusted` on an
    # annotated value, refused without an annotation and on a custom type.
    # 559 since m4-lemmas.md §LM20: `@lemma` on an annotated value, with no
    # name on its answer, then `@trusted`, and refused before another
    # attribute and on a custom type. 561 since §LM24: a measure's call of
    # several arguments in a predicate, and one that ends before a `-`. 562
    # since §LM29: another module's, qualified. 570 since §LM47:
    # `@proofBudget(n)` on an annotated value, then `@lemma`, then
    # `@candidate`, and refused as a fraction, with no number, without an
    # annotation, before `@measure` and on a custom type.
    Suite(
        "compiler",
        "std/compiler/tests",
        [Run("Main", {"passed": 570, "failed": 0})],
        beam=True,
        native=True,
    ),
    Suite(
        "cli",
        "compiler/cli-tests",
        # 76 since 2026-12-04: a command under a prefix names the prefix in its
        # help's usage line (geng-doc.md §DC12). The fork's own since
        # releasing.md Dnene118 moved Cli.* out of compiler-node, whose tests
        # they were. 78 since Dgmk72: -h is --help, before a command, after
        # one and after a prefix, and not after --. 80 since Dgmk76: a line of
        # words counts the space before each word, and an unbroken line is never
        # split (ffi.md §F9.8). 24 since releasing.md §RL22.23: Cli.Parser is
        # gone, geng's command line is argparse's, and its tests are argparse's
        # suite; what is left is Cli.PrettyPrinter's. 30 since m4-windows.md
        # §WN33: Cli.FileNames, a path taken apart with either separator. 40 since its
        # §WN34: Cli.SourceMaps.
        [Run("Main", {"passed": 40, "failed": 0})],
        beam=True,
        native=True,
        beam_reachable=True,
    ),
    # 5 since releasing.md Dnene118 deleted FileSystem.Lock and its six
    # tests: geng.toml found and parsed. 6 since Dgmk73: a [sources] key
    # with no / in it is told how a package from elsewhere is named.
    Suite(
        "compiler-node-cli",
        "std/compiler-node/integration-tests",
        [Run("Main", {"passed": 6, "failed": 0}, output="bin/app", script="test/commands.mjs")],
        kind="node-test",
    ),
    # 122 since 2026-12-08: Dnene133's `Url.Protocol.Other` (ftp, ws, file,
    # git+ssh, an upper-case HTTP, four refused schemes, two round trips),
    # where one test had refused ftp; and Dnene134's encoded and decoded
    # segments (three built, four parsed) (gren-open-issues.md §GI12).
    Suite("url", "std/url/tests", [Run("Main", {"passed": 122, "failed": 0})], beam=True, native=True),
    # 42 since m4-refine-wrap.md §WR10: §WR9's atoms, and the report as JSON.
    # 55 since §WR12: `Bitwise` by a constant against `Bitwise` itself.
    # 60 since §WR14: `popCount` of a constant, of a value left to a call
    # atom, and that atom's bounds sound and refusing what it cannot answer.
    # 69 since §WR15: the eight integer types' ranges, an atom's type in its
    # name, `popCount` and a remainder's partner at each type, and the JSON
    # report naming the type of arithmetic that is not `Int`'s.
    # 186 since §WR25: the gate graph's words against every value at 4 to 6
    # bits and random graphs against brute force, and the blaster's `Bitwise`
    # calls against core's own, the survey's goals and the Omega test.
    # 188 since §WR26: a model's values made small.
    # 200 since §WR36: `BigInt`'s bit operations by a constant against the
    # `BigInt` module's own, and its atoms typed with no range.
    # 221 since §WR38: `pow`'s lemmas against `BigInt.powBy` wrapped to each
    # of seven types, at bases 2, 3 and 10.
    # 223 since §WR58: an `Int`'s membership atom, and another value's, read
    # back as its value and its container.
    # 224 since §WR63: `divFloor` by a value pinned within a divisor of 0.
    # 262 since §WR75: each kind of atom's name classifies as its kind and
    # reads back (review-2026-11-21 §8.1). 263 since §WR78: the element
    # table names each position in its row's role (R21). 272 since §WR79:
    # where a call asks a requirement, nine paths, three of them unasked (R20).
    # 273 since §WR81: `Int`'s ends, written once in `Width`, are where `Int`
    # wraps. 280 since §WR83: the fold's names are all the checker's, and a
    # program's name with a space is found wherever it is bound or read.
    # 285 since §WR86: `nearer` at its negative cases, five (review §8.7).
    # 309 since §WR87: `Test.Goals`, `productBounds` eight, and `Test.Calls`,
    # `answersParam`, `piped` and `constructorCall` sixteen (review §8.7).
    # 317 since §WR92: an atom with no word, `substitute` at a compound atom,
    # and `productsHold`, eight (R19b-d). 318 since 2026-12-03: `str_length`
    # is read as `String.count` (stdlib-refinements.md §SR12). 319 on
    # `proofs` since §LM42: a binder named as a fold's turns is the checker's
    # (m4-lemmas.md). 335 since §LM44: `Test.Sequence`, 16, what a sequence
    # holds reduced to Omega; 342 with its step 2, an equality's atom defined
    # both ways, seven; 344 with step 3, `pushFirst`'s reads, two; 346 with
    # step 4, an append's being `Bytes` or not, two; 351 with step 5, `get`'s
    # answer, five; 352 with §LM45, ors a failure does not depend on split
    # once, one; 353 with §LM46, an or a choice cut down failing by that
    # choice, one; 357 with §LM47, a definition's own budget, four; 365
    # with §LM48, the length of a sequence a predicate makes, eight; 368
    # with §LM49, a fold measure of what a fold has visited carried to a
    # call, three; 371 with §LM50, a measure's own atom held to no range,
    # three; 372 with §LM51, a counting measure's atom held at least 0, one.
    # 374 with §LM60, the quotient beside a wide value's remainder, one; 377
    # with §LM61, what is exact and named for a type, three; 378 with §LM62,
    # the conflicts of a large question, one.
    Suite("refine", "internal/refine/tests", [Run("Main", {"passed": 378, "failed": 0})], beam=True, native=True),
    # The ownership checker's table of primitives held to Geng.Core.Prim
    # both ways (review-2026-11-21 O3, m4-own.md §OW43).
    Suite("own", "internal/own/tests", [Run("Main", {"passed": 1, "failed": 0})], beam=True, native=True),
    # The passes': each of the lint's rules shown to find what breaks it
    # (review-2026-11-21 §8.5), and every primitive's code pinned (core.md
    # C13). The compiler in Haskell held both in its own tests, which no gate
    # ran (m4-self-host.md §SH94).
    Suite("passes", "internal/passes/tests", [Run("Main", {"passed": 38, "failed": 0})]),
    # The BEAM backend's own (review-2026-11-21 E6): `Geng.Beam.Range`, which
    # the corpus reaches only through whole programs.
    Suite("beam-backend", "internal/beam-backend/tests", [Run("Main", {"passed": 15, "failed": 0})], beam=True, native=True),
    # The SAT solver the checker gives questions encoded as clauses
    # (m4-refine-wrap.md §WR23, Dgmk21): small random problems against brute
    # force, every model checked, pigeonhole and parity, the budget and the
    # learnt clauses' reduction.
    Suite("sat", "internal/sat/tests", [Run("Main", {"passed": 37, "failed": 0})], beam=True, native=True),
    # m4-self-host.md §SH98: the solver's union-find against a model without
    # trees, and the occurs check; the front's SHA-256 against Python's, its
    # numbers, escapes, its parser's loop, the distance between names, and an
    # interface's types and bytes (m4-compiler-ram.md §CR23), four.
    Suite("solve", "internal/solve/tests", [Run("Main", {"passed": 8, "failed": 0})], beam=True, native=True),
    Suite("front", "internal/front/tests", [Run("Main", {"passed": 56, "failed": 0})], beam=True, native=True),
    # m4-model-check.md §MK10: Geng.Explore, a lost update found and its
    # lock checked, a node of builders, the limit; §MK16: `eventually` on a
    # spin lock, with and without fairness, a hung holder, a give-up weakly
    # and strongly fair, a wait that blocks, and breadthFirst's count beside
    Suite("explore", pin("explore", "tests"), [Run("Main", {"passed": 11, "failed": 0})], beam=True, native=True, pinned=["explore"]),
    # m4-terminal.md §TU20, §TU21: `ansi`'s `Ansi.Decode` (std/ansi since
    # §TU38), named cases and every key, mouse report and paste puritty's `vt`
    # sends, read back; its writer, fed to `vt` and read back from it; and its
    # probe, against `vt` and tmux 3.4's replies; and layer 2's screen
    # (`termui-screen`), its renderer held to a reference writer in `vt`; and
    # layer 4's `TermUi`, its runtime without a terminal and its loop on a fake
    # device, read back in `vt` (§TU26, §TU27), and random views drawn into
    # `vt` (§TU28). Its tests reach `vt` by a path, so puritty is checked out
    # beside this tree. 229 since §TU40: a paragraph's links, its hanging
    # rows, `lines`, `fit`, and focus that moves a scroll to show it; 233 since
    # §TU41, a screen's `keyAlias`; 239 since §TU42, `anchor` and Tab passing
    # over a scroll that holds a stop; 248 since §TU43, a scroll's position.
    Suite("terminal-ansi", "std/termui/tests", [Run("Main", {"passed": 248, "failed": 0})], beam=True, native=True),
    # The inbox replayed by the simulator (m4-terminal.md §TU35, Dgmk127):
    # nine simulations of a scripted terminal, two of them sessions recorded
    # with `script`, whose module `record.py --check` holds to the logs; each
    # gets 10 s of the search and seeds.
    Suite(
        "terminal-inbox-simulate",
        "std/termui/examples/inbox/simulate",
        [Run("Main", {"passed": 9, "failed": 0}, args=["--budget=90"])],
        kind="simulate",
    ),
    # TermUi's inbox on a pseudo-terminal, in a tmux on a socket of its own
    # (m4-terminal.md §TU26.4, §TU31): built for node, natively and for the
    # BEAM, and run by `pty.py` through both placements, Ctrl-C, Ctrl-Z and
    # `fg`, a resize, a paste, a click, a selection, two drags, and a copy and
    # a cut read back as tmux buffers (§TU33), twelve cases each.
    Suite(
        "terminal-inbox-pty",
        "std/termui/examples/inbox",
        [Run("pty.py", {"passed": 36, "failed": 0})],
        kind="pty",
        prebuild=[
            (f"std/termui/examples/inbox/{runner}", "Main", str(WORK / "terminal-inbox-pty" / f"inbox-{runner}"))
            for runner in ("node", "os", "beam")
        ],
    ),
    # `geng doc --browse` (m4-terminal.md §TU40, Dgmk128; its keys and the
    # platform filter since §TU41, Dgmk129; Tab, the outline and Escape since
    # §TU42, Dgmk130; where a page was, given back, since §TU43, Dgmk131): the
    # program run
    # against TermUi's runtime over a lookup the tests write, and the front end
    # itself in a tmux on a socket of its own, outside a project, where it
    # shows the standard library.
    Suite("browse", "compiler/browse-tests", [Run("BrowseTests", {"passed": 44, "failed": 0})], beam=True, native=True, beam_reachable=True),
    Suite("browse-pty", "compiler/browse-tests", [Run("pty.py", {"passed": 11, "failed": 0})], kind="pty"),
    Suite("node", "std/node/tests", [Run("Main", {"passed": 36, "failed": 0})]),
    Suite(
        "node-console",
        "std/node/integration-tests/console",
        [Run("Main", {"passed": 3, "failed": 0}, output="bin/app", script="test/requests.mjs")],
        kind="node-test",
    ),
    Suite(
        "node-file-system",
        "std/node/integration-tests/file-system",
        [Run("Main", {"passed": 13, "failed": 0}, output="bin/app", script="test/requests.mjs")],
        kind="node-test",
    ),
    Suite(
        "node-child-process",
        "std/node/integration-tests/child-process",
        [Run("Main", {"passed": 6, "failed": 0}, output="bin/app", script="test/requests.mjs")],
        kind="node-test",
    ),
    Suite(
        "node-signals",
        "std/node/integration-tests/signals",
        [Run("Main", {"passed": 3, "failed": 0}, output="bin/app", script="test/requests.mjs")],
        kind="node-test",
    ),
    Suite(
        "node-http-server",
        "std/node/integration-tests/http-server",
        [Run("Main", {"passed": 8, "failed": 0}, output="app", script="test/requests.mjs")],
        kind="node-test",
    ),
    Suite(
        "node-http-client",
        "std/node/integration-tests/http-client",
        [Run("Tests", {"passed": 19, "failed": 0}, output="tests-app", script="test/requests.mjs")],
        kind="node-test",
        prebuild=[("std/node/integration-tests/http-client", "TestsServer", "server-app")],
    ),
    Suite(
        "node-websocket",
        "std/node/integration-tests/websocket",
        # 17 since Dnene83: another origin refused, its own taken, a message
        # past the limit closed with 1009, a client that does not read with 1008
        [Run("Main", {"passed": 17, "failed": 0}, output="app", script="test/requests.mjs")],
        kind="node-test",
    ),
    Suite(
        "core-integration",
        "std/core/integration_tests",
        # 23 since 2026-12-05 (releasing.md §RL17): a suite names its tests
        # before it runs, and these name theirs after an awaited task has
        # answered, so each await that is not under another is one test of
        # the 1,022 checks it held before, which it runs in order and names
        # by path when they fail (its local `Effectful`): 10 of Task's, one
        # for each of Crypto's 12 kinds of key or value, and the random values.
        [Run("Main", {"passed": 23, "failed": 0})],
    ),
    Suite(
        "argparse",
        "std/argparse/tests",
        # 151 since releasing.md §RL22.21: oneArgThenRest's five checks, and
        # a prefixed command's usage checked for the prefix; 154 since
        # §RL22.23: oneOfArgs' usage shows its branches, three checks; 156:
        # -h and --help after -- are arguments (Dgmk72), from the cli suite;
        # 160 since Dgmk110: wrapping measures cells with Unicode.Width.
        [Run("Main", {"passed": 160, "failed": 0})],
        prebuild=[
            ("std/argparse/examples/with-permissions", "Main", "app"),
            ("std/argparse/examples/root-with-permissions", "Main", "app"),
            ("std/argparse/examples/multiline-error", "Main", "app"),
            # Built and not run, so that every example builds (gren-argparse 3.0.0:
            # the runners in node/ and os/; the BEAM's since releasing.md
            # §RL22.24, which beam.py's terminal check runs).
            ("std/argparse/examples/no-subcommand", "Main", "app"),
            ("std/argparse/examples/one-level", "Main", "app"),
            ("std/argparse/examples/two-level", "Main", "app"),
            ("std/argparse/examples/manual", "Main", "app"),
            ("std/argparse/examples/os-no-subcommand", "Main", "app"),
            ("std/argparse/examples/beam-no-subcommand", "Main", "app"),
        ],
    ),
    # `gren-bignum`'s suite, moved into `core` with its two modules
    # (m4-refine-wrap.md Dgmk30): the same 208 checks of `core`'s `BigInt`
    # and `BigDecimal`.
    Suite(
        "bigint",
        "std/core/bigint_tests",
        [Run("Main", {"passed": 208, "failed": 0})],
        kind="unit-node",
        # natively it is `bigint-native`, below, a project of its own
        beam=True,
    ),
    # The same suite natively, where `BigInt` is the C runtime's limbs.
    Suite(
        "bigint-native",
        "std/core/bigint_tests/os",
        [Run("Native", {"passed": 208, "failed": 0})],
        kind="unit-node-native",
    ),
    Suite(
        "civil-time",
        "std/civil-time/tests",
        # 103 since 2026-11-30: year 0 is a date (puritty's LB11), and the
        # probe walks from 0000-01-01.
        [
            Run("Main", {"passed": 103, "failed": 0}),
            Run("Probe", {"passed": 3, "failed": 0}),
        ],
        kind="unit-node",
        beam=True,
        native=True,
    ),
    Suite(
        "unicode",
        "std/unicode/tests",
        # 56 since Dgmk110 (docs/m4-unicode.md): Unicode.Width's rules, UN3's
        # eight groups and UN4's clusters.
        # 162 since Dgmk111 (UN15): Unicode.Category's thirty categories and
        # six families (63), Unicode.Script's scripts, extensions, codes and
        # order (43).
        # 227 since Dgmk112 (UN16): Unicode.Normalize's forms and quick check
        # (41), Unicode.Case's folding and matching (24).
        [Run("Main", {"passed": 227, "failed": 0})],
        kind="unit-node",
        beam=True,
        native=True,
    ),
    # The package's own suite on every target, and then its answers against
    # zlib's: 25,625 questions on node and natively (m4-self-host.md §SH84).
    Suite("compression", "std/compression/tests", [Run("Main", {"passed": 59, "failed": 0})], beam=True, native=True),
    Suite("compression-zlib", "std/compression/tests/zlib", [Run("run.py", {"questions": 25625, "wrong": 0})], kind="zlib"),
    Suite(
        "toml",
        "std/toml/tests",
        # 268 since 2026-10-20: set and respell on an empty path (D818).
        # 271 since 2026-11-28: removeTable keeps the next header's comments
        # and takes a table written with dotted keys (puritty's LB1, LB2);
        # 274 the same day: a rejection's keys and line (LB3).
        # 291 since 2026-11-30: puritty's LB4, LB5, LB7, LB8, LB9 and LB11.
        [Run("Main", {"passed": 291, "failed": 0})],
        kind="unit-node",
    ),
    Suite(
        "diff",
        pin("geng-diff", "tests"),
        # 12 since 2026-10-20: an empty side's hunk is 0,0 (m4-refine.md §RF15).
        [Run("Main", {"passed": 12, "failed": 0})],
        pinned=["geng-diff"],
        beam=True,
        native=True,
    ),
    # gren-i18next, ported for puritty's settings window (Dnene43): 34, as
    # stock Gren 0.6.6 passes the same suite. 39 from 2026-11-30: five tests
    # of placeholders replaced in one pass (puritty's code review LB16),
    # which the Gren version on main passes too.
    Suite(
        "i18next",
        pin("geng-i18next", "tests"),
        [Run("Main", {"passed": 39, "failed": 0})],
        pinned=["geng-i18next"],
        beam=True,
        native=True,
    ),
    # The formatter library's own suite (releasing.md §RL18.5): the fixture
    # pairs as unit tests, the literal escapes, the AST comparison and the
    # divergence catalogue. 400 when it joined, on 2026-12-06. fmt.py's check 5
    # held only the pairs, while this runner was a stock gren.json program.
    # 403 since m1a-fmt.md §F24: ListCommentGroups (Dnene127), the constraint
    # context's comment run and a lambda item in a list written across rows.
    Suite(
        "format",
        "std/format/tests",
        # 404 since geng-doc.md Dnene128: `Classes/MethodDoc`. 405 since
        # syntax.md Dnene139: `NegativePatterns/`. 406 since releasing.md
        # §RL22.26 (Dgmk100): `PatternsAndLiterals/RawControlCharacters`. 407
        # since m4-lemmas.md §LM13: `Attributes/TrustedAttribute`. 408 since
        # §LM20: `Attributes/LemmaAttribute`. 409 since §LM47:
        # `Attributes/ProofBudgetAttribute`.
        [Run("Main", {"passed": 409, "failed": 0})],
    ),
    # The formatter's CLI, whose suite spawns the built app as `../app`: the
    # modes that write files, `--diff`, `--show`, `--remove-unused-imports`
    # (m1a-fmt.md §F18). 90 where it was 92: an import starts at column 1
    # (D685, §SW39), so the two fixtures that glued a comment in front of a
    # removed import are refused and gone, and TrailingCommentChain's kept
    # comment sits on its own row. 91 from 2026-11-07: FieldRefinementUsage,
    # an import a record field's predicate uses and a comment after that
    # signature, both of which the cut lost before (Dnene15). 92 since
    # m4-lemmas.md §LM24: LemmaTrustedShift, a lemma's `@trusted` row moved
    # with the rest, which the cut left behind since §LM20.
    Suite(
        "format-cli",
        "tools/format/tests",
        [Run("Main", {"passed": 92, "failed": 0})],
        kind="unit-node",
        prebuild=[("tools/format", "Main", "app")],
    ),
    Suite(
        "toml-conformance",
        "std/toml/toml-test",
        [
            Run(
                "Main",
                {
                    "valid passed": 214,
                    "valid failed": 0,
                    "encoder passed": 214,
                    "encoder failed": 0,
                    "invalid passed": 467,
                    "invalid failed": 0,
                },
            )
        ],
        kind="toml-test",
    ),
]

# `geng test` itself (D461, `m2-beam-toptier.md` §TT33; `releasing.md` §RL17):
# each fixture is a project whose modules expose `suites`, run by the command,
# which finds them, writes the `main` and runs it. (A `Quiet` module exposed
# `(..)` and failed, to check a module not naming `suites` was left out; it
# went when `(..)` was refused, Dnene121.) On the BEAM the project has a
# tree, whose worker announces itself before the first test's result, and its
# task tests start servers and receive from them (D462, D463, §TT35). `failing`
# is held to what did not pass: a run that fails ends with status 1, and says
# why.
SUITES += [
    Suite(
        "geng-test-beam",
        "harness/geng-test/beam",
        # 11 since 2026-10-16: D755's Test.Scaling measured on the BEAM (m3-cost.md §CO13).
        [Run("geng test", {"passed": 11, "failed": 0})],
        kind="geng-test",
        announced=["the tree is running"],
    ),
    Suite(
        "geng-test-node",
        "harness/geng-test/node",
        # 9 since 2026-10-16: D755's Test.Scaling measured on node (m3-cost.md §CO13).
        # 10 since 2026-12-12: Twice, a module with an extern in src/Ext/, which
        # `geng test` read as a module header (releasing.md §RL17.9, Dgmk71).
        [
            Run("geng test", {"passed": 10, "failed": 0}),
            # A pattern selects what is listed as it does what is run
            # (releasing.md §RL17): a test inside a suite, by its qualified name.
            Run("geng test --list", {}, args=["--list", "arithmetic / m*"], listed=["arithmetic / multiplies"]),
        ],
        kind="geng-test",
    ),
    Suite(
        "geng-test-failing-beam",
        "harness/geng-test/failing",
        [Run("geng test", {"passed": 1, "failed": 3})],
        kind="geng-test",
        said=[
            "=== ERROR: failures / a task that fails ===\nthe reason",
            "the test did not finish within 100 ms, and was stopped",
            "it succeeded with 1",
        ],
    ),
    # Natively (D759): node's modules, and the failures with two crashes
    # beside them, each a failure that says why while the run goes on (D764).
    Suite(
        "geng-test-native",
        "harness/geng-test/native",
        [Run("geng test", {"passed": 9, "failed": 0})],
        kind="geng-test",
    ),
    # A package's own tests (workspaces.md Dnene123): `tests/` beside `src/`,
    # a test dependency the package cannot import, and each runtime
    # `[test] runtimes` names, in turn, under a line naming it.
    Suite(
        "geng-test-package",
        "harness/geng-test/package",
        [Run("geng test", {"passed": 2, "failed": 0})],
        kind="geng-test",
        said=["-- tests on node\n", "-- tests on os\n"],
    ),
    Suite(
        "geng-test-failing-native",
        "harness/geng-test/failing-native",
        [Run("geng test", {"passed": 2, "failed": 5})],
        kind="geng-test",
        said=[
            "=== ERROR: failures / a task that fails ===\nthe reason",
            "the test did not finish within 100 ms, and was stopped",
            "it succeeded with 1",
            "it crashed: TODO in module `Crashes` on line 33: a test that crashes",
            "it crashed: stack exhausted: the program recursed deeper than its 1 GiB stack",
        ],
    ),
]

# puritty's `vt`, the terminal core: its own suite, the largest program in Geng
# and the one most like a user's (m4-test-gaps.md §TG6.18, Dgmk142). Its
# project is a member of puritty's workspace; `derive` gives it a Geng range
# and `vt` by path for the BEAM and natively.
PURITTY = Path(os.environ.get("GENG_PURITTY", str(Path.home() / "prj" / "puritty")))
SUITES.append(Suite("vt", str(PURITTY / "vt" / "tests"), [Run("Main", {"passed": 271, "failed": 0})], beam=True, native=True, outside=True))

# Two applications, built and not run (§TS12). The saloon's server is held to the
# Erlang library its glue calls, which its own build has rebar3 fetch.
SUITES += [
    Suite("saloon-web", pin("story-point-saloon", "web"), [Run("Main", {}, output="main.js")], kind="compile", pinned=["story-point-saloon"]),
    Suite(
        "saloon-server",
        pin("story-point-saloon", "server"),
        [Run("Saloon.Server.Tree Saloon.Server.Socket", {}, output="saloon")],
        kind="compile",
        pinned=["story-point-saloon", "cowlib", "ranch", "cowboy"],
        erlang=("_build/default/lib", ["cowlib", "ranch", "cowboy"]),
    ),
    Suite(
        "ohnotype",
        pin("ohnotype", "game"),
        [Run("Main", {}, output="game.js")],
        kind="compile",
        pinned=["ohnotype"],
        first=["python3", "../tools/embed-locales.py", "../locales", "../build/gen/Locales.geng"],
    ),
]

# Each suite marked `beam`, again, for the BEAM (D459), and each marked
# `native`, again, as a native executable (D759).
SUITES += [
    Suite(f"{s.name}-beam", s.project, s.runs, kind="beam", beam_skip=s.beam_skip, beam_reachable=s.beam_reachable, optimize=s.optimize, outside=s.outside, pinned=s.pinned)
    for s in SUITES
    if s.beam
] + [
    Suite(f"{s.name}-native", s.project, s.runs, kind="native", beam_skip=s.beam_skip, optimize=s.optimize, outside=s.outside, pinned=s.pinned)
    for s in SUITES
    if s.native
]

BEAM_RUNNER = HERE / "beam-runner"
OS_RUNNER = HERE / "os-runner"
BEAM_MEMORY = "4G"


@dataclass
class Platform:
    """What a suite's project becomes to be built for another target."""

    runtime: str
    target: str
    # The directory whose `Test.Runner.Node` hands the suite to the target's runner.
    runner: Path


# Every package a platform needs, `beam` or `os` and its test runner, is
# standard, so a derived project lists none: its runner's `Test.Runner.Node`
# imports the target's runner, and the build includes it (`releasing.md` §RL15).
PLATFORMS = {
    "beam": Platform("beam", "beam", BEAM_RUNNER),
    "native": Platform("os", "native", OS_RUNNER),
}


def derive(suite: Suite, work: Path, platform: Platform) -> Path:
    """The suite's project for another target, derived into `work/project`.

    Its manifest is the suite's with the platform's `runtime` and `target`,
    `node` and `test-runner-node` replaced by the platform's packages, and its
    runner directory among its source directories; a path in `[sources]` is
    made absolute, and a source directory relative to where the project is
    now. A suite with `beam_skip` gets a copy of its sources without those, and
    one with `beam_reachable`, for the BEAM, a copy of only what its runs
    reach by imports. A member of a workspace is given the workspace's Geng
    range, and each `"workspace"` dependency its member by path (Dgmk142).
    """
    project = REPO / suite.project
    out = work / "project"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    text = (project / "geng.toml").read_text()
    found = re.search(r"^source-directories = \[(.*?)\]", text, re.M)
    dirs = [d.strip().strip('"') for d in found.group(1).split(",") if d.strip()] if found else ["src"]
    roots = [(project / d).resolve() for d in dirs]
    if suite.beam_reachable and platform.target == "beam":
        roots = reachable_copy(suite, roots, out)
    if suite.beam_skip:
        copies = []
        for i, root in enumerate(roots):
            copy = out / f"src{i}"
            shutil.copytree(root, copy)
            for f in suite.beam_skip:
                skipped = (project / f).resolve()
                if skipped.is_relative_to(root):
                    (copy / skipped.relative_to(root)).unlink()
            copies.append(copy)
        roots = copies
    roots.append(platform.runner)
    text = from_workspace(project, text)
    lines, section = [], None
    for line in text.splitlines():
        if line.startswith("["):
            section = line.strip()
        if line.startswith("runtime ="):
            lines += [f'runtime = "{platform.runtime}"', f'target = "{platform.target}"']
            continue
        if line.startswith("source-directories"):
            continue
        if section == "[sources]" and "path =" in line:
            key = line.partition("=")[0].strip()
            path = (project / re.search(r'path = "(.*?)"', line).group(1)).resolve()
            line = f'{key} = {{ path = "{path}" }}'
        lines.append(line)
        if line.startswith("geng ="):
            relative = ", ".join(f'"{os.path.relpath(r, out)}"' for r in roots)
            lines.append(f"source-directories = [{relative}]")
    text = "\n".join(lines) + "\n"
    (out / "geng.toml").write_text(text)
    return out


def from_workspace(project: Path, text: str) -> str:
    """A workspace member's manifest made one of its own: the workspace's
    `geng` range, and each `"workspace"` dependency its member by path, at a
    range of the member's version."""
    workspace = next((d for d in project.resolve().parents if (d / "geng.toml").exists() and (d / "geng.toml").read_text().startswith("[workspace]")), None)
    if workspace is None:
        return text
    top = (workspace / "geng.toml").read_text()
    if not re.search(r"^geng =", text, re.M):
        geng = re.search(r"^geng = .*$", top, re.M)
        text = text.replace("[application]\n", f"[application]\n{geng.group(0)}\n", 1)
    members = re.search(r"^members = \[(.*?)\]", top, re.M | re.S)
    names = {}
    for m in re.findall(r'"([^"]+)"', members.group(1) if members else ""):
        manifest = workspace / m / "geng.toml"
        if manifest.exists():
            found = re.search(r'^name = "(.*?)"\s*\nversion = "(\d+)\.(\d+)\.(\d+)"', manifest.read_text(), re.M)
            if found:
                names[found.group(1)] = (workspace / m, int(found.group(2)), int(found.group(3)), found.group(0).split('version = "')[1].rstrip('"'))
    paths = []
    for name in re.findall(r'^"([^"]+)" = "workspace"$', text, re.M):
        where, major, minor, version = names[name]
        upper = f"{major + 1}.0.0" if major else f"0.{minor + 1}.0"
        text = text.replace(f'"{name}" = "workspace"', f'"{name}" = "{version} <= v < {upper}"')
        paths.append(f'"{name}" = {{ path = "{where}" }}')
    if paths:
        if "[sources]" not in text:
            text = text.rstrip("\n") + "\n\n[sources]\n"
        text = text.replace("[sources]\n", "[sources]\n" + "\n".join(paths) + "\n", 1)
    return text


def reachable_copy(suite: Suite, roots: list[Path], out: Path) -> list[Path]:
    """Copies of `roots` holding only the modules the suite's runs reach by
    their imports, as a native build reads them."""
    where = {}
    for root in roots:
        for f in root.rglob("*.geng"):
            where.setdefault(".".join(f.relative_to(root).with_suffix("").parts), (root, f))
    seen, todo = set(), [r.module for r in suite.runs]
    while todo:
        m = todo.pop()
        if m in seen or m not in where:
            continue
        seen.add(m)
        todo += re.findall(r"^import ([A-Z][\w.]*)", where[m][1].read_text(), re.M)
    copies = []
    for i, root in enumerate(roots):
        copy = out / f"reach{i}"
        for m in seen:
            r, f = where[m]
            if r == root:
                target = copy / f.relative_to(root)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, target)
        copy.mkdir(parents=True, exist_ok=True)
        copies.append(copy)
    return copies


def env(report: Path | None = None) -> dict[str, str]:
    e = dict(os.environ)
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GENG_STD"] = str(REPO / "std")
    e["NO_COLOR"] = "1"
    if report is not None:
        e["GENG_SPECIALIZE_REPORT"] = str(report)
    return e


# A native suite is compiled as `run.py`'s `geng-c` compiles the corpus: clang
# under UBSan with every warning an error, nixpkgs' hardening off since its
# `-fwrapv` hides a signed overflow from UBSan (D500), and `Mono` refusing a
# binding it cannot close (D491).
NATIVE_CFLAGS = [
    "-O1", "-g", "-fsanitize=undefined,float-cast-overflow", "-fno-sanitize-recover=all",
    "-Wall", "-Wextra", "-Werror", "-Wno-unused-command-line-argument",
]


def native_env(e: dict[str, str], stress: bool = False) -> dict[str, str]:
    e = dict(e)
    e["GENG_MONO_STRICT"] = "1"
    e["GENG_CC"] = str(DEVBOX_BIN / "clang")
    e["GENG_CFLAGS"] = " ".join(NATIVE_CFLAGS + (["-DGENG_GC_STRESS=1000"] if stress else []))
    e["NIX_HARDENING_ENABLE"] = ""
    return e


def unspecialized_against(report: Path, recorded: list[str]) -> str | None:
    """What is wrong with a build's specializer report, or None when it is the record.

    A missing report is wrong too: it is what a compiler without
    `GENG_SPECIALIZE_REPORT` leaves, and a check that cannot be made is not a pass.
    """
    if not report.exists():
        return f"no specializer report at {report}; is the fork's geng older than D356?"
    found = set(report.read_text().split())
    expected = set(recorded)
    if found == expected:
        return None
    parts = []
    if found - expected:
        parts.append("the specializer newly gives up on " + ", ".join(sorted(found - expected)))
    if expected - found:
        parts.append("it no longer gives up on " + ", ".join(sorted(expected - found)) + " (bring the record down)")
    return "; ".join(parts)


def counts(kind: str, output: str) -> dict[str, int]:
    """The counts a run reported, by the names `Run.expected` uses."""
    found: dict[str, int] = {}
    output = re.sub(r"\x1b\[[0-9;]*m", "", output)
    if kind in ("test-runner-node", "beam", "native", "unit-node", "unit-node-native"):
        # An errored test is counted as failed: either way it did not pass.
        m = re.findall(r"^OK — (\d+) passed$", output, re.M)
        if m:
            found["passed"], found["failed"] = int(m[-1]), 0
        m = re.findall(r"^FAILED — (\d+) passed, (\d+) failed, (\d+) errored$", output, re.M)
        if m:
            passed, failed, errored = m[-1]
            found["passed"], found["failed"] = int(passed), int(failed) + int(errored)
    elif kind == "node-test":
        for key in ("pass", "fail"):
            m = re.findall(rf"^# {key} (\d+)$", output, re.M)
            if m:
                found[f"{key}ed" if key == "pass" else "failed"] = int(m[-1])
    elif kind == "pty":
        found["passed"] = len(re.findall(r"^.* \| ok$", output, re.M))
        found["failed"] = len(re.findall(r"^.* \| FAIL$", output, re.M))
    elif kind == "simulate":
        found["passed"] = len(re.findall(r"^.*: passed, .*$", output, re.M))
        found["failed"] = len(re.findall(r"^-- SIMULATION FAILED: ", output, re.M))
    elif kind == "zlib":
        m = re.search(r"compression: (\d+) questions, (\d+) wrong", output)
        if m:
            found["questions"], found["wrong"] = int(m[1]), int(m[2])
    elif kind == "toml-test":
        for m in re.finditer(r"^\s*(\w+) tests: (\d+) passed,\s+(\d+) failed", output, re.M):
            found[f"{m.group(1)} passed"] = int(m.group(2))
            found[f"{m.group(1)} failed"] = int(m.group(3))
    return found


def warns(label: str, text: str, run: bool, lines: list[str]) -> bool:
    """Whether a build's output, or a run's standard error, has a warning
    (harness/warning_policy.py, m4-test-gaps.md §TG6.4), with what it was
    added to `lines`. A build's `erlc`, C compiler or backend warning is a
    defect in what Geng emits; a run's Node.js warning, in what the program
    does to its runtime."""
    found = warning_policy.in_run(text) if run else warning_policy.in_build(text)
    if found:
        lines.append(f"{label}: {'Node.js warns about the run' if run else 'the build warns'}")
        lines += ["    " + l for l in found[:20]]
    return bool(found)


def run_suite(suite: Suite, verbose: bool) -> tuple[Suite, bool, list[str], float]:
    start = time.monotonic()
    project = REPO / suite.project
    if suite.outside and not project.exists():
        return suite, True, [f"skipped: {project} is not checked out (GENG_PURITTY)"], 0.0
    missing = [unfetched[n] for n in suite.pinned if n in unfetched]
    if missing:
        return suite, False, missing, 0.0
    work = WORK / suite.name
    work.mkdir(parents=True, exist_ok=True)
    if suite.kind == "compile":
        return run_compile(suite, project, work, start)
    if suite.kind in PLATFORMS:
        project = derive(suite, work, PLATFORMS[suite.kind])
    lines: list[str] = []
    ok = True
    for i, (where, module, output) in enumerate(suite.prebuild):
        report = work / f"prebuild-{i}.unspecialized"
        report.unlink(missing_ok=True)
        # A native application is built as a native suite is.
        native = 'target = "native"' in (REPO / where / "geng.toml").read_text()
        build = subprocess.run(
            [str(FORK / "app"), "make", module, f"--output={output}", *OPTIMIZE],
            cwd=REPO / where,
            env=native_env(env(report)) if native else env(report),
            capture_output=True,
            text=True,
            timeout=900,
        )
        if build.returncode != 0:
            ok = False
            lines.append(f"{where} {module}: does not build")
            lines += ["    " + l for l in (build.stdout + build.stderr).splitlines()]
            continue
        if warns(f"{where} {module}", build.stdout + build.stderr, False, lines):
            ok = False
        # The native and BEAM pipelines write no specializer report, as a
        # native or BEAM suite's run does not (below).
        beam = 'target = "beam"' in (REPO / where / "geng.toml").read_text()
        wrong = None if native or beam else unspecialized_against(report, [])
        if wrong:
            ok = False
            lines.append(f"{where} {module}: {wrong}")
    if not ok:
        return suite, ok, lines, time.monotonic() - start
    if suite.kind == "geng-test":
        return run_geng_test(suite, project, verbose, start)
    if suite.kind == "pty":
        return run_pty(suite, project, work, verbose, start)
    if suite.kind == "zlib":
        return run_zlib(suite, project, verbose, start)
    if suite.kind == "simulate":
        return run_simulate(suite, project, verbose, start)
    for run in suite.runs:
        exe = project / run.output if run.output else work / run.module
        exe.parent.mkdir(parents=True, exist_ok=True)
        report = work / f"{run.module}.unspecialized"
        report.unlink(missing_ok=True)
        build = subprocess.run(
            [str(FORK / "app"), "make", run.module, f"--output={exe}", *OPTIMIZE],
            cwd=project,
            env=native_env(env(report)) if suite.kind in ("native", "unit-node-native") else env(report),
            capture_output=True,
            text=True,
            timeout=900,
        )
        if build.returncode != 0:
            ok = False
            lines.append(f"{run.module}: does not build")
            lines += ["    " + l for l in (build.stdout + build.stderr).splitlines()]
            continue
        # A native build writes no specializer report.
        wrong = None if suite.kind in PLATFORMS or suite.kind == "unit-node-native" else unspecialized_against(report, run.unspecialized)
        if wrong:
            ok = False
            lines.append(f"{run.module}: {wrong}")
        # `erlc` compiles the emitted Erlang with every warning on that the
        # emitter does not turn off itself, so one here is a defect in what
        # Geng emits (m2-beam-toptier.md §TT30.5, §TT37).
        # The same holds for the C compiler's and the backend's, on every kind
        # (harness/warning_policy.py).
        if warns(run.module, build.stdout + build.stderr, False, lines):
            ok = False

        if suite.kind == "toml-test":
            if not TOML_TEST.exists():
                ok = False
                lines.append(f"{run.module}: {TOML_TEST.relative_to(REPO)} is missing; run `devbox run test` in std/toml/toml-test once, which installs it with Go")
                continue
            wrappers = []
            for word in ("decode", "encode"):
                wrapper = work / f"toml-{word}"
                wrapper.write_text(f'#!/bin/sh\nexec "{DEVBOX_BIN / "node"}" "{exe}" {word} "$@"\n')
                wrapper.chmod(0o755)
                wrappers.append(wrapper)
            cmd = [str(TOML_TEST), "test", "-toml=1.1.0", f"-decoder={wrappers[0]}", f"-encoder={wrappers[1]}"]
        elif suite.kind == "node-test":
            manifest = json.loads((project / "package.json").read_text())
            needs = manifest.get("dependencies") or manifest.get("devDependencies")
            if needs and not (project / "node_modules").is_dir():
                ok = False
                lines.append(f"{run.module}: {suite.project}/node_modules is missing; run npm ci there once")
                continue
            exe.chmod(0o755)
            # A lock directory a killed run left behind makes every test wait on it.
            shutil.rmtree(project / ".lock", ignore_errors=True)
            cmd = [str(DEVBOX_BIN / "node"), "--test", run.script]
        elif suite.kind in PLATFORMS or suite.kind == "unit-node-native":
            cmd = [
                "systemd-run", "--user", "--scope", "-q",
                "-p", f"MemoryMax={BEAM_MEMORY}", "-p", "MemorySwapMax=0",
                str(exe), *run.args,
            ]
        else:
            cmd = [str(DEVBOX_BIN / "node"), str(exe), *run.args]

        result = subprocess.run(cmd, cwd=project, env=env(), capture_output=True, text=True, timeout=900)
        output = result.stdout + result.stderr
        if warns(run.module, result.stderr, True, lines):
            ok = False
        found = counts(suite.kind, output)
        wrong = {k: (v, found.get(k)) for k, v in run.expected.items() if found.get(k) != v}
        shown = ", ".join(f"{k} {found.get(k)}" for k in run.expected)
        if wrong or result.returncode != 0:
            ok = False
            why = "; ".join(f"{k}: expected {e}, got {g}" for k, (e, g) in wrong.items())
            lines.append(f"{run.module}: {shown} (exit {result.returncode}{'; ' + why if why else ''})")
            lines += ["    " + l for l in output.splitlines()[-40:]]
        else:
            lines.append(f"{run.module}: {shown}")
            if verbose:
                lines += ["    " + l for l in output.splitlines()]
    return suite, ok, lines, time.monotonic() - start


# Why each pinned project that could not be fetched was not.
unfetched: dict[str, str] = {}


def run_compile(suite: Suite, project: Path, work: Path, start: float) -> tuple[Suite, bool, list[str], float]:
    """A `compile` suite: each of its programs is built, without a warning and
    with nothing the specializer gave up on, and is not run."""
    lines: list[str] = []

    def ended(ok: bool) -> tuple[Suite, bool, list[str], float]:
        return suite, ok, lines, time.monotonic() - start

    if suite.erlang:
        at, names = suite.erlang
        try:
            pinned.erlang_libraries(names, DEVBOX_BIN / "erlc", work / "erlang")
        except pinned.Unfetched as e:
            lines.append(str(e))
            return ended(False)
        (project / at).parent.mkdir(parents=True, exist_ok=True)
        (project / at).unlink(missing_ok=True)
        (project / at).symlink_to(work / "erlang", target_is_directory=True)
    if suite.first:
        (project / suite.first[-1]).parent.mkdir(parents=True, exist_ok=True)
        done = subprocess.run(suite.first, cwd=project, env=env(), capture_output=True, text=True, timeout=300)
        if done.returncode:
            lines += [f"{' '.join(suite.first)}: exit {done.returncode}", *(done.stdout + done.stderr).splitlines()[-20:]]
            return ended(False)
    ok = True
    for run in suite.runs:
        out = work / run.output
        report = work / f"{run.output}.unspecialized"
        for old in (out, report):
            old.unlink(missing_ok=True)
        shutil.rmtree(f"{out}.otp", ignore_errors=True)
        js = out.suffix == ".js"
        build = subprocess.run([str(FORK / "app"), "make", *run.module.split(), f"--output={out}", *OPTIMIZE],
                               cwd=project, env=env(report), capture_output=True, text=True, timeout=900)  # fmt: skip
        said = build.stdout + build.stderr
        if build.returncode or not (out if js else Path(f"{out}.otp")).exists():
            ok = False
            lines += [f"{run.module}: does not build", *("    " + l for l in said.splitlines())]
            continue
        wrong = unspecialized_against(report, run.unspecialized) if js else None
        if js and not wrong:
            read = subprocess.run([str(DEVBOX_BIN / "node"), "--check", str(out)], capture_output=True, text=True, timeout=120)
            wrong = f"node cannot read it: {read.stderr[:600]}" if read.returncode else None
        if wrong:
            lines.append(f"{run.module}: {wrong}")
        ok = not (warns(run.module, said, False, lines) or wrong) and ok
        lines.append(f"{run.module}: built")
    return ended(ok)


def run_pty(suite: Suite, project: Path, work: Path, verbose: bool, start: float) -> tuple[Suite, bool, list[str], float]:
    """A `pty` suite: its script, given the directory its prebuilds went to,
    drives them in a tmux of its own and writes a line `NAME | ok` or
    `NAME | FAIL` for each case. The tmux is the system's, as `terminal-ansi`'s
    probe tests use."""
    lines: list[str] = []
    ok = True
    if shutil.which("tmux") is None:
        return suite, False, ["tmux is not on the PATH; the suite drives the programs in a tmux of its own"], time.monotonic() - start
    for run in suite.runs:
        cmd = [
            "systemd-run", "--user", "--scope", "-q",
            "-p", f"MemoryMax={BEAM_MEMORY}", "-p", "MemorySwapMax=0",
            sys.executable, str(project / run.module), str(work),
        ]
        e = env()
        e.pop("TMUX", None)
        e.pop("TMUX_PANE", None)
        result = subprocess.run(cmd, cwd=project, env=e, capture_output=True, text=True, timeout=900)
        output = result.stdout + result.stderr
        if warns(run.module, result.stderr, True, lines):
            ok = False
        found = counts(suite.kind, output)
        wrong = {k: (v, found.get(k)) for k, v in run.expected.items() if found.get(k) != v}
        shown = ", ".join(f"{k} {found.get(k)}" for k in run.expected)
        if wrong or result.returncode != 0:
            ok = False
            why = "; ".join(f"{k}: expected {e_}, got {g}" for k, (e_, g) in wrong.items())
            lines.append(f"{run.module}: {shown} (exit {result.returncode}{'; ' + why if why else ''})")
            lines += ["    " + l for l in output.splitlines()[-60:]]
        else:
            lines.append(f"{run.module}: {shown}")
            if verbose:
                lines += ["    " + l for l in output.splitlines()]
    return suite, ok, lines, time.monotonic() - start


def run_zlib(suite: Suite, project: Path, verbose: bool, start: float) -> tuple[Suite, bool, list[str], float]:
    """A `zlib` suite: the project's own `run.py`, which builds its programs and
    says how many answers were wrong."""
    run = suite.runs[0]
    cmd = ["systemd-run", "--user", "--scope", "-q", "-p", f"MemoryMax={BEAM_MEMORY}", "-p", "MemorySwapMax=0", sys.executable, run.module]
    # clang under UBSan as a native suite's, and not GENG_MONO_STRICT, which the
    # node program would be held to as well
    asked = native_env(env())
    del asked["GENG_MONO_STRICT"]
    result = subprocess.run(cmd, cwd=project, env=asked, capture_output=True, text=True, timeout=600)
    output = result.stdout + result.stderr
    ok = result.returncode == 0 and counts(suite.kind, output) == run.expected
    lines = [f"{run.module}: " + ", ".join(f"{k} {n}" for k, n in counts(suite.kind, output).items())]
    if verbose or not ok:
        lines += ["    " + l for l in output.splitlines()[-60:]]
    return suite, ok, lines, time.monotonic() - start


def run_simulate(suite: Suite, project: Path, verbose: bool, start: float) -> tuple[Suite, bool, list[str], float]:
    """A `simulate` suite: its recordings' module is checked against what
    `record.py` writes from them, then `geng simulate` runs the module's
    simulations, each with an equal part of `run.args`' budget, and its
    report's lines are counted: `NAME: passed, ...` and `-- SIMULATION
    FAILED: NAME` (m4-terminal.md §TU35)."""
    lines: list[str] = []
    ok = True
    check = subprocess.run([sys.executable, "record.py", "--check"], cwd=project, capture_output=True, text=True, timeout=120)
    if check.returncode != 0:
        return suite, False, ["record.py --check: " + (check.stdout + check.stderr).strip()], time.monotonic() - start
    for run in suite.runs:
        cmd = [
            "systemd-run", "--user", "--scope", "-q",
            "-p", f"MemoryMax={BEAM_MEMORY}", "-p", "MemorySwapMax=0",
            str(FORK / "app"), "simulate", run.module, *run.args,
        ]
        result = subprocess.run(cmd, cwd=project, env=env(), capture_output=True, text=True, timeout=900)
        output = result.stdout + result.stderr
        if warns(run.module, result.stderr, True, lines):
            ok = False
        found = counts(suite.kind, output)
        wrong = {k: (v, found.get(k)) for k, v in run.expected.items() if found.get(k) != v}
        shown = ", ".join(f"{k} {found.get(k)}" for k in run.expected)
        if wrong or result.returncode != 0:
            ok = False
            why = "; ".join(f"{k}: expected {e_}, got {g}" for k, (e_, g) in wrong.items())
            lines.append(f"{run.module}: {shown} (exit {result.returncode}{'; ' + why if why else ''})")
            lines += ["    " + l for l in output.splitlines()[-60:]]
        else:
            lines.append(f"{run.module}: {shown}")
            if verbose:
                lines += ["    " + l for l in output.splitlines()]
    return suite, ok, lines, time.monotonic() - start


def run_geng_test(suite: Suite, project: Path, verbose: bool, start: float) -> tuple[Suite, bool, list[str], float]:
    """A `geng-test` fixture: `geng test` in the project, which builds and runs
    in one command, held to its count and to the lines it must announce first."""
    lines: list[str] = []
    ok = True
    for run in suite.runs:
        cmd = [str(FORK / "app"), "test", *run.args]
        if suite.name.endswith(("-beam", "-native")):
            cmd = ["systemd-run", "--user", "--scope", "-q", "-p", f"MemoryMax={BEAM_MEMORY}", "-p", "MemorySwapMax=0", *cmd]
        result = subprocess.run(cmd, cwd=project, env=env(), capture_output=True, text=True, timeout=900)
        output = result.stdout + result.stderr
        if warns(run.module, result.stderr, True, lines):
            ok = False
        if run.listed is not None:
            names = result.stdout.splitlines()
            if names != run.listed or result.returncode != 0:
                ok = False
                lines.append(f"{run.module}: listed {names} (exit {result.returncode}; expected {run.listed})")
                lines += ["    " + l for l in result.stderr.splitlines()[-20:]]
            else:
                lines.append(f"{run.module}: listed {len(names)}")
            continue
        found = counts("test-runner-node", output)
        wrong = {k: (v, found.get(k)) for k, v in run.expected.items() if found.get(k) != v}
        shown = ", ".join(f"{k} {found.get(k)}" for k in run.expected)
        # The first result is the first suite's line, which ends with its time.
        result_line = re.search(r"^\S.* (ok|FAIL|ERROR) .*\(\d+ ms\)$", output, re.M)
        first = result_line.start() if result_line else len(output)
        missing = [a for a in suite.announced if a not in output[:first]]
        unsaid = [t for t in suite.said if t not in output]
        status = 1 if run.expected.get("failed") else 0
        if wrong or missing or unsaid or result.returncode != status:
            ok = False
            why = "; ".join(f"{k}: expected {e}, got {g}" for k, (e, g) in wrong.items())
            why += "".join(f"; {a!r} not written before the results" for a in missing)
            why += "".join(f"; {t!r} not written" for t in unsaid)
            lines.append(f"{run.module}: {shown} (exit {result.returncode}{'; ' + why.lstrip('; ') if why else ''})")
            lines += ["    " + l for l in output.splitlines()[-40:]]
        else:
            lines.append(f"{run.module}: {shown}")
            if verbose:
                lines += ["    " + l for l in output.splitlines()]
    return suite, ok, lines, time.monotonic() - start


def pins_agree() -> list[str]:
    """What is wrong between `pinned.tsv` and the suites that read it."""
    used = {n for s in SUITES for n in s.pinned}
    return [f"pinned.tsv has {n}, which no suite reads" for n in sorted(set(pinned.PINS) - used)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-s", "--suite", action="append", choices=[s.name for s in SUITES], help="suite(s) to run")
    ap.add_argument("-j", "--jobs", type=int, default=3, help="suites at once (default 3)")
    ap.add_argument("-v", "--verbose", action="store_true", help="print each run's output")
    ap.add_argument("--optimize", action="store_true", help="every suite a make builds, with --optimize (the release set's suites-optimize)")
    args = ap.parse_args()

    chosen = [s for s in SUITES if not args.suite or s.name in args.suite]
    if args.optimize:
        global WORK
        OPTIMIZE.append("--optimize")
        WORK = WORK.parent / "suites-optimize"
        chosen = [s for s in chosen if s.kind in OPTIMIZABLE and s.optimize]
    start = time.monotonic()
    for name in sorted({n for s in chosen for n in s.pinned}):
        try:
            pinned.fetch(name)
        except pinned.Unfetched as e:
            unfetched[name] = str(e)
    failed = []
    for wrong in pins_agree():
        print(wrong)
        failed.append("pinned.tsv")
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as ex:
        results = list(ex.map(lambda s: run_suite(s, args.verbose), chosen))
    for suite, ok, lines, seconds in results:
        print(f"[{'  ok  ' if ok else ' FAIL '}] {suite.name:17} {seconds:5.1f}s  {suite.project}")
        for line in lines:
            print(f"         {line}")
        if not ok:
            failed.append(suite.name)
    print(f"\n{len(chosen) - len(failed)}/{len(chosen)} suites pass in {time.monotonic() - start:.0f}s")
    if failed:
        print("failed: " + ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
