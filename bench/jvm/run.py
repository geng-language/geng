#!/usr/bin/env python3
"""The JVM backend against native and node (`docs/m6-jvm.md` §JV11).

    ./bench/jvm/run.py [-f pattern] [--runs N] [--strings | --arrays]

Each program in `bench/jvm/run/` has an `answer`. It is built three ways with
`--optimize`, all from the same front end, and each is run whole, from starting
the process to its end: what is printed is the best wall time of the runs, that
run's processor time, over every thread, and its largest resident size. The
answers must agree, and be the recorded one. The JVM gets a 2 GiB heap and its
own defaults otherwise; its start and its warming up are in the time.

`--strings` runs `bench/jvm/strings/run/` instead, on the JVM three times: with
the runtime's `Str`, a rope, and with each of the two beside it. `--arrays` does
the same with `bench/jvm/arrays/` and the runtime's `Arr`.
"""

import argparse
import os
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "harness"))
import jvm  # noqa: E402
import native  # noqa: E402
import run  # noqa: E402

HERE = Path(__file__).resolve().parent
jvm.WORK = REPO / ".harness-work" / "jvm-bench"


def measure(cmd: list[str]) -> tuple[float, float, int, str, int]:
    with tempfile.TemporaryFile() as out:
        began = time.monotonic()
        pid = os.posix_spawn(cmd[0], cmd, os.environ, file_actions=[(os.POSIX_SPAWN_DUP2, out.fileno(), 1)])
        _, status, use = os.wait4(pid, 0)
        wall = time.monotonic() - began
        out.seek(0)
        return wall, use.ru_utime + use.ru_stime, use.ru_maxrss // 1024, out.read().decode().strip(), os.waitstatus_to_exitcode(status)


def built(name: str, program: native.Program) -> str:
    target = run.TARGETS[name]
    at = jvm.WORK / program.name / name
    native.stage(target, program, at)
    made = native.sh(target.compile_cmd("Main", "app"), at, target.env())
    if made.returncode != 0:
        raise SystemExit(f"{program.name} does not build for {name}:\n{made.stdout}{made.stderr}")
    return str(at / "app")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("-f", "--filter")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--strings", dest="what", action="store_const", const="strings")
    parser.add_argument("--arrays", dest="what", action="store_const", const="arrays")
    args = parser.parse_args()
    native.PROGRAMS = HERE / args.what / "run" if args.what else HERE / "run"
    jvm.WORK = jvm.WORK / (args.what or "run")
    jvm.WORK.mkdir(parents=True, exist_ok=True)
    run.OPTIMIZE = False
    driver, java = jvm.build_driver(), jvm.java_home(None)
    run.OPTIMIZE = True
    runtime = jvm.build_runtime(java)
    others = {f.parent.name: jvm.build_runtime(java, f"runtime-{f.parent.name}", f) for f in sorted((HERE / args.what).glob("*/*.java"))} if args.what else {}
    programs = native.collect(args.filter)

    def commands(p: native.Program) -> dict[str, list[str]] | str:
        path, said = jvm.build(driver, runtime, p)
        if path is None:
            return said
        beside = {}
        for name, classes in others.items():
            beside[f"jvm {name}"] = path.with_name(f"{name}.jar")
            jvm.jar(beside[f"jvm {name}"], [path.parent / "classes", classes])
        node = [str(run.devbox_bin() / "node"), "--stack-size=50000"]
        return {
            "native": [built("geng-c", p)],
            "node": [*node, built("geng-hs", p)],
            "jvm": [str(java / "bin/java"), "-Xmx2g", "-jar", str(path)],
            **{name: [str(java / "bin/java"), "-Xmx2g", "-jar", str(at)] for name, at in beside.items()},
        }

    with ThreadPoolExecutor(3) as pool:
        ready = list(pool.map(commands, programs))
    wrong = 0
    print(f"{'':9}{'':11}{'wall s':>8}{'cpu s':>8}{'MiB':>7}")
    for p, cmds in zip(programs, ready):
        if isinstance(cmds, str):
            print(p.name, cmds)
            wrong += 1
            continue
        for name, cmd in cmds.items():
            best = min(measure(cmd) for _ in range(args.runs))
            ok = best[4] == 0 and best[3] == p.expected
            wrong += not ok
            print(f"{p.name:9}{name:11}{best[0]:8.2f}{best[1]:8.2f}{best[2]:7}" + ("" if ok else f"  exited {best[4]} with {best[3]!r}, not {p.expected!r}"), flush=True)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
