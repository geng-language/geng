#!/usr/bin/env python3
"""`.githooks/pre-commit` (docs/m1a-fmt.md §F25), run by git itself in a
repository of its own. `fmt.py` runs this as its eighth check."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GOOD = "module A exposing (x)\n\n\nx : Int\nx =\n    1\n"
BAD = "module A exposing (x)\n\nx : Int\nx =   1\n"
FIXTURE = "std/format/tests/testfiles/Declarations/A.dirty.geng"


class Hook(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.at = Path(self.dir.name)
        # none of the environment git gives a hook this may be run from
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
        self.git("init", "-q")
        for key, value in (("user.name", "t"), ("user.email", "t@example.com"), ("core.hooksPath", str(REPO / ".githooks"))):
            self.git("config", key, value)

    def tearDown(self) -> None:
        self.dir.cleanup()

    def git(self, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *args], cwd=cwd or self.at, env=self.env, capture_output=True, text=True)

    def write(self, name: str, text: str) -> None:
        path = self.at / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def commit(self, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
        return self.git("commit", "-m", "x", *args, cwd=cwd)

    def refused(self, done: subprocess.CompletedProcess, *names: str) -> None:
        self.assertNotEqual(done.returncode, 0, done.stderr)
        for name in names:
            self.assertIn(name, done.stderr)

    def taken(self, done: subprocess.CompletedProcess) -> None:
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_an_unformatted_source_is_refused_and_not_changed(self) -> None:
        self.write("src/A.geng", BAD)
        self.write("src/B.geng", GOOD)
        self.git("add", ".")
        done = self.commit()
        self.refused(done, "not formatted", "fmt src/A.geng")
        self.assertNotIn("src/B.geng", done.stderr)
        self.assertEqual((self.at / "src/A.geng").read_text(), BAD)
        self.taken(self.commit("--no-verify"))

    def test_a_formatted_source_is_taken(self) -> None:
        self.write("src/A.geng", GOOD)
        self.git("add", ".")
        self.taken(self.commit())

    def test_what_is_written_unformatted_on_purpose_is_taken(self) -> None:
        for name in (
            FIXTURE,
            FIXTURE.replace("dirty", "formatted"),
            "tools/format/tests/testfiles/RemoveUnusedImports/A.dirty.geng",
            "std/format/example/A.geng",
            "std/toml/tools/templates/A.geng",
            "corpus/accept/a/src/Main.geng",
            "docs/a.md",
        ):
            self.write(name, BAD)
        self.git("add", ".")
        self.taken(self.commit())
        self.assertEqual((self.at / FIXTURE).read_text(), BAD)

    def test_it_judges_what_is_staged_and_not_what_is_on_disk(self) -> None:
        self.write("src/A.geng", GOOD)
        self.git("add", ".")
        self.write("src/A.geng", BAD)
        self.taken(self.commit())
        self.git("add", ".")
        self.write("src/A.geng", GOOD)
        self.refused(self.commit(), "src/A.geng")

    def test_commit_with_a_and_from_a_directory_below(self) -> None:
        self.write("src/A.geng", GOOD)
        self.git("add", ".")
        self.taken(self.commit())
        self.write("src/A.geng", BAD)
        self.refused(self.commit("-a", cwd=self.at / "src"), "src/A.geng")

    def test_a_deleted_or_renamed_source(self) -> None:
        self.write("src/A.geng", BAD)
        self.write("src/B.geng", GOOD)
        self.git("add", ".")
        self.taken(self.commit("--no-verify"))
        self.git("mv", "src/B.geng", "src/C D.geng")
        self.git("rm", "-q", "src/A.geng")
        self.taken(self.commit())

    def test_a_source_it_cannot_read_is_refused_with_the_reason(self) -> None:
        self.write("src/A.geng", "module A exposing (x)\n\n\nx =\n    (1\n")
        self.git("add", ".")
        self.refused(self.commit(), "cannot read src/A.geng", "FAILED TO PARSE")

    def test_with_no_compiler_built_it_warns_and_lets_by(self) -> None:
        self.write("src/A.geng", BAD)
        self.git("add", ".")
        done = subprocess.run(
            [sys.executable, str(REPO / "harness" / "fmt.py"), "--staged", "--fmt-bin", str(self.at / "none")],
            cwd=self.at, env=self.env, capture_output=True, text=True,
        )  # fmt: skip
        self.assertEqual(done.returncode, 0)
        self.assertIn("was not checked", done.stderr)


if __name__ == "__main__":
    unittest.main()
