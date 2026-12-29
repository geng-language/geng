exit 1
There is no help topic `nothing`.

# Geng help

`geng help TOPIC` prints one of these:

  language     Geng for Elm and Gren programmers
  packages     Packages: where they come from
  testing      Testing: `geng test` and the `test` package
  simulation   Simulating a program: `geng simulate`
  refinements  Refinement types
  ownership    Ownership: values used only once, written in place
  proofs       What the compiler proves: `geng report proofs`
  performance  Keeping Geng programs linear
  quadratic    The quadratic shapes report
  memory       How Geng manages memory
  native       Running Geng natively
  profile      Profiling a native program
  ast          The syntax tree, for tools
  overflow     Arithmetic that overflows: `geng report overflow`
  hint NAME    A page an error message names; `geng help hint` lists them

`geng help --llm` prints what a language model should read first: the syntax in
brief, every package the project can reach and its modules, and how to find
more.

`geng doc NAME` shows a package's, a module's or a name's documentation, and
`geng doc --search WORD` finds a name. Every command takes `--help`.
