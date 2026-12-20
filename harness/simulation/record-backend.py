#!/usr/bin/env python3
# Records each run of the real backend binary, for geng-lang
# docs/m4-simulation.md §SM22: its GENG_* environment, standard input, output,
# exit status, and, when it ends, a copy of the stage directories it was given
# and of each file it wrote or changed in the directory it runs in (§SM23):
# before its stage line in written-held/, after it in written/ (§SM24).
# The front end runs it in place of the backend:
#
#   REC_DIR=<empty dir> REAL_GENG=<compiler>/geng GENG_BIN=<this file> \
#       GENG_STD=<std> node <compiler>/app make Main --output=out.js
#
# Run as record-erlc, record-escript or record-cc, links to it, it records the program
# REAL_ERLC, REAL_ESCRIPT or REAL_CC names instead, for a BEAM build (GENG_ERLC,
# GENG_ESCRIPT) or a native one (GENG_CC; §SM24), with its arguments in args.json.
#
# Each run goes to REC_DIR/run<N>. Input is passed on as it comes, since a
# held run (GENG_REFINE_HOLD) waits for `go` or `stop` after its stage line,
# and the front end never closes it: the run ends when the backend does.
import os, sys, subprocess, threading, shutil, json
rec = os.environ["REC_DIR"]
real = {"record-erlc": "REAL_ERLC", "record-escript": "REAL_ESCRIPT", "record-cc": "REAL_CC"}.get(os.path.basename(sys.argv[0]), "REAL_GENG")
n = len([d for d in os.listdir(rec) if d.startswith("run")])
d = os.path.join(rec, "run%d" % n); os.makedirs(d)
json.dump({k: v for k, v in sorted(os.environ.items()) if k.startswith("GENG_") or k in ("NO_COLOR", "FORCE_COLOR")}, open(d + "/env.json", "w"), indent=1)
open(d + "/cwd", "w").write(os.getcwd())
json.dump({"program": real, "arguments": sys.argv[1:]}, open(d + "/args.json", "w"), indent=1)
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
# The ownership records' keys fold in the checker's fingerprint, the front
# end's own script: the backend is told of a fixed file instead, so that a
# recording stays the same across builds of the front end (§SM25). The
# records are wherever the manifest says, so the front end finds them.
child = dict(os.environ)
if child.get("GENG_OWN_CHECKER"):
    child["GENG_OWN_CHECKER"] = os.path.join(os.path.dirname(os.path.realpath(__file__)), "recorded-checker")
p = subprocess.Popen([os.environ[real]] + sys.argv[1:], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=child)
# What it wrote in the project before its stage line (§SM24): copied to
# written-held/ when the line passes, before the front end hears it; what it
# writes after is compared with that.
marker = b"\0geng-refine-staged\0"
held = {"seen": b"", "marks": None}
def copy_changed(since, into):
    now = snapshot(os.getcwd())
    for rel, mark in sorted(now.items()):
        if since.get(rel) != mark:
            os.makedirs(os.path.dirname(os.path.join(d, into, rel)), exist_ok=True)
            shutil.copy2(os.path.join(os.getcwd(), rel), os.path.join(d, into, rel))
    return now
def pump(src, dst, log):
    f = open(log, "wb")
    while True:
        b = os.read(src.fileno(), 65536)
        if not b: break
        if src is p.stdout and held["marks"] is None:
            held["seen"] = (held["seen"] + b)[-64:]
            if marker in held["seen"]:
                held["marks"] = copy_changed(before, "written-held")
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
# GENG_JS_HANDOFF: what a JavaScript build's binary leaves for the front
# end, the stage and the request (geng-lang m4-self-host.md §SH17)
for v in ("GENG_REFINE_STAGE", "GENG_STAGE_WRITE", "GENG_OWN_STAGE", "GENG_JS_HANDOFF"):
    path = os.environ.get(v, "")
    if ":" in path: path = path.split(":", 1)[1]
    if path and os.path.isdir(path):
        shutil.copytree(path, os.path.join(d, "tree-" + v))
copy_changed(held["marks"] if held["marks"] is not None else before, "written")
sys.stdout.flush(); os._exit(status)
