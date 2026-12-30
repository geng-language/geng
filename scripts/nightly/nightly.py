#!/usr/bin/env python3
"""The nightly gates (harness/README.md, "The nightly machine", Dgmk143).

One pass, on a machine of its own: it fetches `main` from each source (the
machines where the work is committed, by ssh), and when one has a commit not
yet tested, it checks that commit out, brings `vendor/` from the same
machine, builds the compiler, runs every gate but the release set, and mails
what happened. `loop.sh` runs it over and over, waiting half an hour when
there was nothing new, and from a copy outside the checkout, which moves
under it.

    scripts/nightly/nightly.py              # a run, if a commit is new (exit 3 if none)
    scripts/nightly/nightly.py --force      # a run of the newest commit, tested or not
    scripts/nightly/nightly.py --mail-test  # send a mail and stop

Each run is kept in ~/nightly/runs/<when>-<commit>/: `gates.log`, every
gate's log, and `summary.json`, which `scripts/nightly/status.sh` reads from
another machine. A commit whose gates all pass is tagged `last-green` in the
checkout here.

The mail is sent by Postmark's API, by a server of its own for this, with
the settings in ~/.config/geng-nightly/mail.ini, which is the machine's and
never the repository's:

    [mail]
    from = <a sender Postmark has confirmed>
    to = <who reads it>
    token_file = ~/.config/geng-nightly/postmark-token     # mode 600
"""

from __future__ import annotations

import argparse
import configparser
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HOME = Path.home()
REPO = HOME / "prj" / "geng-lang"
STATE = HOME / "nightly"
RUNS = STATE / "runs"
TESTED = STATE / "tested.json"
MAIL = HOME / ".config" / "geng-nightly" / "mail.ini"
SOURCES = ["gmktec7", "nene"]
KEEP = 30  # runs kept
NOTHING_NEW = 3  # the exit code when no commit is new
BUILD_TIMEOUT = 3 * 3600
GATES_TIMEOUT = 14 * 3600


def log(msg: str) -> None:
    print(time.strftime("%Y-%m-%d %H:%M:%S ") + msg, flush=True)


def env() -> dict[str, str]:
    e = dict(os.environ)
    e["PATH"] = f"{HOME}/bin:{HOME}/.nix-profile/bin:{e.get('PATH', '/usr/bin:/bin')}"
    e["GENG_STAGE0"] = str(HOME / "opt" / f"geng-{stage0_version()}")
    return e


def stage0_version() -> str:
    """The released Geng that the checked-out commit's compiler is first built
    by (compiler/stage0.env, m4-self-host.md §SH11)."""
    try:
        text = (REPO / "compiler" / "stage0.env").read_text()
    except OSError:  # a commit from before the compiler was in Geng
        return "none"
    return next(line.split("=", 1)[1].strip() for line in text.splitlines() if line.startswith("STAGE0_VERSION="))


def git(*args: str, check: bool = True) -> str:
    out = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, env=env())
    if check and out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {out.stderr.strip()}")
    return out.stdout.strip()


def is_ancestor(a: str, b: str) -> bool:
    return subprocess.run(["git", "-C", str(REPO), "merge-base", "--is-ancestor", a, b]).returncode == 0


def tested() -> dict[str, str]:
    try:
        return json.loads(TESTED.read_text())
    except (OSError, ValueError):
        return {}


def heads() -> dict[str, str]:
    """Each reachable source's `main`."""
    found = {}
    for s in SOURCES:
        try:
            git("fetch", "--quiet", s, "main")
            found[s] = git("rev-parse", f"{s}/main")
        except RuntimeError as err:
            log(f"cannot fetch {s}: {err}")
    return found


def next_commit(force: bool) -> tuple[str, str] | None:
    """The commit to test and the source it is from: the newest head not
    tested yet. Where one head contains another, only the newer is tested;
    where they have diverged, each is, the older first."""
    hs = heads()
    done = tested()
    fresh = {s: c for s, c in hs.items() if force or c not in done}
    # A head another fresh head already contains needs no run of its own.
    keep = {s: c for s, c in fresh.items()
            if not any(o != c and is_ancestor(c, o) for o in fresh.values())}  # fmt: skip
    if not keep:
        return None
    by_date = sorted(keep.items(), key=lambda sc: int(git("show", "-s", "--format=%ct", sc[1])))
    source, commit = by_date[-1] if force else by_date[0]
    return commit, source


def run(cmd: list[str], logfile: Path, cwd: Path, timeout: int) -> int:
    with logfile.open("a") as out:
        out.write(f"\n$ {' '.join(cmd)}   (in {cwd})\n")
        out.flush()
        try:
            return subprocess.run(cmd, cwd=cwd, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                  env=env(), timeout=timeout).returncode  # fmt: skip
        except subprocess.TimeoutExpired:
            out.write(f"\ntimed out after {timeout}s\n")
            return 124


def gate_lines(gates_log: Path) -> tuple[list[str], list[str], str]:
    """Each gate's result line, the failed gates' names, and the closing line."""
    lines, failed, closing = [], [], ""
    for line in gates_log.read_text(errors="replace").splitlines():
        if line.startswith("[") and "] " in line[:10]:
            lines.append(line)
            if "FAIL" in line[:8]:
                failed.append(line[8:].split()[0])
        elif " gates pass in " in line:
            closing = line
    return lines, failed, closing


def tail(path: Path, n: int) -> str:
    if not path.exists():
        return f"({path.name} was not written)"
    return "\n".join(path.read_text(errors="replace").splitlines()[-n:])


def test(commit: str, source: str) -> dict:
    when = time.strftime("%Y%m%d-%H%M")
    run_dir = RUNS / f"{when}-{commit[:10]}"
    run_dir.mkdir(parents=True)
    out = run_dir / "gates.log"
    subject = git("show", "-s", "--format=%s", commit)
    log(f"testing {commit[:10]} from {source}: {subject}")
    start = time.time()
    summary = {"commit": commit, "source": source, "subject": subject, "started": int(start),
               "machine": socket.gethostname(), "dir": str(run_dir)}  # fmt: skip

    git("checkout", "--quiet", "--detach", commit)
    git("clean", "-fdq")  # untracked files only: the ignored work, caches and vendor/ stay
    steps = [
        (["rsync", "-a", "--delete", "--exclude=*.folded", "--exclude=.harness-work",
          f"{source}:prj/geng-lang/vendor/", "vendor/"], REPO, 3600),
        # Stage 0, from its GitHub release when this machine has not got it (a
        # commit from before `fetch` can still use one that is here)
        *([(["bash", "-c", "scripts/stage0.sh check || scripts/stage0.sh fetch"], REPO, 3600)]
          if stage0_version() != "none" else []),
        (["devbox", "install"], REPO, BUILD_TIMEOUT),
        # What the suites read beside the checkout; a commit from before the
        # script has none.
        (["bash", "-c", "! [ -x scripts/nightly/inputs.sh ] || scripts/nightly/inputs.sh"], REPO, 3600),
        (["devbox", "run", "build"], REPO / "compiler", BUILD_TIMEOUT),
    ]  # fmt: skip
    for cmd, cwd, limit in steps:
        code = run(cmd, out, cwd, limit)
        if code != 0:
            summary.update(result="broken", step=" ".join(cmd), code=code, wall=int(time.time() - start))
            summary["detail"] = tail(out, 40)
            return finish(summary, run_dir)

    # The devbox's Python, not the machine's: beelink1's is 3.10, and the
    # harness reads TOML with the standard library, which 3.11 has first.
    python = REPO / ".devbox" / "nix" / "profile" / "default" / "bin" / "python3"
    code = run([str(python), "harness/gates.py", "--local"], out, REPO, GATES_TIMEOUT)
    lines, failed, closing = gate_lines(out)
    summary.update(result="green" if code == 0 else "red", code=code, wall=int(time.time() - start),
                   gates=lines, failed=failed, closing=closing)  # fmt: skip
    logs = REPO / ".harness-work" / "gates"
    shutil.copytree(logs, run_dir / "gates", ignore=shutil.ignore_patterns("*.json"), dirs_exist_ok=True)
    summary["detail"] = "\n\n".join(f"--- {g}.log, its last lines\n{tail(logs / f'{g}.log', 25)}" for g in failed)
    if code == 0:
        git("tag", "-f", "last-green", commit)
    return finish(summary, run_dir)


def finish(summary: dict, run_dir: Path) -> dict:
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    done = tested()
    done[summary["commit"]] = summary["result"]
    TESTED.write_text(json.dumps(done, indent=1) + "\n")
    for old in sorted(RUNS.iterdir())[:-KEEP]:
        shutil.rmtree(old, ignore_errors=True)
    log(f"{summary['commit'][:10]}: {summary['result']} in {summary['wall']}s")
    mail(summary)
    return summary


def mail(summary: dict) -> None:
    """The run's result, sent by Postmark's API (a server of its own for this,
    whose token is the machine's): an HTTPS post, so nothing but Python."""
    if not MAIL.exists():
        log(f"no {MAIL}: not mailed")
        return
    cfg = configparser.ConfigParser()
    cfg.read(MAIL)
    m = cfg["mail"]
    secret = Path(os.path.expanduser(m["token_file"]))
    if not secret.is_file():
        log(f"no {secret}: not mailed")
        return
    if secret.stat().st_mode & 0o077:
        log(f"{secret} can be read by others (chmod 600 it): not mailed")
        return
    token = secret.read_text().strip()
    c, r = summary["commit"], summary["result"]
    hours = summary["wall"] / 3600
    words = {"green": "every gate passes", "red": f"{len(summary.get('failed', []))} gate(s) fail",
             "broken": "it did not build"}  # fmt: skip
    body = [
        f"{summary['subject']}",
        f"commit {c}, main of {summary['source']}",
        f"on {summary['machine']}, {hours:.1f} h",
        "",
    ]
    if r == "broken":
        body += [f"failed at: {summary['step']} (exit {summary['code']})", "", summary["detail"]]
    else:
        body += [summary.get("closing", ""), "", *summary.get("gates", [])]
        if summary.get("detail"):
            body += ["", summary["detail"]]
    body += ["", f"logs: {summary['machine']}:{summary['dir']}"]
    message = {
        "From": m["from"],
        "To": m["to"],
        "Subject": f"nightly {r}: {c[:10]} {words.get(r, r)}",
        "TextBody": "\n".join(body) + "\n",
        "MessageStream": m.get("stream", "outbound"),
    }
    request = urllib.request.Request(
        m.get("api", "https://api.postmarkapp.com/email"),
        data=json.dumps(message).encode(),
        headers={"Accept": "application/json", "Content-Type": "application/json", "X-Postmark-Server-Token": token},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as answer:
            log(f"mailed: {json.loads(answer.read()).get('Message', '')}")
    except urllib.error.HTTPError as err:
        log(f"mail refused ({err.code}): {err.read().decode(errors='replace')[:300]}")
    except (OSError, ValueError) as err:
        log(f"mail failed: {err}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="test the newest commit even if it was tested")
    ap.add_argument("--mail-test", action="store_true", help="send a mail and stop")
    args = ap.parse_args()
    STATE.mkdir(exist_ok=True)
    RUNS.mkdir(exist_ok=True)
    if args.mail_test:
        mail({"commit": "0" * 40, "result": "test", "subject": "a test of the nightly mail", "source": "-",
              "machine": socket.gethostname(), "wall": 0, "dir": str(RUNS), "closing": "nothing was run"})  # fmt: skip
        return 0
    try:
        pick = next_commit(args.force)
        if not pick:
            log("nothing new to test")
            return NOTHING_NEW
        test(*pick)
        return 0
    except Exception as err:  # a run that breaks is mailed, and loop.sh goes on
        log(f"run failed: {err!r}")
        mail({"commit": "0" * 40, "result": "broken", "subject": "the nightly runner itself failed",
              "source": "-", "machine": socket.gethostname(), "wall": 0, "dir": str(RUNS),
              "step": "nightly.py", "code": 1, "detail": repr(err)})  # fmt: skip
        return 1


if __name__ == "__main__":
    sys.exit(main())
