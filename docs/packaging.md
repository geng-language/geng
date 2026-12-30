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
number of them, each versioned independently. A package identifier is the
repository's URL path plus the path within it (K7, as amended by D78).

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
name    = "github.com/geng-language/platforms/browser"   # the full identifier, host included (K7)
version = "0.1.0"
license = "BSD-3-Clause"

[platform]
runtime = "any"          # required; not derivable
# target = "any"         # derived from @extern, verified if written; required
                         # when the externs serve less than the runtime (Dgmk48)

[modules]
exposed = ["Basics", "Array", "Dict", "..."]

[dependencies]
"gitlab.com/acme/tooling/argparse" = "1.0.0 <= v < 2.0.0"
# `core` is implied and never listed (K7)
```

`exposed` names the package's own modules. One that is a dependency's is
refused, since nothing could import it from this package (Dnene219,
`m4-self-host.md` §SH64).

**`runtime` is declared** because nothing in the source implies it: a package
that only *names* `Time.now` works on every executing runtime, and one that
wraps `epoll` does not, and no analysis distinguishes them. It takes a value
from D24's hierarchy — `any`, `browser`, `node`, `beam`, `os`, `linux`,
`darwin`, `windows`, `jvm`, `jdk`, `android`, `host` — and compatibility is "the build's runtime is at or
below the declared one."

**`target` is derived.** `ffi.md` F1 makes the set of `@extern` *languages*
across a package's modules determine its target constraint (`js` covers the
`js` and `wasm` targets, D77), precisely so the two cannot drift.
It may be declared anyway, purely so the package registry can index it without
building; a declaration that disagrees with the derived value is a compile
error, not a warning.

*Since 2026-12-09 (ohnotype's wishlist item 7): the two target reports, TARGET
DOES NOT MATCH THE EXTERNS and TARGET NOT DECLARED, say why wasm is there when
JavaScript externs derive it. A WebAssembly build reaches its host through a
JavaScript import object, and the `src/Ext/*.js` files are that object (D77).
A browser package with only `js` rows that wrote `target = ["js"]` was told
its externs "serve js and wasm" and nothing more. The rule is unchanged.
`reject/target-js-only` holds the report for exactly that package, and
`reject/target-axis-drift` and `docs/reject/target-not-declared` gained the
sentence.*

TOML rather than JSON, per SEED.md, which also makes `gilramir/gren-toml` the
first ported package.

*As built 2026-09-17 (`m1b-manifest.md` §MF8, D308): as above, with `summary`
optional, `[modules] exposed` an array or a `[modules.exposed]` table of arrays,
and any key a table does not have refused by name. A package's `runtime` may be
an array of two or more, none above another, `["jdk", "os"]`, since 2026-12-29
(Dnene264, `m6-availability.md` §AV8). `runtime` accepts D24's names
and the compiler builds for `any`, `browser` and `node`; `target` is read and
checked against the externs in 5d.*

*5d built 2026-09-17 (`m1b-manifest.md` §MF9, D318–D322). A package's `target`
is `"any"` or an array of targets equal to what its externs serve, so a package
of `js` externs writes `["js", "wasm"]` (D318); the example's single string is
refused. A package may declare any of D24's runtimes and an application one the
compiler builds for (D319). The backend derives each module's targets from its
Core, checks a package's declaration whenever its Core is in hand (D321), and
checks an application's `target`, `js` unless written, against every module the
build is made of before any backend runs (D320).*

*Dnene262 and Dnene263, built 2026-12-29 (`m6-availability.md`). `target` is what
every unmarked export serves, counting what it calls in other packages, and an
export that works on fewer says so with `@targets(…)`. An application is checked
against what its `main` reaches, not against whole modules.*

*Dgmk48, built 2026-12-04 (`geng-doc.md` §DC14). A package that declares no
`target` is held to what its runtime implies: `any` every target, `browser`
and `node` `js` and `wasm`, `beam` `beam`, and `os`, the systems under it and
`host` `native`. A package whose externs serve less is refused (`TARGET NOT
DECLARED`) until it writes `target`, so a manifest that says `runtime = "any"`
is not read as portable when only JavaScript can build it. `crypto` and
`stream` were the two in the standard library, and declare `["js", "wasm"]`.*

*2026-12-29 (Dnene253, `m6-jvm.md` §JV20). `any` includes `jvm`, so a package at
runtime `any` with externs and no `java` row lists its targets.*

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
| source | for `geng package docs`, the LSP, and error messages that quote a dependency |

**`geng diff` and `geng bump` must compare class sets.** `classes.md` §2.4 makes
the class set semver-relevant: adding a function field to a transparent record
removes `Eq` from it, which is a breaking change to every downstream
`Dict Foo v`. Gren has the machinery (`terminal/Package/Diff.hs`, `Bump.hs`) and
it has to be taught this. *It was on 2026-12-25 (Dnene221,
`m4-self-host.md` §SH69); 0.1.0 does not compare them.*

## K5 · Protobuf — **DECIDED**

### One Geng module per `.proto` file

This is forced, not preferred. One module per *message* is the tidy-looking
option — no collisions, nested messages nesting as submodules — and it is
**broken**: proto messages routinely reference one another in both directions,
and Gren forbids circular module imports. One module per file matches protoc's
own structure exactly, since protoc already rejects import cycles between files.

### The mangling

*Completed 2026-09-13 as D180–D182 (`m1b-protobuf.md` §Q12), from §Q3's list of
what the first table left out. `corpus/accept/protobuf-messages` held a module
written by hand to these rows, compiled and run on every `geng-*` target, until
the generator wrote it. Since 2026-09-14 (§Q18) `geng protobuf` writes it, and
`harness/proto.py` compares the two. Its layout is `geng fmt`'s (D189).*

**Names** (D176, D182):

| proto | Geng |
|---|---|
| file `foo/bar_baz.proto` | module `Foo.BarBaz`: the file's path below its import root, each segment `PascalCase`. `package` does not take part; it scopes proto names, and several files share one |
| message `MyMsg` | `type MyMsg = MyMsg { … }` — always a `type`, never an alias (D180) |
| nested message `MyMsg.Inner` | `MyMsg_Inner`, flattened — Geng has no nested type names |
| any type name — message, enum, `oneof` | each `_`-separated part's first letter capitalized and the rest kept, so `HTTPRequest` stays and `my_msg` is `MyMsg`. An underscore in a Geng type name therefore only ever means nesting |
| enum `MyEnum` | `type MyEnum` |
| enum value `MY_ENUM_FOO_BAR` | constructor `MyEnumFooBar` — each part lower-cased then capitalized, prefix kept (D176) |
| nested enum value `MyMsg.MY_ENUM_FOO` | `MyMsg_MyEnumFoo` |
| an enum value the schema does not name | `MyEnum_Unrecognized Int` (D176) |
| `oneof body` in `MyMsg` | field `body : Maybe MyMsg_Body`, and `type MyMsg_Body` with one constructor per member |
| `oneof` member `label` in `MyMsg` | constructor `MyMsg_Label` |
| field `my_field` | record field `myField`: protoc's JSON name with its first letter lower-cased |
| a field name that is one of Geng's 14 reserved words | trailing underscore: `type_` |
| the preserved unknown fields (D177) | record field `unknown_fields : Array Protobuf.Unknown.Field` in every message. An underscore in the middle is what no field name mangles to |
| generated per message | `decodeMyMsg`, `encodeMyMsg`, `defaultMyMsg` |
| generated per enum | `decodeMyEnum`, `encodeMyEnum` |
| an `import "a/b.proto"` | `import A.B`. protoc forbids cycles between files, so this is always a legal Geng import. *Not in M1b: the parser refuses `import` (D186, `m1b-protobuf.md` §Q10)* |

**Types** (D180, D181):

| proto3 | Geng |
|---|---|
| `double` / `float` | `Float` / `Float32` (D2) |
| `int32`, `sint32`, `sfixed32` | `Int` |
| `int64`, `sint64`, `sfixed64` | `Int64` |
| `uint32`, `fixed32` | `UInt32` |
| `uint64`, `fixed64` | `UInt64` |
| `bool` / `string` / `bytes` | `Bool` / `String` / `Bytes`. A `string` that is not UTF-8 fails the decode, as proto3 requires |
| an enum | its `type` |
| a singular scalar, implicit presence | the type; absent on the wire means the default |
| an `optional` scalar | `Maybe a` |
| a singular message field | `Maybe MyMsg` — a message field always has presence |
| `repeated a` | `Array a` |
| `map<K, V>` | `Dict K V`. Every key type proto allows has `Ord` |

**What generated code writes** (D181):

- A field with implicit presence is left out when it holds its default, and for
  `float` and `double` the default is the zero **bits**: `-0.0` is written.
  Measured, both implementations writing it: Python's `upb` 7.36.1 and Go's
  `google.golang.org/protobuf` 1.36.12 (`scripts/protobuf-survey/upb/negzero.py`,
  `scripts/protobuf-survey/go-defaults`).
- A map entry writes its key and its value even when either is a default, and
  entries go in key order. Both implementations write the defaults, measured by
  the same two programs; the order is `Dict`'s and makes the bytes a function
  of the value.
- Repeated numbers, booleans and enums are packed.

**Rules that are not a row:**

- **A message is a `type` because nothing else works.** A record alias cannot be
  part of a cycle, even through `Maybe` or `Array` — measured on the fork, `ALIAS
  PROBLEM` — and messages refer to each other. A cycle-dependent choice would make
  adding one field turn another message from an alias into a `type`, which is
  D176's objection to stripping enum prefixes only when nothing collides. And an
  alias inside `Array` would not have `Eq`, `Ord` or `Inspect` at all, because a
  record in argument position does not derive (`m1b-classes.md` §G37.4).
- **Generated code writes every imported name qualified** — `Basics.Int`,
  `Maybe.Just`, `Dict.Dict`. A local declaration shadows a default import without
  complaint, measured: a module may declare `type alias String` or a constructor
  `Just`, and a message may be called `String`. A sized type is qualified by the module
  that defines it, which is `Basics`: `Basics.Float32`, `Basics.UInt64`. The
  modules `Float32`, `Int64`, `UInt32` and `UInt64` hold only functions, and
  `Float32.Float32` does not compile (`m1b-protobuf.md` §Q14.4).
- **A collision after mangling is refused by `geng protobuf`, naming both proto
  declarations.** It is never resolved by renaming, for D176's reason. Proto
  names are case-sensitive and these rules fold case, so `foo_bar` beside
  `fooBar`, or a nested enum value `LIT` beside a `oneof` member `lit`, collide.
  A schema following the style guide does not.
- **Well-known types are not shipped** with M1b's generator.
  `google/protobuf/timestamp.proto` and the rest are ordinary files, and an
  import of one works when the file is on the import path. That waits for
  `import` itself, which M1b refuses (D186).

*Surveyed 2026-09-13 (`m1b-protobuf.md` §Q3):* the enum-value row was wrong
as first written, and D176 replaced it. Protobuf does not scope enum values by
their enum, which is why its style guide requires the prefix and an
`_UNSPECIFIED` zero value. So two such enums in one file both strip to
`Unspecified`, and the fork refuses the module with a NAME CLASH. §Q3's second
collision, an enum value against a message's record constructor, **does not
exist**: a Gren record alias defines no constructor, measured in §Q12. The
first table's message row said `type alias`, which the recursion measurement
above rules out.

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

> **A package identifier is a URL path: the host, then the path to the
> package within the repository, forward slashes, no `.` or `..` segments, no
> scheme, no trailing slash.** Go's module path, taken as is.

```toml
[dependencies]
"github.com/geng-language/platforms/browser" = "1.0.0 <= v < 2.0.0"   # platforms/browser/geng.toml in that repo
"gitlab.com/acme/tooling/argparse"       = "2.0.0 <= v < 3.0.0"   # nested GitLab group
"git.corp.example/team/billing-proto"    = "0.4.0 <= v < 0.5.0"   # a company's own git server
"codeberg.org/someone/toml"              = "1.0.0 <= v < 2.0.0"
```

*Amended from the first draft, which wrote `owner/repo` and thereby baked
GitHub into every dependency specification forever — exactly the property
K2 was decided to avoid.* The first draft's `owner/repo` was Gren's model,
and Gren requires a package to be on GitHub and in a central index. Geng
does neither (K9): a package lives wherever a git server is, including
behind a firewall.

The rules that follow from it:

- **The first path element is a hostname**, recognised by containing a dot.
  An identifier whose first element has *no* dot is **toolchain-distributed**
  — Go's rule for distinguishing the standard library from modules — and
  there is exactly one such package: **`core`**. It ships with the compiler,
  versions with the compiler, and needs no host because `@prim` (C13) ties
  it to one compiler version anyway. Every other package, first-party
  included, is an ordinary hosted package: `github.com/geng-language/…` resolves
  exactly like `gitlab.com/acme/…`, which is D59's "no privileged packages"
  applied to distribution.
- The `name` in a package's `geng.toml` **is** its full identifier, host
  included, and the compiler checks the part after the repository root
  against the directory the manifest sits in. A mismatch is an error, so the
  identifier cannot drift from the layout.
- A version tag on a multi-package repository is **`<path>/v<semver>`** —
  `platforms/browser/v1.2.0` — and plain `v<semver>` for a root package. That
  is what lets two packages in one repository version independently (K2)
  through git tags alone, with no registry to hold the mapping.
- The identifier is case-sensitive and ASCII below the host; the host is
  case-insensitive as DNS is, and is stored lower-case.
- The **module namespace is flat and separate** from the identifier: two
  packages may not both expose `Foo.Bar`, exactly as in Gren, and neither the
  host nor the path becomes a module prefix. Nesting is a repository layout
  choice, not a naming one.
  *(Dnene143, 2026-12-09: two **standard** packages for different runtimes
  may expose the same module, as `node` and `browser` both expose
  `HttpClient`; no build can have both, so within a build the rule holds,
  and an import goes to the one the project's runtime can use; `browser.md`
  §BR18.4.)*
- **Moving hosts is a rename**, and a package that moves from
  `github.com/x/y` to `gitlab.com/x/y` is a new identifier. That is the cost
  Go pays too, and the `[sources]` override in K9 is the escape hatch for a
  mirror or a migration period.

*Amended by D289 (`m1b-manifest.md` §MF6), 2026-09-17: the first-party
prefix is `github.com/geng-language/`. The examples here and D59 had written
`github.com/geng-lang/`, which on GitHub is a user account belonging to someone
else.*

*Amended by Dnene106 (`releasing.md` §RL15), 2026-12-05: `core` is no longer
the only toolchain-distributed package. The standard library is every package
in the toolchain's `std/` directory, each with a bare name (`node`, `os`,
`toml`, `civil-time`), and none is ever listed in a manifest: a build includes
the standard packages its modules import. A bare name is lowercase letters,
digits and hyphens, and `app` and `kernel` are not names, since the backend
uses them. The rest of this section holds for every package not in `std/`.*

Rejected: `owner/repo` with GitHub implied (above); a registry-assigned short
name (needs the registry K9 refuses, and cannot be used before it exists);
`owner/repo#path` or `owner/repo:path` (a second separator to escape in every
shell and every URL, for no gain over `/`); making the path a module prefix
(a package moving directories would rename every module in it); an explicit
scheme in the identifier (`https://…` — how to *reach* a host is K9's
business and may differ per machine, while the identifier must not).

## K8 · The application manifest and the lock file — **DECIDED (D76)**

K3 showed `geng.toml` for a package. An application is the same file with a
different top-level table, and the difference is what it *chooses* rather
than what it *declares*:

```toml
[application]
geng    = "0.1.0 <= v"            # compilers it builds with; the upper bound is optional (releasing.md §RL13.2, Dnene89)
target  = "js"                     # chosen: js | beam | native | wasm
runtime = "node"                   # chosen: a leaf or interior of D24's hierarchy
allow-newer = ["gitlab.com/acme/tooling/argparse"]  # its geng upper bound is overruled (releasing.md §RL13.2, Dnene90)

[dependencies]
"github.com/geng-language/platforms/node" = "1.0.0 <= v < 2.0.0"
"gitlab.com/acme/tooling/argparse"    = "2.0.0 <= v < 3.0.0"
# `core` is never listed: it is toolchain-distributed and implied (K7)

[sources]                                   # optional; see K9
"git.corp.example/" = "ssh://git@git.corp.example/"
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

*As built 2026-09-17 (§MF8, D308, D311): an application also has an optional
`source-directories`, default `["src"]`. `geng.lock` holds `[[package]]` for
each package built and `[[read]]` for each version read and passed over, each
with its repository and commit or its path; it is written only when its text
changes, and a build with it and a warm cache runs no git.*

*Amended by D519 (`m3-native.md` §NA34), 2026-09-28: an application lists
the `runtimes` it can be built for rather than choosing one `target` and
`runtime`. `[runtime.R]` tables give each runtime its own source directories
and dependencies, one `geng.lock` resolves them all, and `--runtime`,
`GENG_RUNTIME` or a single listed runtime chooses the build. Not yet built.*

Where the packages in `[dependencies]` come from is K9.

## K9 · Where packages come from — **DECIDED (D78)**

> **There is no registry. A package is fetched from the git server its
> identifier names, over `https://` or `ssh://`, and the lock file pins the
> commit.** Go's model: `github.com`, `gitlab.com`, a Gitea behind a
> firewall, and a bare `git daemon` on a developer's machine are all the same
> thing to the resolver.

Gren requires a package to be hosted on GitHub *and* registered in a central
index before anyone can depend on it. Both requirements are refused here, and
the refusal is D55-shaped in the other direction: a language that starts with
a registry never loses it, because every identifier ends up assuming it.

### Resolution

Given an identifier `host/a/b/c` and a version constraint:

1. **Repository root.** The resolver needs to know where the repository ends
   and the in-repository path begins. In order:
   - a `[sources]` entry whose key is a prefix of the identifier (below)
     says so explicitly;
   - a path element ending in **`.git`** marks the root
     (`git.corp.example/team/pkg.git/sub` — Go's rule, and the one to use
     when a server is not on the list below);
   - for **well-known hosts** — `github.com`, `bitbucket.org`, `codeberg.org`,
     `gitea.com`, `opendev.org`, `git.sr.ht` (Dnene176; `sr.ht` until then)
     — the root is the first three elements; `gitlab.com` allows
     nested groups, so it falls through to probing;
   - otherwise the resolver **probes**: `git ls-remote` on `host/a`, then
     `host/a/b`, then `host/a/b/c`, shortest first, and the first that
     answers is the root. Probing happens once per identifier and the answer
     is recorded in `geng.lock`, so it is paid at `geng add`, not at every
     build.
2. **Transport.** `https://<root>` first, then `ssh://git@<host>/<root path>`
   if that fails. `[sources]` overrides both.
3. **Versions** are the repository's tags, `v<semver>` at the root or
   `<path>/v<semver>` for a sub-package (K7), listed with `git ls-remote
   --tags`. No tag, no version: an untagged commit can be depended on only
   through a `[sources]` pin, and the lock file records that it was.
4. **Pinning.** `geng.lock` stores, per package, the resolved version **and
   the commit hash it pointed at.** A tag that later moves is detected as a
   mismatch and refused rather than silently followed. This is what stands in
   for Go's checksum database: without a central party, the lock file is the
   only witness, so it witnesses the commit, not the tag.
5. **Fetch** is a shallow clone of the one tag into the user's package cache,
   keyed by identifier and commit.

### `[sources]`

An optional table in the application manifest (never honoured from a
dependency's manifest), mapping an identifier *prefix* to where to get it:

```toml
[sources]
"git.corp.example/"                    = "ssh://git@git.corp.example/"     # transport for a whole host
"github.com/geng-language/platforms"       = "https://mirror.corp.example/geng-platforms.git"   # a mirror; also names the root
"gitlab.com/acme/tooling/argparse"     = { path = "../argparse" }         # local checkout, Cargo's `path`
"codeberg.org/someone/toml"            = { git = "https://…/toml.git", rev = "3f2a…" }    # an untagged commit
```

The same table in `~/.config/geng/config.toml` applies to every build on the
machine, which is how a company points every developer at its mirror without
touching any manifest. It is Go's `GOPRIVATE` + `replace` and Cargo's
`[patch]` + `[source]` in one place.

*As built 2026-09-17 (`m1b-manifest.md` §MF8, D309, D310, D312, D313): the
order above, with `geng.lock`'s recorded root and any root that already answered
for a prefix consulted before probing. A version is only a `v<semver>` or
`<path>/v<semver>` tag, and a range's lower bound must be one (minimal version
selection, D299). A `[sources]` string under a key ending in `/` rewrites URLs
and leaves the root to be found; under any other key it names the root. A path
is relative to the file that says it, and the machine's table is
`$XDG_CONFIG_HOME/geng/config.toml`. The cache holds a checkout per repository
and commit, and `gren_packages/` bundles are gone. `harness/resolve.py` holds all
of it to `corpus/resolve/` against a local `git daemon`.*

### What a registry would have provided, and what replaces it

| registry job | replaced by |
|---|---|
| name → location | the identifier *is* the location (K7) |
| version list | git tags |
| integrity | commit hash in `geng.lock` |
| availability when the origin is down | a mirror via `[sources]`, or vendoring the cache |
| search and discovery | **a website**, if someone builds one — an index that *reads* git servers is a convenience, not infrastructure, and nothing in the toolchain depends on it existing |
| API-diff enforcement at publish (`gren publish` refuses a bad bump) | `geng bump` and `geng diff` run locally (K4), and CI runs them; the tag is the publish. Nothing can *prevent* a mis-tagged release, and that is accepted — Go accepts it too |

Cost, accepted: two things Gren's model gives cheaply. **Uniqueness by
construction** — two people cannot both claim `owner/pkg` on one registry,
but they can on two hosts; the host in the identifier is what keeps that from
being a collision. **A publishing gate** — the last row above. Neither is
worth a mandatory central party for a language whose stated use includes
packages that never leave a company's network.

Rejected: a central index as Gren has (refused above); a Go-style proxy and
checksum database as *required* infrastructure (the right thing at Go's scale,
and a `[sources]` mirror plus a commit-pinning lock file covers the
availability and integrity cases without a service to run — a proxy can be
added later as one more `[sources]` shape, additively); Go's HTTPS
`?go-get=1` meta-tag discovery (needs the host to serve HTML at the package
path, which a plain git server does not; the `.git` marker and probing cover
the same ground without it).

## K10 · Renaming the toolchain from `gren` to `geng` — **DECIDED (D174)**

Nothing had said when the fork stops calling itself Gren. On 2026-09-13 the
binary is `gren`, the manifest is `gren.json`, `core` is `gren-lang/core`, the
cache is `~/.cache/gren` under `GREN_HOME`, and source files end in `.gren`.
These are three changes with different costs and different prerequisites, so
they happen at three moments rather than as one flag day.

### Step 1 · The command — **DONE 2026-09-13**

The binary becomes `geng`. `GREN_HOME` becomes `GENG_HOME`, the cache directory
becomes `geng`, and the help text and the name in report headers follow.

- **`geng protobuf` is already specified by that name** (K5). It is the next
  subcommand to be added, and adding it to a binary named `gren` would build the
  mismatch into every script that calls it.
- **Two `gren` binaries currently sit side by side.** devbox supplies stock
  `gren` 0.6.6 as `harness/run.py`'s `stock-gren` oracle, and the fork's binary
  has the same name. The harness avoids confusing them with explicit paths; a
  shell, a script or a new session does not. The confusion gets worse at M2,
  when a Geng program — the BEAM backend — invokes the compiler.
- **Everything written after this point would otherwise say `gren make`**: the
  M2 survey, the backend's invocation, CI, examples.

The known touch points, found 2026-09-13: the `bin` entry in the compiler's
`package.json`; `builder/src/Directories.hs` (`GREN_HOME`, the XDG `gren`
directory); the terminal's help and report text; `build_front_end.sh` and the
front end's `Main.gren`, which pass the backend path as `GREN_BIN`; and the
harness, which names both. Stock Gren keeps its name, since it is the oracle.
Estimated at about a day, with every gate run after it.

#### As built

- **Two binaries were called `gren`, and both are `geng` now.** The command a
  user types is the front end (`package.json`'s `bin`, `Terminal.Parser`'s
  program name); the Haskell backend it runs was the checkout's `./gren`. The
  backend is `gren.cabal`'s `Executable geng`, so `build_dev_bin.sh` leaves
  `./geng` in the checkout. The cabal *package* is still `gren`, with
  `Paths_gren`, as the internals are.
- **`GENG_BIN` and `GENG_HOME`, with no fallback to the old names.** A
  `GREN_HOME` set for stock Gren is exactly what the fork must not read. The
  backend's home defaults to the XDG cache's `geng`, and the front end's cache
  root is `~/.cache/geng/<version>` with the backend expected at `bin/geng`.
- **The front end no longer downloads a backend.** Stock fetches one from
  gren-lang's GitHub releases when none is at the cache path. That binary is
  stock Gren. Under the old name the mix-up was harmless only by luck, and
  after the rename it saved stock's backend as `~/.cache/geng/0.6.6/bin/geng`,
  which a run without `GENG_BIN` then used as the fork. That happened in the
  session that did this work. The backend is now `GENG_BIN`, or a `geng` already
  at the cache path. Otherwise the front end stops and names the variable.
  **`harness/fmt.py` depended on the download without knowing it.** `geng fmt`
  never runs the backend, but the front end will not start without finding one.
  The gate named none, so it had been starting on stock's downloaded
  `~/.cache/gren/0.6.6/bin/gren`, and it failed all 170 sources until it passed
  `GENG_BIN` too.
- **Every command in help and report text** (`geng make`, `geng package
  install`, `geng init`, `geng diff`, `geng bump`, `geng fmt`, …) in the front
  end, `compiler-node`'s doc comments and the Haskell reports.
- **The harness**: `run.geng_home`, `GENG_HOME` and `GENG_BIN` in `run.py`,
  `cache.py` and `core-golden.py`, the fork's binary at `…/compiler/geng` in
  `run.py` and `wire.py`, and `--geng-bin` on `core-golden.py` and `fmt.py`.
  `stock-gren` still runs devbox's `gren`.
- **The front end bootstraps across the rename once.** An `app` built before it
  reads `GREN_BIN`, so the first new `app` was built with that variable, and
  `build_front_end.sh`'s self-check then passed under `GENG_BIN`. The script
  says so for a checkout that is still behind.
- **Package sources are not migrated.** The fork's package cache is
  `~/.cache/geng/0.6.6/packages`, and a machine with only stock's has to fill
  it once, by copying `~/.cache/gren/0.6.6/packages` (what was done here, 95 MB)
  or by downloading it again.

Still `gren` after step 1, because they belong to the later steps: `gren.json`
and its `gren-version` field, `gren_packages/`, the project's `.gren/` build
directory and the `.gren` extension (steps 2 and 3); `gren-lang/*` package
names (K7); the npm package name `gren-lang`; the `hints/` links, which point at
upstream's documents; and `Generate.Html`'s `id="gren"`, which is output rather
than a name a user types. The greeting still says "Gren 0.6.6", which is the
language version projects are checked against until step 2 replaces
`gren-version`. `bin/compiler`, the minified bundle `npm publish` ships, is
stale, as it already was. Documents written before this step say `gren make`
and `GREN_HOME`, because they record what was run at the time.

Measured after step 1, with the checkout rebuilt by `devbox run build`:
`run.py` 445 case-runs, 15 known divergences, 53 skips and no failures, the same
as the last recorded run (`m1b-classes.md` §G50). `core-golden.py` checked 66
items, `repl.py` agreed except for the 20 known divergences, `fmt.py` changed no
Core, `spike.py` passed 7 of 7, `wire.py` decoded 132 modules, and `cache.py`
passed 65 checks. None of the checked-in reports changed.

### Step 2 · The manifest and package identity — **after `@extern`, before the package ports**

`gren.json` becomes `geng.toml` (K3, D50), `gren-lang/core` becomes the
toolchain-distributed `core` (K7, D76), package identifiers become URL paths,
and `geng.lock` arrives (K8, K9, D78).

- **It cannot come first.** D50 derives a package's `target` from its `@extern`
  languages. A `geng.toml` written before `@extern` exists would be half its
  design, or would need a stopgap `target` field of exactly the kind D50 exists
  to prevent.
- **It must come before the package ports** (gren-argparse, gren-unit-node,
  gren-toml; D23) and before anything is published, or those packages are ported
  twice, and K8 already puts the lock file before the first publish.
- **The cost to scope when it is planned: two outline readers.** The Haskell
  builder reads the manifest in `Gren/Outline.hs`, and the Gren front end reads
  it in `compiler-node`'s `Compiler/Outline.gren`, along with every `package`
  subcommand in `src/Terminal/`. Each needs a TOML reader, which is D86's
  two-implementations shape for a second format; the brief counts them before
  promising the change is cheap.
  *Measured 2026-09-16 (`m1b-manifest.md` §MF1.1): there is one reader. Only the
  front end reads the manifest from disk, and the backend decodes the outline
  from the JSON line the front end hands it, so the Haskell builder needs no
  TOML at all. The cost is elsewhere: the package name's two parts reach the
  wire schema, the generated JavaScript, the artifact cache and over a thousand
  golden lines (§MF1.4), and the one TOML reader, `gilramir/gren-toml`, depends
  on two packages that do not build on the fork (§MF1.6).*
  *5b built 2026-09-17 (`m1b-manifest.md` §MF7, D303–D307): a package is named
  by its identifier in the compiler, the Core schema, generated names, the
  artifact cache and every manifest the fork builds, still in `gren.json`, and
  `core` comes from beside the compiler or `GENG_CORE` and is refused where a
  manifest lists it.*
  *5c built 2026-09-17 (§MF8, D308–D317): every manifest the fork builds is a
  `geng.toml`, read by `gren-toml` in the front end, with `geng.lock` and all of
  K9's resolution. The backend still receives the outline as JSON.*
  *5d built 2026-09-17 (§MF9, D318–D322): `runtime` is checked on D24's
  hierarchy and `target` is derived from the externs and checked.*

### Step 3 · The file extension — **decided together with step 2**

`.gren` against `.geng` is undecided; SEED.md lists it as a "maybe". It is the
same kind of flag day as step 2 — every file of every package — so it is decided
with it rather than separately. The leaning is to rename: Geng source carries
`class`, `@derive` and constraint arrows, which Gren tools and editor modes that
recognize `.gren` would misparse. The cost is losing free Gren highlighting in
editors.

*Decided as D301 and built 2026-09-17 (`m1b-manifest.md` §MF10, D323, D324):
the compiler reads `.geng` only, every `geng.toml` project in the tree and the
corpus are renamed, and the harness renames a case's sources for `stock-gren`.
A `gren.json` project, which only stock builds, keeps `.gren`: upstream's own
suites and `gren-format`. The formatter's fixtures are `.geng` since D325.*

### Not renamed

- **The Haskell compiler's internals** — `Gren.ModuleName` and its siblings,
  `gren.cabal`, the `vendor/gren-lang/*` checkouts. M4's self-hosting retires
  the Haskell compiler; renaming its insides churns every file for nothing a user
  sees, and makes diffs against upstream and standalone upstream reproductions
  harder to read.
- **`Gren.Kernel.*`**, which D45 deletes.
- **The `stock-gren` harness target**, which is Gren and stays named for it.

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
  *Until the generator exists, `corpus/accept/protobuf-messages` holds the rows
  it can by hand: a nested message and enum, a `oneof`, `optional`, two maps,
  recursion three ways and the unknown fields (`m1b-protobuf.md` §Q13).*
  *2026-09-14 (§Q18): the generator writes that module now, and
  `corpus/proto/reject/mangling.proto` holds D182's collisions.*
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
- `corpus/accept/resolve-non-github` — a dependency on a package served by a
  local `git daemon` with a nested path resolves by probing, and the same
  package with a `.git` marker resolves without probing (K9).
- `corpus/reject/moved-tag` — a tag re-pointed after `geng.lock` was written
  is refused with a message naming the package and both commits (K9).
- `corpus/accept/sources-override` — a `[sources]` `path` entry shadows the
  hosted package, and a `[sources]` entry in a *dependency's* manifest is
  ignored (K9).
- `corpus/reject/core-in-dependencies` — listing `core` under
  `[dependencies]` is an error saying it is toolchain-distributed (K7).
- *2026-09-17 (`m1b-manifest.md` §MF8): the seven resolution cases above are
  `corpus/resolve/<name>/`, without the `accept`/`reject` prefix, since they are
  sequences of builds that `harness/resolve.py` runs rather than programs.*
- *2026-09-17 (§MF9): `reject/application-target-mismatch` and
  `reject/target-axis-drift` are built, naming each module under its package
  and each declaration that refuses the target, and
  `reject/runtime-incompatible` holds D24's check, which no case did.*
