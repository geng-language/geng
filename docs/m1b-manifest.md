# `geng.toml`, `core`, URL identifiers and `geng.lock`

Status: **survey §MF1–§MF5, written 2026-09-16.** Nothing is built. The questions
that block the work are §MF4, and the checkpoints are §MF3. §MF4.1 is answered
as D289 (§MF6): first-party packages are `github.com/geng-language/`. §MF4.2
is answered as D290: the TOML ports are `geng` branches. Checking them needs
`gren-lang/test` ported first, which `m1b-test.md` surveys (D291). 5a is built
(`m1b-test.md` §TS6). Gilbert took §MF4.3–§MF4.10's leanings on 2026-09-17 as
D295–D302, so every question is answered and 5b starts from them. **5b is
built** (§MF7, 2026-09-17, D303–D307). **5c is built** (§MF8, 2026-09-17,
D308–D317): `geng.toml`, `geng.lock` and K9's resolver, with a gate of its own.
**5d is built** (§MF9, 2026-09-17, D318–D322): `runtime` checked on D24's
hierarchy and `target` derived from the externs, checked against a package's
declaration and against the modules a build is made of. **5e is built** (§MF10,
2026-09-17, D323–D324): Geng source is `.geng` in every project the fork builds,
and item 5 is done.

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
    `_u`, `.` is `_d` and `-` is `_h` (and `~` is `_t` since Dnene176):
    `$github_dcom$x$y_hz$Basics$add`, and `$core$Basics$add`. 5b measures the size difference over `bench/json`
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
    package is published from elsewhere. (2026-12-18: one was, and Dnene172,
    `releasing.md` §RL22.29, has them find a package as `install` does.)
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

The name itself goes into the JavaScript as it is when it is ASCII. A codepoint
past ASCII is written `$u<hex>$` (`x꟝` is `$app$$Case$x$uA7DD$`), and a field
past ASCII is a quoted key, because an engine knows the letters of its own
Unicode and not the pinned version's (`unicode.md` U3, Dgmk109).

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
  escape covers. (2026-12-18: Dnene176, `releasing.md` §RL22.32, lets `~` in,
  for SourceHut's `git.sr.ht/~user/name`, and D296 escapes it as `_t`.) A host written with a capital is refused rather than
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


---

## MF8 · 5c · Built

5c is (B) and (C) of §MF2: `geng.toml` read with `gren-toml`, `geng.lock`, and
all of K9's resolution (D300), with minimal version selection (D299). Built
2026-09-17, with ten decisions of its own (§MF8.3, D308–D317). Every manifest
the fork builds is a `geng.toml`, the tree's own packages are `[sources]` path
entries, and a new gate holds resolution against a local git daemon.

### MF8.1 · What changed

**The manifest.** `compiler-node`'s `Compiler.Outline` reads `geng.toml` through
`Toml.Decode`, refusing a key a table does not have and naming it, and keeps the
JSON form only as what the front end hands the backend and what `geng init`
never writes. An application is `[application]` with `geng` (a range),
`runtime`, an optional `target` and optional `source-directories`; a package is
`[package]`, `[platform]` and `[modules]`. Both have `[dependencies]`, ranges
only, and `[sources]` (D308, D309). An application's `indirect` table is gone:
what it held is the lock file's. `Outline.toToml` writes a new manifest, and
`setDependency` and `removeDependency` edit one through `Toml.Edit`, which keeps
the file's comments and layout (`corpus/resolve/package-commands`).

**Resolution.** `compiler-common`'s `Compiler.Dependencies` was a breadth-first
intersection of ranges that loaded each range's lower bound. It is minimal
version selection as three pure functions: `wanted` names the versions still to
be loaded, `select` chooses the highest version asked for and leaves out what
only a passed-over version needed, and `check` names each range the choice
falls outside of, with the requirement that made the choice (D310). The loading
is `Terminal.PackageInstall`'s: a package `[sources]` pins is read from its
directory or its commit, and any other from its git server.

**Git.** `Git.gren` answers K9's three questions. The repository root comes from
a `[sources]` entry that names one, a path element ending in `.git`, the
well-known hosts, `geng.lock`, a root that has already answered for a shorter
identifier, or else probing, shortest prefix first. The URL is a `[sources]`
rewrite, or `https://` and then `ssh://` with prompts turned off. A version is
a `v<semver>` tag at a repository's root and `path/v<semver>` below it (D312).
A version is checked out once into the package cache, under its repository and
commit, by cloning beside its place and renaming into it, so a checkout that
exists is whole (D313). The per-project `gren_packages/` bundles are not written
any more.

*Amended 2026-11-26* (the review of 2026-11-21, B6 and B7). Whole when it was
placed is not the same as unchanged since, so a checkout is no longer trusted
because its directory exists. It is used only if `git rev-parse HEAD` is its
commit and `git status --porcelain --untracked-files=all` lists nothing. One
that fails either check is a `ChangedCheckout`, which names the directory and
says to remove it. The build does not remove it, because it does not know what
changed it (`changed-checkout`, a file written into the checkout between two
builds). The check is two local git processes per checkout, about 1 ms each.
`git status` compares the files' stat data with the index, so an edit that keeps
a file's size and modification time gets past it. Every URL git is handed now
comes after `--`, so a `[sources]` URL that begins with `-` is a repository
git refuses ("strange pathname … blocked"), not one of git's options. Before
this, a project that was itself a git checkout, with a remote on a local path,
and a URL of `--upload-pack=touch RAN; git-upload-pack` ran `touch`: measured
with plain `git ls-remote --tags` and those arguments, and blocked with the `--`.
`source-url-like-an-option` holds the fix with a URL of `--version`. Its git
shim now logs the repository the way git parses the arguments, and before the
fix it logged `(none)`.

**The lock file.** `compiler-node`'s `Compiler.Lock` reads and writes
`geng.lock` (D311). A build writes it only when its text changes. A hosted
entry keeps the repository and commit, a path entry the path as the manifest
wrote it. A build with a lock and a warm cache asks no git server anything
(`lock-file-roundtrip`, step 6). Since 2026-11-26 it runs git locally, to
check each checkout it reads (above). A tag that names a different commit from the
lock's is refused, whether the clone or a tag listing finds it (`moved-tag`).

**The package commands.** `geng package install <id>` adds a range from the
newest release to the next breaking one, and resolves, and writes both files
once confirmed. `uninstall` removes the key and names the packages the project
stops being built with. `outdated` compares each listed dependency's chosen
version with its repository's newest tag. `init` writes a `geng.toml`. `validate`,
`bump` and `diff` read `geng.toml` and keep their GitHub-only `ls-remote`
(D300), with the `v` tags K7 names. `bump`'s one write is the backend's, and it
edits the `version` line of `[package]` rather than bring TOML to Haskell
(D314).

**The backend's reports** name `geng.toml` and its tables. `Reporting/Exit.hs`'s
five `Details` constructors nothing built, whose text was about `gren.json`'s
hand-pinned dependencies, are deleted (D317).

**The tree.** 44 `gren.json` files became `geng.toml`: 17 applications and 27
packages and tests across this repository and ten vendored checkouts, by a
one-off script that turned each `local:` into a `[sources]` path and each
direct `local:` dependency into a range from its checkout's version. The
compiler's own manifest lists `gren-toml`, `gren-bignum` and `gren-civil-time`,
which `compiler-node` now depends on. Every application's `geng.lock` is
committed (D316). The manifests of upstream's tests and examples, which stock
builds against published packages, are untouched, as in 5b.

Converting found that `bench/json` and its three subprojects had not listed
`stream` since §SO21 made `node` depend on it, so the old front end would have
refused them for a missing indirect dependency. The new resolver went looking
for it on `github.com`. They list it now, as a path.

**The harness.** `Target.manifest()` writes each target's manifest, `gren.json`
for `stock-gren` and `geng.toml` for a fork target, whose dependencies are the
tree's packages as `[sources]` paths, and every gate and script that wrote
`target.shell()` as JSON calls `write_manifest`. `bench/manifest.py` writes the
benchmarks' projects. `reject/core-in-dependencies` writes `core` as a range,
since a manifest's dependency is one, and its recording names `geng.toml`.
`compiler-node`'s integration tests find and parse `geng.toml`, and compare what
`Compiler.Outline` read with the file.

**The resolution gate** (D315). `harness/resolve.py` runs `corpus/resolve/`, ten
cases that are sequences of `geng` runs against repositories it builds fresh
each time, with fixed authors and dates so commits and lock files are the same
on every machine, served by `git daemon` under the host `git.test`. `git` runs
through a shim that records every `ls-remote` and `clone`. K6's seven cases for
this checkpoint are `lock-file-roundtrip`, `multi-package-repo`,
`multi-package-tags`, `resolve-non-github`, `moved-tag`, `sources-override` and
`package-name-mismatch`. Three are new: `minimal-version-selection` (D299,
D310), `package-commands`, and `machine-sources` (the user's `config.toml`).

**The bootstrap.** The pre-5c front end, which reads `gren.json`, built the new
sources while the tree still had its `gren.json` files, with the TOML packages
added to the compiler's. The bundle that built was then run on the converted
`geng.toml` tree and built itself byte for byte the same, 2,284,722 bytes
against 2,078,177 before. The extra bytes were not measured by package.

### MF8.2 · What `resolve.py` recorded

| case | what it shows |
|---|---|
| `lock-file-roundtrip` | the first build probes `acme` before `acme/widget`; the second, from the lock, runs no git; raising the lower bound lists the tags without probing, since the lock has the root |
| `multi-package-repo` | `alpha` and `beta` in `acme/tools` from one probe and one clone |
| `multi-package-tags` | `alpha` 1.1.0 from the second commit and `beta` 2.0.0 from the first, though `beta/v2.1.0` exists |
| `resolve-non-github` | `team/other.git/lib` found by its `.git` element with no probe; `team/sub/pkg` by three probes; with the cache emptied, the second build only clones |
| `moved-tag` | the report names `git.test/acme/widget`, the tag and both commits, and leaves the lock as it was |
| `sources-override` | `widget` is the path entry and is never fetched; `gadget`'s own `[sources]` entry for it, a directory that does not exist, is ignored |
| `package-name-mismatch` | `PACKAGE NAME MISMATCH`, naming the manifest in the cache |
| `minimal-version-selection` | `base` 1.2.0, asked for by `mid`, not the newest 1.3.0, with 1.0.0 under `[[read]]`; narrowing the application's range refuses, saying `mid` 1.0.0 asked for 1.2.0 |
| `package-commands` | `install` adds `1.1.0 <= v < 2.0.0`, `outdated` names `gadget` 1.0.0 -> 2.0.0, `uninstall` gives back the file as it was, both comments kept |
| `machine-sources` | `config.toml`'s rewrite reaches `gadget`, its relative path gives `widget`, and the project's own entry for `widget` wins |

### MF8.3 · Decisions

- **D308** — 2026-09-17. **`geng.toml`, key by key.** K3 and K8 as written,
  with what they left open. An application's `geng` is a range, and its
  `source-directories` default to `["src"]`. A package's `summary` is optional,
  since K3 does not show one, and `geng package validate` still requires it.
  `[modules] exposed` is an array, or a `[modules.exposed]` table of arrays,
  which is how `core` groups its modules for documentation. A key a table does
  not have is refused and named, so a misspelling is not a setting left at its
  default. `runtime` takes D24's names, and the compiler builds for three of
  them, `any`, `browser` and `node`, which are the platforms the backend still
  calls `common`, `browser` and `node`; the others are refused as runtimes it
  does not build for. `target` is read, checked against its possible values, and
  not yet checked against anything else, which is 5d.
- **D309** — 2026-09-17. **`[sources]`, as built.** The four shapes of K9 are
  told apart by the value and by whether the key ends in a slash: a string under
  a key ending in `/` rewrites that prefix of URLs and leaves the root to be
  found; a string under any other key names that key as a repository root and
  its URL; `{ path }` is a directory; `{ git, rev }` is a repository root and a
  commit. The longest key that is a prefix of an identifier, a whole path
  element at a time, applies, and a path entry keyed by a prefix finds the
  package in the directory the rest of the identifier names. A path is relative
  to the file that says it. `$XDG_CONFIG_HOME/geng/config.toml`, or
  `~/.config/geng/config.toml`, holds a `[sources]` table and nothing else, and
  a project's own entry wins over the machine's for the same key. The project
  being built has its `[sources]` honoured whether it is an application or a
  package, and a dependency never does. A key naming `core` is refused (D297).
- **D310** — amends D299's detail, 2026-09-17. **Minimal version selection,
  exactly.** The version a range asks for is its lower bound, and it has to be a
  released tag: nothing looks for the next version up, which is Go's rule. The
  versions loaded are every version a requirement asks for, including the
  requirements of versions that will be passed over, so the answer does not
  depend on the order things were loaded in; the build is then only what the
  root reaches through the chosen versions. Upper bounds do not choose anything:
  they are checked once the choice is made, and the report says which
  requirement made it. A package `[sources]` pins has the version its manifest
  says, and ranges are checked against it, which is Cargo's `[patch]` and not
  Go's `replace`.
- **D311** — 2026-09-17. **`geng.lock`.** `lock-version = 1`, then
  `[[package]]` for each package the project is built with and `[[read]]` for
  each version whose manifest was read and passed over, sorted, since a passed-
  over version's requirements are part of the choice and its commit needs a
  witness as much as a chosen one's. A hosted entry is `repository` and
  `commit`, a `{ git, rev }` one adds `pinned = true`, and a path entry is the
  path as its manifest wrote it. The lock decides nothing: it gives each
  identifier's root, so probing happens once, and each version's commit, so a
  moved tag is refused rather than followed. It is written only when its text
  changes, and `core` is never in it.
- **D312** — 2026-09-17. **Roots, transports and tags.** A root is taken, in
  order, from a `[sources]` entry naming one, a `.git` path element, the
  well-known hosts `github.com`, `bitbucket.org`, `codeberg.org` and `sr.ht` (the
  first three elements; since Dnene176, `releasing.md` §RL22.32, `gitea.com`,
  `opendev.org` and `git.sr.ht` in place of `sr.ht`), `geng.lock`, a root that already answered for a prefix
  of the identifier, and last a probe. The third to last is equivalent to
  probing, which would stop there too, and it makes a second package in a
  repository cost nothing. `https://` then `ssh://git@host/path`, with
  `GIT_TERMINAL_PROMPT=0` and, unless the user set one, `ssh -o BatchMode=yes`,
  since nothing is at git's terminal to answer. A version is only a `v<semver>`
  or `path/v<semver>` tag. Gren's bare `1.2.3` tags are not versions, which keeps
  a repository's Gren releases, such as the `main` of `gren-toml`, from being
  resolved as Geng ones (D23).
- **D313** — 2026-09-17. **The package cache is by commit, and bundles are
  gone.** A checkout is `packages/<root>/<commit>/` under the cache root, with
  the root escaped as a file name is (D296), made by a clone beside it that is
  renamed into place. A hosted package is read from its checkout, as a path
  package is read from its directory. `gren_packages/*.pkg.gz` existed to keep
  what a version-keyed cache could not promise was the same thing twice, which a
  commit-keyed one does. (2026-11-26: and a checkout found there is checked
  before it is used, §MF8's amendment.)
- **D314** — 2026-09-17. **The backend keeps its JSON outline.** Only the front
  end reads `geng.toml`; it hands the backend the outline in `gren.json`'s
  shape, with an application's chosen versions as `direct` and `indirect`. The
  backend's one write, `geng package bump`'s new version, edits the `version =`
  line of `[package]` and says so when it cannot find one, rather than bring a
  TOML library to Haskell (§MF1.1).
- **D315** — 2026-09-17. **Resolution has a gate of its own**, the ninth:
  `harness/resolve.py` over `corpus/resolve/`, against a `git daemon` and a git
  shim, with commits made the same everywhere (§MF5 said the corpus's shapes do
  not fit these cases).
- **D316** — 2026-09-17. **The tree's applications commit `geng.lock`**, as K8
  says an application does. Theirs hold only path entries, so they change when
  a vendored package's version does.
- **D317** — 2026-09-17. **The backend's reports name `geng.toml`**, its
  `[modules]` table and `runtime`, and the five `Exit.Details` constructors no
  code built are deleted, since what they said was about `gren.json`.

### MF8.4 · What it was checked against, and what moved

- **`cabal test`**: 391 of 391.
- **The gates**: nine of nine, the ninth `resolve.py` with its ten cases. `run.py`
  is 942 case-runs, as after 5b: no case was added to it, and two recordings
  name `geng.toml` now, `reject/core-in-dependencies`'s title line and first
  sentence and a sentence of `reject/capability-in-a-dependency`'s dependency
  report. `core-golden`, `wire`'s reports, `spike`'s finding, `cache`, `fmt`,
  `proto` and `repl` moved nothing: a manifest's format does not reach Core,
  and the envelope the backend reads has the shape it had.
- **The front end** built by the pre-5c bundle from the new sources, and by
  itself from the converted tree, is the same bytes both times.
- **5a's suites, again**: `gren-lang/test` 382 and 1, `gren-unit-node` 35,
  `gren-bignum` 208, `gren-civil-time` 101, `gren-toml` 266, and the official
  TOML runner 214, 214 and 467, each built from its `geng.toml`.
- **`compiler-node`'s integration tests**: 10 of 10, with the two that parsed
  `gren.json` finding and parsing `geng.toml` and comparing what was read with
  the file's `[dependencies]` and `[sources]`.
- **Every application in the tree** resolves with `geng package install`, which
  is how their lock files were written. `bench/json`'s four needed `stream`
  (§MF8.1).

### MF8.5 · What 5c does not do

- **Nothing first-party is published**, so `geng init`, and `geng package
  install` of a `github.com/geng-language/` package, reach an organization with
  no repositories. `init` cannot finish until one is. The tree never fetches.
- **The gate speaks `git://` only.** `https://`, the `ssh://` fallback, and the
  well-known-host table are not exercised by it, and nor are `validate`, `bump`
  and `diff`, which need GitHub.
- **A lock with a warm cache verifies nothing.** That is what lets a build run
  with no network. A moved tag is found when a version is cloned or a
  repository's tags are listed, and not before.
- **A machine-wide path source puts an absolute path in `geng.lock`**, which is
  the machine's (`machine-sources`).
- **`Compiler.Package`'s bundle functions** have no caller in the front end
  now. They are `compiler-node`'s API, and are left for whoever publishes that
  package to keep or remove.
- **5d** checks `runtime` and `target` (§MF9), and **5e** is `.geng` (§MF10).

---

## MF9 · 5d · Built

5d is (E) of §MF2: `runtime` checked on D24's hierarchy and `target` derived
from the `@extern` languages and checked (D50, D77). Built 2026-09-17. One
question came up that the documents had not settled, what a package's `target`
holds, and Gilbert answered it (D318). The rest are D319–D322.

### MF9.1 · What was measured first

- **The runtime check existed, and nothing held it.** `PackageInstall` refused a
  dependency whose platform was not the project's or `common`, which on the
  three platforms the compiler builds is exactly D24's rule. No case in
  `corpus/` or `corpus/resolve/` reached it. Stock Gren has the same check and
  its report (§MF9.6).
- **What the tree's packages derive.** Read off their sources: `core` has 12
  `js` rows in 7 modules, 2 of them with a body, so it serves js and wasm, as
  do `node` (83 rows), `stream` (16), `crypto` (30), `url` (2) and
  `gren-lang/test` (1). No package in the tree has a row in another language,
  and no manifest writes `target`. The `c` and `erlang` rows are corpus cases.
- **Core already carries what derivation needs.** Each `Extern` has its rows'
  languages and whether it has a body (D222), and a dependency's cached
  artifacts hold its Core, so a cached package can be asked as a fresh one is
  and nothing is re-parsed.
- **`target` is a set, and K3 wrote one string.** Under D77 a `js` row serves
  both `js` and `wasm`, and a declaration with `js` and `erlang` rows serves
  three targets, which no single value names.
- **F1 checks a module, not a call.** A build that imports a module whose
  externs have no row for its target fails, whether or not it calls them. The
  check that existed, `EXTERN HAS NO IMPLEMENTATION`, was at link time over the
  externs the program reaches, and one of its two refusals (an extern with no
  `js` row) is the gate's to make.

### MF9.2 · What changed

**The front end.** `compiler-common` has `Compiler.Runtime`, D24's nine runtimes
with `parent`, `isAtOrBelow` and the mapping to the three platforms. A package's
outline holds a `Runtime` and its declared `target`, `"any"` or a sorted array
of targets, refusing a single target by name, an empty array and a target
named twice. An application's holds its platform, as before, and its `target`,
`js` unless it says otherwise. `PackageInstall` asks `isAtOrBelow` of the
project's runtime and each chosen package's, and refuses a project whose runtime
the compiler does not build for (`RUNTIME NOT BUILT FOR`). The report is
`INCOMPATIBLE RUNTIME`, naming both runtimes and the rule. The outline the
backend reads carries `target` for an application always and for a package when
it declares one.

**The backend.** `Core.Target` holds D77's table, what a declaration, a module
and a package serve, the modules a build is made of (`reached`), and the
declarations that refuse a target. `Gren.Outline` decodes both `target`s.
`Gren.Details` checks a dependency's declared target against its Core when it
is compiled and when it is read from the cache, before the artifacts are
written or used, and `Build.fromExposed` checks the project's when it is a
package (`TARGET DOES NOT MATCH THE EXTERNS`). `Generate` checks the build's
target against the modules it is made of before any backend runs, in a build,
an `--optimize` build and the REPL (`EXTERNS DO NOT SERVE THE TARGET`), and then
refuses a target it has no backend for (`NO BACKEND FOR THE TARGET`).
`externFiles` keeps only the missing-file refusal, and an extern with no `js`
row reaching it is a compiler error.

**The corpus.** Four new `reject` cases, recorded for `geng-hs`:
`extern-target-gating`, `application-target-mismatch`, `target-axis-drift` and
`runtime-incompatible`. `extern-no-implementation` loses its `now`, which had no
`js` row and is `extern-target-gating`'s now, and its recording loses that line.
`case.json` has an `application` field, keys for the case project's
`[application]` table, which `run.py` writes into a fork target's `geng.toml`.

**The bootstrap.** The pre-5d front end sends no application `target`, so the
backend's decoder takes a missing one as `js`, and the old bundle built the new
one. The new bundle, 2,300,792 bytes against 2,288,485, built itself byte for
byte the same.

### MF9.3 · Decisions

- **D318** — 2026-09-17, Gilbert. **A package's `target` is `"any"` or an
  array of targets, and it has to equal the derived set.** A package whose
  externs are all `js` writes `["js", "wasm"]`, and one that writes `["js"]` is
  refused with the set to write. Declaring less than the externs serve is drift
  as much as declaring more, since what `target` is for is an index that says
  what the package builds for (K3). The other two shapes considered were a set
  of extern languages, whose values would not be targets, and K3's one string
  read as a claim that the target is in the derived set, which cannot catch a
  package that serves more than it says. *Since Dnene263
  (`m6-availability.md` §AV7) the derived set is what every export with no
  `@targets` serves, with what it calls in other packages counted.* An
  application's `target` stays one
  string, `js` by default, because it is the build's choice and not a
  description (D308).
- **D319** — amends D308, 2026-09-17. **A package may declare any of D24's nine
  runtimes, and an application only the three the compiler builds for.**
  Compatibility is the hierarchy: the project's runtime is the package's or
  below it. D308 refused `beam`, `os` and the rest in every manifest, which made
  a package for one of them unreadable rather than incompatible, and kept a
  closed list in `geng.toml` that `open-items.md`'s standing check says it
  should not. A package whose own runtime the compiler does not build for is
  refused as the project, including by `geng package install`, since the backend
  has no platform to build it as.
- **D320** — 2026-09-17. **The gate is over the modules a build is made of: the
  project's own and every module they refer to, a module at a time.** A module
  is in when a binding or instance method of a module that is in names one of
  its values or constructors. F1 says a build that imports a module fails, and
  Core has no import list; a module imported and never referred to contributes
  no code to any backend, so leaving it out refuses nothing a backend would
  need. The check runs in `Generate` before the program is linked, not in the
  front end, which never sees an extern. F8 writes the case as a BEAM build
  importing a `js`-only module; `extern-target-gating` is the same check made by
  a `js` build of a module with only an `erlang` row, because a BEAM build is
  refused today for whatever of `core`'s `Console`, `Time`, `Random`,
  `Process` and `Bytes` it uses before its own modules are looked at.
  `application-target-mismatch` is F8's direction, with a `main` that reaches
  none of them. *Amended 2026-12-29 by Dnene263 (`m6-availability.md` §AV5): the
  gate is over what the program's roots reach, a value at a time.*
- **D321** — 2026-09-17. **A declared `target` is checked wherever the
  package's Core is in hand**: when it is compiled as a dependency, when its
  cached artifacts are read, and when it is the project. The artifacts are named
  for a package's sources and not its manifest, so a check only at compile time
  let a `target` edited afterwards through, which checking a manual edit found
  (§MF9.4). *Since Dnene263 the target is in the artifacts' fingerprint, so an
  edited one is compiled again and checked then.*
- **D322** — 2026-09-17. **A target the compiler has no backend for is refused
  after the gate, not before**, so an application that asks for `beam` first
  learns what it uses that could never build there. Only `wasm` gets past the
  gate today, since `core` serves js and wasm.

### MF9.4 · What it was checked against, and what moved

- **`cabal test`**: 391 of 391.
- **The gates**: nine of nine. `run.py` is 966 case-runs, 24 more than after 5c
  for the four new cases on six targets; its reject cases on `geng-hs` are 48 of
  48. `extern-no-implementation`'s recording lost one line. No other gate moved:
  a manifest's `target` does not reach Core, and a derived one is computed from
  it, not written into it.
- **`compiler-node`'s integration tests**: 10 of 10.
- **By hand**, in a copy of a case project: an application with `target =
  "wasm"` and a `main` of `Console.write` is `NO BACKEND FOR THE TARGET`; with
  `beam`, the gate names `core`'s `Console` and its `write` and `writeErr`;
  `target = "jvm"` is refused as not a target; a dependency declaring `os` is
  `INCOMPATIBLE RUNTIME` and one declaring `plan9` is not a runtime; a package
  `target` of `"js"`, of `["js", "js"]`, of `["js"]` and of `["beam", "js",
  "wasm"]` are each refused, the last naming `beam` and the declaration, and
  `["wasm", "js"]` builds. `["js"]` was first accepted, from the cache, which is
  D321. `geng make` in `target-axis-drift`'s package is the same report, and
  with `runtime = "linux"` is `RUNTIME NOT BUILT FOR`.

### MF9.5 · What 5d does not do

- **`runtime` and `target` are not checked against each other.** A `browser`
  application built for `beam` gets as far as the gate. A table of which
  runtimes each target can reach would be a second closed list, and until there
  is a second backend it could only be written, not tested. *Built 2026-09-21 by D405
  (`m2-interop.md` §EI11): the table is `Compiler.Outline.runtimesFor`,
  checked when the manifest is read, and `beam` is a runtime the compiler
  builds.*
- **No case holds a package's own drift or runtime as the project**:
  `run.py`'s projects are applications. Both were checked by hand (§MF9.4).
- **`geng init` never writes `target`**, and `geng package validate` does not
  require it. *An application's `toToml` writes a `target` other than `js` since D405,
  though `init` still makes only `js` applications.*
- **An application's `target` is not a command-line choice.**

---

## MF10 · 5e · Built

5e is (F) of §MF2: Geng source is `.geng` (D301). Built 2026-09-17. The
compiler reads `.geng` only, every project the fork builds has its sources
renamed, and the harness names each copied source for the target reading it.
Measuring the tree again found that D301's formatter clause rested on a count
that mixed the fork's sources with a suite stock builds, and 5e narrows it
(D323).

### MF10.1 · What was measured first

§MF1.7 counted 1,297 `.gren` files by repository. Counted again, by the manifest
that owns each file, 1,471 are tracked across this repository and the thirteen
`geng` checkouts that have any (the corpus's resolution cases and the ports'
tests came after the survey). **542 belong to a `geng.toml` project or to the
corpus and harness, and 929 to a `gren.json` project**, which only stock Gren
builds:

| kept as `.gren` | files | what builds it |
|---|---|---|
| `gren-format-lib/tests` | 746 | a stock `gren.json` test application; the formatter's fixtures and their runner |
| `gilramir/gren-format` | 98 | the stock CLI |
| `core` `tests/`, `integration_tests/` | 20 | upstream's, on published packages |
| `compiler-common/tests`, `compiler-node/tests` | 20, 20 | upstream's |
| `node` `tests/`, `integration-tests/` | 10 | upstream's |
| `gren-argparse` `examples/`, `tests/` | 11 | stock |
| `gren-unit-node/examples` | 2 | stock |
| `bench/deep-tail-recursion` | 2 | stock, the comparison half of that benchmark |

The upstream and formatter suites are the ones `open-items.md` registers as
unbuildable on the fork since D131 (§SO19), and no gate runs any of them. Of
the formatter's fixtures in particular: no gate reads them, 24 files of their
runner and scripts name the extension, and `geng fmt` formats a file it is
named whatever it is called, which is how §SO20 checked them by hand.

**What names the extension in code**, as §MF1.7 found it and no more: four
places in `Build.hs`, `Exit.hs`'s two messages and its module-name table,
`Reporting.hs`'s one message, `Terminal/Format`'s two filters, `Protobuf`'s
output name, three help texts, `Compiler.Outline.findSourceFiles` and
`Cli.Parser`'s file parser. The `.gren/` *directory*, the per-project artifact
cache, is a different name and is not changed.

### MF10.2 · What changed

**The compiler** reads, finds, formats and writes `.geng`: the backend's path
roots and module-name table, the front end's source discovery, `geng fmt`'s
directory walk, `geng protobuf`'s output, and every message and help text that
named a `.gren` file. `Cli.Parser`'s file values are `geng-file`s.

**The renames**, with `git mv`, 542 in all: this repository 287 (`corpus` 216,
`bench` 43, `packages` 15, `harness` 12, `scripts` 1), `core` 41, `test` 38,
`gren-format-lib` 36, `gren-toml` 28, `compiler` 23, `compiler-common` 23,
`gren-civil-time` 16, `node` 14, `gren-unit-node` 12, `compiler-node` 10,
`gren-bignum` 9, `gren-argparse` 3 and `test-runner-node` 2. The ports'
generators (`gren-civil-time`'s three and `gren-toml`'s two) read their
templates and write their outputs under the new names, and
`compiler-node/integration-tests`' Makefile depends on `../src/**/*.geng`.

**The harness.** A `Target` has an `extension`, `geng` except for `stock-gren`.
`run.py` and `repl.py` copy a case's or a session's `.geng` sources into the
workspace and rename them for a target that reads `.gren`, and write the
runner and the warm-up module under the target's extension (D324). The other
gates build with the fork only and name `.geng`, as do the scripts and
benchmarks that write or copy sources, and the three `.proto` files whose
`// generates:` line names the module `proto.py` compares. 41 recorded
rejections and the REPL's divergence name `src/Main.geng` or `src/Shapes.geng`
in their headers, which are the same width, so no dash count moved. Two of those
recordings are shared with `stock-gren`, whose report names the file it was
given, so `run.py` maps a source path's target extension back to `.geng` before
comparing: the name is the harness's, not the compiler's. `corpus/resolve/`'s repositories
are commits of files, so every commit hash in its locks and two reports is new,
and nothing else in them changed.

**The bootstrap.** The pre-5e front end cannot find a `.geng` module. So the
code changed first, with every file still `.gren`, the pre-5e bundle built the
new one from that tree, the files were renamed, and the new bundle built itself
from the renamed tree byte for byte the same as the bundle that built it.

### MF10.3 · Decisions

- **D323** — narrows D301, 2026-09-17. **A `.gren` file becomes `.geng` when
  the project that owns it is a `geng.toml` project, or it is the corpus's or
  the harness's; a `gren.json` project keeps `.gren`.** The extension says which
  compiler reads the file, and the manifest already says which compiler builds
  the project, so the two agree. D301 renamed the formatter's fixtures with the
  rest, on §MF1.7's count of 880 "formatter" files: 746 of those are a stock
  test suite's inputs, 98 are the stock CLI, and none is read by anything the
  fork builds or any gate runs. Renaming them means editing that suite's runner
  and scripts for no reader. They, and upstream's own suites, are renamed with
  their manifests when they are ported. *The fixtures' part is reversed by
  D325 (§MF10.6).*
- **D324** — 2026-09-17. **The corpus is `.geng` on disk, and a workspace names
  each copied source for its target**, as D301 said: a `Target.extension`, used
  by `run.py` and `repl.py`, the two gates that run stock. The compiler accepts
  one extension, so no tool that looks for sources has to know two.
- **D325** — amends D323, 2026-09-17, Gilbert. **The formatter's test fixtures
  are `.geng`**, since they are Geng source, `Classes/` among them, whatever
  builds their runner (§MF10.6).
- **D326** — 2026-09-17, Gilbert. **The formatter's fixtures pin what `geng
  fmt` does with the fork's parser, and `harness/fmt.py` holds them to it.**
  An expectation that only stock's recorded positions produced is changed,
  and a fixture of syntax the fork refuses is deleted (§MF10.7).

### MF10.4 · What it was checked against, and what moved

- **`cabal test`**: 391 of 391.
- **The gates**: nine of nine, and `run.py` 966 case-runs with the same counts
  as after 5d, on the second run (below).
- **The front end**: built by the pre-5e bundle from the unrenamed tree and by
  itself from the renamed one, the same 2,300,792 bytes.
- **`resolve.py`** re-recorded: 14 files, 21 lines, each a commit hash.
- **The first gate run** failed two: `proto`, on the three `// generates:`
  lines, and `run`, on the two recordings `stock-gren` shares. Both are fixed
  above.
- **5a's suites, again**: `gren-lang/test` 382 and 1, `gren-unit-node` 35,
  `gren-bignum` 208, `gren-civil-time` 101, `gren-toml` 266, and the official
  TOML runner 214, 214 and 467, each built by module name from its renamed
  sources. `compiler-node`'s integration tests 10 of 10.
- **By hand**: a project whose `src/Main.gren` is not renamed is `MODULE DOES
  NOT EXIST` for `Main`; renamed, it builds and `geng fmt --check` reads it.
  `geng make` takes module names and not paths, before 5e and after.

### MF10.5 · What 5e does not do

- **A leftover `.gren` file is not named.** A project whose modules are still
  `.gren` is told its module does not exist, with nothing about the extension.
- **The documents keep the file names they were written with.** A section that
  quotes `src/Main.gren` described the tree on its date.
- **Upstream's suites, `gren-format` and `bench/deep-tail-recursion` stay
  `.gren`** (D323). The formatter's fixtures did too, until D325.

### MF10.6 · The formatter's fixtures are `.geng` after all

Gilbert asked for them renamed the same day (**D325**, amends D323 for them).
`gren-format-lib`'s 744 files under `tests/testfiles/` are `.geng`, and 146
references to a fixture's name, `<Name>.dirty.geng` and `<Name>.formatted.geng`,
in 27 files of its runner, scripts and documents name the new files. The runner
itself, `tests/src`, stays `.gren` with its `gren.json`, since stock builds it. The
stock `gren-format` CLI, which the scripts shell out to, formats a file it is
named whatever it is called (checked: `--show` on the same fixture as `.gren` and
`.geng` writes the same bytes), and only its project walk filters by extension,
over scratch projects the scripts write as `.gren`, which are not fixtures and
are unchanged. `check-divergence-index.py` finds its 34 fixtures, and
`find-identical-fixtures.py` its 372 pairs and 48 identical ones, as before the
rename.

**What `geng fmt` makes of them**, measured for the first time, since the
fixtures are now Geng files: it refuses one pair,
`PatternsAndLiterals/NegativeHexLiteral`, whose `-0x1 ->` pattern the fork
refuses on purpose (`reject/negative-literal-pattern`). Of the other 371, every
`.formatted.geng` is a fixed point under `geng fmt --check`, and every
`.dirty.geng` formats to its pair except four, each stable under a second pass
and each a comment inside a declaration's keywords or an import:
`Declarations/AliasKeywordComment`, and in `ImportStatements`,
`ImportInnerAndTrailingMultiline`, `ImportInnerCommentSortsEitherOrder` and
`ImportInnerMultilineComment`. Registered in `open-items.md`; nothing here
changes a file's bytes, so they predate the rename.

### MF10.7 · `geng fmt` reproduces every fixture

Gilbert asked for the five of §MF10.6 to be settled the same day (**D326**).
`NegativeHexLiteral` is **deleted** with its line in the runner: what it pinned
was the sign of a negative hex *pattern*, which the fork refuses, and no other
fixture refers to it.

**The other four were one cause, and it is the parser's fix, not the
formatter's bug.** Stock's parser records an `import`, `type` or `type alias`
at its name's row with the column forced to 1 (compiler-common#25). The fork's
records the keyword (compiler-common `15ea594`, 2026-09-05). The four
expectations were written against stock, where a comment written between the
keyword and the name on an earlier row than the name lay *before* the
declaration and was placed as a comment between declarations. With the keyword's
row it lies inside. The stock `gren-format` built on 2026-09-06 still gives the
old expectations for `AliasKeywordComment` and `ImportInnerMultilineComment`
(checked). Its `--lpt` has `S`'s declaration starting on `alias S`'s row and
`{- own row -}` as an item of its own above it. The same tree from the fork's
parser, printed by a scratch application over the library, starts the
declaration on the `type` row with the comment inside it, after the
`type alias` token.

What the formatter should do with the true position differs by keyword:

- **After `import`** there is a slot: the keyword is a real token and the
  module name is another. A comment there keeps it,
  `import {- x` ⏎ `y -}` ⏎ `    Dict`, as the one-row form
  `import {- between iz -} Zebra` in `SortingCommentZoo` always did. The three
  `ImportStatements` expectations are what `geng fmt` makes of them, and the two
  that are the same imports in either order still format to the same import
  block. Each fixture's header, which explains the sorter bug stock's positions
  caused, gains a paragraph saying why that no longer happens. The formatter is
  unchanged for them.
- **Between `type` and `alias`** there is none, because `alias` has no position.
  `geng fmt` put the comment after the one `type alias` token the formatter
  builds, `type alias {- own row -} S =`, which moves it across a keyword. On one
  row the same comment already led the declaration, since that token's width
  covers the columns `alias` occupies. `MakeLogical.processAliasDecl` now says so
  across rows too: when the name is below `type`, the token ends where the name
  starts, so any comment before the name leads the declaration. The expectation
  loses the two blank lines under `{- own row -}`, which were there because stock
  saw the comment as a separate declaration-level item. `type alias` ⏎
  `{- c -}` ⏎ `S =`, `type alias {- d -}` ⏎ `S2 =` and `type` ⏎ `alias -- e` ⏎
  `S3 =` all lead their declaration and are fixed points, checked by hand.

`knownLimitations.md`'s section on a line break inside a declaration's head
described compiler-common#25's blank line under `-- a comment` / `import` ⏎
`String`. `geng fmt` gives no blank line there (checked), and the section now
says the fork's parser fixed it.

**`harness/fmt.py` has a fifth check**, since nothing ran these fixtures through
`geng fmt`. The library's runner is a stock `gren.json` application, and stock
reads neither `.geng` sources nor the fork's parser. Each `.dirty.geng` is
formatted and compared with its `.formatted.geng` byte for byte, and each
`.formatted.geng` must pass `--check`. It runs before the Core comparison, and
`-f` narrows it by `fixtures/<Suite>/<Name>`. Given the old
`AliasKeywordComment` expectation it fails and shows the diff with `-v`.

- **The fixtures**: 371 of 371 reproduced, and every `.formatted.geng` a fixed
  point.
- **`fmt.py`**: 295 sources parse, `--check` agrees and all are idempotent, as
  before.
- **The gates**: nine of nine, run together in 989 s, and `run.py` 966
  case-runs: 835 pass, 33 diverge, 98 skip.

