#!/bin/sh
# GENG_CC for the #line survey (m3-native.md §NA29): copy the directory a
# native build compiles to $KEEP_DIR, which the build deletes, then run $REAL_CC.
for a in "$@"; do
    case "$a" in
        */program.c) rm -rf "$KEEP_DIR"; cp -r "$(dirname "$a")" "$KEEP_DIR" ;;
    esac
done
exec "$REAL_CC" "$@"
