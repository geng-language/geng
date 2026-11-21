# Reproductions for the 2026-11-21 code review

The programs `docs/review-2026-11-21.md` names, one directory per reader's
area and one per case, each an application's `src/` with `Main` its root.

    ./probe.sh <case-dir> [cache-name]   # build for node; report.txt, errors.txt, queries.txt beside src
    STRICT=1 ./probe.sh <case-dir>       # the build a user gets (no GENG_UNCHECKED_REFINEMENTS)
    ./run.sh <case-dir>                  # run what probe.sh built
    cback/nb.py <case-dir> [cc] [flags]  # build natively to <case-dir>/out, with harness/run.py's geng-c environment
    cback/nl.py <case-dir>               # build a host library (cback/lib1, with host.c)
    cback/gen-big-literal.py 6000 > cback/t8/src/Main.geng   # finding N1's program
    beam/bprobe.sh <case-dir>            # build for the BEAM to <case-dir>/app (run with the devbox's bin on PATH)
    builder/b.sh <case-dir>              # build and run; used for the cache scenarios

Every script caps memory with `systemd-run`. Build output, compiler caches
(`homes/`, `home/`) and the generated `geng.toml` are ignored by git.

`own/` cases print the ownership checker's verdicts with `GENG_OWN_REPORT=<file>`
and `GENG_OWN_ERRORS=<file>` set. `bits/h1`, `h2` and `h3` are differential
harnesses for the bit-blaster and the SAT solver, built against a copy of
`packages/` (see each file's header). `beam/fz.erl` is a randomized model test
of `geng_prim`'s arrays, strings and transients. `driver/corehole` needs a copy
of `core` with `Array.findIndex`'s body replaced, given as `GENG_CORE`.
`builder/trunc/*.corepb` are the hostile wire files of finding B2
(`GENG_WIRE_READ=<file> vendor/gren-lang/compiler/geng`).
