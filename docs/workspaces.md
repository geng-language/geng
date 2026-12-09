# Workspaces: one project of several packages

Status: **survey, 2026-12-07 on nene; decided the same day (§WK6, Dnene123–Dnene126). Dnene126, Dnene123 and Dnene124 built 2026-12-09 (§WK7, §WK8, §WK10), item 13 as Dnene144 (§WK9), and Dnene145 the same day (§WK11).** Gilbert asked for it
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

## WK8 · A package's tests are in the package (Dnene123, built 2026-12-09)

`geng test` runs in a package. Its tests are the modules in `tests/`, beside
`src/`, that expose `suites`, as an application's are.

```toml
[test-dependencies]
"example.com/geng-test/helper" = "1.0.0 <= v < 2.0.0"

[test]
runtimes = ["node", "os"]
```

**What it builds.** For each runtime, an application (`Terminal.Test.testProject`):
- **source directory:** the package's `tests/`;
- **dependencies:** the package's, its `[test-dependencies]`, and the package
  itself by path, with the package's `[sources]`;
- **its `geng`:** the package's.

The tests see the package's exposed modules, as a package that depends on
it does. They do not see its internal ones: the self-dependency keeps the
tests to the API, and it is what `vt/tests` and `core/tests` did as projects
of their own, so moving them in changes no import. A test dependency is
refused when `[dependencies]` lists it too. The package's own build never
sees one: `import` of it from `src/` is a missing module.

**Runtimes.** A package's own runtime, or for `any` each one `[test]
runtimes` names, or `node`. Each is built and run in turn. When there are
several, each run is under a line `-- tests on <runtime>`. The command fails
if any run fails. Refused, each with a report:
- a runtime with no runner (`browser`, and every runtime but `node`, `beam`
  and `os`): `NO TEST RUNNER`;
- a runtime other than its own, for a package that is not `any`:
  `A RUNTIME THE PACKAGE CANNOT RUN ON`;
- a runtime named twice: the manifest's error.

**Where it is built.** Each runtime's build resolves at
`.geng/test/<runtime>/`: its `geng.lock` is there, so the package's own
lock is untouched. It is then handed to the binary with the package's
directory as its project, so its errors name `tests/Foo.geng`, as the
binary writes every path relative to the project. Its cache is
`.geng/test/<runtime>/.geng/`, so the package's own build and each runtime's
do not overwrite each other's module list. The resolution carries it as
`cachePath`, and the binary is told it in `GENG_PROJECT_CACHE`
(`Directories.projectCache`), a hand-off variable. `geng run`'s
`ByPlatform` runner now takes the build's outline. It used to read the
manifest beside the output, and a package's tests have none.

The package is reached by a path in its own repository, so it is the tests'
own code (§WK7), and its errors print in full.

**Measured,** in a scratch package of runtime `any`, beside a package `lib`
from another repository:

| what | what `geng test` did |
|---|---|
| a passing test, no `[test]` | one run on node, no heading, exit 0 |
| `runtimes = ["node", "os"]` | two runs under their headings, exit 0; caches `.geng/test/node/.geng/<key>` and `.geng/test/os/.geng/<key>` |
| `runtimes = ["node", "beam"]` | both run, exit 0 |
| a failing test | exit 1 |
| a type error in `tests/PkgtTest.geng` | `TYPE MISMATCH` at `tests/PkgtTest.geng` |
| `lib` as a test dependency | the tests import it; `import Lib` in `src/` is `MODULE NOT FOUND` |
| the package's `geng.lock` | unchanged by the tests' builds |

**Held by** the suites gate's `geng-test-package`
(`harness/geng-test/package`): a package with a test dependency beside it,
tested on node and os, 2 tests each, with both headings written. Compiler
`be7f4bd1`, compiler-node `59f0e50`.

## WK9 · A package not to be published says `UNLICENSED` (Dnene144, 2026-12-09)

ohnotype's wishlist item 13: its packages are not published, and its
manifests still had to name an OSI license. Gilbert's decision (12-09): the
`license` key stays required, since "everyone will forget", and a sentinel
says a package is not to be published. The sentinel is `UNLICENSED`, npm's
word for the same thing.

- **A build takes it.** `Compiler.License` accepts it beside the OSI
  identifiers, and so does the binary's `Gren.Licenses`, which decodes the
  manifest too. A license neither is now refused as "not an OSI approved SPDX
  license identifier, or UNLICENSED".
- **`geng package validate` refuses it** before anything is fetched, with
  `NOT TO BE PUBLISHED`. That says to name the license the package is
  published under and to put its text in `LICENSE`.
  `License.isPublishable` is the test.

Measured in the same scratch package: `geng make` and `geng test` build it,
and `validate` answers `NOT TO BE PUBLISHED`. The fixture of §WK8 is
`UNLICENSED`, so the suites gate builds one every run. `Compiler.License`'s
summary in the docs gate's `doc/index` case now names it. Compiler
`be7f4bd1`, compiler-common `9a8ff36`.

**One more gate change:** the oracle gate solves the refinement gate's
package cases again, and leaves out one whose package does not compile.
`package/does-not-compile` (§WK7) asks the solver nothing.

## WK10 · A workspace (Dnene124, built 2026-12-09)

A `geng.toml` with a `[workspace]` table, and no table but `[sources]`
beside it:

```toml
[workspace]
members = ["core", "extra", "game"]
geng = "0.6.0 <= v < 0.7.0"

[sources]
"git.test/" = "{GIT}"
```

**The manifest** (`Compiler.Outline`). `members` are directories below the
root: an absolute one, one with `..`, `.` and a member listed twice are
refused. `geng` is required. Read as anything else, a workspace's manifest
says so: "this is a workspace's manifest, which lists its members and
builds none of its own". A member reads with `readFromPathIn`, which takes
the workspace's `geng` when the member names none. A manifest that names
no `geng` and is not a member says that is the rule: "a workspace above
this one that does not list it in members does not count".

**Finding it** (`Terminal.Workspace.find`). From the project's directory,
the toolchain walks up to the nearest `geng.toml` with a `[workspace]`
table. The project is a member if that table lists it. If not, it is a
project on its own; a further workspace above is not asked. A project
inside a member's `.geng/` is the member's, which is how a package's test
projects (§WK8) are its own.

**One graph, whichever member is built.** Every build in a workspace adds
the same requirements to its own (`Workspace.requirements`):
- each package member at its exact version, so that it is loaded and asks
  for its dependencies as it would as anyone's dependency;
- each package member's test dependencies;
- each application member's dependencies.

Where two ask for one package, the higher lower bound is kept
(`Workspace.require`), since MVS would choose it. The first version of
this did not add the package members themselves. It resolved the same
*versions* from every member, but a member's own requirements were only
asked when someone else loaded it. Building `core` itself then never read
base 1.0.0, and its `geng.lock` had no `[[read]]` entry that `game`'s
build wrote. The resolve case below caught that.

**What a build takes** (`PackageInstall.reachable`). Everything selected
goes in the lock. The build takes what its own dependencies reach through
the chosen versions, so a package only another member reaches, a browser
one in a node member, is not built and its runtime is not checked. The
compiler and runtime checks look only at what is reached.

**The lock.** One `geng.lock` at the root (`Workspace.lockFile`), written
from any member. It lists no member: each member is always the one at its
path, and listing them would make the lock depend on which was built. A
path in `[sources]` is written relative to the root, where the lock is.

**Sources.** A member's are the workspace's, with each path made absolute
from the root, plus a path for each package member
(`Workspace.sourcesFor`). The member's own `[sources]`, then the user's
`config.toml`, then the workspace's: the first to name a package wins.

**The cache** is `.geng/members/<member>/` at the root, as the resolution's
`cachePath` (§WK8's `GENG_PROJECT_CACHE`). A package's tests use
`<member>-test-<runtime>`. Each holds only that build's own modules and its
`d.dat`. Not moved: `geng run`'s program (`<member>/.geng/app`) and a
package's generated test runner (`<member>/.geng/test/<runtime>/`), which
are outputs rather than cache.

**Commands** (`Main.parseUserArgs`). The toolchain runs itself again with
the member's directory as the working directory, so a command means the
same from the root as in the member:

| where | what |
|---|---|
| `--member=<dir>`, from the root or any member | the command, in that member |
| at the root, `test`, `checks`, `fmt` with no paths | every member in turn, under `-- <dir>`, exit 1 if any failed |
| at the root, `make`, `run`, `profile`, `repl`, `release` and the package-editing commands | refused, naming the members |

`--member` and not §WK3.2's `-p`: `--package` is already `run`'s and
`profile`'s flag for a package's module, and the command-line parser has
no short flags. In a run over every member, `GENG_EVERY_MEMBER=1` makes a
member with no tests print `no tests` and pass. Outside one, a package with
no `tests/` is `NO TESTS`, where it was a directory that could not be read.
`checks` over every member gives an application `Main` when no module is
named, since `checks` in an application needs one.

**Found on the way,** each fixed:
- **`geng fmt` in a package skipped `tests/`** (§WK8). It formats them now.
- **A published member** is read with `Package.loadFromPathIn`, so it
  takes `geng` from the root manifest of its repository's checkout.

**Measured,** in a scratch workspace like ohnotype's. Its members were
`core` (`any`, base `1.0.0 <=`, a test dependency on `helper`), `extra`
(`any`, base `1.2.0 <=`), `game` (a node application on `core`) and
`helper`. base was a local repository tagged v1.0.0 (`size = 10`) and
v1.2.0 (`size = 12`):

| what | result |
|---|---|
| `geng test` in `core` | lib 1.2.0, which only `extra` asks for: `Core.score 2` is 14 |
| `geng run Main` in `game` | 14 |
| `geng test` at the root | `core` 2 passed; `extra`, `game`, `helper` `no tests`; exit 0; a failing test makes it exit 1 |
| `geng checks` / `geng fmt --check` at the root | every member, exit 0; an unformatted `core/tests/CoreTest.geng` fails it |
| `--member=game` from the root and from `core` | 14 |
| an application outside, `core` by path | `core` takes the workspace's `geng`; its own lock chooses lib 1.0.0, prints 12 |
| the same, `core` fetched by its tag `core/v0.1.0` | the same: 12 |
| `geng package validate` in `core` | stops at fetching versions: it asks the identifier's own remote and reads no `[sources]`, and looks for `v0.1.0`, not `core/v0.1.0`. A gap of K2's packages in a directory, older than workspaces: register |

**Held by** the resolve gate's `workspace` case. It builds `game`, then
`core`, and checks the lock is the same byte for byte each time, with
base 1.2.0 chosen and 1.0.0 read. It also checks that `game` gets no lock
of its own, that `make` at the root asks for a member, that
`--member=game` builds and `--member=nope` names the members, and that a
member taken out of `members` is told why its missing `geng` matters. The
gate's `geng` steps now take `"in"`, a directory below `app/`, and `{GIT}`
is replaced in every manifest there. Compiler `974fbbfd`, compiler-node
`0b81d4a`.

## WK11 · A member needs no version, and names another with none (Dnene145, 2026-12-09)

**Why.** After §WK10, Gilbert asked why packages in a repository's
subdirectories have version numbers at all, and how Go and Rust handle it.
K2 gave every package its own version, tagged `<dir>/v<version>`, after
Go's multi-module repositories. In a workspace like ohnotype's, nothing is
published. Yet every package member had to name a `version`, and every
member that used it a range such as `"0.1.0 <= v < 0.2.0"`, which can
only ever match the one copy in the directory.

The others:
- **Go:** a sibling module still has a version in `go.mod`'s `require`,
  and `go.work` swaps in the directory, so Go keeps the ceremony.
- **Cargo:** since 1.75 `version` is optional, and a crate without one is
  0.0.0 and cannot be published. A path dependency needs no version unless
  the crate is published.

Gilbert's decision (12-09): take Cargo's answer, after the §WK10 commit.

**What was built:**
- **`version` is optional in `[package]`.** A package without one is
  0.0.0 (`PkgOutline.versioned` is false). `geng package validate` and
  `bump` refuse it with `NOT TO BE PUBLISHED`, as `UNLICENSED` is refused
  (§WK9). A workspace still requires each package member at its exact
  version, 0.0.0 included, which is the member at its path.
- **A dependency written `"workspace"`** names another member, in
  `[dependencies]` or `[test-dependencies]`:

  ```toml
  [dependencies]
  "github.com/you/game/core" = "workspace"
  ```

  It is read as a range every version is in, since the member always comes
  from its directory, and its name is kept in the outline's
  `fromWorkspace`. Refused, each with its own message:
  - outside a workspace, at the manifest: "this manifest is not a member
    of one";
  - when no package member has that name, by the workspace
    (`Workspace.membersNamed`), which lists the package members;
  - when publishing: `geng package validate` says `A DEPENDENCY ON A
    WORKSPACE MEMBER`, since someone who depends on the published package
    has no workspace.
- **`geng init`**, the one command that writes a whole manifest, writes
  no `version` for an unversioned package and `"workspace"` back as
  written. Every other edit goes through `Toml.Edit` and keeps what is
  there.

The binary never reads `version` from `geng.toml`: it is handed JSON, in
which an unversioned package is 0.0.0. So nothing changed on the Haskell
side.

**Measured,** in §WK10's scratch workspace with `core`, `extra` and
`helper` unversioned, `game` naming `core` as `"workspace"`, and `core`
naming its test dependency `helper` the same way:
- `geng test` at the root passes, and `game` prints 14 as before;
- the lock lists lib alone, as before;
- each refusal above gives its message.

**Held by** the resolve gate's `workspace-unversioned` case, which is
§WK10's case with `core` and `extra` unversioned and `game` naming `core`
as `"workspace"`. Its lock is byte for byte the ranged case's. It also
checks `validate`'s `NOT TO BE PUBLISHED`, a `"workspace"` dependency
that names no member, and one in a member taken out of `members`. Compiler
`208a4d5b`, compiler-node `92d5aa1`.

**Found converting ohnotype,** the same day, and fixed: a package member
that names another as `"workspace"` (`web`, which names `core`) broke the
build of anything that depends on it. The binary got its outline with the
range `0.0.0 <= v` and refused it, since it reads a package's ranges with
both bounds. Neither test had a package member using another (compiler `9e14370f`,
compiler-node `dc28ef7`). Now
`Compiler.Backend.depsToJson` hands each dependency's outline the build's
chosen versions, and `Outline.toJson` writes a `"workspace"` dependency as
exactly the version chosen. `workspace-unversioned` now has `extra` name
`core` as `"workspace"` and `game` use both. Run against the compiler
before the fix, its first step fails with the binary's `DecodeProblem`.

**ohnotype as a workspace** (its `a986a16`): a root `geng.toml` with
`members = ["core", "web", "game"]` and the one `[sources]` line for
gren-i18next. Its manifests lost:
- 3 `geng` fields and 2 `version`s;
- 3 path lines naming a member, and every range between members;
- `core/tests/geng.toml` and 2 of its 3 locks.

`core/tests/src/Test/` moved to `core/tests/Test/`. The books module the
tests read is generated into `core/tests/BookFiles.geng`, since a
package's tests have one source directory. `make test` runs `geng test` at
the root. Measured against the tree before:

| what | before | after |
|---|---|---|
| `make test` | 206 passed | `-- core` 206 passed; `web` and `game` `no tests` |
| `make site`'s `game.js` | `ef5f38f0…` | the same bytes |
| `make checks` | 0 entries against the baseline | the same |
| locks | `core/`, `core/tests/`, `game/` | the root's, listing gren-i18next alone |

