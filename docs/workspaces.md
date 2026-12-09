# Workspaces: one project of several packages

Status: **survey, 2026-12-07 on nene; decided the same day (§WK6, Dnene123–Dnene126). Dnene126 built 2026-12-09 (§WK7); Dnene123 and Dnene124 not yet.** Gilbert asked for it
after Oh No! Type! (`~/prj/ohnotype`), a browser game an LLM wrote in Geng,
came out as four `geng.toml` files. He asked whether that is the right
shape, given how Go and Rust do it. Its wishlist's items 8 and 9 are part of
the same question (§WK4). It comes before `releasing.md` step 1.6, which
rewrites every manifest's `geng` field, because a workspace changes how many
there are.

---

## WK1 · What the projects look like today

Counted on 2026-12-07 over each repository's `geng.toml` files, leaving out
build directories, `corpus/` and vendored trees:

| project | manifests | packages | applications | `geng.lock` files | `[sources]` paths | of them absolute | `source-directories` reaching up |
|---|---|---|---|---|---|---|---|
| puritty | 53 | 11 | 42 | 41 | 89 | 26 | 10 |
| ohnotype | 4 | 2 | 2 | 3 | 15 | 0 | 1 |
| Story Point Saloon | 4 | 1 | 3 | 3 | 4 | 1 | 0 |

Every one of the 61 manifests says `geng = "0.6.0 <= v < 0.7.0"`.

**Why there are so many.** Each is one of three kinds, and two rules make
the count:

1. **A package's tests are a project of their own.** `geng test` refuses a
   package: "A package's tests are a project of their own that depends on
   it" (`Terminal.Test`, §RL17). So `core/` has `core/tests/`, and
   puritty's `vt/` has `vt/tests/` and `vt/tests/native/`, one per runtime
   the tests run on.
2. **An application has one runtime and one target.** puritty's app is
   `app/linux/` and `app/windows/`. Its unit tests are `app/tests/` (node),
   `app/tests/native/` and `app/tests/windows/`. Each harness tool and
   probe is an application too, 30 of them.

A package is also where a runtime is checked. ohnotype's `core` is `any`,
so the game and its node tests can share it, and its `web` is `browser`,
because it holds JavaScript externs. That boundary is worth having.

**What the rules cost:**
- **Every application lists a path for each package it reaches.** A
  dependency's `[sources]` is never read (packaging.md K9). So the same
  block of paths is repeated: four of puritty's applications list 9 or
  10 paths each, nearly the same ones.
- **The paths go stale together.** 26 of puritty's paths are absolute
  paths into `/home/gram/prj/geng-lang`, and ohnotype's name the standard
  packages as `github.com/geng-language/node`, which this tree has refused
  since step 1.1. ohnotype was written against an older checkout.
- **Each application has its own lock and its own `.geng/`.** puritty
  resolves and builds its shared packages up to 41 times.
- **Code is shared without a package by reaching up.** puritty's tests
  build the app's own modules with `source-directories = ["src", "../src",
  "../../src", "../../linux/src"]`. That is Elm's habit, and it works, but
  nothing says which modules are shared, and a module can be compiled into
  two programs under two meanings of "here".
- **Step 1.6 will touch every manifest.** It rewrites the `geng` field in
  61 files across the three projects, and puritty's identifiers in dozens
  of `[dependencies]` and `[sources]` lines.

## WK2 · How others do it

**Go.** One `go.mod` per module, and usually one module per repository. A
package is a directory with no manifest of its own. `internal/` makes a
package private to the module. Tests sit beside the code (`_test.go`), and
`go test ./...` runs them all. A platform's code is chosen per file by
build tags (`_linux.go`). One `go.sum`, one build cache. `go.work` (Go 1.18)
joins several modules for local work without editing their `go.mod`s, and
is not committed as a rule.

**Rust.** One `Cargo.toml` per crate, as Geng has one per package, but a
**workspace** joins them: a root `Cargo.toml` with `[workspace] members =
[...]`.
- One `Cargo.lock` and one `target/` for every member.
- `[workspace.package]` and `[workspace.dependencies]` hold the version,
  edition and dependency ranges once, and a member says `version.workspace
  = true`. `cargo publish` writes the values into the published manifest.
- Commands take `--workspace` or `-p <member>`, and run from any member's
  directory, finding the root by walking up past the member's manifest.
- Tests live in the crate, in a `#[cfg(test)]` module or `tests/`, with
  `[dev-dependencies]` that only tests see.

**Gleam,** the nearest language in kind (BEAM and JavaScript), has no
workspaces: one `gleam.toml` per package. But a package's `test/` directory
and `[dev-dependencies]` are part of it, and `gleam test` runs them.

**Elm and Gren** have neither. Elm's `elm.json` has `test-dependencies` and
a `tests/` directory. Gren dropped those, which is where `geng test`'s rule
comes from.

The common ground: **every one of them keeps a package's tests inside the
package**, and the two that have several packages per repository give them
one lock and one build directory.

## WK3 · The proposal

Two pieces, either useful alone.

### WK3.1 · A package's tests are in the package

- **Layout:** a package's `tests/` directory, beside `src/`, holds modules
  that expose `suites`, as an application's tests do today.
- **Dependencies:** `[test-dependencies]` in the package's manifest, which
  only `geng test` reads. A package that depends on this one never sees
  them.
- **Runtimes:** `geng test` builds the tests for the package's runtime.
  For `any`, it builds them for each runtime the package names under
  `[test] runtimes = ["node", "os"]`, or for node when it names none. That
  replaces puritty's three manifests for `vt/` with one line.
- **What it removes:** every `<package>/tests/geng.toml`. That is 6 of
  puritty's manifests (`vt`, `tmux`, `ssh` and `ssh-crypto`'s), 1 of
  ohnotype's and 1 of the Saloon's.

An application's own tests are already in the application, so nothing
changes for them, except that its `tests/` could hold the modules too.

### WK3.2 · A workspace

A root `geng.toml` with a `[workspace]` table and no `[application]` or
`[package]`:

```toml
[workspace]
members = ["core", "web", "game"]
geng = "0.1.0 <= v"

[sources]
"github.com/gilramir/gren-i18next" = { path = "../geng-lang/vendor/gilramir/gren-i18next" }
```

- **Members** are directories with a manifest of their own, `[package]` or
  `[application]`, as now. A member that depends on another names it in
  `[dependencies]`, and the workspace supplies the path, so no member lists
  one.
- **One `geng.lock` and one `.geng/`,** at the root, so a package shared by
  three applications is resolved once and built once.
- **`geng` and `[sources]` once.** A member may leave out `geng`, and then
  it takes the workspace's. The root's `[sources]` apply to every member,
  as an application's do today.
- **Commands** run from the root or any member's directory. The toolchain
  takes the nearest manifest and keeps walking up to a `[workspace]` that
  lists it. `geng make`, `run` and `test` act on the member you are in, or
  on a member named with `-p`. `geng test`, `checks` and `fmt` at the root
  act on every member.
- **Members are the project's own code** (§WK4).
- **Published packages stand alone.** A member fetched as someone else's
  dependency is read with its repository, so the root manifest is there.
  Its `geng` comes from the root, and the root's `[sources]` and lock are
  ignored, as a dependency's `[sources]` are today (K9).

What it changes for ohnotype: one root manifest and three members, with no
`[sources]` line naming a member, one lock instead of three, and `core/tests`
gone by §WK3.1. For puritty: 89 path lines become the few that point
outside the repository, the 41 locks become one, and the 53 `geng` fields
become one.

### WK3.3 · What it does not settle

- **puritty's two apps are one program on two platforms.** `app/linux/`
  and `app/windows/` differ in a source directory each. That is Go's build
  tags, or D519's manifest with several runtimes (planned for 0.2), and a
  workspace would only hold the two as members.
- **`source-directories` reaching up** still works, and a workspace does
  not forbid it. A rule against it would be its own decision.

## WK4 · Items 8 and 9: the project's own packages

ohnotype's wishlist found two places where a package taken by path from
the same repository is treated as someone else's:

- **Item 8:** a module of it that does not parse is reported as "does not
  parse", with the error itself only under `GENG_DEP_ERRORS=1`
  (`m2-beam-toptier.md` §TT37). This survey's own work hit it: a mistake
  in `packages/refine` read "its module Geng.Refine.Check.Goals does not
  parse" until the variable was set.
- **Item 9:** an unproved refinement in it ends with "a dependency, and this
  project cannot fix it. Its author can" (`Terminal.Refine.dependencyLine`).

`geng checks` already draws the line: "your own code: the application, and
each package your `geng.toml` takes from a path inside the same
repository" (`geng help checks`). The proposal is that `geng make` draws the
same line, and that a workspace's members are on the own side by
definition:
- **For item 8,** a dependency on the own side prints its errors in full,
  as the application's do.
- **For item 9,** its refinement errors read as the application's.

This is independent of §WK3.2 and could go first, using `checks`' rule as
it stands.

## WK5 · Questions for Gilbert

1. **Package tests (§WK3.1):** in the package, with `[test-dependencies]`
   and `[test] runtimes`? Leaning: yes. It is the piece every other
   language has.
2. **Workspaces (§WK3.2):** a root `[workspace]`, with members, one lock
   and one `.geng/`, and `geng` and `[sources]` written once? Leaning: yes.
3. **Before or after 0.1.0?** Leaning: before. Both change the manifest
   format, which 0.1.0 publishes. Step 1.6 rewrites every manifest anyway,
   and with a workspace it rewrites far fewer.
4. **Own code (§WK4):** `make` takes `checks`' rule for errors, and a
   workspace's members count as own? Leaning: yes, and first, since it is
   small.

## WK6 · Decided (2026-12-07)

Gilbert said yes to all four questions of §WK5, after a preview of what the
change does to ohnotype:

- **Dnene123 · A package's tests are in the package** (§WK3.1). They go in
  its `tests/` beside `src/`, with `[test-dependencies]` and `[test]
  runtimes`, and `geng test` runs in a package.
- **Dnene124 · A workspace** (§WK3.2). A root `geng.toml` with
  `[workspace] members`, one `geng.lock` and one `.geng/`, and `geng` and
  `[sources]` written once.
- **Dnene125 · Both come before 0.1.0.** They go after the rest of the
  ohnotype list and before `releasing.md` step 1.6, so step 1.6 rewrites
  the fewer manifests.
- **Dnene126 · `geng make` takes `checks`' rule for own code** (§WK4). A
  package taken from a path in the same repository, and every workspace
  member, prints its errors in full and its refinement errors as the
  application's. It is done first, since it needs neither of the others.

**The preview, for ohnotype:**
- **Manifests:** still four, a root and three members, since
  `core/tests/geng.toml` goes.
- **Shorter files:** about 10 `[sources]` lines in one place instead of 15
  in three, none of them naming a member. One lock instead of three.
- **Unchanged:** the `core`/`web` split, which is where the runtime
  boundary is checked.

The same day, ohnotype was brought up to this tree (its `3c622ca`). Its
manifests named the standard packages, and its tests ran on
`gren-unit-node`, which the standard `test` package replaced (Dnene111).

**A user guide** is begun beside this: `docs/user/repositories.md`. It says
how to arrange a repository today and marks what these decisions will
change.

## WK7 · Own packages' errors are shown in full (Dnene126, built 2026-12-09)

`geng make`, and every other command whose build the refinement checker
holds (`run`, `test`, `release`, a `beam` build), now draws `geng checks`'
line between the project's own code and someone else's. Wishlist items 8
and 9 are fixed.

**The rule.** A dependency is the project's own when it was taken from a
path (`[sources]`'s `path`), and its nearest directory with a `.git` is
the project's. With no `.git` above it, it is own when it lies under the
project's repository, or under the project when that has none.
`ownPackagesOf` (`src/Main.geng`) is the one place that decides it, and
`checks` calls it too.

The nearest-`.git` part is new; `checks` used a path prefix. Without it a
checkout nested in a repository is "own", which this tree's own layout
shows: `vendor/gren-lang/node` is under geng-lang's directory, and is
gren-lang's code. So is the refinement gate's package case, whose package
is a repository of its own beside the application.

**What changes for an own package:**
- **A module that does not compile or parse** prints its errors as the
  application's do, under the file's path from the project
  (`../lib/src/Lib.geng`), with no variable set. The front end names the
  own packages to the binary in `GENG_OWN_PACKAGES`, a line for each with
  the name, a tab and the directory. `Gren.Details.depErrorPath` reads it,
  before `GENG_DEP_ERRORS`. The `PROBLEM BUILDING DEPENDENCIES` report
  follows, and its reason says the errors are above.
- **A refinement or ownership error** reads as the application's: no
  "a dependency, and this project cannot fix it" line
  (`Terminal.Refine.withDependency`, with the checker's `Sources.own`).

**Measured,** in a scratch repository whose application takes `../lib` by
path:

| `lib` | before | after |
|---|---|---|
| a type error | "One of its modules does not compile. Set GENG_DEP_ERRORS=1…" | the `TYPE MISMATCH` report at `../lib/src/Lib.geng`, then the reason "…its errors are above" |
| a module that does not parse | "its module Lib does not parse" | `UNFINISHED PARENTHESES` at the file, then "…and the error is above" |
| an unproved refinement | the error, then "This is in github.com/example/lib 1.0.0, a dependency…" | the error alone |
| the same, `lib` in a `git init`ed directory of its own | the same | unchanged: the dependency line, and a type error asks for `GENG_DEP_ERRORS` |

`GENG_OWN_PACKAGES` is one of the hand-off variables. One inherited from the
environment is handed to the binary empty, as the refinement checker's are.

**Held by** the refinement gate's package cases, which have a fourth row:
the application inside the package's repository, run without
`GENG_DEP_ERRORS`. `package/does-not-compile` is new: its type error is
shown there under `../src/Refined.geng`. `reject/capability-in-a-dependency`'s
package is in geng-lang's repository, as the corpus's projects are, so its
error is now headed by the file's path. Compiler `955b438b`.
