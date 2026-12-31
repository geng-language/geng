#!/usr/bin/env python3
"""What `jobsched.py` schedules a job for, from its history.

    ./harness/test_jobsched.py
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jobsched as sched  # noqa: E402


def need(runs: list[dict], **job) -> sched.Need:
    with tempfile.TemporaryDirectory() as d:
        at = Path(d) / "history.json"
        at.write_text(json.dumps({"g": runs}))
        return sched.History(at).need(sched.Job("g", ["true"], Path(d) / "g.log", **job), 16)


SMALL = {"code": 0, "wall": 900.0, "cpu": 2600.0, "peak_mb": 1700}


class Memory(unittest.TestCase):
    def test_learned(self):
        self.assertEqual(need([SMALL]).mem_mb, int(1700 * sched.MEM_MARGIN) + 256)

    def test_a_job_that_grew_is_given_its_least(self):
        self.assertEqual(need([SMALL] * 3, mem_mb=10240, least_mb=10240).mem_mb, 10240)

    def test_more_than_its_least_is_learned(self):
        self.assertGreater(need([{**SMALL, "peak_mb": 12000}], least_mb=10240).mem_mb, 12000)

    def test_killed_at_its_cap_it_is_given_more(self):
        killed = {"code": 1, "oom": True, "wall": 3264.5, "peak_mb": 6144}
        self.assertGreater(need([SMALL, killed]).mem_mb, 6144)


if __name__ == "__main__":
    unittest.main()
