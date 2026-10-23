# Float-in survey (`docs/m3-floatin.md`, D878)

- `prototype.patch`: `Core.Pass.FloatIn` against the fork at `65a57933`.
  Apply it in `vendor/gren-lang/compiler`, run `devbox run ./build_bin.sh`, and
  the pass runs after `float` when `GENG_FLOATIN=1` is set;
  `GENG_FLOATIN_CENSUS=<file>` appends a line per binding it looks at. Without
  `GENG_FLOATIN` the binary builds the front end as the fork's does. Revert
  the patch and rebuild afterwards.
- `array-branch/`: the sweep probe of §FI2, `performance.md`'s fork. It is not
  under `bench/sweep/probes/` because the scaling gate judges every probe there
  and this one has no recorded sizes until the pass is built (§FI10 step 4). To
  run it, copy it to `bench/sweep/probes/library/array-branch` and run
  `./sweep.py run --probe array-branch --targets native,node,beam`, with and
  without `GENG_FLOATIN=1`; delete `.harness-work/sweep/library/array-branch`
  between the two, since the sweep keeps a build it has made.
- `census.py FILE...`: the table of §FI5 from census files, each binding
  counted once.

The census of §FI5 is the front end built on node
(`node app make Main` in the fork with `GENG_FLOATIN=1`) and
`./harness/suites.py` with the same two variables.
