# A tree of several Geng processes

`docs/m2-beam-toptier.md` §TT41. `geng/src/Fanout.geng` fans requests out to
several `Beam.Server`s at once, races them against a timeout, and runs many
Geng processes making calls; `erlang/fanout_erl.erl` is each as Erlang would
write it.

```bash
./run.sh [WORKLOAD ...]            # sequential, fanout, fanout_raced, fibers
VARIANTS="soonest" ./run.sh        # against a patched copy of the runtime
./perf.sh NAME fibers 4 256 312 15 # perf of one Geng row, 15 seconds
./categorize.py profiles/NAME.perf.data
```

`variants/` holds §TT41.2's three fixes to the request deadline; `micro/` the
scope and dictionary micro-benchmarks of §TT41.3, run with
`erl -noshell -pa geng/lib.otp/ebin micro/ebin -s scope_micro main` after
`erlc -o micro/ebin micro/*.erl`.

The variants are patches to the runtime as it was at geng-lang 530e9d2, before
D467 and D470 built `soonest` and the in-place waits into it (§TT43); they
apply to a build of that commit, not to one made since.
