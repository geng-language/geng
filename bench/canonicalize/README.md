# bench/canonicalize

Holds `Geng.Front.Report.Canonicalize`, the reports of canonicalize's
errors, to the Haskell's `Reporting.Error.Canonicalize` on every
constructor (`docs/m4-self-host.md` §SH60).

    bench/canonicalize/run.py [--seed N] [--each K] [--native] [--coverage]

It is `bench/syntax` for canonicalize's `Error`, and shares its
programs' frame: K random values of each of its 107 constructors (60 by
default), each with a random source of a few lines, written as Haskell
against the compiler's own library and as Geng against `internal/front`.
Each program prints every report's title, region, plain text and colored
text, and the two are compared report by report.

**A field's value comes from its Haskell type.** The bench reads the
`data` declaration with `scripts/front-reports.py`'s reader. So a field
added to an error gets values without a change here. Each type is made
as its AST has it:

- names, among them operators and non-ASCII names;
- module names, with packages;
- `OneOrMore`, `PossibleNames`, the source and canonical types, and an
  extern's Core type;
- the enumerations.

A tuple is written as the record the Geng's declaration has for it.

**Regions are the parser's.** A region is inside the source and ends
where it starts or after it. An error's regions are apart from each
other, as two places in a program are. `Code.toPair` is still given its
two regions in either order, and the port wraps a column's difference as
the Haskell's `Word16` does.

**One constructor is held to what canonicalize makes.** A
`TypeVarsMessedUpInAlias` always has a variable unused or unbound. With
neither, the Haskell's `init` fails on an empty list.

With `--coverage`, the Haskell program is built against a copy of
`Reporting/Error/Canonicalize.hs` compiled with `-fhpc`, and `hpc
report` says how much of it the values reach. The outputs are kept in
`.harness-work/bench-canonicalize/`, as `haskell.out` and `geng.out`.
