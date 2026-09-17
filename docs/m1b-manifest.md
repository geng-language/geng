# `geng.toml`, `core`, URL identifiers and `geng.lock`

Status: **survey §MF1–§MF5, written 2026-09-16.** Nothing is built. The questions
that block the work are §MF4, and the checkpoints are §MF3. §MF4.1 is answered
as D289 (§MF6): first-party packages are `github.com/geng-language/`. §MF4.2
is answered as D290: the TOML ports are `geng` branches. Checking them needs
`gren-lang/test` ported first, which `m1b-test.md` surveys (D291). 5a is built
(`m1b-test.md` §TS6). Gilbert took §MF4.3–§MF4.10's leanings on 2026-09-17 as
D295–D302, so every question is answered and 5b starts from them. **5b is
built** (§MF7, 2026-09-17, D303–D307).

This is the **fifth item of the M1b close-out** (`open-items.md`, "M1b close-out
— before M2"): D174's step 2, with step 3's file-extension decision
(`packaging.md` K10). `gren.json` becomes `geng.toml`, `gren-lang/core` becomes
the toolchain-distributed `core`, package identifiers become URL paths, and
`geng.lock` arrives.

Governing decisions, all taken and none reopened here: **D50** (`geng.toml`
declares `runtime` and derives `target` from `@extern` languages; K3), **D76**
(the identifier is a URL path, and `core` is the one toolchain-distributed
package; K7, K8), **D77** (extern languages, not targets), **D78** (no registry:
git hosts, tags, a commit-pinning lock file, `[sources]`; K9), **D24** (the
runtime hierarchy), **D23** (Gren package compatibility ends at the fork, and
our own packages are ported by hand), **D59** (no privileged packages, with the
first-party class gate keyed on an identifier prefix until D10 opens), **D174**
(the rename in three steps).

K10 scoped the item with one sentence of cost: "two outline readers", the
Haskell builder's and the front end's, each needing a TOML reader. The survey
measured the tree first, and that sentence is wrong in both directions. There
is one reader, not two. But the package *name* is in far more than the readers:
it is in the wire schema, the generated JavaScript, the artifact cache, the
first-party check and over a thousand golden lines.

---

## MF1 · What is true today, measured

Measured 2026-09-16 against the tree at `m1b-source.md` §SO24's checkpoint
(geng-lang 2a003d7, compiler 6ac7155b). Paths below `vendor/gren-lang/` are
written without that prefix.

### MF1.1 · One manifest reader, not two

**Only the Gren front end reads `gren.json` from disk.** `geng make` runs as
follows:

1. `Compiler.Paths.projectOutline` (`compiler-node/src/Compiler/Paths.gren`
   41–59) walks up from the working directory to a `gren.json`.
2. `Terminal.PackageInstall.readProjectOutline` (1252–1277) decodes it with
   `Compiler.Outline.jsonDecoder` (`compiler-node/src/Compiler/Outline.gren`,
   478 lines).
3. `PackageInstall.run` (94–270) resolves the dependencies and loads their
   sources.
4. `Compiler.Backend` (483 lines) spawns `geng` with **no arguments** and writes
   **one line of JSON on its standard input**. The line holds the command, the
   flags, the project's outline re-encoded by `Outline.toJson`, and every source
   file's text, the project's and every dependency's, with each dependency's
   outline.

The Haskell side reads that line (`terminal/Main.hs` 34) and decodes it in
`terminal/Command.hs`, calling `Gren.Outline.decoder` at five places. **It never
opens a `gren.json` for a build.** `Gren.Outline.read` (`builder/src/Gren/Outline.hs`
189–260) has no caller, and nor do `Directories.findRoot` or
`Directories.getPackageCache`. The one Haskell write is `Outline.write`, from
`geng package bump` (`terminal/Package/Bump.hs` 121).

So the manifest's *format* is the front end's business alone. The backend
decodes an *outline shape* that happens to be `gren.json`'s, because the front
end re-encodes into it. A `geng.toml` needs **one** TOML reader, in Gren, and
the backend needs only to decode whatever shape the envelope carries.

**Dead Haskell code beside it**, which this item can delete rather than port:
`Outline.read` and its helpers (including the only "`gren-lang/core` is
required" check), `Directories.findRoot` and `getPackageCache`, `Pkg.toUrl` and
`nearbyNames` (no callers), `Exit.Solver` (823–~1038, never constructed),
`OutlineNoPkgCore`, `OutlineNoAppCore`, `ValidateHasLocalDependencies`, and the
unexposed duplicate `compiler-node/src/Compiler/Dependencies.gren`. `Exit.hs`
names `gren.json` 104 times, most of them in those reports.

### MF1.2 · Fetching is already git, and already has no registry

The front end does what K9 describes, for one host:

- **Versions** come from `git ls-remote --tags https://github.com/<author>/<name>.git`
  (`compiler/src/Git.gren` 197–248). Every tag that parses as a semantic version
  is one.
- **Fetching** is `git clone --branch <version> --depth 1` of the same URL
  (98–132) into `~/.cache/geng/0.6.6/packages/<author>_<name>__<M>_<m>_<p>`.
- `package.gren-lang.org` is contacted nowhere. It survives only in help text.

What K9 adds is everything past that: any host, the repository root (a
`[sources]` entry, a `.git` marker, a well-known-host table, or probing),
`<path>/v<semver>` tags for a package below the repository root, `ssh://` after
`https://`, commit pinning, and `[sources]`. **Both URLs are hard-wired to
`https://github.com/`**, so today a package's name *is* its GitHub path.

**Resolution is not a solver.** `Compiler.Dependencies.solve`
(`compiler-common/src/Compiler/Dependencies.gren`, 97 lines) walks requirements
breadth-first and intersects ranges. When a package is missing,
`installStep` loads **the lower bound** of its range
(`PackageInstall.gren` 436–439). A package already loaded is not re-checked
against a narrower range found later (289–344). For an application,
`strictResolution` then requires every indirect dependency to be written into
`gren.json` by hand at an exact version (351–355). That lower-bound choice is Go's
minimal version selection in all but name, with a hole where MVS takes the
maximum of the minimums.

**What an application directory carries:** `gren_packages/*.pkg.gz`, one gzip
per version dependency, holding `{"outline": …, "sources": {module: text}}`.
It is written at install (501–550) and read at every build (1398–1458), so a
build after install does not clone. `local:` dependencies are never
bundled.

### MF1.3 · `local:` is the front end's too

`local:<path>` is parsed in `Outline.gren` 358–380. `PackageInstall.run` loads
the package from the real path and checks that its `gren.json` name matches the
key. A dependency may declare a `local:` dependency only if it resolves to the
same real path as the root's. `package validate` refuses one, and
`package outdated` skips one. Haskell parses `local:` into `PossibleFilePath`
and never resolves it (`Details.hs` 253–258), since the sources arrive inline.

The tree leans on it heavily: 23 of the 44 `gren-lang/core` dependencies in the
tree's manifests are `local:`, and 27 of the 37 `gren-lang/node` ones.

### MF1.4 · Where the `author/project` shape reaches

This is the item's real size. The name is a two-part record on both sides, and
the two parts are load-bearing well past the manifest:

| where | what assumes two parts |
|---|---|
| **parsers** | `compiler-common`'s `PackageName.fromString` (88–127: exactly one `/`, author and name character rules) and `Gren.Package.parser` (`compiler/src/Gren/Package.hs` 230–236). The CLI's `packageNameParser` (`compiler-node/src/Cli/Parser.gren` 1088–1099) |
| **the first-party check** | `Pkg.isKernel` and `Pkg.isFirstParty` are both `author == "gren-lang"` (`Gren/Package.hs` 78–94), at 8 call sites across `Details`, `Parse.Module` and four canonicalizer modules. `isFirstParty`'s comment already says it becomes a `github.com/geng-lang/` prefix at K7 |
| **`core`'s home** | `Pkg.core` 48 references (23 in `Gren/ModuleName.hs`, 16 in tests), and 139 uses of the module constants built on it (`ModuleName.basics`, `.maybe`, …) across 25 files |
| **the Core wire schema** | `v5.proto` `ModuleName { uint32 author = 1; uint32 project = 2; uint32 module = 3; }`, with the name table ordered by `(author, project, module, name)`. `Core/Wire/Encode.hs` and `Decode.hs`, `packages/core-wire`'s generated `V5.gren`, and `wire.py`'s second codec (453–473, 768–777) all read two fields |
| **generated JavaScript** | `Generate/JavaScript/Name.hs` 81–88 writes `$<author>$<project>$<Module>$<name>`, `-` becoming `_`: `$gren_lang$core$Basics$add`, and `$author$project$Main$main` for an application. `$gren_lang$core$` occurs 9,129 times in `bench/json`'s five outputs. An extern's object is `$<author>$<project>$Ext$<Module>$$` |
| **the C spike** | `Core/Low.hs` 1638–1645: `geng_<author_project>__<Module>_<name>` |
| **dump files and harness** | `Core/Dump.hs` 52–55 names `<author>-<project>.<Module>.core`; `core-golden.py` 73 and `cache.py` 114–122 match `author-project.` |
| **the artifact cache** | `…/artifacts/<author>/<project>/<version>/<fingerprint>.dat` (`Directories.hs` 194–196), and fingerprints hash `Pkg.toChars` (`Details.hs` 315, 324, 356) |
| **goldens** | `harness/core-golden/link/`: `gren-lang/core:` 570 occurrences in 108 files, `gren-lang/kernel:` 481, `author/project:` 122 in all 112, `geng/protobuf:` 12. `deps.sha256`: 68 rows keyed `gren-lang-core.Basics`. `harness/spike/FINDING.txt`: 8 lines |
| **recorded errors** | `reject/capability-in-a-dependency` names `gren-lang/node` and `geng-corpus/sneaky` (4 lines). `reject/prim-outside-core` says "only `gren/core` may name a", which is already wrong (`Reporting/Error/Canonicalize.hs` 556, 978). 13 `divergence.txt` comments name upstream issues as `gren-lang/core#140`, which are GitHub references and stay |
| **the front end** | `PackageName.toString` 35 calls and `fromString` 8 across the package commands; `Git.gren` 102 and 201 build URLs from it; bundle and cache file names (`PackageInstall.gren` 1213–1227, `Git.gren` 145–149) |

`Pkg.kernel` (`gren-lang/kernel`) is a sixth kind: the pseudo-package the
kernel's names live under (11 references). It leaves with the splicer, not with
this item.

### MF1.5 · The tree's manifests

**46 `gren.json` files**: 35 applications at `gren-version` 0.6.6 and one at
0.6.3 (`compiler-node/tests`), all `platform: node`; 10 packages at
`"0.6.0 <= v < 0.7.0"`, 7 of them `platform: common`. By area: 17 under
`vendor/gren-lang`, 4 under `vendor/gilramir`, 13 under `bench`, 4 in
`packages/`, one in a corpus case's own package, one in `scripts/`, and
`.spike-work`'s.

**Writers of generated manifests**: `run.py`'s `PROJECT_SHELL` (80–89),
`shell()` and `LOCAL_PACKAGES`, which every other harness script calls through
`target.shell()` (`cache.py` 147, `core-golden.py` 174, `spike.py` 170,
`repl.py` 154, `proto.py` 127, `wire.py` 1323 and 1362–1364, two `scripts/`
sweeps). `cache.py` 515–526 authors a package outline, `acme/widget`.
`bench/arrays/run.sh` and `bench/bytes/run.sh` write manifests from inline
Python, and `bench/protobuf-decode/run.sh` rewrites one with `sed`.

**The `stock-gren` target** reads the same `PROJECT_SHELL` with published
`core` 7.4.2 and `node` 6.1.3. It keeps `gren.json`: stock cannot read anything
else.

**Dependency keys across the tree's manifests**, as mentions and how many are
`local:`: `gren-lang/core` 44/23, `gren-lang/node` 37/27, `gren-lang/url` 36/0,
`geng/stream` 18/16, `gren-lang/compiler-common` 8/4, `gren-lang/test` 8/0,
`gren-lang/test-runner-node` 6/0, `gren-lang/compiler-node` 4/3,
`gilramir/gren-format-lib` 3/2, `gilramir/gren-argparse` 3/0, `geng/protobuf`
2/1, `gilramir/gren-diff` 2/0, `gren-lang/parser` 2/0, `gilramir/gren-unit-node`
2/0, `gilramir/gren-pretty-expressive` 1/0, and two `blaix/*` test packages.

**Every non-`local:` key is a published Gren package fetched from GitHub**, and
all of them ship a `gren.json`, which a `geng.toml`-only resolver cannot read
(D23). The one every node program needs is **`gren-lang/url`**, 36 times, an
indirect dependency of `node`. The rest are the CLI's (`gren-argparse`,
`gren-diff`, `gren-pretty-expressive`, `gren-lang/parser`) and upstream's test
runners, which §SO19 already found cannot build.

### MF1.6 · A TOML reader exists, and does not build on the fork

`gilramir/gren-toml` 1.1.0 is at `~/prj/gren-toml` (origin
`github.com/gilramir/gren-toml`): a TOML 1.1 parser that keeps comments and
formatting, 8,855 lines in 11 modules, including `Toml.Decode` and `Toml.Edit`.
It depends on `gilramir/gren-bignum` (6,660 lines) and
`gilramir/gren-civil-time`, both checked out beside it.

**Neither dependency builds against the fork's `core`.** Measured by an
application that imports each through `local:`:

| package | reports before the build stops |
|---|---|
| `gren-bignum` | 5 NAMING ERRORs, beginning with `Math.modBy`, which D145 moved |
| `gren-civil-time` | 4 NAMING ERRORs and a NO INSTANCE for `Eq` |

Those are a lower bound: a module that fails hides the modules that import it.
`gren-toml` itself was not reached. D23 lists these three as ports allowed to
run beside M2. **This item needs them before it**, since `geng.toml` cannot be
read without them. `Toml.Edit` is what `geng package install` and `uninstall`
would rewrite a manifest with, keeping the user's comments, where today they
rewrite the whole `gren.json` with `Json.encode 4`.

**The Haskell side has no TOML library**, none in `plan.json` or the cabal
store. It does not need one (§MF1.1).

### MF1.7 · The file extension

**1,297 `.gren` files**, of which 880 are the formatter's: `gren-format-lib` 782
(746 of them test fixtures) and `gren-format` 98. The rest: `corpus` 168,
`compiler-common` 42, `bench` 46, `core` 61, `compiler-node` 30, `node` 24,
`compiler/src` 23, `harness` 12, `packages` 10, `scripts` 1.

**Code that names the extension**: `builder/src/Build.hs` 4 (1023, 1037, 1038,
1049), `Reporting/Exit.hs` 1 and 2 messages, `Reporting.hs` 1 message;
`Terminal/Format.gren` 2 and 1 message, `Terminal/Protobuf.gren` 1,
`Cli/Parser.gren` 1 and 2 examples, `Compiler/Outline.gren` 1;
`gren-format`'s `Format.gren` 3 and 1 message. Python: 24 lines in the harness
(`cache.py` 6, `proto.py` 6, `core-golden.py` 3, `spike.py` 3, `run.py` 2,
`wire.py` 2, `fmt.py` 1, `repl.py` 1) and 11 in `scripts/`. **Recorded outputs**
name `.gren` 52 times in 42 `expected.txt` and `divergence.txt` files, since a
compile error quotes its file.

The `.gren/` *directory*, the per-project artifact cache, is a separate name
(`Directories.hs` 33) and is not an extension.

### MF1.8 · The first-party prefix names an account nothing records

K7's examples, D59's first-party gate and `Pkg.isFirstParty`'s comment all
write first-party identifiers as `github.com/geng-lang/…`. **There is no
`geng-lang` organization on GitHub. `geng-lang` is a user account**, created
2025-12-21, with no name and no public repositories. Nothing in this tree says
who holds it. Every fork this project has pushed lives under
`github.com/gilramir/…`: this repository, `gren-compiler`, `gren-lang-core`,
`gren-lang-node`, `gren-compiler-node`, `gren-compiler-common`, and the
formatter.

The identifier is the location (K9). So the first identifier written into a
manifest decides where `core`'s siblings are fetched from and what the class gate
admits, and it cannot be changed later without renaming every package (K7).

### MF1.9 · `target`, as D50 derives it

The tree's `@extern` attributes name three languages: `js` 216, `c` 7 and
`erlang` 5. The `c` and `erlang` rows are corpus cases for D222's bodies. There
is one backend, JavaScript. So every package's derived target set today is `js`
or unconstrained, and the check D77 describes (a build's chosen target in each
dependency's language set) can be written now and exercised only by choosing a
target nothing can build. `ffi.md` F8's `reject/extern-target-gating`, which
`m1b-extern.md` moved to this item, is that case: resolution refuses before any
backend would be asked.

---

## MF2 · What the item is

Six changes, and they are more separable than K10's one line suggests:

- **(A) Identity.** A package name becomes an identifier: a URL path, or
  `core`. It runs through both name types, the first-party check, the wire
  schema, JavaScript and C names, dump files, the artifact cache, the goldens and
  every error that prints a name. **This is independent of the manifest's
  format**: `gren.json` can carry a URL key as well as `geng.toml` can.
- **(B) The manifest.** `geng.toml` read by `gren-toml` in the front end, the
  envelope to the backend carrying a shape of the front end's choosing, and
  `geng package install` and `uninstall` editing it with `Toml.Edit`. Needs the
  three ports.
- **(C) Resolution and the lock file.** K9 over any host, `<path>/v<semver>`
  tags, `geng.lock` with commit hashes, `[sources]` in place of `local:`, and no
  hand-written indirect dependencies.
- **(D) `core` is toolchain-distributed.** It ships with the compiler, is never
  listed, and the tree still has to be able to build against a working copy.
- **(E) The axes.** `runtime` declared and checked (D24), `target` derived and
  checked (D50, D77).
- **(F) The extension**, if §MF4 says `.geng`.

### The order

1. **The ports**: `gren-bignum`, `gren-civil-time`, `gren-toml` build on the
   fork. Nothing else can read TOML.
2. **(A) and (D) together**, while the manifest is still JSON. They move every
   golden and the schema, and they move nothing a user writes but dependency
   keys. Doing them in JSON keeps a golden diff that is only a rename.
3. **(B) and (C) together**, since `geng.lock` is what replaces the hand-pinned
   `indirect` table, and a `geng.toml` without it would need one.
4. **(E)**, which needs (B)'s fields.
5. **(F)**, last and mechanical, because it touches the most files and nothing
   depends on it.

The `stock-gren` target keeps `gren.json` throughout, so from step 3 the harness
writes two manifests per workspace.

---

## MF3 · Checkpoints

| | checkpoint | moves |
|---|---|---|
| **5a** | the three ports build on the fork, with their own tests where they have them | nothing in this tree |
| **5b** | identifiers and toolchain `core` (A, D), in `gren.json` | every link golden, `deps.sha256`, the schema, JS names, `bench` outputs, 5 recorded error lines in 2 cases |
| **5c** | `geng.toml`, `geng.lock`, K9's resolver and `[sources]` (B, C) | every manifest in the tree, the harness's writers, the package commands |
| **5d** | `runtime` and `target` checked (E), and `reject/extern-target-gating` | new cases |
| **5e** | `.geng` (F) | 1,297 files, 52 recorded lines |

---

## MF4 · The questions

1. **Which identifiers do first-party packages get?** §MF1.8: the documents
   assume `github.com/geng-lang/`, which is a user account that nothing here
   records the owner of, and every repository this project has is under
   `github.com/gilramir/`. The identifier is where a package is fetched from, and
   what `Pkg.isFirstParty` will admit. *No leaning. This is Gilbert's to answer:
   whether `geng-lang` is his, and if not, what the first-party prefix is.* It
   blocks 5b.
2. **Where do the ported TOML packages live?** `gren-toml`, `gren-bignum` and
   `gren-civil-time` are Gilbert's own repositories with published Gren
   releases. *Leaning: a `geng` branch in each, checked out under
   `vendor/gilramir/` as `gren-format-lib` is*, so the Gren releases stay as they
   are and the port can take upstream fixes. The alternative, copying them into
   `packages/`, forks them without history. Also Gilbert's to say, since they
   are his published packages.
3. **What does the schema carry for a package?** `ModuleName` has `author` and
   `project`. *Leaning: one `package` string, `uint32 package = 4`, with fields 1
   and 2 reserved and the schema staying at version 5*, as D274 did for the
   managers: the artifact key fingerprints the backend executable, so no old
   artifact is read by a new reader. The name table sorts by the one string.
4. **How is a URL identifier written into a JavaScript or C name?**
   `github.com/x/y-z` has `.`, `/` and `-`, and mapping all three to `_` is not
   injective: `a.b/c` and `a/b.c` would collide. *Leaning: an injective escape,
   segments joined by `$` and, within a segment, `_` as `_u`, `.` as `_d` and
   `-` as `_h`*: `$github_dcom$x$y_hz$Basics$add`, and `$core$Basics$add` for
   `core`. The alternative, a short per-program index in link order
   (`$p3$Basics$add`), is shorter and deterministic under C14, but makes a name
   in a stack trace unreadable. 5b measures the size difference over
   `bench/json` before choosing.
5. **Where does `core` come from, and how does the tree override it?** K7 says
   it ships with the compiler and is never listed. The tree builds against
   `vendor/gren-lang/core`, and the harness passes it as `local:`. *Leaning: the
   front end finds `core` beside its own install (`$GENG_HOME/core`, or the
   checkout's `vendor/gren-lang/core` when it runs from a checkout), and
   `GENG_CORE` overrides it for the harness.* A `[sources]` entry naming `core`
   is refused, as listing it is (K6's `reject/core-in-dependencies`).
6. **What happens to the published Gren packages the tree depends on?**
   §MF1.5: `gren-lang/url` is needed by every node program, and it has a
   `gren.json`. D23 ends compatibility, so a `geng.toml` resolver does not read
   one. *Leaning: `url` moves into `packages/` as `stream` and `crypto` did
   (§SO21), under the first-party prefix §MF4.1 settles, and `node` depends on
   it there.* The CLI's four and the test runners are 5c's problem: the CLI's
   dependencies are ported in 5a's way or vendored, and the test runners stay
   registered with their port (open-items).
7. **Resolution: which version is chosen?** Today it is a range's lower bound,
   with a hole (§MF1.2). K8 and K9 say what is pinned and where it is fetched
   from, and not which version satisfies a set of ranges. *Leaning: minimal
   version selection*, Go's rule: the highest of the lower bounds that reach a
   package, which is what the front end nearly does, needs no backtracking, is
   reproducible without the lock file, and makes the lock file a record of the
   choice rather than the only witness of it.
8. **Does 5c build all of K9 at once?** *Leaning: yes for resolution*: the
   well-known-host table, the `.git` marker, probing, `https://` then `ssh://`,
   `<path>/v<semver>` tags, commit pinning and all four `[sources]` shapes. It is
   one module of the front end, and K6's cases need a local `git daemon`, which
   the harness can start. *And no for `geng package validate`, `bump` and `diff`
   across hosts*: they move to the identifier and keep their GitHub-only
   `git ls-remote` until a package is published from elsewhere.
9. **Is the extension `.geng`?** K10's leaning is yes: Geng source carries
   `class`, `@derive` and constraint arrows that tools reading `.gren` misparse.
   *Leaning: yes, `.geng` only, in 5e*, with the formatter's 880 fixture files
   renamed in the same checkpoint. The measured cost is §MF1.7. **The corpus is
   the one place both names are needed**, because `stock-gren` compiles the same
   case sources and reads only `.gren`. The corpus keeps `.geng` on disk, and the
   harness names each copied source for its target when it builds a workspace,
   as it already writes a different project shell per target. A compiler that
   accepted both extensions would move that choice from one harness function
   into every tool that looks for sources.
10. **Does the dead Haskell outline code go?** *Leaning: yes, in 5b*: `Outline.read`,
    `findRoot`, `getPackageCache`, `Exit.Solver`, the no-outline reports, and the
    unexposed `Compiler.Dependencies` duplicate (§MF1.1). Porting any of it to a
    new name first would be porting code that has no caller.

Questions 1 and 2 are Gilbert's alone. The other eight are leanings to be
objected to.

---

## MF5 · Corpus obligations

K6 lists eleven cases for this item. What each needs:

| case | needs | checkpoint |
|---|---|---|
| `reject/core-in-dependencies` | a manifest listing `core` | 5b |
| `reject/package-name-mismatch` | a package whose `name` path disagrees with its directory | 5c |
| `accept/lock-file-roundtrip` | the harness running `geng` twice and comparing `geng.lock` | 5c |
| `accept/multi-package-repo`, `accept/multi-package-tags` | a local git repository with two packages and `<path>/v<semver>` tags | 5c |
| `accept/resolve-non-github` | a local `git daemon`, a nested path and a `.git` marker | 5c |
| `reject/moved-tag` | re-pointing a tag after the lock file is written | 5c |
| `accept/sources-override` | a `[sources] path` entry, and one in a dependency's manifest that is ignored | 5c |
| `reject/target-axis-drift` | a declared `target` that disagrees with the externs | 5d |
| `reject/application-target-mismatch` | an application choosing `beam` with a `js`-only dependency | 5d |
| `reject/extern-target-gating` | `ffi.md` F8's, the same check named by module | 5d |

None of the resolution cases is a program's output, so the corpus's `accept` and
`reject` shapes do not fit them. They need a harness feature, a case that runs
`geng` against a prepared set of git repositories and compares what it wrote or
refused, which 5c adds. The existing corpus is insulated otherwise: no case
source names a package, and only `reject/capability-in-a-dependency` carries a
manifest of its own.

---

## MF6 · Decisions

- **D289** — §MF4.1, 2026-09-17. **First-party packages are
  `github.com/geng-language/…`**, a GitHub organization Gilbert created for the
  purpose. `geng-lang`, which K7, D59, `syntax.md` S1.1, `classes.md` §8.3 and
  `Pkg.isFirstParty`'s comment had written, is a personal user account that is
  not his, and organizations and users share one namespace, so the name could not
  be taken. The documents and the comment now say `geng-language`, and K7 carries
  the amendment. No manifest carried the old prefix, so nothing else moves. The
  repositories stay under `github.com/gilramir/` until 5c resolves from the
  organization.
- **D290** — §MF4.2, 2026-09-17. **`gren-toml`, `gren-bignum` and
  `gren-civil-time` are ported on a `geng` branch in each of Gilbert's own
  repositories**, checked out under `vendor/gilramir/` and pinned in
  `vendor-pins.tsv` with no backup column, as `gren-format-lib` is. Their Gren
  releases on `main` are untouched. `gren-argparse` and `gren-unit-node`, which
  the three packages' suites run on, are ported the same way.
- **D291** — 2026-09-17, on starting 5a. **5a's checks are the three packages'
  own unit suites and the official TOML conformance suite, so `gren-lang/test`
  is ported first**, as close-out item 6 would have done after this item.
  Measuring found that its fuzzer keeps unsigned 32-bit values in `Int`
  throughout, which the fork's `Int` cannot hold (D2), and that a port which
  narrowed it would compile and quietly weaken every integer fuzzer. Gilbert
  chose the full port over checking with the conformance suite alone or a
  narrowed library. `m1b-test.md` is its survey.
- **D295–D302** — §MF4.3–§MF4.10, 2026-09-17. **Gilbert took the eight
  leanings as written**, after asking for §MF4.3 to be shown on `Toml.parse`
  and on `github.com/geng-language/platforms/browser`, which has no
  author/project split.
  - **D295** (§MF4.3): the Core schema's `ModuleName` carries one `package`
    string, `uint32 package = 4`, with fields 1 and 2 reserved. The schema stays
    at version 5, since the artifact key fingerprints the backend. The name table
    sorts by (package, module, name).
  - **D296** (§MF4.4): a URL identifier enters a JavaScript or C name through an
    injective escape. Segments are joined by `$`, and within a segment `_` is
    `_u`, `.` is `_d` and `-` is `_h`: `$github_dcom$x$y_hz$Basics$add`, and
    `$core$Basics$add`. 5b measures the size difference over `bench/json`
    first, against a per-program index, and the choice holds unless that
    measurement makes it untenable.
  - **D297** (§MF4.5): the front end finds `core` beside its own install
    (`$GENG_HOME/core`, or the checkout's `vendor/gren-lang/core`), and
    `GENG_CORE` overrides it for the harness. A `[sources]` entry naming `core`
    is refused, as listing it is.
  - **D298** (§MF4.6): `gren-lang/url` moves into `packages/` under the
    first-party prefix, as `stream` and `crypto` did, and `node` depends on it
    there. The CLI's dependencies and the test runners are 5c's.
  - **D299** (§MF4.7): resolution is minimal version selection, the highest of
    the lower bounds that reach a package.
  - **D300** (§MF4.8): 5c builds all of K9's resolution at once. `geng package
    validate`, `bump` and `diff` keep GitHub-only `git ls-remote` until a
    package is published from elsewhere.
  - **D301** (§MF4.9): the extension is `.geng` only, in 5e, with the
    formatter's fixtures renamed in the same checkpoint. The corpus keeps
    `.geng` on disk, and the harness names each copied source for its target.
  - **D302** (§MF4.10): the dead Haskell outline code goes in 5b.

---

## MF7 · 5b · Built

5b is (A) and (D) of §MF2, in `gren.json`: a package is named by its identifier
everywhere a name reaches, and `core` is the toolchain's. Built 2026-09-17 from
D295–D302, with five decisions of its own below (D303–D307). The manifest is
still JSON, so every golden diff is a rename.

### MF7.1 · What changed

**The backend's name is one string.** `Gren.Package.Name` is a newtype over the
identifier, and `Author`, `Project`, `toUrl`, `nearbyNames` and `Canonical` are
gone. `Pkg.isValid` is K7's rule as D306 settles its details, and `Pkg.parser`
reads every character an identifier may hold and then checks it, so a JSON key
like `gren-lang/core` is refused where it is decoded. Two names are not
identifiers and are the compiler's own: `app`, which an application's modules
are compiled under (it was `author/project`), and `kernel`, the pseudo-package
the kernel's names live under until the splicer goes (D304). Neither has a dot,
so no manifest can write one. `Pkg.isKernel` is `core` alone and
`Pkg.isFirstParty` is `core` or `github.com/geng-language/…` (D305, D289). The
binary instance writes the identifier with a length prefix, since an identifier
has no 255-byte limit. The suggestions a missing import prints lose `core`'s
modules, which are never installed.

**The schema (D295).** `ModuleName` is `module = 3` and `package = 4`, with 1
and 2 reserved and named, and the version stays 5. The name table is ordered by
(package, module, name). The Haskell reader reports a tag 1 or 2 as a deleted
field rather than one out of order. `packages/core-wire`'s `V5.gren` is
regenerated by `geng protobuf` and `Geng.Core.Wire` checks the one field.
`harness/wire.py`'s second codec keys the table the same way. Its authored
malformed files used `author` as the vehicle for an index and now use
`package`, and one is new: `author-field-reserved`, which both readers refuse,
the Haskell one naming the deleted field.

**Generated names (D296, D303).** An identifier's path elements are escaped
(`_` as `_u`, `.` as `_d`, `-` as `_h`) by `Pkg.escapedSegments`, and each
generator joins them with a separator its language allows:

| where | `core:Basics.add` | `github.com/geng-language/node:FileSystem.readFile` |
|---|---|---|
| JavaScript | `$core$$Basics$add` | `$github_dcom$geng_hlanguage$node$$FileSystem$readFile` |
| the C spike | `geng_core__Basics_add` | `geng_github_dcom_sgeng_hlanguage_snode__FileSystem_readFile` |
| a dump file | `core.Basics.core` | `github_dcom-geng_hlanguage-node.FileSystem.core` |
| the artifact cache | `artifacts/core/7.4.2/<fp>.dat` | `artifacts/github.com/geng-language/node/6.1.3/<fp>.dat` |

An application's modules are `$app$$Main$main` and `app.Main.core`.

**`core` is implied.** `Gren.Details.directDependencies` is a package's listed
dependencies and `core`, except for `core` itself, and it is what the
application's interfaces, a dependency's compile and the artifact fingerprint
all read. The front end is the other half: `PackageInstall.run` loads `core`
from `Config.corePath` beside the root's dependencies and never hands it to the
solver, since nothing may ask for a version of it. `Main.findCore` sets the
path from `GENG_CORE`, or else `core` beside the directory the front end runs
from, which is `vendor/gren-lang/core` for a checkout (D297, D307). Two reports
are new: `CORE NOT FOUND`, naming the path and `GENG_CORE`, and `CORE IS NOT A
DEPENDENCY`, for a root manifest or a dependency's that lists `core`.

**The front end's name.** `Compiler.PackageName` is one string, with
`fromString` checking what `Pkg.isValid` checks and `toFileName` giving the
escaped elements joined by `-`. `Compiler.Outline` refuses a dependency key that
is not an identifier while decoding, naming it. It used to become
`PackageName.example` in whichever reader parsed it later. `Git` fetches from
`https://<identifier>.git`, which is what it did for a package at a GitHub
repository's root; finding the root below it is 5c's. The bundle and clone
directory names use `toFileName`, which is injective where the old
`-`/`.`/`/`-to-`_` rewrite was not. `geng init` lists no `core`, and the CLI's
examples are identifiers.

**Dead code (D302).** `Outline.read` and the source-directory checks only it
called, `Directories.findRoot`, the package cache it named, `Pkg.toUrl` and
`nearbyNames`, `Exit.Solver` and its report, the `Outline` exit type with its
five reports (`OutlineNoPkgCore` and `OutlineNoAppCore` among them), the
`OutlineProblem` report, which only those reached, `ValidateHasLocalDependencies`,
the `Diff`, `Bump`, `Docs`, `Validate` and `Details` constructors that carried an
`Outline` or a `Solver`, and `compiler-node`'s unexposed copy of
`Compiler.Dependencies`. `Reporting/Exit.hs` is 828 lines shorter. None of it
had a caller. `Exit.Details` keeps five constructors nothing builds either, but
they are not the outline's, and D302 did not name them.

**`url` is this repository's (D298).** `packages/url` is `gren-lang/url` 6.0.0,
named `github.com/geng-language/url` at the same version, and `node` depends on
it there. Two things in it could not stay. Its kernel file,
`Gren/Kernel/Url.js`, is `Ext/Url.js` behind two `@externPure`s, with
`percentDecode` handed `Just` and `Nothing` (D192). And `Url.Parser` declared
`infix` operators, `</>` and `<?>`, which only `core` may since D305, and which
D58 removes from the language: the port exposes `slash` and `questionMark`,
the functions they stood for, and its documentation's examples call them.

**Manifests.** Every manifest the fork builds names identifiers and lists no
`core`: `core`, `node`, the compiler, `compiler-common`, `compiler-node` and its
integration tests, the four packages in `packages/`, `gren-lang/test`,
`test-runner-node`, the six `gilramir` ports and their suites, 17 benches, a
script's walk and the corpus's `sneaky` package. An application's `url` is a
`local:` path to `packages/url`. The manifests upstream's own tests and
examples keep, which stock builds against published packages, are untouched.
They were already registered as unbuildable by the fork (open-items, "Upstream's
own test runners").

**The harness.** A fork target's shell is built without `core` and names every
package by identifier, `url` among `LOCAL_PACKAGES`, and its environment sets
`GENG_CORE` to the checkout, so what a run compiles against is written in
`run.py`. A case may add entries to its own project's dependencies with a
`dependencies` field, and the `toolchain-core` feature gates the one case that
uses it. `core-golden.py` and `cache.py` read the application's modules under
`app.`, and `cache.py` recognizes a dependency by a lower-case first character,
since a package prefix begins with its host or with `core` and a module name
never does. `spike.py` reads `kernel:`. `bench/arrays` and `bench/bytes` build
each column with `GENG_CORE`, and their kernel columns' worktrees are old
enough to name themselves `gren-lang/core`, which the scripts now say.

**The bootstrap.** The front end builds itself (D134), and neither the old
bundle nor the old backend can read a 5b manifest. The first 5b bundle was built
by the pre-5b `app` and `geng` from a scratch tree holding the new sources beside
the old manifests. `build_front_end.sh` then built the real one from it, and
that one built itself byte for byte.

### MF7.2 · D296's measurement, and what it did not say

D296 asked for the size of the escape against a per-program index over
`bench/json` before it was built. Measured by rewriting the names in outputs of
the pre-5b compiler, which is exact because a name is the only thing that
differs:

| output | today | D296 as written | with `$$` (D303) | per-program index |
|---|---|---|---|---|
| `bench/json/built`, `--optimize` | 249,178 (gzip 53,065) | 229,921 (52,628) | 232,080 (52,713) | 223,321 (52,388) |
| `bench/json/built`, dev | 254,504 (53,651) | 235,247 (53,303) | 237,406 (53,355) | 228,647 (53,036) |
| `bench/json/fast` | 247,340 (52,853) | 229,763 (52,432) | 231,864 (52,516) | 222,278 (52,163) |
| the compiler's front end | 2,048,029 (297,386) | 2,048,590 (297,183) | 2,068,247 (297,647) | 1,743,700 (289,604) |

2,159, 2,159, 2,101 and 19,657 global names respectively. On a program that is
mostly `core`, the escape is 7% smaller than the author/project names it
replaces, because `core` is shorter than `gren_lang$core`, and an index would
save 3.5% more raw and 0.6% gzipped. On the front end, which is mostly other
packages, the index saves 15% raw and 2.7% gzipped. Nothing there makes readable
names untenable, so D296 holds.

What the measurement could not show is that **D296 as written is not
injective**, which was the reason it gave for escaping at all. It joins a
package's path elements with `$`, and a module's parts are already joined with
`$`. K7 lets a path element begin with a capital, as a module part does, so
`example.com/x/Y`'s `Basics.f` and `example.com/x`'s `Y.Basics.f` are both
`$example_dcom$x$Y$Basics$f`: two packages in one program would share a global.
**D303 ends the package with `$$`.** An escaped element is never empty, so `$$`
cannot occur inside the package, and a module part never begins with one. It
costs 0.9% over D296 as written on `bench/json`, and 1% on the front end.
`Gren.PackageSpec` holds the collision apart. The C spike and dump files have
the same question and answer it with their own separators (§MF7.1).

The front end the real build produced is 2,078,177 bytes, against 2,048,029
before. The names account for 20,218 of the 30,148, which is the table's
prediction, and the rest is 5b's own source: `url`'s externs, the two reports
and `findCore`.

### MF7.3 · Decisions

- **D303** — amends D296, 2026-09-17. **A generated JavaScript name ends its
  package with `$$`**: `$core$$Basics$add`. D296's join put a package's path
  elements and a module's parts behind the same `$`, so a package path element
  that begins with a capital could pass for a module part and two globals could
  share a name. Measured at 0.9% over D296 as written (§MF7.2). The C spike
  joins elements with `_s` and ends the package with `__`, and a dump file
  joins them with `-` and ends the package with `.`.
- **D304** — 2026-09-17. **The tree's packages are named for where they will
  live.** A package this project forked from `gren-lang` or wrote itself is
  first-party: `github.com/geng-language/node`, `url`, `compiler-common`,
  `compiler-node`, `test`, `test-runner-node`, `stream`, `protobuf`, `crypto` and
  `core-wire`. Gilbert's own packages keep their homes: `github.com/gilramir/
  gren-toml` and the other five. A fixture is `example.com/…`. The names are flat,
  where K8's example writes `platforms/node`, because nothing yet decides the
  first-party repositories' layout, and 5c's check of a name against its
  directory is where it will be decided. **An application's modules are
  compiled under `app`, and the kernel's names under `kernel`**, neither of which
  is an identifier.
- **D305** — 2026-09-17. **`Pkg.isKernel` is `core` alone.** It gates kernel
  code, `infix` declarations and a reference to a kernel module, and it was
  every package `gren-lang` wrote. Of those, only `core` holds any, except
  `url`, which moved into `packages/` with a kernel file and two operators. The
  kernel file became externs, since D45 makes a package's JavaScript `@extern`,
  and the operators became the functions they named, since D58 removes `infix`
  from the language and `syntax.md` S1 rejected keeping the gate for
  first-party packages.
- **D306** — 2026-09-17. **K7's identifier, to the character.** `core`, or a
  host, then one or more path elements. The host has a dot, is lower-case ASCII
  letters, digits, `.` and `-`, has no `..` and neither begins nor ends with `.`
  or `-`. An element is ASCII letters, digits, `.`, `_` and `-`, not empty, and
  neither begins nor ends with a dot, which excludes `.` and `..`. That is Go's
  module path rule without its `~`, and it is exactly the characters D296's
  escape covers. A host written with a capital is refused rather than
  lower-cased, so an identifier's bytes are its identity everywhere it is
  compared. There is no length limit.
- **D307** — 2026-09-17. **Where `core` is, and what a manifest that lists it
  gets.** `GENG_CORE` if it is set, and otherwise the `core` directory beside the
  one the front end runs from, after resolving the script's own path through any
  link. That is D297's "beside its own install" made concrete, and it is the
  same relative place in a checkout (`vendor/gren-lang/compiler/app`) and in an
  install (`bin/compiler`). A `core` that is not there is `CORE NOT FOUND`. A
  manifest, the root's or a dependency's, that lists `core` is `CORE IS NOT A
  DEPENDENCY`, which is K6's `reject/core-in-dependencies`.

### MF7.4 · What it was checked against, and what moved

- **`cabal test`**: 391 of 391. `Gren.PackageSpec` is new: identifiers K7
  accepts and ones it refuses, `gren-lang/core` among them, the escape, D296's
  two examples, and the collision D303 exists for.
- **`run.py`**: 942 case-runs, which is §TS6's 936 and
  `reject/core-in-dependencies` on six targets, five passes and a stock skip.
  Two recordings name packages and were rewritten by hand:
  `reject/capability-in-a-dependency`, whose package is
  `example.com/geng-corpus/sneaky` and whose capability is declared by
  `github.com/geng-language/node`, and `reject/prim-outside-core`, which said
  only `gren/core` may name a primitive, a name no package has ever had.
- **`core-golden`**: 113 link goldens, every one of which is its old text with
  each package renamed, checked by mapping the old names forward and comparing
  whole files. `deps.sha256`'s 68 rows are keyed by the new dump names, and 67
  digests are the same: a dependency module's printed Core does not name
  packages. The one that moved is `Url`'s, whose kernel functions are externs
  now. `Url.Parser`'s is not among them, since an operator never reached Core.
- **`spike`**: `FINDING.txt`'s eight names.
- **`wire`**: the second codec, the generated one and 46 authored files, one of
  them new (§MF7.1). `SIZES.txt` says what one field did to the file: the 199
  modules are 1,734,104 bytes against 1,760,260, and `ModuleName`'s own bytes
  61,604 against 84,397, 27% less, since each is one index where it was two.
  The rest of both reports' movement is `url`'s modules, whose kernel calls are
  extern calls now.
- **`cache`**, **`proto`**, **`repl`** and **`fmt`** move nothing of their own.
  `cache` failed once, on the first run of all eight at once, with
  `main-crash-exit-status`'s "a corrupt cache changed what the program printed".
  It passed alone and on the second full run. The cache was not the cause:
  the gate compared a stack trace that V8 does not print the same way twice
  (§MF7.5).
  `cache`'s local-dependency check names its package `example.com/acme/widget`.
- **5a's suites, again, on the 5b compiler**: `gren-bignum` 208,
  `gren-civil-time` 101, `gren-toml` 266, `gren-unit-node` 35, `gren-lang/test`
  382 and 1, and the official TOML runner 214, 214 and 467. The same numbers as
  §TS6.1.
- **`compiler-node`'s integration tests**: 10 of 10. They parse the fork's
  `gren.json` and the package's, and both are identifiers now.
- **A project with no `GENG_CORE`** builds against the `core` beside the
  checkout's `app`, and one with `GENG_CORE=/nowhere` is `CORE NOT FOUND`.

### MF7.5 · The cache gate's flake was the stack trace

`cache`'s check 6b compares what the program prints after a build from a
scribbled `.gren/` with what it printed after the cold build. The failure said
the output differed, and the check just before it had passed: the two builds
were the same JavaScript, byte for byte. So one set of bytes had printed two
different things, and the cache could not have been the cause.

`main-crash-exit-status` runs out of stack on purpose, and `Project.run` joined
its standard output to its **whole** standard error, stack trace and all. The
trace's first frame is where V8 hit the stack limit. That is sometimes the
entry of `Int.add`, at `766:45`, and sometimes its body, at `767:2`. Measured on
node 22.23.2, 16 cores, one compiled `app` run again and again:

| How it ran | Runs | `767:2` | `766:45` |
|---|---|---|---|
| idle | 200 | 198 | 2 |
| beside 20 busy loops | 200 | 190 | 10 |
| idle, straight after | 100 | 93 | 7 |
| `--single-threaded` | 150 | 0 | 150 |
| `--no-concurrent-recompilation --no-concurrent-sparkplug` | 150 | 0 | 150 |
| `--jitless` | 150 | 150 | 0 |

Each of the last three settings prints the same trace in all 150 runs. With
no compiler at all the interpreter always stops at `767:2`. With compilation
done on the main thread, every run stops at `766:45`. With compilation on a
background thread, which is the default, the frame depends on whether that
compiler finished before the stack ran out, so it is a race. Load slows the
background compiler down, and the rare frame becomes more common.
Check 3 and check 6b each compare one run against the cold run, so with every
gate running at once each full run of the gate had a chance of a few percent.

`run.py` never saw this, because it holds a program to its standard output,
its exit status and the **first line** of standard error. That line is the
message, and the message does not move. `Project.run` now observes those same
three things, so the check is exactly as strict as the corpus. It also compares
the exit status now, which it did not before.

