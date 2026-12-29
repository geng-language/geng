#!/bin/sh
# A stand-in for the backend that dies as a crashing one does: it reads the
# command it is given for a second, as the backend reads it whole, then is
# ended by SIGSEGV, writing nothing (releasing.md §RL23 item 15).
timeout 1 cat >/dev/null
kill -SEGV $$
