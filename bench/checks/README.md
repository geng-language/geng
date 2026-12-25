# bench/checks

Holds the reports of the five checks after canonicalize, but for the
solver's, to the Haskell's (`docs/m4-self-host.md` §SH62):

| Geng | Haskell | the errors are from |
|---|---|---|
| `Geng.Front.Report.Instance` | `Reporting.Error.Instance` | `Geng.Front.Resolve` |
| `Geng.Front.Report.Pattern` | `Reporting.Error.Pattern` | `Geng.Front.Nitpick.PatternMatches` |
| `Geng.Front.Report.Literal` | `Reporting.Error.Literal` | `Geng.Front.Nitpick` |
| `Geng.Front.Report.Main` | `Reporting.Error.Main` | `Geng.Front.Nitpick.Main` |
| `Geng.Front.Report.Capability` | `Reporting.Error.Capability` | `Geng.Front.Nitpick` |

    bench/checks/run.py [--seed N] [--each K] [--native] [--coverage]

It is `bench/canonicalize` for these modules, in one pair of programs: K
random errors of each of their 15 constructors (200 by default). Each
comes with a random source, which its regions are inside, and a random
module header whose imports are the localizer, as in `bench/types`. Each
error is written as Haskell against the compiler's own library and as
Geng against `internal/front`. Each program prints every report's title,
region, plain text and colored text, and the two are compared report by
report.

The fields' values come from their Haskell types, read by the generator's
own reader. A type is the solver's `CanType` in the front, and is written
with every form it has, an alias over a function among them, which the
instance report looks through. A missing pattern is drawn with literals
too. The check itself never reports one, but the report can write it.

The values are in modules of 250, which GHC compiles in parallel, since
its time on one list grows faster than the list (§SH61). The two programs
are built at the same time. Each seed has a directory of its own,
`.harness-work/bench-checks/seed-<N>/`, so several seeds may run at once;
`haskell.out` and `geng.out` are kept there. With `--coverage`, the
Haskell is built against copies of the five modules compiled with
`-fhpc`, and `hpc report` says how much of each the values reach.
