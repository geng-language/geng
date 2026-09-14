#!/usr/bin/env bash
# `docs/m1b-protobuf.md` §Q4: a schema-free protobuf walker, in Geng and in
# Python, over the distinct Core modules `./harness/wire.py` dumps.
#
#   devbox run scripts/protobuf-survey/walk/run.sh [rounds]
#
# `app` is the walker against the vendored `core` as it is. `app-fixed` is the
# same bundle with the two `Bytes.Decode` defects patched in the kernel: `fail`
# answers `Nothing`, and `bytes` is bounded by the view it reads. Modes are
# flat32, flat64, nest32 and nest64 (64-bit varints, payloads tried as
# submessages); the default is nest64.
set -e
cd "$(dirname "$(realpath "$0")")"
REPO=$(realpath ../../..)
ROUNDS=${1:-5}

rm -rf files && mkdir files
find /tmp/geng-wire/dump -name '*.corepb' | while read -r f; do
  cp "$f" "files/$(sha256sum "$f" | cut -c1-16).corepb"
done
echo "$(ls files | wc -l) distinct modules, $(cat files/* | wc -c) bytes"

GENG_BIN="$REPO/vendor/gren-lang/compiler/geng" \
  node "$REPO/vendor/gren-lang/compiler/app" make Main --output=app >/dev/null

python3 - <<'PY'
s = open("app").read()
s = s.replace(
    "var _Bytes_decodeFailure = F2(function () {\n  throw 0;\n});",
    "var _Bytes_decodeFailed = {};\n\nvar _Bytes_decodeFailure = F2(function () {\n  throw _Bytes_decodeFailed;\n});",
)
s = s.replace("if (e instanceof RangeError) {", "if (e instanceof RangeError || e === _Bytes_decodeFailed) {", 1)
head = "var _Bytes_read_bytes = F3(function (len, bytes, offset) {\n"
s = s.replace(head, head + '  if (len < 0 || offset + len > bytes.byteLength) {\n    throw new RangeError("Bytes.Decode.bytes: past the end");\n  }\n', 1)
open("app-fixed", "w").write(s)
PY

echo "== Geng, kernel fixed"
node app-fixed "$ROUNDS" nest64 files/*.corepb
echo "== Python"
python3 walk.py "$ROUNDS" files/*.corepb
echo "== Geng, kernel as it is (one round; stock core's fail crashes, so this may die)"
node app 1 nest32 files/*.corepb || true
