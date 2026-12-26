#!/usr/bin/env bash
# Records what erlc, escript and clang do in a build, for the simulation's
# stand-ins (geng-lang docs/m4-simulation.md §SM28):
#
#   harness/simulation/backend/record.sh PROJECT OUT
#
# builds a copy of PROJECT with `geng make Main --output=app`, by the front
# end in Geng, with ../record-tool.py in place of each program and a cache of
# its own, and writes to OUT/<n>/ each run: which program, its arguments, the
# files it wrote in the project, its output, errors and status. The paths that
# name where it was made are written as @PROJECT@, @CORE@ and @CACHE@,
# which the stand-ins put back as the simulation's own.
# check.sh records again and compares, so a recording the front end has moved
# past fails.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
R=$(cd "$here/../../.." && pwd)
C=$R/compiler
export PATH=$R/.devbox/nix/profile/default/bin:$PATH
project=$(cd "$1" && pwd)
out=$2
work=$(mktemp -d "${TMPDIR:-/tmp}/geng-record.XXXXXX")
trap 'rm -rf "${work:?}"' EXIT
cp -r "$project" "$work/project"
rm -rf "$work/project/.geng" "$work/project/geng.lock"
mkdir "$work/cache" "$work/rec"
(cd "$work/project" && XDG_CACHE_HOME=$work/cache REC_DIR=$work/rec GENG_FRONT=geng GENG_BIN=$C/geng \
    REAL_ERLC=$(command -v erlc) REAL_ESCRIPT=$(command -v escript) REAL_CC=$(command -v clang) \
    GENG_ERLC=$here/../record-erlc GENG_ESCRIPT=$here/../record-escript GENG_CC=$here/../record-cc \
    GENG_STD=$R/std node "$C/app" make Main --output=app >"$work/said" 2>&1) || { cat "$work/said" >&2; exit 1; }
python3 - "$work" "$(realpath "$R/std/core")" "$out" <<'PY'
import io, json, os, shutil, sys, zipfile
work, core, out = sys.argv[1:4]
runs = sorted(os.listdir(work + "/rec"), key=lambda r: int(r[3:]))
if not runs:
    sys.exit("record.sh: the build ran none of the programs")
names = [(work + "/project", "@PROJECT@"), (core, "@CORE@"), (work + "/cache", "@CACHE@")]
def normal(data):
    for path, name in names:
        data = data.replace(path.encode(), name.encode())
    return data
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
for n, r in enumerate(runs):
    tool = os.path.join(work, "rec", r)
    into = str(n)
    os.makedirs(os.path.join(out, into))
    given = json.load(open(tool + "/args.json"))
    put(into + "/program", given["program"].encode() + b"\n")
    put(into + "/arguments", b"".join(a.encode() + b"\n" for a in given["arguments"]))
    put(into + "/output", open(tool + "/stdout", "rb").read())
    put(into + "/errors", open(tool + "/stderr", "rb").read())
    put(into + "/status", open(tool + "/status", "rb").read() + b"\n")
    for base, _, files in os.walk(tool + "/written"):
        for f in files:
            rel = os.path.join(into, "written", os.path.relpath(os.path.join(base, f), tool + "/written"))
            os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True)
            put(rel, steady(open(os.path.join(base, f), "rb").read()))
PY
