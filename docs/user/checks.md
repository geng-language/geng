# What the compiler proves: `geng checks`

*First draft, 2026-11-09, with `geng checks` ([`m4-proof-report.md`
§PR15], Dnene34). For anyone reviewing a Geng program, their own or one an
LLM wrote. The output shown is the gate's case
`corpus/refine/checks/fallbacks`.*

`geng checks` says, function by function, what the compiler proved about
your program and where the program falls back to a default.

```
geng checks Main
```

It builds `src/Main.geng` as `geng make` does, up to the refinement checker,
and builds nothing after it. It reports on your own code: the application,
and each package your `geng.toml` takes from a path inside the same
repository. `core`, a package fetched from a registry, and a path outside
your repository are libraries: the checker uses what they promise and does
not report on them.

## What it says

```
geng checks: fallbacks/app

  0 checks hold    2 fallbacks never run    4 can run    1 open

Main
  never runs   lastOf:17       the Nothing branch never runs
  can run      headOr:23       the default of Maybe.withDefault is used when Array.length a = 0
  never runs   firstWord:29    the default of Maybe.withDefault is never used
  can run      at:40           the _ branch runs when Array.length the array at 35:22 = 3, i = 3
  can run      parsed:51       the Err branch runs
  open         total:57        the sum a + b can wrap, when a = -2147483648, b = -1
  can run      total:62        the Nothing branch runs when Array.length the array at 57:28 = 3, a = 3, b = 0
```

Every line is one of four things:

- **checks hold**: in that function, refined conditions the compiler showed
  are met at calls, and sums it showed cannot wrap, counted. It says what
  was proved there, never that the function is correct.
- **never runs**: a *fallback* the compiler showed no values reach. A
  fallback is a `Nothing ->` or `Err _ ->` branch, a `_ ->` (or a name)
  after `Just` or `Ok`, or the default of `Maybe.withDefault`,
  `Maybe.withDefaultLazy` or `Result.withDefault`.
- **can run**: a fallback that values reach, with values that do, when the
  compiler has them. This is the list to read: for each, ask whether the
  program can be in that state, and whether the default is the right
  answer when it is.
- **open**: a check the compiler could not prove: a sum that can wrap, with
  the values that make it wrap, or a question it could not decide. A sum
  is asked about only where it feeds a check, as in `total`, where `a + b`
  is the index of a read.

A rule on a record type ([refinements.md], "A refined record alias is a type
invariant") is checked each time a record of that type is built or
updated. Those checks are counted on a line of their own, since one rule on
a record updated in fifty places is fifty checks of one fact.

A fallback that can run is not a bug. `parsed`'s `Err` branch runs when the
string is not a number, which is what it is for. The report shows you where
the program depends on a default, so you can look at each one in seconds
instead of finding them by reading every line.

## Moving a fallback into a proof

Most fallbacks that can run in a program that reads input are meant to. For
the others, the fix is usually to tell the compiler what you know:

- an index that is always in range: refine the parameter or the record that
  holds it, and read with `Array.getProven`; the fallback is gone;
- two arrays read at the same index: walk them together with `Array.map2`;
- a `withDefault` on a lookup that cannot fail: a rule on the type that
  says why.

Then run the report again. The fallback is gone, not just marked "never
runs", and the checks that hold have grown: the build itself now proves
what the fallback was guarding.

## Its other outputs

- `--json FILE` writes the report as data: the totals, and each module's
  goals with what was asked, the outcome and the values.
- `--html DIR` writes `DIR/index.html`, one page with no other files: the
  totals, the fallbacks that can run with the source around each, grouped
  as index reads, other library lookups and your own functions, the open
  checks, and each module's source with every check marked on its line.
- `--baseline FILE` holds the program to a list: every fallback that can run
  and every open check, by module, function and what was asked, without line
  numbers. A run that finds one not on the list prints `NEW` for each and
  fails; one gone is printed as `gone` and passes. A file that is not there
  is written. `--update` writes it again from this run.

`--baseline` is for CI. The change it catches is the one a reviewer misses:
a new `Maybe.withDefault 0` where the code used to prove the value was
there.

```
NEW   1  Main  parsed  the Err branch reachable
5 entries against ../baseline.tsv: 1 new, 0 gone.
-- NEW FALLBACKS OR OPEN CHECKS ------------------------------------------------
```

## What it costs

It builds the program up to the checker and has the checker go through
every function of your own code, where a build checks only the functions
that owe something. puritty, a terminal emulator of about 30,000 lines
of its own: 23 seconds.

[`m4-proof-report.md` §PR15]: ../m4-proof-report.md
[refinements.md]: refinements.md
