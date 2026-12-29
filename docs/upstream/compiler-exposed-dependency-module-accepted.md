# A package can expose a module it does not have, if one dependency does

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6; `main` at d225285b has the same code
**Status:** not yet filed

## Summary

A package's `exposed-modules` may name a module of one of its dependencies.
`gren make` and `gren docs` both succeed, and the module is then nowhere: it
is not in `docs.json`, and an application that imports it from the package is
told that it does not exist.

`own` has `src/Mine.gren`, depends on `example/lib`, whose module is `Lib`,
and exposes both names:

| what | result | expected |
|---|---|---|
| `gren make` in `own` | `Success! Compiled 1 module.` | `MISSING MODULE`, naming `Lib` |
| `gren docs` in `own` | `Success! Compiled 1 module.` | the same |
| `gren make Main` in an application that depends on `own` and imports `Lib` | `MODULE NOT FOUND`, suggesting `Mine` | never reached: `own` did not build |

The compiler already has the text for this: "It is not possible to
"re-export" modules from other packages. You can only expose modules that you
define in your own code." It is said only when two dependencies have a module
of the name (`Import.AmbiguousForeign`).

## Reproduction

`lib/` is a package with one module, `Lib`, that exposes `one = 1`.
`own/gren.json`:

```json
{
    "type": "package",
    "platform": "common",
    "name": "example/own",
    "summary": "Exposes a module of its dependency",
    "license": "BSD-3-Clause",
    "version": "1.0.0",
    "exposed-modules": [ "Lib", "Mine" ],
    "gren-version": "0.6.6 <= v < 1.0.0",
    "dependencies": {
        "gren-lang/core": "7.0.0 <= v < 8.0.0",
        "example/lib": "local:../lib"
    }
}
```

`own/src/Mine.gren` is a documented module exposing `one = 1`.

```console
$ cd own && gren make
Success! Compiled 1 module.
```

`app/gren.json` has `"example/own": "local:../own"` in `direct` and
`"example/lib": "local:../lib"` in `indirect`:

```console
$ cd app && gren make Main      # Main.gren: import Lib
-- MODULE NOT FOUND ---------------------------------------------- src/Main.gren

You are trying to import a `Lib` module:

3| import Lib
          ^^^
```

## Cause

`builder/src/Build.hs`, `addImportProblems`. An exposed module that was not
found is a problem (`RNotFound`), and one that is a dependency's (`RForeign`)
is not.

## Fix

Make `RForeign` a problem there too, reported with the "re-export" text.
