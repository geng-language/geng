#!/bin/sh
# Keeps the C of every program compile (the args naming program.c), then runs
# the real compiler unchanged.
for a in "$@"; do
  case "$a" in
    */program.c)
      d=$(mktemp -d "$KEEP_DIR/c.XXXXXX")
      printf '%s\n' "$@" > "$d/args.txt"
      w=$(dirname "$a")
      cp "$w"/*.c "$w"/*.h "$d"/ 2>/dev/null
      for b in "$@"; do case "$b" in *.c) [ -f "$b" ] && cp "$b" "$d"/ 2>/dev/null;; esac; done
      ;;
  esac
done
exec "$REAL_CC" "$@"
