#!/usr/bin/env python3
"""Run a command and write the most memory any process of it was resident in,
in KB, to a file: `peak-resident.py FILE COMMAND ARGS...`.

`run.py` runs a case under it when the case's `case.json` bounds its peak
memory (`peak-resident-mb`, D566, `docs/m3-memory.md` §MM13), so that a leak
the program's output cannot show fails the corpus. The figure is
`getrusage(RUSAGE_CHILDREN)`'s `ru_maxrss` once the command has ended: the
largest resident set of any process under it that was waited for, which
follows a `sh -c '... exec'` or an `erl` that starts its emulator.

The command keeps this process's standard streams, and its status is this
one's, a signal raised again. It is killed if this process dies first, as a
harness timeout kills this one, so that nothing is left running.
"""

import ctypes
import os
import resource
import signal
import sys

PR_SET_PDEATHSIG = 1


def main() -> None:
    out, cmd = sys.argv[1], sys.argv[2:]
    pid = os.fork()
    if pid == 0:
        ctypes.CDLL(None, use_errno=True).prctl(PR_SET_PDEATHSIG, signal.SIGKILL)
        try:
            os.execvp(cmd[0], cmd)
        except OSError as e:
            print(f"peak-resident.py: {cmd[0]}: {e.strerror}", file=sys.stderr)
            os._exit(127)
    _, status = os.waitpid(pid, 0)
    with open(out, "w") as f:
        f.write(f"{resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss}\n")
    if os.WIFSIGNALED(status):
        sig = os.WTERMSIG(status)
        signal.signal(sig, signal.SIG_DFL)
        os.kill(os.getpid(), sig)
    sys.exit(os.waitstatus_to_exitcode(status))


if __name__ == "__main__":
    main()
