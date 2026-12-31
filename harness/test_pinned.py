#!/usr/bin/env python3
"""What `pinned.py` fetches, from repositories made here: no network.

    ./harness/test_pinned.py
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinned  # noqa: E402


class Fetch(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        top = Path(self.dir.name)
        self.repo = top / "them" / "it"
        self.repo.mkdir(parents=True)
        self.git("init", "-q")
        self.git("config", "uploadpack.allowAnySHA1InWant", "true")
        self.first = self.commit("one")
        self.commit("two")
        self.kept = pinned.WORK, dict(pinned.PINS)
        pinned.WORK = top / "pinned"
        pinned.PINS["it"] = ("them/it", self.first)
        self.github = f"file://{top}/"

    def tearDown(self):
        pinned.WORK = self.kept[0]
        pinned.PINS.clear()
        pinned.PINS.update(self.kept[1])
        self.dir.cleanup()

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *args], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, text: str) -> str:
        (self.repo / "said").write_text(text)
        self.git("add", "said")
        self.git("commit", "-q", "--no-verify", "-m", text)
        return self.git("rev-parse", "HEAD")

    def test_the_commit_and_not_the_branch(self):
        self.assertEqual((pinned.fetch("it", self.github) / "said").read_text(), "one")

    def test_one_that_is_here_needs_no_network(self):
        at = pinned.fetch("it", self.github)
        self.assertEqual(pinned.fetch("it", "file:///nowhere/"), at)

    def test_one_that_cannot_be_fetched_says_so_and_leaves_nothing(self):
        with self.assertRaisesRegex(pinned.Unfetched, "it: .* could not be fetched in 3 tries: .*nowhere"):
            pinned.fetch("it", "file:///nowhere/", wait=0)
        self.assertEqual(list(pinned.WORK.iterdir()), [])

    def test_a_short_commit_is_refused(self):
        short = Path(self.dir.name) / "pinned.tsv"
        short.write_text("it\tthem/it\tmain\tabc123\n")
        with self.assertRaises(SystemExit):
            pinned.read(short)


if __name__ == "__main__":
    unittest.main()
