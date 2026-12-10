#!/usr/bin/env python3
# Records each run of the real backend binary, for geng-lang
# docs/m4-simulation.md §SM22: its GENG_* environment, standard input, output,
# exit status, and, when it ends, a copy of the stage directories it was given
# and of each file it wrote or changed in the directory it runs in (§SM23).
# The front end runs it in place of the backend:
#
#   REC_DIR=<empty dir> REAL_GENG=<compiler>/geng GENG_BIN=<this file> \
#       GENG_STD=<std> node <compiler>/app make Main --output=out.js
#
# Each run goes to REC_DIR/run<N>. Input is passed on as it comes, since a
# held run (GENG_REFINE_HOLD) waits for `go` or `stop` after its stage line,
# and the front end never closes it: the run ends when the backend does.
import os, sys, subprocess, threading, shutil, json
rec = os.environ["REC_DIR"]
n = len([d for d in os.listdir(rec) if d.startswith("run")])
d = os.path.join(rec, "run%d" % n); os.makedirs(d)
json.dump({k: v for k, v in sorted(os.environ.items()) if k.startswith("GENG_") or k in ("NO_COLOR", "FORCE_COLOR")}, open(d + "/env.json", "w"), indent=1)
open(d + "/cwd", "w").write(os.getcwd())
# What is in the directory it runs in, the project's, before it runs: what it
# writes there is copied to written/ when it ends.
def snapshot(root):
    seen = {}
    for base, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in ("node_modules", ".git")]
        for name in files:
            full = os.path.join(base, name)
            st = os.lstat(full)
            seen[os.path.relpath(full, root)] = (st.st_size, st.st_mtime_ns)
    return seen
before = snapshot(os.getcwd())
p = subprocess.Popen([os.environ["REAL_GENG"]] + sys.argv[1:], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
def pump(src, dst, log):
    f = open(log, "wb")
    while True:
        b = os.read(src.fileno(), 65536)
        if not b: break
        f.write(b); f.flush()
        try: os.write(dst.fileno(), b)
        except OSError: pass
    if dst is p.stdin:
        try: dst.close()
        except OSError: pass
threading.Thread(target=pump, args=(sys.stdin.buffer, p.stdin, d + "/stdin"), daemon=True).start()
o = threading.Thread(target=pump, args=(p.stdout, sys.stdout.buffer, d + "/stdout")); o.start()
e = threading.Thread(target=pump, args=(p.stderr, sys.stderr.buffer, d + "/stderr")); e.start()
status = p.wait(); o.join(); e.join()
open(d + "/status", "w").write(str(status))
for v in ("GENG_REFINE_STAGE", "GENG_STAGE_WRITE", "GENG_OWN_STAGE"):
    path = os.environ.get(v, "")
    if ":" in path: path = path.split(":", 1)[1]
    if path and os.path.isdir(path):
        shutil.copytree(path, os.path.join(d, "tree-" + v))
after = snapshot(os.getcwd())
for rel, mark in sorted(after.items()):
    if before.get(rel) != mark:
        os.makedirs(os.path.dirname(os.path.join(d, "written", rel)), exist_ok=True)
        shutil.copy2(os.path.join(os.getcwd(), rel), os.path.join(d, "written", rel))
sys.stdout.flush(); os._exit(status)
