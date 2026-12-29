# bench/syntax

Holds `Geng.Front.Report.Syntax`, the reports of the parser's errors, to
the Haskell's `Reporting.Error.Syntax` on every constructor
(`docs/m4-self-host.md` §SH59).

    bench/syntax/run.py [--seed N] [--each K] [--native] [--coverage]

`bench/build` holds the reports of the corpus's reject cases to the
binary's text, but a case can only reach what some program's error
reaches. This bench makes the errors itself:

- **Every constructor.** Each of the errors' 327 constructors gets `K`
  values. Each value is a random path of constructors from `Error` down
  to it, through other errors half the time, so that a report is seen in
  each context it can be reached in. The other fields are random.
- **Positions the parser would give.** A position is inside the source,
  and a nested error's is never before the position of the error around
  it.
- **The source the report looks at.** The source is a few random lines.
  The innermost error's position starts with one of the things
  `Code.whatIsNext` tells apart: a keyword, an operator, a closing
  bracket, a capitalized or lower-case name, or one of the characters the
  reports name. By default `K` is one value for each such starting token,
  so every constructor is seen with every one.

The values are written twice:

- in Haskell, linked against the compiler's own library
  (of the version `gren.cabal` names, through `cabal exec`);
- in Geng, built against `internal/front`, on node or natively.

Each program prints every report's title, region, plain text
(`D.toString`) and colored text (`renderPretty 1 80`). The two outputs
are compared report by report. A report the Haskell crashes on is counted
apart.

With `--coverage`, the Haskell program is built against a copy of
`Reporting/Error/Syntax.hs` compiled with `-fhpc`, and `hpc report` says
how much of it the values reach.

The outputs are kept in `.harness-work/bench-syntax/`, as `haskell.out`
and `geng.out`.
