# A dependency that fails to build is reported as version 1.0.0, with an empty note and no cause

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6
**Status:** not to be filed — known to the maintainer, though no issue is open (2026-09-26)

## Summary

When a package the application depends on does not build, the report names the
package at version `1.0.0` whatever its version is, prints a note that ends in
an empty block where "the following information" should be, and says nothing
about what is wrong. For a package whose module imports a module that does not
exist — the commonest broken package there is, one module renamed — nothing in
the output names either module:

| the dependency | what `gren make` says | what it should say |
|---|---|---|
| `example/lib` at **3.2.1**, whose `Lib` does `import Missing` | `example/lib 1.0.0`; "This probably means it has package constraints that are too wide"; an empty "following information" | `example/lib 3.2.1`, and that `Lib` imports `Missing`, which neither the package nor its dependencies have |
| a module whose header says `module Other` in `Lib.gren` | the same | the same package and version, and that the file of `Lib` says it is `Other` |
| a module with a type error | the same | the same package and version, and that a module does not compile |

The guess about constraints is wrong for all three, and the advice it leads to
(tweak `gren.json`) cannot help.

## Reproduction

`lib/gren.json`:

```json
{
    "type": "package",
    "platform": "common",
    "name": "example/lib",
    "summary": "A package whose one module imports a module that does not exist",
    "license": "BSD-3-Clause",
    "version": "3.2.1",
    "exposed-modules": [ "Lib" ],
    "gren-version": "0.6.0 <= v < 0.7.0",
    "dependencies": { "gren-lang/core": "7.0.0 <= v < 8.0.0" }
}
```

`lib/src/Lib.gren`:

```gren
module Lib exposing (value)

import Missing


value : Int
value =
    1
```

`app/gren.json` depends on it as `"example/lib": "local:../lib"`, and
`app/src/Main.gren` is `import Lib` and `value = Lib.value`.

```console
$ cd app && gren make Main --output=/dev/null
-- PROBLEM BUILDING DEPENDENCIES -----------------------------------------------

I ran into a compilation error when trying to build the following package:

    example/lib 1.0.0

This probably means it has package constraints that are too wide. It may be
possible to tweak your gren.json to avoid the root problem as a stopgap. Head
over to https://gren-lang.org/community to get help figuring out how to take
this path!

Note: To help with the root problem, please report this to the package author
along with the following information:

    

If you want to help out even more, try building the package locally. That should
give you much more specific information about why this package is failing to
build, which will in turn make it easier for the package author to fix it!
```

## Cause

`builder/src/Gren/Details.hs`. Every `BD_BadBuild` is built as
`Exit.BD_BadBuild pkg V.one Map.empty`: `V.one` is the placeholder version
`1.0.0`, and the empty map is the "following information", which Elm filled
with the dependency solution and nothing here fills. And the crawl that finds a
package's modules answers every failure — an import nothing provides, a module
in two dependencies, a module both the package's and a dependency's, a file
whose header names another module — as the one constructor `CrawlCorruption`,
which carries no reason, so there is nothing to report.

## Fix

Give `CrawlCorruption` a reason (the module, and the module that imports it),
build `BD_BadBuild` with the package's own version (it is in the
`PkgOutline` already destructured there) and that reason, and drop the note and
its empty block. A type error in a dependency has no one-line reason, and the
report can say that one of its modules does not compile.
