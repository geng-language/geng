# Working on some targets and not others

A package can offer something that not every target can do. This guide is about
saying so, and what a program that uses such a package sees. The design is
`docs/m6-availability.md`.

The targets are `beam`, `js`, `jvm`, `native` and `wasm`.

## Using a package

Nothing is asked of a program until it uses something its own target does not
have. Then the build is refused, with the way it got there:

```
-- NOT AVAILABLE ON THIS TARGET ------------------------------------------------

This program is built for the js target, and it uses what does not work there:

    Lib.resize works on native
        Main.main -> Main.sized -> Lib.resize
```

Only what `main` reaches counts. Importing the module is fine, and so is a
function of your own that uses `Lib.resize`, as long as `main` never gets to it.

## Marking an export

Put `@targets(…)` above the type of an exposed value, with the targets it works
on, or before a constructor's name:

```
{-| Change the size of a terminal. -}
@targets(native)
resize : Terminal -> TerminalSize -> Task Error {}


type Connection
    = Integrated
    | External
    | @targets(native) Terminal TerminalOptions
```

- **An export with no mark works on every target of the package.** The compiler
  checks it: if `resize` calls an extern with only a `c` row, and has no mark, the
  package is refused.
- **A value's mark has to be true.** The compiler works out what the value reaches,
  and refuses a mark that names too many targets or too few. When you add a `java`
  row later, it tells you which marks to correct.
- **A constructor's mark is taken at its word**, since nothing in a constructor
  says where it works.
- **Only exposed things have one.** What a helper works on is worked out. So is
  what an application's functions work on, and an application has no marks.
- **`target` in `geng.toml`** is what every export with no mark works on. Leave it
  out unless the compiler asks for it.

It goes over `@inline`, `@extern` and the other attributes of a declaration.

## A `when` over a marked constructor

A `when` has to cover a constructor that can exist on at least one of the targets
its code is for. An application is for one target, and a package for all of its
own.

| code | has to handle `Terminal` |
|---|---|
| an application for `native` | yes |
| an application for `js` | no |
| a package for every target | yes |

You may always write the branch. Where no such value can exist, it is left out of
the program, so it can use what only `native` has:

```
start connection =
    when connection is
        Integrated ->
            startIntegrated

        External ->
            startExternal

        Terminal options ->
            startInTerminal options
```

Here `start` works on every target, though `startInTerminal` works on `native`
alone. It needs no mark.

## Marks and versions

`geng package diff` compares what each export works on. Losing a target is a MAJOR
change, and gaining one is MINOR for a value. For a constructor it is MAJOR either
way: a `when` on the new target may have no branch for it.

It compares `runtime` in `geng.toml` as well: no longer working on a runtime is
MAJOR, and working on one more is MINOR.
