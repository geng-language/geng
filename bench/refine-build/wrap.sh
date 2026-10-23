#!/bin/bash
# Log each start of the binary: start, end, whether it is a first run (stage) or a second (checked).
log="${PROBE_LOG:?}"
t0=$(date +%s.%N)
kind=plain
[ -n "$GENG_REFINE_STAGE" ] && kind=stage
[ -n "$GENG_REFINE_CHECKED" ] && kind=checked
"$REAL_GENG_BIN" "$@"
rc=$?
[ -n "$KEEP_STAGE" ] && [ "$kind" = stage ] && cp -r "$GENG_REFINE_STAGE" "$KEEP_STAGE"
t1=$(date +%s.%N)
echo "$kind $t0 $t1 $rc $PWD" >> "$log"
exit $rc
