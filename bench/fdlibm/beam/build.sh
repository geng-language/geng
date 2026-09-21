#!/usr/bin/env bash
# §FD3's beam half: builds Main (and with it ../src/Fdlibm.geng, copied in,
# since a source directory cannot be a symlink), the words variant and the
# hand-written floor, then runs bench.escript. Needs work/ from ../runtimes.sh.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../../.."
export PATH="$root/.devbox/nix/profile/default/bin:$PATH" GENG_BIN="$root/vendor/gren-lang/compiler/geng"
cd "$here"
cp ../src/Fdlibm.geng src/Fdlibm.geng
node "$root/vendor/gren-lang/compiler/app" make Main --output=app
python3 words.py
erlc -pa app.ebin app@FdlibmWords.erl hand_log.erl
escript bench.escript ../work/unary.txt ../work/j.log
