# Quadratic shapes, reported: D1060's kit

`docs/m4-quadratic.md` is the survey. This directory holds what it ran.

| file | what |
|---|---|
| `quad-report.patch` | `Core.Pass.Quad`, the prototype report, against the fork at `1e7a804f`: `GENG_QUAD_REPORT=<file>` appends a line per site (check, package, module, definition, row:col, detail), from the front end's Core before any pass |
| `survey.py` | builds the ported suites' node runs, the self-compile driver and visiterm with the report on: `python3 survey.py <outdir> [suites] [self] [visiterm]` |
| `resolve.py` | the reports' sites, deduplicated, with the source file each is in: `python3 resolve.py <outdir>/q-*.tsv > sites.tsv` |
| `count.py` | the table of checks by package (§QD4) |
| `sites.tsv` | the 275 sites |
| `verdicts.tsv` | each site but the appends, read at its source and given a verdict (§QD5) |
| `Misses.geng` | six quadratic shapes, to see which the checks find (§QD6) |

The probes are `bench/sweep/probes/quadratic/` (`./sweep.py run --family
quadratic`), their results `bench/sweep/results/2026-11-04-d1060*.tsv`.

To run it again:

```sh
git -C vendor/gren-lang/compiler apply ../../../bench/quadratic/quad-report.patch
(cd vendor/gren-lang/compiler && devbox run build)
GENG_QUAD_REPORT=$OUT/q-corpus.tsv ./harness/run.py -t geng-hs -k accept -j 8
python3 bench/quadratic/survey.py $OUT suites self visiterm
python3 bench/quadratic/resolve.py $OUT/q-*.tsv > $OUT/sites.tsv
git -C vendor/gren-lang/compiler checkout -- . && rm vendor/gren-lang/compiler/compiler/src/Core/Pass/Quad.hs
```

A build with `--output=/dev/null` generates nothing and runs no pass, so
it writes no report. Visiterm's link needs its own devbox's `pkg-config`, but
the report is written before the link.
