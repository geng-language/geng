# Arranging a repository

This guide is about how to lay out a repository's directories and
`geng.toml` files. It is written for the compiler as it stands on
2026-12-09, before 0.1.0.

One change has been decided and is not built yet: a repository of several
packages will be one **workspace** (Dnene124). The last section says what
it changes. The design is `docs/workspaces.md`.

## The pieces

- **An application** is a program: a directory with a `geng.toml` that
  has an `[application]` table, and a `src/` directory with `Main.geng`. It
  has one `runtime` (`node`, `browser`, `os` or `beam`) and builds for that
  runtime's target.
- **A package** is a library: a `geng.toml` with a `[package]` table, its
  `exposed` modules, and a runtime that may be `any`. Packages are
  identified by a URL path, such as `github.com/you/project-core`, and
  fetched from git.
- **The standard packages** (`core`, `node`, `browser`, `os`, `test`,
  `url` and the rest) come with the toolchain. A manifest never lists
  them: importing one of their modules is enough.
- **`[sources]`** points a package at a path or another git location
  instead of its published home. It is how one repository's applications
  use that repository's packages.
- **`geng.lock`** pins what an application resolved, and `.geng/` holds
  its build. Both sit beside the application's `geng.toml`. Commit the
  lock, and ignore `.geng/`.

## One program

Most projects start as one application:

```
my-tool/
  geng.toml        [application], runtime = "node"
  geng.lock
  src/
    Main.geng
    Parse.geng
    Test/Parse.geng   exposes  suites : Array Suite
```

`geng test` runs every module in the source directories that exposes
`suites` by name. So an application's tests can sit beside its code, and
`geng make Main` leaves them out, because nothing `Main` imports reaches
them. A test module imports `Test` and `Expect`, and needs no
dependencies, since `test` is a standard package:

```geng
module Test.Parse exposing (suites)

import Expect
import Parse
import Test exposing (Suite)


suites : Array Suite
suites =
    [ Test.suite
        { name = "Parse"
        , setUpSuite = Test.noSuiteFixture
        , tearDownSuite = Test.noTearDown
        , setUp = Test.noFixture
        , tearDown = Test.noTearDown
        , tests =
            [ Test.pure "an empty line is no command" <| \_ ->
                Expect.equal Nothing (Parse.command "")
            ]
        }
    ]
```

The tests run on the application's own runtime: node through
`test-runner-node`, natively through `test-runner-os`, or on the BEAM.

## Module names

An `import` names a module, never a package. So when two places have a
module of one name, the compiler has to choose one, and the rules are:

- **Your module wins over the standard library's.** With a
  `src/Time.geng` of your own, `import Time` in your modules is yours. That
  includes `core`'s modules, such as `Dict`, `Time`, `Random`, `Process` and
  `Json.Decode`. The same holds for a module of a package in
  `[dependencies]`. `core`, and every package that uses `core`'s `Time`,
  still gets that one. Your own modules cannot reach it, so pick another
  name if you need both.
- **The eight default imports keep their names:** `Basics`, `Array`,
  `Maybe`, `Result`, `String`, `Char`, `Debug` and `Inspect`. Every module
  imports them without writing it, so a module of your own by one of these
  names is an error.
- **Two dependencies with one module name are an error,** where the module
  is imported. The error names both packages. Keep one of them.
- **Your module and a dependency's with one name are an error.** Rename
  yours, or drop the dependency.

Because the standard library gives way, a module added to it later never
changes a program that already has one of that name. Elm and Gren refuse a
local module named like any of `core`'s. `geng help hint imports` has the
same rules.

## When to make a package

Split code into a package of your own for one of these reasons:

- **To keep a runtime boundary.** A package with `runtime = "any"` cannot
  use a JavaScript extern or an operating-system call, and the compiler
  holds it to that. Logic that should run anywhere goes there. Code that
  needs the browser or the OS goes in a package or application of that
  runtime.
- **To test logic on another runtime.** A browser game's rules are easier
  to test under node. If the rules are an `any` package, a node project
  can test them.
- **To share code between programs,** such as a terminal's Linux and
  Windows builds, or a server and its command-line client.
- **To publish it.**

Code reached by `source-directories = ["src", "../src"]` from another
directory also works. That is a habit carried over from Elm. Nothing says
which modules are shared, though, and the same module can be compiled into
two programs. Prefer a package.

## Several packages in one repository, today

A browser game with its logic in an `any` package, its browser code in a
`browser` package, and node tests:

```
game-repo/
  core/             [package]  runtime = "any"      the rules
    geng.toml
    src/
    tests/                                          core's tests
      *.geng
  web/              [package]  runtime = "browser"  externs: keys, sound
    geng.toml
    src/
  game/             [application]  runtime = "browser"
    geng.toml
    geng.lock
    src/Main.geng
```

**Each application lists every package it reaches, with a path.** A
package's own `[sources]` is not read when it is a dependency. So
`game/geng.toml` names `core` and `web` both:

```toml
[application]
geng = "0.6.0 <= v < 0.7.0"
runtime = "browser"

[dependencies]
"github.com/you/game-core" = "0.1.0 <= v < 0.2.0"
"github.com/you/game-web" = "0.1.0 <= v < 0.2.0"

[sources]
"github.com/you/game-core" = { path = "../core" }
"github.com/you/game-web" = { path = "../web" }
```

**A package's tests are in the package** (Dnene123, built 2026-12-09).
`geng test` in `core/` builds the modules in `core/tests/` against
`core`, and runs them. They see `core`'s exposed modules, as a package
that depends on it would. Dependencies only the tests use go under
`[test-dependencies]`, and the package's own code cannot import them:

```toml
[test-dependencies]
"github.com/someone/fixtures" = "1.0.0 <= v < 2.0.0"

[test]
runtimes = ["node", "os"]
```

A package is tested on its own runtime. A package of runtime `any` is
tested on node, or on each runtime `[test] runtimes` names, one after
another. The tests' builds keep their lock and cache in
`core/.geng/test/<runtime>/`, so nothing beside `geng.toml` is written.

**Paths are relative.** Write `path = "../core"`, not an absolute path.
Then the repository builds wherever it is checked out.

**Each application has its own lock and `.geng/`.** A package shared by
three applications is resolved and built three times.

## What has changed, and what is decided

- **A workspace joins the repository** (Dnene124). A `geng.toml` at the
  root lists the members:

  ```toml
  [workspace]
  members = ["core", "web", "game"]
  geng = "0.1.0 <= v"

  [sources]   # only what lives outside the repository
  "github.com/someone/i18n" = { path = "../i18n" }
  ```

  A member names another member under `[dependencies]` with no path, and
  leaves out `geng`. There is one `geng.lock` and one `.geng/`, at the
  root. Commands run from the root or from any member's directory.
- **Your packages' errors are shown as your own** (Dnene126, built
  2026-12-09). A package taken from a path in the same repository is your
  code: a module of it that does not compile prints its errors in full,
  under the file's path, and a refinement it fails does not say "its
  author can fix it". A package in a repository of its own, even one
  checked out inside yours, is still someone else's: it says only that it
  does not compile, until `GENG_DEP_ERRORS=1` is set. `geng checks` draws
  the same line.

Until then, the layout above is the one to use. It is also the layout a
workspace will take its members from, so a repository arranged this way
today moves over by adding the root manifest and deleting lines.
