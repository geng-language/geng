#!/usr/bin/env bash
# §Y12.4's trick: a built module is one function, so replacing its
# `_Program_export` line with an assignment onto the wrapper's own parameter
# makes the compiled `core` callable from node. Writes <Module>.lib.js.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
sed 's|^_Program_export({.*$|module.exports.fromFloat = $core$$String$fromFloat; module.exports.decimal = $core$$String$Ryu$decimal; module.exports.fromUInt64 = $core$$String$fromUInt64; module.exports.place = $core$$String$place;}(this.module ? this.module.exports : this));|' \
    "$here/PrintFloat.js" > "$here/PrintFloat.lib.js"
sed 's|^_Program_export({.*$|module.exports.fromFloat32 = $core$$String$fromFloat32;}(this.module ? this.module.exports : this));|' \
    "$here/PrintFloat32.js" > "$here/PrintFloat32.lib.js"
