# Survey brief: what stronger compile-time predicates would reach (`docs/m4-refine-next.md`)

You are doing one part of a measured survey for a language-design decision.
**Read-only**: do NOT edit, build, format or commit anything in
`/home/gram/prj/geng-lang`, its `vendor/` checkouts or `/home/gram/prj/visiterm`.
Do not run the compiler, `devbox`, or any build (the machine is
memory-limited). Only write your output file. The shell is zsh: quote globs.

## Background

Geng is a fork of the Gren language (Elm-like, pure functional; `when x is` is
`case x of`; files are `.geng`). It has refinement types, built
(`docs/user/refinements.md`, `docs/m4-refine.md`). An earlier census (§RF7,
`bench/refine/census/`, its brief `bench/refine/census/BRIEF.md`) found 748
sites where code answers a failure its author treats as impossible, and
classed each by the fact that removes the branch. This survey asks the next
question: **which stronger predicate systems, from the research literature,
would reach what today's checker does not, and what does each cost?**

## The ladder

Each rung includes the ones below it. Judge each site by the LOWEST rung that
removes its impossible branch (or proves its property).

- **T0, built.** Predicates over `Int` (32-bit; the checker proves the
  program's `+`/`-` that feed a fact do not wrap): integer literals, argument
  names, `+`, `-`, `*` by a literal, comparisons, `&&`, `||`, `not`. Measures:
  `Array.length`, `Bytes.length`, `String.count`, `Dict.count`, `Set.count`,
  applied to an argument. Refinements on function arguments and results and on
  type aliases. Path-sensitive (facts from `if` tests and refined arguments).
  `min`/`max`/`clamp` understood. Loop (self-recursive, unexposed) invariants
  inferred when they relate two values; otherwise written by the author. NOT:
  user-defined measures, record fields, a refinement inside `Maybe`/`Task`/
  `Result`/any type argument, `when` over more than two cases, sets, element
  predicates, division.
- **T1, measures and reach.** Adds: a package's own measures (an `Int`-valued
  function of its own type: a `Builder`'s length, a tree's size, a `BigInt`'s
  sign, a custom type's constructor as a fact, "this is `Just`"); refinements on
  record fields and inside type arguments (`Maybe { v | ... }`, `Task x { v | ... }`,
  an array of refined `Int`s); `when` over any custom type followed (the
  constructor is known in each branch); `//` and `modBy` by a constant;
  bitwise operations with a constant. Still decidable: linear arithmetic with
  uninterpreted functions (Liquid Haskell's measures).
- **T2, sets.** Adds: set and map theory: a key is in a `Dict`, an element is in
  a `Set`, `Dict.insert k` makes `k` a member, two dicts have the same keys,
  `Dict.keys` of a dict built by folding over a list holds the list.
- **T3, element predicates.** Adds abstract refinements (Vazou, ESOP 2013): a
  predicate over every element of a container, possibly naming another value:
  every row of a table has length `n + 1`; every index stored in an array is
  `< Array.length other`; each value of a dict names its own key; an array is
  sorted (each element `<=` the next); a predicate preserved by `map`/`filter`/
  `foldl`.
- **T4, reflection.** A user's own function lifted into the logic, with a proof
  the author writes as code or the solver finds by unfolding (refinement
  reflection, Vazou POPL 2018; Stainless): "this AST is well-scoped", "this list
  is what `parse` produced, so it has shape X", functional correctness
  (`decode (encode x) == x`).
- **T5, dependent.** Needs an indexed type or full dependent types (a typed AST
  indexed by its type; a value's type depending on a runtime value) beyond what
  T4's predicates state.
- **type.** Better answered by an ordinary type with no predicate: a non-empty
  `{ first : a, rest : Array a }`, a custom type that makes the state
  unbuildable.
- **none.** The branch is real (reachable by design and handled), or no system
  above reaches it.

Also judge, per site, two flags:
- **inferable**: if the rung needs an invariant written on a loop or recursive
  function, could invariant inference (Horn-clause solving, as Liquid Haskell's
  liquid inference or Spacer do) find it from the code? `yes`/`no`/`n/a`.
- **ownership**: would an affine/ownership fact help (a value used once, a
  handle not used after close, a buffer not shared)? `yes`/`no`.

## Output

A TSV at the path your prompt names, header line, one row per site,
columns:

`file	line	what	class	rung	inferable	ownership	reachable	note`

- `file`: path relative to the repository it is in (prefix visiterm paths with
  `visiterm/`); `line`: line number.
- `what`: the call or property (`Array.get`, `Dict.get`, `withDefault`,
  `comment`, `invariant`, ...).
- `class`: §RF7's classes: `size`, `membership`, `pairing`, `structural`,
  `real`, or for a stated property, `property`.
- `rung`: `T0`..`T5`, `type` or `none`.
- `reachable`: `no`, `yes` or `unsure`: is a branch the author treats as
  impossible reachable by some input? For `yes`, give the input and the wrong
  result in the note: these are verified by hand afterwards.
- `note`: one line: the fact or property, stated as the predicate you would
  write, and why that rung and not the one below.

Be concrete and honest: a site you could not judge is `none` with `unsure`
and the reason. Do not guess a rung to look complete.

At the end of your final message (not the file) give: rows, counts by class,
by rung, by `inferable` and by `ownership`; every `reachable=yes` row in full;
two or three representative rows for each rung with file:line; and anything
you found that the ladder does not describe. Keep it under 800 words.
