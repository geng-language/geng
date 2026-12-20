#!/usr/bin/env bash
# Records the real backend binary building a project, for the recorded
# backend stand-in (geng-lang docs/m4-simulation.md §SM23, Dgmk67):
#
#   harness/simulation/backend/record.sh PROJECT OUT [OUTPUT]
#
# builds a copy of PROJECT with `geng make Main --output=OUTPUT` (out.js
# unless given), through
# ../record-backend.py, with a cache of its own, and writes to OUT what the
# stand-in replays: the command it was given, the answer it was given after
# its stage line, its output before and after that line, its errors, its exit
# status, its stage, the files it wrote in the project, and for a JavaScript
# build what it left in GENG_JS_HANDOFF (handoff/, §SH17). The paths that
# name where it was made are written as @PROJECT@, @CORE@, @CACHE@,
# @STAGE@ and @HANDOFF@, which the stand-in puts back as the simulation's own, and the
# backend's build, in its cache directory's name and the project's
# .geng/<build>/, as @BACKEND@.
# A BEAM build's erlc and escript runs, and a native build's clang runs, are
# recorded too (§SM24), each under
# tools/<n>/: which program, its arguments, the files it wrote in the project,
# its output, errors and status. What the backend wrote in the project
# before its stage line is in written-held/, and after it in written/.
# check.sh records again and compares, so a recording the backend or the
# front end has moved past fails.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
R=$(cd "$here/../../.." && pwd)
C=$R/compiler
export PATH=$R/.devbox/nix/profile/default/bin:$PATH
project=$(cd "$1" && pwd)
out=$2
output=${3:-out.js}
work=$(mktemp -d "${TMPDIR:-/tmp}/geng-record.XXXXXX")
trap 'rm -rf "${work:?}"' EXIT
cp -r "$project" "$work/project"
rm -rf "$work/project/.geng" "$work/project/geng.lock" "$work/project/out.js"
mkdir "$work/cache" "$work/rec"
(cd "$work/project" && XDG_CACHE_HOME=$work/cache REC_DIR=$work/rec REAL_GENG=$C/geng GENG_BIN=$here/../record-backend.py \
    REAL_ERLC=$(command -v erlc) REAL_ESCRIPT=$(command -v escript) REAL_CC=$(command -v clang) \
    GENG_ERLC=$here/../record-erlc GENG_ESCRIPT=$here/../record-escript GENG_CC=$here/../record-cc \
    GENG_STD=$R/std node "$C/app" make Main --output="$output" >/dev/null 2>&1) || true
python3 - "$work" "$(realpath "$R/std/core")" "$out" <<'PY'
import io, json, os, re, shutil, sys, zipfile
work, core, out = sys.argv[1:4]
runs = sorted(os.listdir(work + "/rec"), key=lambda r: int(r[3:]))
programs = [json.load(open(work + "/rec/" + r + "/args.json"))["program"] for r in runs]
if programs[:1] != ["REAL_GENG"] or programs.count("REAL_GENG") != 1:
    sys.exit("record.sh: the build ran the backend %d times, and a recording is of one" % programs.count("REAL_GENG"))
run = work + "/rec/run0"
env = json.load(open(run + "/env.json"))
names = [(work + "/project", "@PROJECT@"), (core, "@CORE@"), (work + "/cache", "@CACHE@")]
if env.get("GENG_REFINE_STAGE"):
    names.append((env["GENG_REFINE_STAGE"], "@STAGE@"))
if env.get("GENG_JS_HANDOFF"):
    names.append((env["GENG_JS_HANDOFF"], "@HANDOFF@"))
def normal(data):
    for path, name in names:
        data = data.replace(path.encode(), name.encode())
    # The backend's build, which names its cache directory, changes with every
    # build of it; what it builds changes the stage itself.
    return re.sub(rb"@CACHE@/geng/[0-9]+\.[0-9]+\.[0-9]+-geng\.[0-9a-f]+/", b"@CACHE@/geng/@BACKEND@/", data)
# An escript is a header and a zip archive, whose entries carry the time they
# were made and, compressed, the paths a .beam was compiled from: written
# again with a fixed time and the paths as placeholders, so that a recording
# repeats.
def steady(data):
    at = data.find(b"PK\x03\x04")
    if at < 0:
        return data
    try:
        archive = zipfile.ZipFile(io.BytesIO(data[at:]))
    except zipfile.BadZipFile:
        return data
    again = io.BytesIO()
    with zipfile.ZipFile(again, "w") as z:
        for entry in archive.infolist():
            fixed = zipfile.ZipInfo(entry.filename, date_time=(1980, 1, 1, 0, 0, 0))
            fixed.compress_type = entry.compress_type
            fixed.external_attr = entry.external_attr
            z.writestr(fixed, normal(archive.read(entry.filename)))
    return data[:at] + again.getvalue()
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
def copy_tree(src, name):
    if not os.path.isdir(src):
        return
    for base, _, files in os.walk(src):
        for f in files:
            rel = os.path.relpath(os.path.join(base, f), src)
            rel = re.sub(r"^\.geng/[0-9]+\.[0-9]+\.[0-9]+-geng\.[0-9a-f]+/", ".geng/@BACKEND@/", rel)
            os.makedirs(os.path.dirname(os.path.join(out, name, rel)), exist_ok=True)
            put(os.path.join(name, rel), steady(open(os.path.join(base, f), "rb").read()))
for tree, name in (("tree-GENG_REFINE_STAGE", "stage"), ("tree-GENG_JS_HANDOFF", "handoff"), ("written-held", "written-held"), ("written", "written")):
    copy_tree(os.path.join(run, tree), name)
for n, r in enumerate(runs[1:]):
    tool = os.path.join(work, "rec", r)
    into = "tools/%d" % n
    os.makedirs(os.path.join(out, into))
    given = json.load(open(tool + "/args.json"))
    put(into + "/program", {"REAL_ERLC": b"erlc", "REAL_ESCRIPT": b"escript", "REAL_CC": b"clang"}[given["program"]] + b"\n")
    put(into + "/arguments", b"".join(a.encode() + b"\n" for a in given["arguments"]))
    put(into + "/output", open(tool + "/stdout", "rb").read())
    put(into + "/errors", open(tool + "/stderr", "rb").read())
    put(into + "/status", open(tool + "/status", "rb").read() + b"\n")
    copy_tree(os.path.join(tool, "written"), into + "/written")
PY
