#!/usr/bin/env python3
"""Run every gate at once, each into a log of its own.

    ./harness/gates.py                    # all twenty-six, fmt-fuzz among them
    ./harness/gates.py --release          # and the release set: gen, semver-oracle
    ./harness/gates.py --build            # `devbox run build` in the fork first
    ./harness/gates.py -g core-golden -g fmt
    ./harness/gates.py -j 4               # each job's own worker count (default 3)
    ./harness/gates.py --plan             # the jobs, what each needs, run nothing

`CLAUDE.md` names the gates, and a change is not finished until all of them
agree. Each gate is a job, and `run` and `optimize` are a job per target,
since `run.py` runs its thirteen targets one after another and as one job it
was the longest gate by an hour, with most of the machine idle beside it.
`jobsched.py` runs the jobs: a job starts when its cores and memory fit in what
the running ones leave free, the longest first, each in a systemd scope of
its own with a memory cap. What a job needs is learned: each run records
every job's wall time, CPU time and peak memory in
`.harness-work/gates/history.json`, and the next run schedules by them
(`harness/README.md`, "Running the gates together", Dnene24).

What makes running them at once safe is written down in the same section:
every gate, and every one of `run.py`'s targets, has a work directory of its
own, a gate that deletes a compiler cache gives each worker a `GENG_HOME` of
its own, and the one cache every gate shares, the dependencies' artifacts
under `~/.cache/geng`, is written by rename (D101).

**`suites` runs first, alone** (`m1b-test.md` §TS10.6). Some of the packages'
own tests measure wall-clock time: `core`'s integration tests hold
`Task.concurrent` to a bound, and `compiler-node`'s lock tests race two
processes. At a load average of 20 they failed while the other gates ran
beside them, and passed alone. So the one gate that measures time is given a
quiet machine, and the others start when it is done.

The logs are `.harness-work/gates/<gate>.log`; a split gate's parts are in
`parts/`, and its log is theirs put together, ending in their counts added
up. Each gate's last line is printed when it finishes, then what every job
cost, and the run fails if any gate does.
"""

from __future__ import annotations

import argparse
import math
import os
import re
import shlex
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jobsched as sched  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
LOGS = REPO / ".harness-work" / "gates"
FORK = REPO / "compiler"

# In the order `CLAUDE.md` lists them. `run.py` has always taken `-j`; the other
# gates that compile case after case took it when this driver was written, and
# `native.py` has ten programs and the primitive differential, three compiles each, and runs in about two minutes. `proto.py` runs the front
# end once per `.proto` file and takes about ten seconds (`m1b-protobuf.md` §Q17).
# `suites.py` builds and runs seven packages' own suites, and `-j` is how many
# of them at once. `beam.py` compiles the BEAM runtime and runs its rules, and
# then compiles every accept case to a stage directory and holds the Geng
# linker to the compiler's own link; `-j` is how many cases at once. `fmt-fuzz.py` builds the formatter's CLI and runs its
# fuzzers over Geng's syntax, and `-j` is each fuzzer's workers
# (`m1a-fmt.md` §F18); `scaling.py` counts each sweep probe's work at three
# sizes, and `-j` is how many points run at once (`m3-scaling.md` §SG10); it builds the CLI's `app` that `suites`' `format-cli`
# also builds, which is safe because `suites` runs alone, first.
GATES = {
    "run": ["run.py"],
    # D659: the accept cases under `--optimize`, on the three targets a
    # program ships to, in a work directory of its own (m3-closeout.md §CL11).
    "optimize": ["run.py", "--optimize", "-k", "accept", "-t", "geng-hs", "-t", "geng-beam", "-t", "geng-c"],
    "core-golden": ["core-golden.py"],
    "fmt": ["fmt.py"],
    "native": ["native.py"],
    "wire": ["wire.py"],
    "cache": ["cache.py"],
    "proto": ["proto.py"],
    "resolve": ["resolve.py"],
    # The refinement checker's reports over corpus/refine/ (m4-refine.md §RF19).
    "refine": ["refine.py"],
    # Every question the checker puts to its solver, put to Z3 (m4-refine.md §RF25, D803).
    "oracle": ["oracle.py"],
    # The ownership checker's refusals over corpus/own/, each case built cold
    # and warm (m4-own.md §OW27).
    "own": ["own.py"],
    # The quadratic shapes report over corpus/quad/ (m4-quadratic.md §QD12, D1070).
    "quad": ["quad.py"],
    # corpus/browser/ in Playwright's Chromium, Firefox and WebKit (browser.md
    # §BR8, D1098).
    "browser": ["browser.py"],
    # `geng generate docs` on every standard package, and corpus/docs/ (geng-doc.md
    # §DC11, Dgmk43-Dgmk46).
    "docs": ["docs.py"],
    "suites": ["suites.py"],
    "beam": ["beam.py"],
    "embed": ["embed.py"],
    # The JVM: the accept corpus by `geng make`, the runtime, `geng make` by
    # hand, and every JAR through Android's D8 (m6-jvm.md §JV22).
    "jvm": ["jvm.py"],
    "scaling": ["scaling.py"],
    # harness/simulation/check.sh: the simulation build and `geng simulate`
    # beyond what a corpus case can hold (m4-simulation.md §SM12-§SM28;
    # releasing.md Dgmk93).
    "simulation": ["simulation.py"],
    # The bootstrap from the released compiler compiler/stage0.env pins:
    # stages 1, 2 and 3 cold, and stage 3 is stage 2 byte for byte
    # (m4-self-host.md §SH11, Dnene185).
    "stage0": ["stage0.py"],
    # What geng prints when it refuses, in every form, and the wording of every
    # error it has (m4-self-host.md §SH91, Dnene234).
    "reports": ["reports.py"],
    # A few programs' JavaScript held to recordings, and the backend in Geng to
    # the binary's own over the corpus, every file byte for byte, dev and
    # --optimize (m4-self-host.md §SH17 and §SH91, Dnene190).
    "js": ["js.py"],
    # What the compiler writes for other programs: every accept case's source
    # map and every reject case's JSON report, read back strictly
    # (m4-test-gaps.md §TG6.3).
    "outputs": ["outputs.py"],
    # The gates that hold the version, run in scratch trees at two versions no
    # release has had, and the version written only where set-version writes
    # it (m4-test-gaps.md §TG6.7).
    "rehearse": ["rehearse.py"],
    "fmt-fuzz": ["fmt-fuzz.py"],
    # The release set (m4-test-gaps.md §TG6.14, Dgmk139): before a release,
    # not on every run. Generated programs on the three targets a program
    # ships to (§TG6.12), and `geng package diff` held to a consumer (§TG6.13).
    "gen": ["gen.py"],
    "semver-oracle": ["semver_oracle.py"],
}
# The gates a run leaves out unless `--release` or `-g` names them.
RELEASE = ("gen", "semver-oracle")
TAKES_JOBS = {"run", "optimize", "core-golden", "fmt", "wire", "cache", "suites", "beam", "embed", "jvm", "scaling", "reports", "js", "outputs", "rehearse", "fmt-fuzz", "gen"}


# Gates that measure wall-clock time, and so run alone before the rest.
QUIET = ("suites",)


def last_line(path: Path) -> str:
    lines = [l for l in path.read_text(errors="replace").splitlines() if l.strip()]
    return lines[-1].strip() if lines else ""


# The first guess at each gate's wall time, in seconds, from the run of
# 2026-11-08 (all eighteen together); only the order of the first scheduled
# run uses it, and the history replaces it after that.
FIRST_WALL = {
    "run": 5080, "optimize": 2229, "core-golden": 1699, "fmt": 2092, "native": 520,
    "wire": 1182, "cache": 1692, "proto": 16, "resolve": 62, "refine": 211,
    "oracle": 214, "own": 207, "quad": 50, "browser": 310, "docs": 120, "suites": 135,
    "beam": 1080, "embed": 2137, "jvm": 600, "scaling": 2113, "simulation": 600, "stage0": 70, "reports": 110, "js": 1500, "outputs": 600, "rehearse": 3800, "fmt-fuzz": 2100,
    "gen": 1500, "semver-oracle": 90,
}  # fmt: skip

# The two gates split into a job per target: `run.py` runs its targets one
# after another, so as one job it is the longest gate by an hour, with the
# machine idle beside it. Each target builds in a work directory of its own
# (`run.py`'s `WORK / target.name`; `--optimize`'s under `optimize/`), so
# they can run at once.
OPTIMIZE_TARGETS = ["geng-hs", "geng-beam", "geng-c"]
SPLIT = {"run", "optimize"}

# Each `run.py` target first builds one small case, alone, so that `core` and
# the shell's packages are compiled into `~/.cache/geng` once: their artifacts
# are filed under a key of the compiler build, so after every rebuild of the
# fork the cache is cold, and a target's workers, and every gate sharing the
# real cache, would otherwise each compile them at the same moment (D101 makes
# that safe, not free). A warm job's failure does not hold anything back: it
# exits 0, and the gate that needs the target shows what is wrong. `stock-gren`
# has none: it is the published compiler, with a cache of its own.
WARM_CASE = "accept/annotated-literals"
# The gates that build in the real `~/.cache/geng`, and the target whose warm
# job they wait for; the others make a `GENG_HOME` of their own.
WARMED_BY = {
    "wire": "geng-hs", "beam": "geng-beam", "native": "geng-c", "embed": "geng-c",
    "scaling": "geng-c", "simulation": "geng-hs",
}  # fmt: skip

# The gates whose work runs in systemd scopes of their own, outside their
# job's cgroup (`scaling`'s measured runs are `sweep.capped`'s), so what their
# history says they used is less than they use.
ESCAPES = {"native", "jvm", "oracle", "own", "suites", "scaling"}

# A job that would take more than about half the shortest run the machine
# allows gets more workers, as many as bring it under that, up to this many:
# the longest job is the floor of the run, and in the first scheduled run it
# was `fmt` with three workers, 2,602 s, over the 2,358 s the CPU set.
MAX_WORKERS = 8

HISTORY = LOGS / "history.json"
PARTS = LOGS / "parts"

# Gates that stay on this machine when another is given (`--remote`):
# `suites` and `scaling` measure time and instructions, which are the
# machine's; `wire` writes its reports into the repository; `browser` needs
# Playwright's browsers, installed here. Every other gate, and each part of
# `run` and `optimize`, reads the repository and writes only its work
# directory and its log, so it may run in a mirror there (Dnene28).
LOCAL_ONLY = {"suites", "scaling", "wire", "browser"}
# What the mirror leaves out: the vendored checkouts' git history (this one's
# is kept, 51 MB: `fmt` lists its files with `git ls-files`), the compilers'
# caches, the gates' work, and this machine's devbox: the mirror has its own,
# installed there from this checkout's `devbox.json` whenever `devbox.lock`
# differs from the one it was installed from (`.devbox/synced.lock`), so that
# a package added here is there too and nothing of the remote's own
# checkout is used or changed (Dnene33).
SYNC_INCLUDES = ["/.git"]
SYNC_EXCLUDES = [".git", ".gren", ".geng", "dist-newstyle", ".harness-work", ".devbox", "__pycache__", "erl_crash.dump"]


def remote_host(name: str) -> sched.Host:
    """A remote host: its cores, three quarters of its memory, and the mirror's
    path, under `~/geng-gates/` there, named after this machine."""
    out = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", name,
                          "nproc; grep MemTotal /proc/meminfo; echo $HOME"],
                         capture_output=True, text=True, timeout=30)  # fmt: skip
    lines = out.stdout.split("\n")
    if out.returncode != 0 or len(lines) < 3:
        sys.exit(f"gates.py: cannot reach {name} by ssh:\n{out.stderr}")
    # The mirror's path is as long as this checkout's: an expectation that
    # holds a path the compiler wrapped at 80 columns before the harness
    # wrote `{WORK}` over it wraps where it did here only then.
    prefix = f"{lines[2].strip()}/geng-gates/"
    room = len(str(REPO)) - len(prefix)
    if room < 1:
        sys.exit(f"gates.py: {name}'s home is too long for a mirror as long as {REPO}")
    root = prefix + (socket.gethostname() + "x" * room)[:room]
    return sched.Host(name, ncpu=int(lines[0]), mem_mb=int(lines[1].split()[1]) // 1024 * 3 // 4,
                      root=root, home=f"{root}-home", local_root=REPO)  # fmt: skip


def sync_job(h: sched.Host, after: list[str]) -> sched.Job:
    """The mirror brought up to this checkout, as it is, before any job there."""
    excludes = " ".join([*(f"--include={shlex.quote(i)}" for i in SYNC_INCLUDES),
                         *(f"--exclude={shlex.quote(e)}" for e in SYNC_EXCLUDES)])  # fmt: skip
    install = (
        f"cd {h.root} && {{ test -L .devbox && rm .devbox; "
        "cmp -s devbox.lock .devbox/synced.lock || { devbox install && cp devbox.lock .devbox/synced.lock; }; }"
    )
    script = (
        f"ssh -o BatchMode=yes {h.name} 'mkdir -p {h.root} {h.home}' && "
        f"rsync -a --delete {excludes} ./ {h.name}:{h.root}/ && "
        f"ssh -o BatchMode=yes {h.name} {shlex.quote(install)}"
    )
    return sched.Job(f"sync:{h.name}", ["sh", "-c", script], PARTS / f"sync-{h.name}.log", cores=1, mem_mb=512,
                     wall=30, after=after, group="sync", cwd=REPO, beside_alone=True)  # fmt: skip


def ready_targets() -> tuple[list[str], list[str]]:
    """`run.py`'s targets that can run here, and the ones it would skip."""
    out = subprocess.run(
        [sys.executable, str(HERE / "run.py"), "--list-targets"], capture_output=True, text=True, cwd=REPO
    ).stdout
    ready, skipped = [], []
    for line in out.splitlines():
        if not line or line[0].isspace():
            continue
        name, _, status = line.partition(" ")
        (ready if status.strip() == "ready" else skipped).append(name)
    return ready, skipped


def workers_for(name: str, default: int, history: sched.History, aim: float) -> int:
    wall = history.wall_for(name, default)
    if wall is None:
        return default
    return max(default, min(MAX_WORKERS, math.ceil(default * wall / aim)))


def jobs_for(names: list[str], default_workers: int, build: bool, history: sched.History, ncpu: int,
             hosts: list[sched.Host] | None = None) -> list[sched.Job]:  # fmt: skip
    jobs: list[sched.Job] = []
    hosts = hosts or []
    aim = max(600.0, history.cpu_total() / ncpu / 2)
    first = ["build"] if build else []
    if build:
        jobs.append(sched.Job("build", ["devbox", "run", "build"], LOGS / "build.log", cores=16, mem_mb=16384,
                              wall=600, group="build", cwd=FORK))  # fmt: skip
    ready = None
    warmed: set[str] = set()

    def warm(t: str) -> str:
        if t not in warmed:
            warmed.add(t)
            run = [sys.executable, str(HERE / "run.py"), "-t", t, "-f", WARM_CASE, "-j", "1"]
            jobs.append(sched.Job(f"warm:{t}", ["sh", "-c", '"$@"; exit 0', "sh", *run],
                                  PARTS / f"warm-{t}.log", cores=1, mem_mb=2048, wall=60,
                                  after=list(first), group="warm", cwd=REPO))  # fmt: skip
        return f"warm:{t}"

    for g in names:
        script = str(HERE / GATES[g][0])
        if g in SPLIT:
            if g == "run":
                if ready is None:
                    ready, skipped = ready_targets()
                    for t in skipped:
                        print(f"run: skipping target {t}, which is not ready here")
                # `jvm` runs `geng-jvm`'s.
                targets = [t for t in ready if t != "geng-jvm"]
            else:
                targets = OPTIMIZE_TARGETS
            for t in targets:
                workers = workers_for(f"{g}:{t}", default_workers, history, aim)
                cmd = [sys.executable, script, *GATES[g][1:]]
                # `optimize`'s own `-t`s name all three; this job is one.
                cmd = [c for i, c in enumerate(cmd) if not (c == "-t" or (i > 0 and cmd[i - 1] == "-t"))]
                cmd += ["-t", t, "-j", str(workers)]
                jobs.append(sched.Job(f"{g}:{t}", cmd, PARTS / f"{g}-{t}.log", cores=workers, mem_mb=4096,
                                      wall=FIRST_WALL[g] / max(1, len(targets)), after=[*first, *([warm(t)] if t != "stock-gren" else [])], group=g, cwd=REPO,
                                      workers=workers))  # fmt: skip
            continue
        cmd = [sys.executable, script, *GATES[g][1:]]
        workers = workers_for(g, default_workers, history, aim) if g in TAKES_JOBS else None
        if workers:
            cmd += ["-j", str(workers)]
        after = list(first)
        # `scaling` builds the CLI's `app`, which `suites`' `format-cli` builds too.
        if g == "scaling" and "suites" in names:
            after.append("suites")
        if g in WARMED_BY:
            after.append(warm(WARMED_BY[g]))
        jobs.append(sched.Job(g, cmd, LOGS / f"{g}.log", cores=workers if g in TAKES_JOBS else 1, mem_mb=4096,
                              wall=FIRST_WALL.get(g, 300), after=after, alone=g in QUIET, group=g, cwd=REPO,
                              workers=workers, escapes=g in ESCAPES))  # fmt: skip
    # Each host's mirror is synced once the build is done, and every job that
    # may run there waits for it.
    syncs = [sync_job(h, ["build"] if build else []) for h in hosts]
    for j in jobs:
        if hosts and j.group not in LOCAL_ONLY and j.group not in ("build", "warm"):
            j.remote = True
            j.after = [*j.after, *(x.name for x in syncs)]
    return jobs + syncs


SUMMARY = re.compile(r"^(\d+) case-runs: (.*)$")


def combine(group: str, outcomes: list[sched.Outcome]) -> None:
    """A split gate's parts, written as one log, ending in the counts added up."""
    total = 0
    counts: dict[str, int] = {}
    with (LOGS / f"{group}.log").open("w") as out:
        for o in outcomes:
            text = o.job.log.read_text(errors="replace") if o.job.log.exists() else ""
            out.write(text)
            m = SUMMARY.match(last_line(o.job.log)) if o.job.log.exists() else None
            if m:
                total += int(m[1])
                for part in m[2].split(", "):
                    n, _, what = part.partition(" ")
                    if n.isdigit():
                        counts[what] = counts.get(what, 0) + int(n)
            elif o.code != 0:
                out.write(f"\n{o.job.name}: {'did not run' if o.code < 0 else 'failed'}\n")
        bad = [o.job.name.split(":", 1)[1] for o in outcomes if o.code != 0]
        line = f"{total} case-runs: " + ", ".join(f"{n} {w}" for w, n in counts.items())
        if bad:
            line += f"; failed: {', '.join(bad)}"
        out.write("\n" + line + "\n")


def fmt_mb(mb: int | None) -> str:
    return "?" if mb is None else f"{mb / 1024:.1f}G"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-g", "--gate", action="append", choices=list(GATES), help="gate(s) to run")
    ap.add_argument("--release", action="store_true", help="the release set too: " + ", ".join(RELEASE))
    ap.add_argument("--build", action="store_true", help="devbox run build in the fork first")
    ap.add_argument("-j", "--jobs", type=int, default=3, help="workers inside each job that takes them (default 3)")
    ncpu, mem_total = sched.machine()
    ap.add_argument("--cpus", type=int, default=ncpu, help=f"cores to schedule over (default {ncpu})")
    ap.add_argument("--mem", type=float, default=round(mem_total * 0.75 / 1024),
                    help="GiB of memory to schedule over (default 3/4 of the machine's)")  # fmt: skip
    ap.add_argument("--plan", action="store_true", help="print the jobs and what each needs, and run nothing")
    ap.add_argument("--remote", action="append", metavar="HOST",
                    help="another machine to run jobs on, by ssh (default: $GENG_GATES_REMOTE, comma-separated)")  # fmt: skip
    ap.add_argument("--local", action="store_true", help="no remote host, whatever $GENG_GATES_REMOTE says")
    args = ap.parse_args()
    remotes = [] if args.local else (args.remote or [r for r in os.environ.get("GENG_GATES_REMOTE", "").split(",") if r])
    hosts = [remote_host(r) for r in remotes]

    LOGS.mkdir(parents=True, exist_ok=True)
    names = args.gate or [g for g in GATES if args.release or g not in RELEASE]
    history = sched.History(HISTORY)
    jobs = jobs_for(names, args.jobs, args.build, history, args.cpus, hosts)

    if args.plan:
        needs = {j.name: history.need(j, args.cpus) for j in jobs}
        rank = sched.ranks({j.name: j for j in jobs}, needs)
        print(f"{'job':28} {'cores':>5} {'memory':>7} {'wall':>6} {'chain':>6}  from")
        for j in sorted(jobs, key=lambda j: -rank[j.name]):
            n = needs[j.name]
            print(f"{j.name:28} {n.cores:5} {fmt_mb(n.mem_mb):>7} {n.wall:6.0f} {rank[j.name]:6.0f}  "
                  f"{'history' if n.learned else 'first guess'}")  # fmt: skip
        return 0

    print(f"running {', '.join(names)}: {len(jobs)} jobs over {args.cpus} cores and {args.mem:.0f}G"
          + "".join(f", and {h.ncpu} cores and {h.mem_mb // 1024}G on {h.name}" for h in hosts)
          + f"; logs in {LOGS.relative_to(REPO)}/")  # fmt: skip
    sys.stdout.flush()
    start = time.monotonic()
    groups: dict[str, list[sched.Job]] = {}
    for j in jobs:
        groups.setdefault(j.group, []).append(j)
    finished: dict[str, list[sched.Outcome]] = {}
    failed: list[str] = []

    def on_done(o: sched.Outcome) -> None:
        g = o.job.group
        finished.setdefault(g, []).append(o)
        if o.oom:
            print(f"         {o.job.name} hit its memory cap and was killed: see {o.job.log.relative_to(REPO)}")
        if len(finished[g]) < len(groups[g]):
            return
        outs = sorted(finished[g], key=lambda x: [j.name for j in groups[g]].index(x.job.name))
        if g in SPLIT:
            combine(g, outs)
        ok = all(x.code == 0 for x in outs)
        if not ok:
            failed.append(g)
        took = time.monotonic() - start
        status = "  ok  " if ok else (" skip " if all(x.code < 0 for x in outs) else " FAIL ")
        print(f"[{status}] {g:12} {took:5.0f}s  {last_line(LOGS / f'{g}.log') if (LOGS / f'{g}.log').exists() else ''}")
        sys.stdout.flush()

    outcomes = sched.run(jobs, history, ncpu=args.cpus, mem_budget_mb=int(args.mem * 1024),
                         on_done=on_done, stats_dir=PARTS, hosts=hosts)  # fmt: skip
    history.save()
    wall = time.monotonic() - start

    # What each job cost, and the floor the machine sets: all the CPU time
    # spread over every core, or the longest job, whichever is more.
    ran = [o for o in outcomes if o.code >= 0]
    cpu = sum(o.cpu or 0 for o in ran if not o.host)
    longest = max((o.wall for o in ran), default=0)
    print(f"\n{'job':28} {'start':>6} {'wall':>6} {'cores':>6} {'peak':>7}  where")
    for o in sorted(ran, key=lambda o: o.started):
        avg = f"{o.cpu / o.wall:.1f}" if o.cpu and o.wall else "?"
        print(f"{o.job.name:28} {o.started - start:6.0f} {o.wall:6.0f} {avg:>6} {fmt_mb(o.peak_mb):>7}  {o.host or 'here'}")
    print(f"\nCPU time {cpu / 3600:.1f} core-hours; the floor is {max(cpu / args.cpus, longest):.0f}s "
          f"(CPU over {args.cpus} cores {cpu / args.cpus:.0f}s, longest job {longest:.0f}s)")  # fmt: skip
    print(f"\n{len(names) - len(failed)}/{len(names)} gates pass in {wall:.0f}s")
    if failed:
        print("failed: " + ", ".join(f"{n} ({(LOGS / f'{n}.log').relative_to(REPO)})" for n in failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
