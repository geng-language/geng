#!/bin/sh
# The binary, with the command the command line writes it kept: GENG_BIN
# names this script, GENG_CAPTURE a directory and GENG_CAPTURED the binary.
# Each run's input is copied to a file of its own, by process id, and the
# variables it reads beside it, each ended by a NUL, for run.py's replays;
# and the ownership checker's facts, which `docs` gives it, as facts.tsv.
#
# The binary is this process, so the command line waits on it alone: `tee`
# runs beside it through a FIFO, and ends when the command line closes the
# binary's input. A pipeline would have the shell wait on `tee`, which waits
# for that input to close, which the command line does only once the shell
# has exited. A background job's input is /dev/null unless it is redirected,
# so the input goes to `tee` through descriptor 3.
env -0 | grep -z '^GENG_' > "$GENG_CAPTURE/env-$$.txt"
if [ -n "$GENG_OWN_FACTS" ] && [ -f "$GENG_OWN_FACTS/new.tsv" ]; then cp "$GENG_OWN_FACTS/new.tsv" "$GENG_CAPTURE/facts.tsv"; fi
fifo="$GENG_CAPTURE/fifo-$$"
# a package command's verdicts and facts, for packages.py
if [ -n "$GENG_REFINE_VERDICTS" ] && [ -f "$GENG_REFINE_VERDICTS" ]; then cp "$GENG_REFINE_VERDICTS" "$GENG_CAPTURE/verdicts-$$.txt"; fi
for which in old new; do
  if [ -n "$GENG_OWN_FACTS" ] && [ -f "$GENG_OWN_FACTS/$which.tsv" ]; then cp "$GENG_OWN_FACTS/$which.tsv" "$GENG_CAPTURE/$which-$$.tsv"; fi
done
mkfifo "$fifo"
exec 3<&0
tee "$GENG_CAPTURE/command-$$.json" <&3 > "$fifo" &
exec 3<&-
exec "$GENG_CAPTURED" "$@" < "$fifo"
