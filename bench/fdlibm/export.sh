#!/usr/bin/env bash
# `m1b-ryu.md` §Y12.4's trick, as `bench/ryu/export.sh` does it: replace the
# built program's `_Program_export` line so the compiled functions are callable
# from node. Writes Bench.lib.js.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
sed 's|^_Program_export({.*$|module.exports.log = $app$$Fdlibm$log; module.exports.logBase = $core$$Math$logBase; module.exports.toBits = $core$$Math$toBits; module.exports.coreLog = $core$$Math$Fdlibm$log; module.exports.coreLog10 = $core$$Math$Fdlibm$log10;}(this.module ? this.module.exports : this));|' \
    "$here/Bench.js" > "$here/Bench.lib.js"
