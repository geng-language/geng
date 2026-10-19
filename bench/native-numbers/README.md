# Native's number rows against the host

The host's side of `warts.md` §9.4, measured for `m3-closeout.md` §CL18: the
loops in `bench/sweep/probes/library/math-fns` and `string-numbers`, written
once over glibc's libm, `snprintf` and `strtol` (`ref.c`) and once over V8's
`Math`, `Number.prototype.toString` and `parseInt` (`ref.js`), and timed
in-process as the best of three, in nanoseconds a call.

    cc -O2 -ffp-contract=off -fno-fast-math ref.c -lm -o ref && ./ref 16384000
    node ref.js 16384000

The Geng side is the sweep's, net of the empty run and divided by the size:

    cd bench/sweep
    ./sweep.py run --probe library/math-fns --targets native,node --out results/<file>.tsv
    ./sweep.py run --probe library/string-numbers --targets native,node --out results/<file>.tsv

Each loop computes what the probe's does, so `log` is `log (x + 0.001) /
log e`, as `Math.logBase Math.e` is, and the inputs repeat every 10,000
steps as the probe's do. `fromFloat`'s C side is the shortest of `%.15g`,
`%.16g` and `%.17g` that reads back equal, which is how a C program commonly
prints a double that round-trips; it is not shortest-digits in Ryu's sense,
so it is a reference for the cost and not for the text.

The numbers of 2026-10-18 are in `warts.md` §9.4.
