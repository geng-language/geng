#!/usr/bin/env bash
# Records the real backend binary building a project, for the recorded
# backend stand-in (geng-lang docs/m4-simulation.md §SM23, Dgmk67):
#
#   harness/simulation/backend/record.sh PROJECT OUT
#
# builds a copy of PROJECT with `geng make Main --output=out.js`, through
# ../record-backend.py, with a cache of its own, and writes to OUT what the
# stand-in replays: the command it was given, the answer it was given after
# its stage line, its output before and after that line, its errors, its exit
# status, its stage, and the files it wrote in the project. The paths that
# name where it was made are written as @PROJECT@, @CORE@, @CACHE@ and
# @STAGE@, which the stand-in puts back as the simulation's own, and the
# backend's build, in its cache directory's name and the project's
# .geng/<build>/, as @BACKEND@.
# check.sh records again and compares, so a recording the backend or the
# front end has moved past fails.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
R=$(cd "$here/../../.." && pwd)
C=$R/vendor/gren-lang/compiler
export PATH=$R/.devbox/nix/profile/default/bin:$PATH
project=$(cd "$1" && pwd)
out=$2
work=$(mktemp -d "${TMPDIR:-/tmp}/geng-record.XXXXXX")
trap 'rm -rf "${work:?}"' EXIT
cp -r "$project" "$work/project"
rm -rf "$work/project/.geng" "$work/project/geng.lock" "$work/project/out.js"
mkdir "$work/cache" "$work/rec"
(cd "$work/project" && XDG_CACHE_HOME=$work/cache REC_DIR=$work/rec REAL_GENG=$C/geng GENG_BIN=$here/../record-backend.py \
    GENG_STD=$R/std node "$C/app" make Main --output=out.js >/dev/null 2>&1) || true
python3 - "$work" "$(realpath "$R/std/core")" "$out" <<'PY'
import json, os, re, shutil, sys
work, core, out = sys.argv[1:4]
runs = sorted(os.listdir(work + "/rec"))
if runs != ["run0"]:
    sys.exit("record.sh: the build ran the backend %d times, and a recording is of one" % len(runs))
run = work + "/rec/run0"
env = json.load(open(run + "/env.json"))
names = [(work + "/project", "@PROJECT@"), (core, "@CORE@"), (work + "/cache", "@CACHE@")]
if env.get("GENG_REFINE_STAGE"):
    names.append((env["GENG_REFINE_STAGE"], "@STAGE@"))
def normal(data):
    for path, name in names:
        data = data.replace(path.encode(), name.encode())
    # The backend's build, which names its cache directory, changes with every
    # build of it; what it builds changes the stage itself.
    return re.sub(rb"@CACHE@/geng/[0-9]+\.[0-9]+\.[0-9]+-geng\.[0-9a-f]+/", b"@CACHE@/geng/@BACKEND@/", data)
shutil.rmtree(out, ignore_errors=True)
os.makedirs(out)
def put(name, data):
    open(os.path.join(out, name), "wb").write(normal(data))
stdin = open(run + "/stdin", "rb").read()
command, _, answer = stdin.partition(b"\n")
put("command", command + b"\n")
put("answer", answer)
stdout = open(run + "/stdout", "rb").read()
marker = b"\0geng-refine-staged\0\n"
before, found, after = stdout.partition(marker)
put("before", before + found if found else stdout)
put("after", after if found else b"")
put("errors", open(run + "/stderr", "rb").read())
put("status", open(run + "/status", "rb").read() + b"\n")
for tree, name in (("tree-GENG_REFINE_STAGE", "stage"), ("written", "written")):
    src = os.path.join(run, tree)
    if not os.path.isdir(src):
        continue
    for base, _, files in os.walk(src):
        for f in files:
            rel = os.path.relpath(os.path.join(base, f), src)
            rel = re.sub(r"^\.geng/[0-9]+\.[0-9]+\.[0-9]+-geng\.[0-9a-f]+/", ".geng/@BACKEND@/", rel)
            os.makedirs(os.path.dirname(os.path.join(out, name, rel)), exist_ok=True)
            put(os.path.join(name, rel), open(os.path.join(base, f), "rb").read())
PY
