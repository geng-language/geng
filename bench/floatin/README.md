# Float-in survey (`docs/m3-floatin.md`, D878)

- `prototype.patch`: `Core.Pass.FloatIn` against the fork at `65a57933`.
  Apply it in `vendor/gren-lang/compiler`, run `devbox run ./build_bin.sh`, and
  the pass runs after `float` when `GENG_FLOATIN=1` is set;
  `GENG_FLOATIN_CENSUS=<file>` appends a line per binding it looks at. Without
  `GENG_FLOATIN` the binary builds the front end as the fork's does. Revert
  the patch and rebuild afterwards.
- The probe of §FI2, `performance.md`'s fork, is
  `bench/sweep/probes/library/array-branch` since the pass was built (§FI12),
  and the scaling gate holds it. During the survey it sat here, outside the
  gate, and was run with and without `GENG_FLOATIN=1`.
- `census.py FILE...`: the table of §FI5 from census files, each binding
  counted once.

The census of §FI5 is the front end built on node
(`node app make Main` in the fork with `GENG_FLOATIN=1`) and
`./harness/suites.py` with the same two variables. The pass as built
(`Core.Pass.FloatIn`, D879) runs by default and keeps
`GENG_FLOATIN_CENSUS`, whose outcomes are `moved`, `dropped`, `refused-…`
and `stays`; §FI12's table is that census.
