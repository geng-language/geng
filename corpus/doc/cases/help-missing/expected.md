exit 1
There is no help topic `nothing`.

# Geng help

`geng help TOPIC` prints one of these:

- `language`: What Geng keeps from Gren and Elm, what it changes, and where to read more: classes, sized numbers, tasks as the whole of effects, externs, packages from git, refinement types and ownership.
- `packages`: Where a package comes from, how `[sources]` and your own configuration change that, how to add and upgrade one, and how to publish one.
- `testing`: Tests are written with the `test` package and run with `geng test`, which finds every module in the project that exposes `suites : Array Suite`, builds them for the project's target and runs them.
- `simulation`: `geng simulate` runs a program's tasks on a simulated clock, file system and child processes, through every order their events can complete in, and replays any failure it finds exactly.
- `refinements`: A refinement is a fact about an argument or a result, written in its type, that the compiler proves at every call before the program runs.
- `ownership`: A value of an affine type, such as `Array.Builder`, can be used only once, so that Geng can always write it in place.
- `proofs`: `geng report proofs` says, function by function, what the compiler proved about your program and where the program falls back to a default.
- `performance`: Most slow Geng code is quadratic through a few common mistakes; this page shows what each costs on each target and what to write instead.
- `quadratic`: `GENG_QUAD_REPORT` has the compiler list the places where your program has one of the shapes most quadratic code is written in.
- `memory`: Geng's values never change, but underneath it writes some in place; this page says where, what makes that safe, and how each target frees memory.
- `native`: A program built for `target = "native"` is a Linux executable, or a Windows one built on Linux, and this page says what it needs, what it costs and how it differs from the others.
- `profile`: `geng profile` tells you where a native program's instructions go, and which lines of your program they come from.
- `ast`: `geng generate ast` writes each module's syntax tree as JSON, for a tool to read: a linter, an editor's outline, a script that finds every call of a function, or a program that counts what a codebase uses.
- `hint NAME`: a page an error message names: bad-recursion, custom-types, docs, implicit-casts, import-cycles, imports, infinite-type, init, missing-patterns, optimize, recursive-alias, shadowing, type-annotations.

`geng help --llm` prints what a language model should read first: the syntax in brief, every package the project can reach and its modules, and how to find more.

`geng doc NAME` shows a package's, a module's or a name's documentation, and `geng doc --search WORD` finds a name. Every command takes `--help`.
