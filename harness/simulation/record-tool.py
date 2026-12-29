#!/usr/bin/env python3
# Records each run of erlc, escript or a C compiler in a build, for geng-lang
# docs/m4-simulation.md §SM28: its arguments, output, errors and exit status,
# and a copy of each file it wrote or changed in the directory it runs in.
# Run as record-erlc, record-escript or record-cc, links to it, which
# GENG_ERLC, GENG_ESCRIPT and GENG_CC name, it runs the program REAL_ERLC,
# REAL_ESCRIPT or REAL_CC names. Each run goes to REC_DIR/run<N>.
import json, os, shutil, subprocess, sys

rec = os.environ["REC_DIR"]
name = {"record-erlc": "erlc", "record-escript": "escript", "record-cc": "clang"}[os.path.basename(sys.argv[0])]
real = os.environ[{"erlc": "REAL_ERLC", "escript": "REAL_ESCRIPT", "clang": "REAL_CC"}[name]]
d = os.path.join(rec, "run%d" % len([r for r in os.listdir(rec) if r.startswith("run")]))
os.makedirs(d)
with open(d + "/args.json", "w") as f:
    json.dump({"program": name, "arguments": sys.argv[1:]}, f, indent=1)


def snapshot():
    seen = {}
    for base, dirs, files in os.walk("."):
        dirs[:] = [x for x in dirs if x not in ("node_modules", ".git")]
        for file in files:
            full = os.path.join(base, file)
            st = os.lstat(full)
            seen[os.path.relpath(full, ".")] = (st.st_size, st.st_mtime_ns)
    return seen


before = snapshot()
done = subprocess.run([real] + sys.argv[1:], stdin=subprocess.DEVNULL, capture_output=True)
for rel, mark in sorted(snapshot().items()):
    if before.get(rel) != mark:
        into = os.path.join(d, "written", rel)
        os.makedirs(os.path.dirname(into), exist_ok=True)
        shutil.copy2(rel, into)
for file, data in (("stdout", done.stdout), ("stderr", done.stderr), ("status", str(done.returncode).encode())):
    with open(os.path.join(d, file), "wb") as f:
        f.write(data)
sys.stdout.buffer.write(done.stdout)
sys.stderr.buffer.write(done.stderr)
sys.exit(done.returncode)
