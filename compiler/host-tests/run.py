#!/usr/bin/env python3
"""The native host's modules against node's (docs/m4-self-host.md §SH82).

    ./run.py [PROGRAM ...]

`compiler/native` has modules of the names `std/node` has, written over `os`.
Each program in `src/` is built for node, where it gets `std/node`'s, and
natively, where it gets `compiler/native`'s, and has to write the same text.
"""

import os
import socket
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMPILER = HERE.parent


def output(host: str, program: str) -> bytes:
    where = HERE / host
    out = where / f"out-{program}"
    out.unlink(missing_ok=True)
    env = {**os.environ, "GENG_BIN": str(COMPILER / "geng"), "GENG_STD": str(COMPILER.parent / "std")}
    built = subprocess.run(["node", str(COMPILER / "app"), "make", program, f"--output={out.name}"],
                           cwd=where, env=env, capture_output=True, text=True)
    if built.returncode != 0:
        raise SystemExit(f"{program} does not build for {host}:\n{built.stdout}{built.stderr}")
    with tempfile.TemporaryDirectory(prefix="geng-host-") as made:
        prepare(Path(made))
        if program == "Serving":
            ran = served(out, Path(made))
        else:
            ran = subprocess.run([str(out)], cwd=made, input=b"what is typed\n", capture_output=True, timeout=60)
        for shut in ("shut", "locked"):
            (Path(made) / shut).chmod(0o700)
    if ran.returncode != 0:
        raise SystemExit(f"{program} ended with {ran.returncode} on {host}:\n{ran.stderr.decode(errors='replace')}")
    return ran.stdout.replace(made.encode(), b"{HERE}")


REQUESTS = [
    b"GET / HTTP/1.1\r\nHost: a\r\n\r\n",
    b"GET /a%20b/%ED%95%9C?q=1&r=/x HTTP/1.1\r\nHost: 127.0.0.1:80\r\nAccept: */*\r\n\r\n",
    b"HEAD /head HTTP/1.1\r\nHost: a\r\n\r\n",
    b"GET /moved HTTP/1.1\r\nHost: a\r\n\r\n",
    b"GET /none HTTP/1.1\r\nHost: a\r\n\r\n",
    b"GET /large HTTP/1.1\r\nHost: a\r\n\r\n",
    b"GET /old HTTP/1.0\r\nHost: a\r\n\r\n",
    b"GET /long HTTP/1.1\r\nHost: a\r\nX: " + b"y" * 9000 + b"\r\n\r\n",
    b"GET /longer HTTP/1.1\r\nHost: a\r\nX: " + b"y" * 30000 + b"\r\n\r\n",
    b"nonsense\r\n\r\n",
]


def served(out: Path, made: Path) -> subprocess.CompletedProcess:
    """The server asked each request, whole and then a few bytes at a time,
    with a client that says nothing and one that goes away beside it. What is
    compared is the status, the headers the program set and the body."""
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    (made / "port").write_text(str(port))
    ran = subprocess.Popen([str(out)], cwd=made, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    said = [ran.stdout.readline().replace(str(port).encode(), b"PORT")]
    silent = socket.create_connection(("127.0.0.1", port))
    gone = socket.create_connection(("127.0.0.1", port))
    gone.sendall(REQUESTS[5])
    gone.close()
    for whole in (True, False):
        for request in REQUESTS + ([b"GET /end HTTP/1.1\r\nHost: a\r\n\r\n"] if not whole else []):
            said.append(b" ".join([request[:20].split(b"\r")[0], ask(port, request, whole)]))
    silent.close()
    _, errors = ran.communicate(timeout=30)
    return subprocess.CompletedProcess([], ran.returncode, b"\n".join(said) + b"\n", errors)


def ask(port: int, request: bytes, whole: bool) -> bytes:
    with socket.create_connection(("127.0.0.1", port), timeout=10) as s:
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        try:
            for piece in [request] if whole else [request[:7], request[7:-3], request[-3:-1], request[-1:]]:
                s.sendall(piece)
                if not whole:
                    time.sleep(0.02)
        except OSError:
            pass
        got = b""
        try:
            while b"\r\n\r\n" not in got:
                more = s.recv(65536)
                if not more:
                    return b"closed after %d" % len(got)
                got += more
            head, body = got.split(b"\r\n\r\n", 1)
            lines = head.split(b"\r\n")
            headers = dict(line.lower().split(b": ", 1) for line in lines[1:])
            length = 0 if request.startswith(b"HEAD") else int(headers.get(b"content-length", b"0"))
            while len(body) < length:
                more = s.recv(65536)
                if not more:
                    break
                body += more
        except ConnectionResetError:
            return b"reset"
    shown = [name + b"=" + headers[name] for name in (b"content-type", b"cache-control", b"location") if name in headers]
    return b" ".join([lines[0].split(b" ", 1)[1], *shown, b"%d" % len(body), body[:80].strip()])


def prepare(made: Path) -> None:
    """What a program finds in the directory it runs in that it cannot make
    itself: links, a script, and what its user may not open."""
    links = made / "links"
    links.mkdir()
    (links / "file").symlink_to("../script")
    (links / "dir").symlink_to("../e")
    (links / "broken").symlink_to("nowhere")
    (links / "loop").symlink_to("loop")
    (made / "script").write_text("#!/bin/sh\n")
    (made / "script").chmod(0o755)
    (made / "plain").write_text("text")
    (made / "badinterpreter").write_text("#!/nowhere/sh\n")
    (made / "badinterpreter").chmod(0o755)
    (made / "locked").write_text("")
    (made / "locked").chmod(0)
    (made / "shut").mkdir(mode=0)


def main() -> int:
    programs = sys.argv[1:] or sorted(p.stem for p in (HERE / "src").glob("*.geng"))
    failed = 0
    with ThreadPoolExecutor() as pool:
        outputs = [(p, pool.submit(output, "node", p), pool.submit(output, "native", p)) for p in programs]
        for program, on_node, natively in outputs:
            node, native = on_node.result().splitlines(), natively.result().splitlines()
            wrong = [(a, b) for a, b in zip(node, native) if a != b]
            same = not wrong and len(node) == len(native) and len(node) > 0
            failed += not same
            print(f"[{'  ok  ' if same else ' FAIL '}] {program}: {len(node)} lines on node, {len(native)} natively, {len(wrong)} differ")
            for a, b in wrong[:5]:
                print(f"    node:   {a.decode(errors='replace')}\n    native: {b.decode(errors='replace')}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
