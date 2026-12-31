#!/usr/bin/env python3
"""harness/tiers.py's table, held to what a change of each kind must run
(Dgmk143). `gates.py --changed` runs this first when the change touches the
gate runner; run it by hand with `python3 harness/test_tiers.py`."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gates  # noqa: E402
import jobsched as sched  # noqa: E402
import tiers  # noqa: E402

SCRIPTS = {argv[0]: g for g, argv in reversed(list(gates.GATES.items())) if argv[0] != "run.py"}


def select(*paths: str) -> tiers.Selection:
    return tiers.select(list(paths), SCRIPTS)


def families(sel: tiers.Selection) -> set[str]:
    """The families whose main target a selection runs."""
    return {f for f, d in tiers.FAMILIES.items() if d["main"][0] in sel.jobs}


class Memory(unittest.TestCase):
    def test_a_job_killed_at_its_cap_gets_a_higher_one(self) -> None:
        """`simulation` came to need 10 GB, was killed at the 6 GB its history
        gave it, and left no record (m4-self-host.md §SH99)."""
        with tempfile.TemporaryDirectory() as d:
            where = Path(d)
            history = sched.History(where / "history.json")
            history.data["eater"] = [{"code": 0, "wall": 1.0, "cpu": 1.0, "peak_mb": 10}]
            job = sched.Job("eater", [sys.executable, "-c", "x = bytearray(900 << 20)"], where / "log", cores=1, mem_mb=10, wall=1, cwd=where)
            floor, sched.CAP_FLOOR_MB = sched.CAP_FLOOR_MB, 200
            try:
                first = sched.run([job], history, ncpu=1, mem_budget_mb=8000, on_done=None, stats_dir=where)[0]
                self.assertTrue(first.oom)
                self.assertGreater(first.code, 0)
                again = history.need(job, 1)
                self.assertGreater(again.mem_mb * sched.CAP_FACTOR, 1000)
                self.assertEqual(sched.run([job], history, ncpu=1, mem_budget_mb=8000, on_done=None, stats_dir=where)[0].code, 0)
            finally:
                sched.CAP_FLOOR_MB = floor


class Tiers(unittest.TestCase):
    def test_a_source_of_the_repositorys_own_is_held_to_its_format(self) -> None:
        """The nightly run of 0dcf782e7 found one that was not, which the
        commit tier had let by (m4-self-host.md §SH109)."""
        path = "internal/passes/src/Geng/Pass/Inline.geng"
        sel = select(path)
        self.assertEqual(sel.filters["fmt"], {path})
        self.assertEqual(gates.narrow("fmt", [path, "accept/closures"]), ["-f", "accept/closures/", "-f", path])
        self.assertEqual(set(select(".githooks/pre-commit").jobs), {"fmt"})
        self.assertNotIn("fmt", select("internal/c-backend/runtime/geng_rt.c").jobs)

    def test_a_document_runs_nothing(self) -> None:
        sel = select("docs/m4-terminal.md", "CLAUDE.md", "harness/README.md")
        self.assertEqual(sel.jobs, {})
        self.assertEqual(len(sel.quiet), 3)

    def test_one_backend_runs_its_family_alone(self) -> None:
        sel = select("internal/c-backend/runtime/geng_rt.c")
        self.assertEqual(families(sel), {"c"})
        for job in ("run:geng-c", "optimize:geng-c", "native", "embed", "run:geng-c-gc", "run:geng-c-gcc"):
            self.assertIn(job, sel.jobs)
        self.assertEqual(families(select("internal/beam-backend/src/Beam/Emit.geng")), {"beam"})
        self.assertEqual(families(select("internal/js-backend/src/Geng/Js/Expression.geng")), {"js"})

    def test_a_package_extern_is_its_backend(self) -> None:
        self.assertEqual(families(select("std/log/src/Ext/geng_log.erl")), {"beam"})
        self.assertEqual(families(select("std/log/src/Ext/geng_log.c")), {"c"})
        self.assertEqual(families(select("std/log/src/Ext/Log.js")), {"js"})
        self.assertEqual(families(select("std/os/src/Ext/windows/geng_os_net.c")), {"c"})
        self.assertIn("suites", select("std/log/src/Ext/Log.js").jobs)

    def test_common_code_runs_every_family(self) -> None:
        for path in ("compiler/src/Main.geng", "internal/front/src/Geng/Front/Nitpick.geng", "std/core/src/Array.geng",
                     "harness/run.py", "somewhere/new.txt"):  # fmt: skip
            sel = select(path)
            self.assertEqual(families(sel), set(tiers.FAMILIES), path)
            self.assertIn("core-golden", sel.jobs, path)
            self.assertNotIn("run:geng-c-gc", sel.jobs, path)  # a variant is nightly's

    def test_a_pass_runs_the_pass_targets(self) -> None:
        sel = select("internal/passes/src/Geng/Pass/Float.geng")
        self.assertIn("run:geng-hs-without-float", sel.jobs)
        self.assertEqual(families(sel), set(tiers.FAMILIES))

    def test_a_case_runs_only_itself(self) -> None:
        sel = select("corpus/accept/closures/src/Main.geng", "corpus/accept/closures/expected.txt")
        self.assertEqual(sel.filters["run:geng-c"], {"accept/closures"})
        self.assertEqual(sel.filters["optimize:geng-beam"], {"accept/closures"})
        self.assertEqual(sel.filters["fmt"], {"accept/closures"})
        self.assertEqual(families(sel), set(tiers.FAMILIES))
        reject = select("corpus/reject/bad-import/expected.txt")
        self.assertNotIn("optimize:geng-hs", reject.jobs)
        self.assertEqual(reject.filters["run:geng-hs"], {"reject/bad-import"})

    def test_a_whole_run_wins_over_a_case(self) -> None:
        sel = select("corpus/accept/closures/expected.txt", "compiler/src/Main.geng")
        self.assertNotIn("run:geng-hs", sel.filters)
        self.assertEqual(sel.filters["fmt"], {"accept/closures", "compiler/src/Main.geng"})
        sel = select("compiler/src/Main.geng", "corpus/accept/closures/expected.txt")
        self.assertNotIn("run:geng-hs", sel.filters)

    def test_a_gate_script_is_that_gate(self) -> None:
        self.assertEqual(set(select("harness/refine.py").jobs), {"refine"})
        self.assertEqual(set(select("harness/suites.py").jobs), {"suites"})
        self.assertEqual(set(select("harness/gates.py").jobs), {"tiers"})

    def test_the_toolchain_is_the_nightly_set(self) -> None:
        self.assertTrue(select("devbox.lock").all)
        self.assertFalse(select("compiler/src/Main.geng").all)

    def test_the_parser_runs_the_fuzzers(self) -> None:
        self.assertIn("fmt-fuzz", select("internal/front/src/Geng/Front/Parser/Expression.geng").jobs)
        self.assertNotIn("fmt-fuzz", select("compiler/src/Main.geng").jobs)

    def test_what_builds_the_compiler_is_held_to_the_bootstrap(self) -> None:
        for path in ("compiler/src/Main.geng", "internal/front/src/Geng/Front/Make.geng", "std/core/src/Array.geng",
                     "internal/passes/src/Geng/Pass/Lint.geng", "internal/c-backend/src/C/Emit.geng"):  # fmt: skip
            self.assertIn("stage0", select(path).jobs, path)
        self.assertNotIn("stage0", select("internal/js-backend/src/Geng/Js/Name.geng").jobs)

    def test_every_path_named_exists(self) -> None:
        """A rule whose paths are gone would leave what took their place to
        the common rule, as the compiler in Haskell's did when it was removed."""
        root = HERE.parent
        files = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True).stdout.split("\n")
        for patterns, _, _ in tiers.RULES:
            for p in patterns:
                self.assertTrue(any(tiers.fnmatch.fnmatchcase(f, p) for f in files), p)

    def test_every_job_named_exists(self) -> None:
        """A job the table names is a gate, or a target of `run` or
        `optimize` that run.py has: a renamed target, or a family added
        without its target, fails here rather than running nothing."""
        out = subprocess.run([sys.executable, str(HERE / "run.py"), "--list-targets"],
                             capture_output=True, text=True, check=True).stdout  # fmt: skip
        targets = {line.split()[0] for line in out.splitlines() if line and not line[0].isspace()}
        named = {j for words in tiers.WORDS.values() for j in words}
        named |= {w for _, needs, _ in tiers.RULES for w in needs if w not in tiers.WORDS and w != "all"}
        for job in sorted(named - {"tiers"}):
            gate, _, target = job.partition(":")
            self.assertIn(gate, gates.GATES, job)
            if target:
                self.assertIn(target, targets, job)
                if gate == "optimize":
                    self.assertIn(target, gates.OPTIMIZE_TARGETS, job)


if __name__ == "__main__":
    unittest.main()
