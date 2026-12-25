# bench/types

Holds `Geng.Front.Report.Solve`, the reports of the solver's errors, to
the Haskell's `Reporting.Error.Type` on random type errors
(`docs/m4-self-host.md` §SH61).

    bench/types/run.py [--seed N] [--count K] [--native] [--coverage]

It is `bench/canonicalize` for the solver's `Error`, and shares its
programs' frame. It makes K random errors (4,000 by default), each with
three things:

- a random source of a few lines, which the error's regions are inside;
- a random module header, whose imports are the localizer, parsed by
  each side and made one by `L.fromModule` and `RT.fromModule`;
- random nominal aliases, with invariants or without, and the module's
  own names.

Each error is written as Haskell against the compiler's own library and
as Geng against `internal/front`. Each program prints every report's
title, region, plain text and colored text, and the two are compared
report by report.

**The reports turn on the two types, so the types come in pairs.** The
solver's `Error` has four constructors. A mismatch's report depends on
its category, its context and above all its two types. The second type
is often the first changed in one place:

- a field renamed, dropped or added, or the record's extension changed;
- an argument more or fewer;
- `Int` for `Float`, or a type variable for a type;
- a `Maybe` or an `Array` around it;
- an alias written out, or another alias of its shape;
- the same name from another module.

Those are what the diff and the hints look for. Three in ten
mismatches are an operator's side, `OpLeft` or `OpRight` of an operator
the reports know, with the two sides drawn from the types those reports
test for (`Int`, `Float`, `String`, `Array`, a function).

The other fields come from their Haskell types, as in
`bench/canonicalize`: the generator's reader reads the `data`
declarations, so a field added to a context gets values without a
change here.

The values are the front's `Report.TypeError`, which has the reports'
regions. The solver's own errors are turned into those by `fromSolve`,
and `bench/build` exercises that on every type error a build refuses.

With `--coverage`, the Haskell program is built against copies of
`Reporting/Error/Type.hs` and `Type/Error.hs` compiled with `-fhpc`, and
`hpc report` says how much of each the values reach. The outputs are
kept in `.harness-work/bench-types/`, as `haskell.out` and `geng.out`.
