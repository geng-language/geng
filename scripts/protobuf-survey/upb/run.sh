#!/usr/bin/env bash
# `docs/m1b-protobuf.md` §Q12, §Q13: what Python's protobuf (upb) does, for the
# rows K5 and `geng/protobuf` had to settle by measurement rather than reading,
# and a one-time confirmation of the bytes worked by hand in
# `corpus/accept/protobuf-wire`, `corpus/accept/protobuf-messages` and (§Q14)
# `corpus/accept/protobuf-edges`. Nothing here is an expectation: the corpus
# files are authored (D68), and this is the second opinion they were checked
# against once.
#
#   scripts/protobuf-survey/upb/run.sh
#
# Needs network the first time, for a venv with `protobuf` in it. The Go half
# of the `-0.0` and map measurements is `../go-defaults` (`go run .`), and
# `../go-edges` is Go on the two rows of §Q14 where upb disagreed.
set -e
cd "$(dirname "$(realpath "$0")")"
VENV=${VENV:-/tmp/geng-upb-venv}
[ -x "$VENV/bin/python" ] || { python3 -m venv "$VENV" && "$VENV/bin/pip" install -q protobuf; }
for f in negzero maps scalars shape edges; do echo "== $f"; "$VENV/bin/python" "$f.py"; done
