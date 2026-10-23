# Who pays for a refined build, and where the time goes

`m4-refine.md` §RF36. `wrap.sh` stands in for the fork's `geng` binary
(`GENG_BIN`), runs the real one (`REAL_GENG_BIN`) and appends a line per
start to `PROBE_LOG`: `stage` for a first run, `checked` for a second, its
start and end times, exit code and directory. With `KEEP_STAGE` it copies a
first run's staged Core there.

- `census.py` builds every accept case without packages on `geng-hs`, as
  `run.py` stages it, and records which took two runs
  (`.harness-work/refine-build/census.json`).
- `suites_probe.py` runs `harness/suites.py -j 1` with the wrapper.
- `prof.py PROFILE PATTERN...` sums a `node --cpu-prof` profile's self time
  by module and the inclusive time under each function pattern;
  `prof2.py PROFILE PATTERN` lists inclusive time by function under one.

The large program is the fork's own CLI (`src/`, `geng.toml` with its
paths made absolute) with one definition appended to `Main.geng`:

    probeFirst : Array Int -> Int
    probeFirst arr =
        if Array.length arr > 0 then
            Array.getAt 0 arr

        else
            0

built with `node app make Main` under devbox's `node`.
