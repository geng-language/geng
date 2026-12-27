#!/usr/bin/env python3
"""`compiler/bootstrap.js` hands the backend the front end's own command
(`docs/releasing.md` §RL22.26, Dgmk100).

    ./harness/bootstrap.py        # also run by the resolve gate, after its cases

`bootstrap.js` builds the first front end of a checkout that has none, by
reading the manifests, the standard library and the sources itself, so it is
a second reader of what the front end reads: a manifest key it does not know,
a standard package it would not find, or a source it would not send is a
bootstrap that builds something else, or nothing. This holds its command to
the one `compiler/app-node make Main` gives the backend for the same tree, value
for value, but for where the output goes. The front end's is caught by a
`GENG_BIN` that keeps what it is handed and passes it to the real backend,
in a build by the binary: only it is handed anything (`GENG_FRONT`,
`docs/m4-self-host.md` §SH73).
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPILER = ROOT / "compiler"


def differences(front, boot, where=""):
    if type(front) is not type(boot):
        return [f"{where or '/'}: the front end has {json.dumps(front)[:80]}, bootstrap.js {json.dumps(boot)[:80]}"]
    if isinstance(front, dict):
        out = []
        for key in sorted(set(front) | set(boot)):
            if key not in boot:
                out.append(f"{where}/{key}: only the front end's")
            elif key not in front:
                out.append(f"{where}/{key}: only bootstrap.js's")
            else:
                out += differences(front[key], boot[key], f"{where}/{key}")
        return out
    if front != boot:
        return [f"{where}: the front end has {json.dumps(front)[:80]}, bootstrap.js {json.dumps(boot)[:80]}"]
    return []


def check():
    """The problems found, none when the two commands agree."""
    # node is the devbox's, as the other harness scripts run it: a machine
    # whose shell has no node of its own still runs the check.
    devbox = ROOT / ".devbox" / "nix" / "profile" / "default" / "bin"
    env = {**os.environ, "GENG_STD": str(ROOT / "std"),
           "PATH": f"{devbox}{os.pathsep}{os.environ.get('PATH', '')}"}
    boot = subprocess.run([str(devbox / "node"), str(COMPILER / "bootstrap.js"), "--command"],
                          capture_output=True, text=True, env=env)
    if boot.returncode != 0:
        return [f"bootstrap.js --command failed:\n{boot.stderr}"]
    with tempfile.TemporaryDirectory() as tmp:
        kept = Path(tmp) / "command.json"
        catcher = Path(tmp) / "geng"
        # The catcher becomes the backend, so the front end waits on the
        # backend itself: a pipeline `tee | geng` would leave the shell
        # waiting on `tee`, and `tee` on a standard input the front end keeps
        # open until its child exits, for the `go` it may still have to send.
        # `tee` reads it through fd 3, since a job sent to the background has
        # its standard input taken for /dev/null.
        fifo = Path(tmp) / "fifo"
        os.mkfifo(fifo)
        catcher.write_text(
            "#!/bin/sh\n"
            "exec 3<&0\n"
            f"tee '{kept}' <&3 > '{fifo}' &\n"
            f"exec '{COMPILER / 'geng'}' \"$@\" < '{fifo}' 3<&-\n"
        )
        catcher.chmod(0o755)
        made = subprocess.run([str(devbox / "node"), str(COMPILER / "app-node"), "make", "Main", f"--output={Path(tmp) / 'app'}"],
                              cwd=COMPILER, capture_output=True, text=True,
                              env={**env, "GENG_BIN": str(catcher), "GENG_FRONT": "binary"})
        if not kept.exists() or kept.stat().st_size == 0:
            return [f"the front end handed the backend nothing:\n{made.stdout}{made.stderr}"]
        # The command is the first line; a build held at the refinement cut is
        # told `go` or `stop` on a line after it (Main.talkHeld).
        front = json.loads(kept.read_text().split("\n", 1)[0])
    ours = json.loads(boot.stdout)
    front["output"] = ours["output"] = None
    return differences(front, ours)


def main():
    problems = check()
    if problems:
        print("[ FAIL ] bootstrap: bootstrap.js's command is not the front end's")
        for p in problems[:20]:
            print("        " + p)
        if len(problems) > 20:
            print(f"        and {len(problems) - 20} more")
        return 1
    print("[  ok  ] bootstrap: bootstrap.js's command is the front end's")
    return 0


if __name__ == "__main__":
    sys.exit(main())
