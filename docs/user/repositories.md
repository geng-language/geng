# Arranging a repository

This guide is about how to lay out a repository's directories and
`geng.toml` files. It is written for the compiler as it stands on
2026-12-09, before 0.1.0.

A repository of several packages and programs is one **workspace**
(Dnene124, built 2026-12-09). The design is `docs/workspaces.md`.

## The pieces

- **An application** is a program: a directory with a `geng.toml` that
  has an `[application]` table, and a `src/` directory with `Main.geng`. It
  has one `runtime` (`node`, `browser`, `os` or `beam`) and builds for that
  runtime's target.
- **A package** is a library: a `geng.toml` with a `[package]` table, its
  `exposed` modules, and a runtime that may be `any`, or several:
  `runtime = ["browser", "node"]`. Packages are
  identified by a URL path, such as `github.com/you/project-core`, and
  fetched from git.
- **The standard packages** (`core`, `node`, `browser`, `os`, `test`,
  `url` and the rest) come with the toolchain. A manifest never lists
  them: importing one of their modules is enough.
- **`[sources]`** points a package at a path or another git location
  instead of its published home. It is how one repository's applications
  use that repository's packages.
- **`geng.lock`** pins what an application resolved, and `.geng/` holds
  its build. Both sit beside the application's `geng.toml`, or at a
  workspace's root. Commit the lock, and ignore `.geng/`.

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

## Several packages in one repository: a workspace

A browser game with its logic in an `any` package, its browser code in a
`browser` package, and the game itself:

```
game-repo/
  geng.toml         [workspace]
  geng.lock         the one lock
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
    src/Main.geng
```

**The root manifest lists the members:**

```toml
[workspace]
members = ["core", "web", "game"]
geng = "0.6.0 <= v < 0.7.0"

[sources]   # only what lives outside the repository
"github.com/someone/i18n" = { path = "../i18n" }
```

A member is a directory below the root with a manifest of its own. A
member's `[sources]` still apply to it, and override the workspace's.

**A member names another as `"workspace"`, and leaves out `geng`.** The
workspace supplies the path of each package member, and its `geng` range.
A member is always the copy in its directory, so it needs no version range:

```toml
[application]
runtime = "browser"

[dependencies]
"github.com/you/game-repo/core" = "workspace"
"github.com/you/game-repo/web" = "workspace"
```

**A package needs no `version` until it is published** (Dnene145). One
without a version builds as 0.0.0, and `geng package validate` refuses it,
as it refuses `"workspace"` dependencies: someone who depends on a
published package has no workspace, so it names ranges. A version range
for a member still works, when a member is published and you want the
range checked.

**Every member builds with the same versions.** The whole workspace is
resolved as one: every member's dependencies, and each package's test
dependencies. The choice goes in the one `geng.lock` at the root, which is
the same whichever member you build. So if `core` asks for a library at
1.0 or later and `web` asks for 1.2 or later, `game` gets 1.2 even through
`core`. A member's build uses only what it reaches: a browser package that
`web` needs never lands in a node member's build.

**Commands run in a member, or from the root:**

| where | what |
|---|---|
| in a member's directory | `geng make`, `run`, `test`, `checks` and `fmt` act on that member |
| anywhere in the workspace, with `--member=game` | the command acts on `game` |
| at the root: `geng test`, `geng report proofs`, `geng fmt` | every member in turn, each under a line `-- core`, failing if any fails; a member with no tests says `no tests` |
| at the root: `geng make` or `geng run` | asks you to name a member |

Builds keep their cache under the root's `.geng/members/`. `geng run`'s
program and a package's generated test runner are still written in the
member's own `.geng/`.

**A package's tests are in the package** (Dnene123, built 2026-12-09).
`geng test` in `core/` builds the modules in `core/tests/` against
`core`'s exposed modules. A test dependency goes in the package's
manifest:

```toml
[test-dependencies]
"github.com/someone/fixtures" = "1.0.0 <= v < 2.0.0"

[test]
runtimes = ["node", "os"]
```

A package is tested on its own runtime. A package of runtime `any` is
tested on node, or on each runtime `[test] runtimes` names, one after
another.

**Your packages' errors are shown as your own** (Dnene126, built
2026-12-09). A workspace's members, and any package taken from a path in
the same repository, are your code: a module of one that does not compile
prints its errors in full, under the file's path, and a refinement it
fails does not say "its author can fix it". A package in a repository of
its own, even one checked out inside yours, is still someone else's: its
errors name the package and module rather than a file of yours, and are
followed by a report that names the package and its version.
`geng report proofs` draws the same line.

**Paths are relative.** Write `path = "../i18n"`, not an absolute path.
Then the repository builds wherever it is checked out.

**A published member stands alone.** Someone who depends on
`github.com/you/game-repo/core` fetches the repository, and `core` takes
its `geng` from the root manifest there. The workspace's `[sources]` and
lock are ignored, as any dependency's are, so that build chooses its own
versions. Publishing a package from a directory of a repository is not
finished yet: `geng package validate` and `bump` look for a tag `v0.1.0`
where such a package's tag is `core/v0.1.0`.

## Without a workspace

A repository with no root manifest still works, as it did before
workspaces. Each application then lists every package it reaches, with a
path, since a package's own `[sources]` is not read when it is a
dependency. Each application has its own lock and `.geng/`, so a package
shared by three applications is resolved three times, and may come out at
three versions. A workspace is that layout with a root manifest added and
the path lines deleted.
