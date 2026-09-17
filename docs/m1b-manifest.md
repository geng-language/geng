# `geng.toml`, `core`, URL identifiers and `geng.lock`

Status: **survey §MF1–§MF5, written 2026-09-16.** Nothing is built. The questions
that block the work are §MF4, and the checkpoints are §MF3. §MF4.1 is answered
as D289 (§MF6): first-party packages are `github.com/geng-language/`. §MF4.2
is answered as D290: the TOML ports are `geng` branches. Checking them needs
`gren-lang/test` ported first, which `m1b-test.md` surveys (D291). 5a is built
(`m1b-test.md` §TS6). Gilbert took §MF4.3–§MF4.10's leanings on 2026-09-17 as
D295–D302, so every question is answered and 5b starts from them.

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
