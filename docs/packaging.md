# Packaging, namespaces and protobuf

Status: **decided.** This is the O8 deliverable from `docs/open-items.md`.

Governing decisions: **D7** (embedding), **D23** (Gren compatibility ends at the
fork), **D24** (the runtime hierarchy), **R4** (specialization at final link, so
the artifact carries Core), **F1** (the `target` axis is derived from `@extern`
attributes), `classes.md` §2.4 (the class set is part of the published
interface).

---

## K1 · Re-export — **DECIDED**

> **A module's `exposing` list may name imported values and types, not only
> locally defined ones.**

```gren
module Foo.Bar exposing (Baz, decoder, encoder)

import Foo.Bar.Baz exposing (Baz, decoder, encoder)
```

Re-exporting a type carries its constructors **if they were exposed to the
re-exporting module**. A module cannot re-export more than it can see, so the
abstraction boundary of the original module is preserved.

This is the smallest change that solves the problem: no new keyword, no new
declaration form, and nothing for the docs tool to learn beyond following one
more hop. It is useful well beyond generated code — any package can present a
curated top-level module over an internal tree, which Gren cannot do today.

Cost, accepted: "where is this defined" takes one more hop for readers and for
go-to-definition.

Rejected: a dedicated `reexport` declaration (easier to grep, but a second way
to say what `exposing` already says, and every tool must handle both); explicit
`type alias` re-binding with no language change (**does not work** — a
`type alias` does not carry constructors, so custom types cannot be re-exported
at all, which is most of what protobuf generates, and this is precisely the
elm-protobuf limitation SEED.md cites).

## K2 · Multiple packages per repository — **DECIDED: yes**

A package is a directory containing `geng.toml`. A repository may contain any
number of them, each versioned independently. A package identifier is
`owner/repo` plus a path.

Nothing forces this — a large `.proto` tree fits comfortably in one package with
hierarchical modules. It is decided **now because it is cheap now and expensive
later**: the identifier format appears in every dependency specification ever
written, and changing it after an ecosystem exists is not possible.

The immediate beneficiary is first-party: Geng will ship `core`, `browser`,
`node`, `os`, `beam`, `crypto`, `regex` and `stream` (`portable-core.md` P1–P2),
and versioning eight repositories in lockstep through every breaking change
during M1b is the kind of friction that makes people skip the breaking change.

Cost, accepted: package-manager complexity, and a longer package identifier
everywhere.

## K3 · `geng.toml` — **DECIDED**

```toml
[package]
name    = "geng-lang/core"
version = "0.1.0"
license = "BSD-3-Clause"

[platform]
runtime = "any"          # required; not derivable
# target = "any"         # optional; derived from @extern, verified if written

[modules]
exposed = ["Basics", "Array", "Dict", "..."]

[dependencies]
"geng-lang/json" = "1.0.0 <= v < 2.0.0"
```

**`runtime` is declared** because nothing in the source implies it: a package
that only *names* `Time.now` works on every executing runtime, and one that
wraps `epoll` does not, and no analysis distinguishes them. It takes a value
from D24's hierarchy — `any`, `browser`, `node`, `beam`, `os`, `linux`,
`darwin`, `windows`, `host` — and compatibility is "the build's runtime is at or
below the declared one."

**`target` is derived.** `ffi.md` F1 makes the set of `@extern` *languages*
across a package's modules determine its target constraint (`js` covers the
`js` and `wasm` targets, D77), precisely so the two cannot drift.
It may be declared anyway, purely so the package registry can index it without
building; a declaration that disagrees with the derived value is a compile
error, not a warning.

TOML rather than JSON, per SEED.md, which also makes `gilramir/gren-toml` the
first ported package.

## K4 · The compiled package artifact — **DECIDED**

A `.gengpkg` archive containing, per module:

| Content | Why |
|---|---|
| the interface: types, values, signatures with constraints | as today's `.gri` |
| **class sets per type** | `classes.md` §2.4 — downstream code needs it to know whether `Foo` can be a `Dict` key, and for an abstract type it is the only way to know |
| **instance declarations** | O9; instances travel with the type, not through `exposing` |
| **`@extern` declarations** | so an importer can check target compatibility without the implementation files |
| **both platform axes** | K3 |
| **serialized Core** | not optional — R4 makes specialization happen at final link, so Core *is* the artifact |
| source | for `geng docs`, the LSP, and error messages that quote a dependency |

**`geng diff` and `geng bump` must compare class sets.** `classes.md` §2.4 makes
the class set semver-relevant: adding a function field to a transparent record
removes `Eq` from it, which is a breaking change to every downstream
`Dict Foo v`. Gren has the machinery (`terminal/Package/Diff.hs`, `Bump.hs`) and
it has to be taught this.

## K5 · Protobuf — **DECIDED**

### One Geng module per `.proto` file

This is forced, not preferred. One module per *message* is the tidy-looking
option — no collisions, nested messages nesting as submodules — and it is
**broken**: proto messages routinely reference one another in both directions,
and Gren forbids circular module imports. One module per file matches protoc's
own structure exactly, since protoc already rejects import cycles between files.

### The mangling

| proto | Geng |
|---|---|
| file `foo/bar/baz.proto`, `package foo.bar` | module `Foo.Bar.Baz` |
| each path segment | `snake_case` → `PascalCase` |
| message `MyMsg` | `type alias MyMsg` (or `type` where a oneof requires it) in that module |
| nested message `MyMsg.Inner` | `MyMsg_Inner`, flattened — Geng has no nested type names |
| enum `MyEnum` | `type MyEnum` |
| enum value `MY_ENUM_FOO_BAR` | constructor `FooBar` — the conventional enum-name prefix is stripped, then `PascalCase` |
| field `my_field` | record field `myField` |
| any name colliding with a Geng keyword | trailing underscore |
| generated per message | `decoder`, `encoder`, `default` |

Sized integer types (`DESIGN.md` §3.1) remove the other half of the problem:
`int32`, `int64`, `uint32`, `uint64`, `fixed32`, `fixed64` stop needing library
emulation and become `Int`, `Int64`, `UInt32`, `UInt64` directly.

### Shipped as `geng protobuf` — **DECIDED**

Code generation is a compiler subcommand, not a separate tool or a `protoc`
plugin. SEED.md asks for Go-style batteries by name — test, coverage, profiling
— and this is the same argument: **the mangling above becomes part of the
language's specification rather than one tool's convention**, so every generated
codebase agrees and a second generator cannot drift. Core is protobuf's first
customer anyway (`core.md` C10).

Cost, accepted: the compiler acquires a `.proto` parser and a schema-evolution
surface to maintain forever.

Rejected: a separate first-party tool (mangling degrades from specification to
convention, and it is one more thing to install before generated code works); a
`protoc` plugin left to the ecosystem (SEED.md's stated reason for revisiting
namespacing *was* protobuf, and unowned the spec drifts from what any generator
emits).

## K7 · The package identifier — **DECIDED (D76)**

K2 decided multiple packages per repository *because* the identifier lands in
every dependency specification forever, and then did not write the identifier.
It is:

> **`owner/repo` for a package at the repository root; `owner/repo/path`
> for a package in a subdirectory, the path taken literally, forward slashes,
> no `.` or `..` segments, and no trailing slash.**

```toml
[dependencies]
"geng-lang/core"                  = "1.0.0 <= v < 2.0.0"   # repository root
"geng-lang/platforms/browser"     = "1.0.0 <= v < 2.0.0"   # platforms/browser/geng.toml
"gilramir/gren-toml"              = "2.0.0 <= v < 3.0.0"
```

The rules that follow from it:

- The `name` in a package's `geng.toml` **is** its identifier, path included,
  and the compiler checks it against the directory the manifest sits in when
  the package is built from a repository. A mismatch is an error, so the
  identifier cannot drift from the layout.
- A version tag on a multi-package repository is **`<path>/v<semver>`** —
  `platforms/browser/v1.2.0` — and plain `v<semver>` for a root package. That
  is what lets two packages in one repository version independently (K2)
  through the git tags Gren already uses for resolution.
- The identifier is case-sensitive and ASCII; owner and repo follow GitHub's
  rules, the path follows the filesystem's minus the two dot segments.
- The **module namespace is flat and separate** from the identifier: two
  packages may not both expose `Foo.Bar`, exactly as in Gren, and the path
  segment does not become a module prefix. Nesting is a repository layout
  choice, not a naming one.

Rejected: a registry-assigned short name (a registry is not decided, K8, and
an identifier that needs one to resolve cannot be used before it exists);
`owner/repo#path` or `owner/repo:path` (a second separator to escape in every
shell and every URL, for no gain over `/`); making the path a module prefix
(a package moving directories would rename every module in it).

## K8 · The application manifest and the lock file — **DECIDED (D76)**

K3 showed `geng.toml` for a package. An application is the same file with a
different top-level table, and the difference is what it *chooses* rather
than what it *declares*:

```toml
[application]
geng    = "0.1.0 <= v < 0.2.0"     # compiler version constraint, as gren.json's gren-version
target  = "js"                     # chosen: js | beam | native | wasm
runtime = "node"                   # chosen: a leaf or interior of D24's hierarchy

[dependencies]
"geng-lang/core"       = "1.0.0 <= v < 2.0.0"
"geng-lang/platforms/node" = "1.0.0 <= v < 2.0.0"
```

- A package *declares* the most general `runtime` it works on and *derives*
  its `target` (K3, F1). An application *chooses* both, and every dependency
  is checked against the choice: the build fails at resolution, naming the
  package, when the chosen runtime is not at or below the package's declared
  one, or when the chosen target is not in the package's extern-language set
  (`ffi.md` F1, as amended by D77).
- `geng build --target beam` overrides the manifest for the one build. The
  manifest holds the default, so `geng build` with no flags means something.
- **Dependencies are constraints in both kinds of manifest, and the resolved
  set lives in `geng.lock`**, generated, committed for applications and
  ignored for packages — Cargo's and npm's convention. Gren's `gren.json`
  instead has the application list *exact* versions for direct and indirect
  dependencies by hand; a generated lock file is the same information
  without the hand maintenance, and TOML makes it a natural second file
  rather than a second section.
- A `[package]` manifest carries `geng` too, as a constraint the resolver
  checks, so a package written for a later compiler is rejected with a
  message rather than a parse error.

**Not decided here, on purpose:** where packages come from. Gren resolves
through GitHub plus a package index repository, and nothing in K7 or K8
depends on which registry, mirror or vendoring scheme Geng ends up with. That
is a tooling decision with no D55 shape — it can change — and it is not
reopened.

## K6 · Corpus and follow-on obligations

- `corpus/accept/reexport` — a re-exported custom type is usable with its
  constructors downstream, and a re-export of something not exposed to the
  re-exporter is rejected.
- `corpus/accept/multi-package-repo` — two packages in one repository resolve
  and version independently.
- `corpus/reject/target-axis-drift` — a `geng.toml` declaring a `target` that
  disagrees with the module's `@extern` attributes fails to compile.
- `corpus/accept/proto-mutual-recursion` — two messages in one `.proto` file
  referencing each other generate one module and compile.
- `corpus/accept/proto-mangling` — one entry per K5 row.
- **`geng diff` teaching**: adding a function field to a transparent record is
  reported as a breaking change to its class set (`classes.md` §7).
- `corpus/reject/package-name-mismatch` — a `geng.toml` whose `name` path does
  not match its directory in the repository is rejected (K7).
- `corpus/accept/multi-package-tags` — two packages in one repository resolve
  to different versions through `<path>/v<semver>` tags (K7).
- `corpus/reject/application-target-mismatch` — an application choosing
  `target = "beam"` with a dependency whose only extern language is `js` fails
  at resolution, naming the package (K8, D77).
- `corpus/accept/lock-file-roundtrip` — `geng.lock` is regenerated identically
  from an unchanged manifest, and a constraint change regenerates it (K8).
