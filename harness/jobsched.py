"""A small scheduler for a graph of jobs on one machine, and on others it
can reach by ssh.

Each job declares the cores and memory it needs and the jobs it waits on.
The scheduler starts a ready job when its cores and memory fit in what the
running jobs leave free, the jobs on the longest remaining chain first, and
runs each one in a systemd scope of its own capped at a multiple of what it
needs, so one job that grows cannot take the machine down with it.

What a job needs is learned: every run records each job's wall time, CPU
time and peak memory (`jobwrap.py` reads them from the job's cgroup) into a
history file, and the next run schedules by those numbers rather than by the
job's declaration, which is only the first guess. `gates.py` is the user;
`harness/README.md`, "Running the gates together", says what it does.

A **remote host** (`Host`) is another machine with a copy of the repository,
a mirror `gates.py` syncs before the jobs that may run there. A job marked
`remote` starts here when it fits and there when it does not: the same
command, under the same `jobwrap.py` in a systemd scope there, its paths
moved to the mirror's and its output streamed back into its log here. The
remote machine's own load, read by ssh every few seconds, is counted as this
one's is, since others may be using it ("Gates on another machine",
Dnene28).
"""

from __future__ import annotations

import json
import os
import shlex
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent

# What a run keeps of a job's history, and what the scheduler adds on top of a
# learned peak before it trusts it: the peak moves a little from run to run.
KEEP = 5
MEM_MARGIN = 1.25
# A job's systemd cap, as a multiple of what it is scheduled for, and never
# below the floor: the cap is there for the job that runs away, not to make a
# job that grew a little fail.
CAP_FACTOR = 2.5
CAP_FLOOR_MB = 6144
# A job not yet measured is capped here: high, since its first guess is a guess.
CAP_UNMEASURED_MB = 16384
# How busy the machine is, as well as what the jobs declared: a job with three
# workers runs compilers with threads of their own, and a declaration (or a
# history taken on a crowded machine, where wall time stretches and CPU over
# wall comes out low) can be far under what it uses. So a job also starts only
# when the threads ready to run, smoothed, leave room for it.
SMOOTH = 0.3
# And a job takes seconds to show in the load, so while jobs run, one more
# starts at most this often.
SETTLE = 3.0


def runnable() -> int:
    """Threads ready to run now, from `/proc/loadavg`'s fourth field, less this one."""
    try:
        return max(0, int(Path("/proc/loadavg").read_text().split()[3].split("/")[0]) - 1)
    except (OSError, ValueError, IndexError):
        return 0


@dataclass
class Job:
    name: str
    cmd: list[str]
    log: Path
    cores: int = 1  # the first guess, before there is a history
    mem_mb: int = 2048  # the first guess
    wall: float = 300.0  # the first guess, for ordering only
    after: list[str] = field(default_factory=list)
    alone: bool = False  # nothing else runs beside it (it measures time)
    group: str = ""  # the gate it is part of
    cwd: Path | None = None
    # The workers it was given (`-j`), for a job that takes them: its history
    # is per worker, so a run with more workers is scheduled for them.
    workers: int | None = None
    # Its work runs in systemd scopes of its own, outside its cgroup, so what
    # it learns understates it: schedule it at least at its declaration.
    escapes: bool = False
    # Never scheduled for less, whatever it learned: a job that grew has runs in
    # its history from when it was smaller, and their cap would kill it.
    least_mb: int = 0
    # It may run on a remote host: it reads the repository and writes only
    # its work directory and its log.
    remote: bool = False
    # It may start beside a job that runs alone: it is light enough not to
    # disturb what that job measures (a sync, mostly the network).
    beside_alone: bool = False
    # It runs only some of its gate's cases (`gates.py --changed`): its
    # memory is read from its history, but not its time, and it writes none,
    # so that the whole job is still scheduled by whole runs.
    narrowed: bool = False


@dataclass
class Host:
    """A machine reached by ssh, with a mirror of the repository at `root`."""

    name: str  # the ssh destination
    ncpu: int
    mem_mb: int
    root: str  # the mirror's path there
    home: str  # the GENG_HOME jobs there use, the mirror's own
    local_root: Path  # the repository here, whose paths a job's command names
    # How much longer a job takes there than here: a job goes there only
    # when, that much longer, it is not the longest chain left. gmktec7's
    # second run measured 0.85 to 1.1 (`run:geng-hs-staged` 722 s here, 605 s
    # there; `run:geng-beam` 548 s and 602 s); at 1.3, from a first run where
    # it was crowded too, it sat idle for 17 minutes (Dnene28).
    slow: float = 1.1
    used_cores: int = 0
    used_mem: int = 0
    busy: float = 0.0
    polled: float = 0.0

    def load(self) -> float:
        """Threads ready to run there, as `runnable` counts them here."""
        try:
            out = subprocess.run(["ssh", "-o", "BatchMode=yes", self.name, "cat /proc/loadavg"],
                                 capture_output=True, text=True, timeout=10).stdout  # fmt: skip
            return max(0, int(out.split()[3].split("/")[0]) - 1)
        except (subprocess.SubprocessError, OSError, ValueError, IndexError):
            return float(self.ncpu)  # unreachable: as if full

    def moved(self, arg: str) -> str:
        """An argument with the repository's path here moved to the mirror's."""
        if arg == sys.executable:
            return "python3"
        here = str(self.local_root)
        return self.root + arg[len(here):] if arg.startswith(here) else arg

    def command(self, job: Job, cap_mb: int, stats: str) -> list[str]:
        inner = ["systemd-run", "--user", "--scope", "-q", "-p", f"MemoryMax={cap_mb}M", "-p", "MemorySwapMax=0",
                 "python3", f"{self.root}/harness/jobwrap.py", stats, "--", *(self.moved(a) for a in job.cmd)]  # fmt: skip
        cwd = self.moved(str(job.cwd or self.local_root))
        line = f"cd {shlex.quote(cwd)} && GENG_HOME={shlex.quote(self.home)} exec {shlex.join(inner)}"
        return ["ssh", "-o", "BatchMode=yes", self.name, line]

    def stats(self, path: str) -> dict:
        try:
            out = subprocess.run(["ssh", "-o", "BatchMode=yes", self.name, f"cat {shlex.quote(path)}"],
                                 capture_output=True, text=True, timeout=30).stdout  # fmt: skip
            return json.loads(out)
        except (subprocess.SubprocessError, OSError, ValueError):
            return {}


@dataclass
class Outcome:
    job: Job
    code: int  # -1 when it never ran because a job it waits on failed
    wall: float = 0.0
    cpu: float | None = None
    peak_mb: int | None = None
    oom: bool = False
    started: float = 0.0
    host: str = ""  # the remote host it ran on, or "" here


@dataclass
class Need:
    cores: int
    mem_mb: int
    wall: float
    learned: bool


class History:
    def __init__(self, path: Path):
        self.path = path
        try:
            self.data: dict[str, list[dict]] = json.loads(path.read_text())
        except (OSError, ValueError):
            self.data = {}

    def need(self, job: Job, ncpu: int) -> Need:
        runs = [r for r in self.data.get(job.name, []) if r.get("code") == 0 and r.get("wall")]
        if not runs:
            return Need(min(job.cores, ncpu), job.mem_mb, job.wall, False)
        # Each run scaled to this run's workers, as if each worker did the same
        # share, before the median: runs with different workers mix otherwise.
        recent = runs[-3:]

        def scale(r: dict) -> float:
            return job.workers / r["workers"] if job.workers and r.get("workers") else 1.0

        wall = statistics.median(r["wall"] / scale(r) for r in recent)
        used = statistics.median(r.get("cpu", r["wall"] * job.cores) / r["wall"] * scale(r) for r in recent)
        peak = max(int(r.get("peak_mb", job.mem_mb) * scale(r)) for r in recent)
        # Killed at its cap since it last passed: it needs more than that now,
        # and without this it would be given the same cap every time.
        since = self.data[job.name][self.data[job.name].index(runs[-1]) + 1:]
        peak = max([peak, *(r["peak_mb"] for r in since if r.get("oom") and "peak_mb" in r)])
        cores = max(1, min(ncpu, round(used)))
        mem = int(peak * MEM_MARGIN) + 256
        if job.escapes:
            cores, mem = max(cores, job.cores), max(mem, job.mem_mb)
        mem = max(mem, job.least_mb)
        if job.narrowed:
            return Need(min(job.cores, ncpu), mem, job.wall, False)
        return Need(cores, mem, wall, True)

    def wall_for(self, name: str, workers: int) -> float | None:
        """A job's median wall time for this many workers, from its history."""
        runs = [r for r in self.data.get(name, []) if r.get("code") == 0 and r.get("wall")]
        if not runs:
            return None
        return statistics.median(r["wall"] * r["workers"] / workers if r.get("workers") else r["wall"] for r in runs[-3:])

    def cpu_total(self) -> float:
        """The CPU seconds of every job's last good run."""
        total = 0.0
        for runs in self.data.values():
            good = [r for r in runs if r.get("code") == 0 and r.get("cpu")]
            if good:
                total += good[-1]["cpu"]
        return total

    def record(self, o: Outcome) -> None:
        if o.code < 0 or o.job.narrowed:
            return
        entry = {"code": o.code, "wall": round(o.wall, 1), "when": int(time.time())}
        if o.cpu is not None:
            entry["cpu"] = o.cpu
        if o.peak_mb is not None:
            entry["peak_mb"] = o.peak_mb
        if o.oom:
            entry["oom"] = True
        if o.job.workers:
            entry["workers"] = o.job.workers
        if o.host:
            entry["host"] = o.host
        self.data.setdefault(o.job.name, []).append(entry)
        self.data[o.job.name] = self.data[o.job.name][-KEEP:]

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=1, sort_keys=True) + "\n")
        tmp.replace(self.path)


def ranks(jobs: dict[str, Job], needs: dict[str, Need]) -> dict[str, float]:
    """Each job's wall time plus the longest chain of jobs waiting on it."""
    children: dict[str, list[str]] = {n: [] for n in jobs}
    for j in jobs.values():
        for d in j.after:
            if d in children:
                children[d].append(j.name)
    memo: dict[str, float] = {}

    def rank(n: str) -> float:
        if n not in memo:
            memo[n] = needs[n].wall + max((rank(c) for c in children[n]), default=0.0)
        return memo[n]

    return {n: rank(n) for n in jobs}


def run(
    jobs: list[Job],
    history: History,
    *,
    ncpu: int,
    mem_budget_mb: int,
    on_done=None,
    stats_dir: Path,
    hosts: list[Host] | None = None,
) -> list[Outcome]:
    hosts = hosts or []
    by_name = {j.name: j for j in jobs}
    for j in jobs:
        j.after = [d for d in j.after if d in by_name]
    needs = {j.name: history.need(j, ncpu) for j in jobs}
    rank = ranks(by_name, needs)
    stats_dir.mkdir(parents=True, exist_ok=True)

    pending = sorted(by_name, key=lambda n: -rank[n])
    running: dict[str, tuple[subprocess.Popen, Outcome, object]] = {}
    caps: dict[str, int] = {}
    done: dict[str, Outcome] = {}
    used_cores = 0
    used_mem = 0
    busy = float(runnable())
    last_start = 0.0

    def remote_for(n: str) -> Host | None:
        """A remote host the job fits on now, if it may run on one."""
        if not by_name[n].remote:
            return None
        need = needs[n]
        longest = max((rank[p] for p in pending), default=0.0)
        for h in hosts:
            if rank[n] * h.slow > longest:
                continue
            if time.monotonic() - h.polled > 5:
                h.busy = (1 - SMOOTH) * h.busy + SMOOTH * h.load() if h.polled else h.load()
                h.polled = time.monotonic()
            c = min(need.cores, h.ncpu)
            if (h.used_cores + c <= h.ncpu and h.used_mem + need.mem_mb <= h.mem_mb
                    and (h.busy + c <= h.ncpu or not h.used_cores)):  # fmt: skip
                return h
        return None

    def finish(o: Outcome) -> None:
        done[o.job.name] = o
        history.record(o)
        if on_done:
            on_done(o)

    while pending or running:
        # A job whose prerequisite failed does not run, and neither do its own
        # dependents, which this loop reaches on a later pass.
        for n in list(pending):
            if any(d in done and done[d].code != 0 for d in by_name[n].after):
                pending.remove(n)
                finish(Outcome(by_name[n], -1))
        ready = [n for n in pending if all(d in done for d in by_name[n].after)]
        alone_ready = [n for n in ready if by_name[n].alone]
        alone_running = any(o.job.alone for _, o, _ in running.values())
        if alone_ready:
            # Start no one else, so the machine drains, then run it by itself.
            to_start = [(alone_ready[0], None)] if not any(o.host == "" for _, o, _ in running.values()) else []
        elif alone_running:
            # The job alone is alone on this machine; another may take work.
            to_start = []
            if time.monotonic() - last_start >= SETTLE:
                for n in ready:
                    if by_name[n].beside_alone:
                        to_start.append((n, None))
                        break
                    h = remote_for(n)
                    if h:
                        to_start.append((n, h))
                        break
        elif running and time.monotonic() - last_start < SETTLE:
            to_start = []
        else:
            to_start = []
            cores, mem, load = used_cores, used_mem, busy
            for n in ready:
                need = needs[n]
                if not running and not to_start or (
                    cores + need.cores <= ncpu
                    and mem + need.mem_mb <= mem_budget_mb
                    and load + need.cores <= ncpu
                ):
                    to_start.append((n, None))
                    cores += need.cores
                    mem += need.mem_mb
                    load += need.cores
                    # One at a time, idle machine or not, so each shows in the load.
                    break
                placed = remote_for(n)
                if placed:
                    to_start.append((n, placed))
                    break
            # What was just started counts before it shows in the load.
            busy = load
        if to_start:
            last_start = time.monotonic()
        for n, host in to_start:
            job = by_name[n]
            need = needs[n]
            pending.remove(n)
            cap = caps[n] = max(int(need.mem_mb * CAP_FACTOR), CAP_FLOOR_MB if need.learned else CAP_UNMEASURED_MB)
            stats = stats_dir / f"{n}.json"
            stats.unlink(missing_ok=True)
            job.log.parent.mkdir(parents=True, exist_ok=True)
            out = job.log.open("wb")
            if host:
                cores = min(need.cores, host.ncpu)
                remote_stats = host.moved(str(stats))
                cmd = host.command(job, cap, remote_stats)
                subprocess.run(["ssh", "-o", "BatchMode=yes", host.name,
                                f"mkdir -p {shlex.quote(str(Path(remote_stats).parent))} && rm -f {shlex.quote(remote_stats)}"],
                               capture_output=True, timeout=30)  # fmt: skip
                proc = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
                host.used_cores += cores
                host.used_mem += need.mem_mb
                host.busy += cores
                running[n] = (proc, Outcome(job, 0, started=time.monotonic(), host=host.name), out)
                continue
            cmd = [
                "systemd-run", "--user", "--scope", "-q",
                "-p", f"MemoryMax={cap}M", "-p", "MemorySwapMax=0",
                sys.executable, str(HERE / "jobwrap.py"), str(stats), "--", *job.cmd,
            ]  # fmt: skip
            proc = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=job.cwd)
            running[n] = (proc, Outcome(job, 0, started=time.monotonic()), out)
            used_cores += need.cores
            used_mem += need.mem_mb
        if not running:
            continue
        time.sleep(0.5)
        busy = (1 - SMOOTH) * busy + SMOOTH * runnable()
        for n, (proc, o, out) in list(running.items()):
            code = proc.poll()
            if code is None:
                continue
            out.close()
            del running[n]
            o.code = code
            o.wall = time.monotonic() - o.started
            host = next((h for h in hosts if h.name == o.host), None)
            if host:
                host.used_cores -= min(needs[n].cores, host.ncpu)
                host.used_mem -= needs[n].mem_mb
                s = host.stats(host.moved(str(stats_dir / f"{n}.json")))
            else:
                used_cores -= needs[n].cores
                used_mem -= needs[n].mem_mb
                try:
                    s = json.loads((stats_dir / f"{n}.json").read_text())
                except (OSError, ValueError):
                    s = {}
            o.cpu = s.get("cpu")
            o.peak_mb = s.get("peak_mb")
            o.oom = bool(s.get("oom_kills"))
            if code < 0 and not s and not host:
                # The scope's memory ran out and jobwrap was killed with the
                # job, so there are no stats: what it used is at least its cap.
                o.code, o.oom, o.peak_mb = 128 - code, True, caps[n]
            finish(o)
    return [done[j.name] for j in jobs]


def machine() -> tuple[int, int]:
    """CPUs, and memory in MiB."""
    ncpu = len(os.sched_getaffinity(0))
    mem = 0
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemTotal:"):
            mem = int(line.split()[1]) // 1024
    return ncpu, mem
