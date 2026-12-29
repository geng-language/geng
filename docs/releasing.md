# Releasing the toolchain and the standard library

Status: **plan, written 2026-11-06 on gmktec7; Gilbert answered §RL9 the
same day on nene (§RL10, Dnene8–Dnene11), all but the final package list;
the first release is Linux alone (§RL11, Dgmk42); a source tarball builds
offline on Ubuntu 24.04 and RHEL 8 and 9 (§RL12, Dnene79, 2026-11-30);
how breaking changes are made before and after 1.0 is proposed in §RL13
(2026-12-03); the final package list, where each repository goes, and the
order to 0.1.0 are proposed in §RL14 (2026-12-05), and Gilbert answered
its questions the same day (§RL14.7, §RL14.8, §RL14.10, §RL14.11, Dnene93–Dnene105); §RL14.12 is the plan as it stands. §RL15 is step 1.1, the standard library beside the toolchain (Dnene106–Dnene108); §RL16 and §RL17 are steps 1.2 and 1.3; §RL18 is step 1.4, the breaks (Dnene115–Dnene119); §RL19 is step 1.5, a race that keeps what its readers took (Dnene122). §RL21 is step 2, the repositories, with the fold before 0.1.0 (Dgmk78–Dgmk82), 0.1.0 itself (§RL21.9) and `gren-format` folded in (§RL21.10, Dgmk83). §RL22 is step 1.7, the binary tarball, starting with the C compiler a build finds (Dgmk84); `geng init` and `validate` are fixed (§RL22.6) and `simulation` is standard (§RL22.7); the binary tarball is built (§RL22.8); the gate's images have OTP 27 (§RL22.9); `release/gate.sh` is the release gate (§RL22.13); the cache prunes itself (§RL22.14, Dgmk94) and is one directory (§RL22.15, Dgmk95); `harness/https.py` is the `https://` resolver gate, waiting on the packages' tags and visibility (§RL22.16); the documentation, the release notes and `release/release.sh` (§RL22.17); `Runtime.built` names linux and windows (§RL22.18); Dgmk96, `Geng` in place of `Unicode` (§RL22.19); the standard library says its version once (§RL22.20); §RL22.21 surveys `argparse` as a standard package and `geng` on it, §RL22.22 makes it one (Dgmk97), §RL22.23 moves `geng`'s command line onto it, and §RL22.24 gives it a runner for the BEAM (Dgmk98); §RL22.25 credits what Geng is built from, in `THIRD-PARTY-NOTICES.md` and `LICENSES/` (Dgmk99); §RL22.26 builds the first front end with `compiler/bootstrap.js`, with no seed, and the backend reads every JSON escape (Dgmk100); §RL22.28 pins the backend's Hackage index (Dnene171); §RL22.29 has `validate`, `bump` and `diff` find a package as `install` does (Dnene172), and `geng doc` outside a project shows the whole standard library (Dnene173, `geng-doc.md` §DC25); §RL22.30 publishes and installs a package on gitlab.com, and fixes what that found (Dnene174); §RL22.31 names a new package from its clone and adds `geng package upgrade` (Dnene175); §RL22.32 widens the well-known hosts and lets `~` into names (Dnene176).**
Gilbert asked for this so that applications, starting with
`~/prj/hangil-collab`, can build in CI against a released Geng instead of a
checkout of this tree.

Governing decisions: **D59** (no privileged packages), **D76** (the package
identifier, `packaging.md` K7), **D78** (where packages come from, K9),
**D174** (the toolchain is `geng`, K10), **D307** (where `core` is),
**Dgmk1** (decision numbers per machine, below), **Dnene8–Dnene11** (§RL10),
**Dnene79** (the source tarball, §RL12), **Dnene89** (the `geng` field may
leave its upper bound off, §RL13.2), **Dnene90** (`allow-newer`, §RL13.2).

---

## RL0 · Decision numbers per machine — **DECIDED (Dgmk1)**

**Dgmk1** — 2026-11-06, Gilbert. Two machines now write decisions into this
tree (gmktec7, and the one doing the Windows work), and on 2026-11-06 both had
taken D1072 onward; gmktec7's were renumbered to D1092–D1102 in the merge
(`e81f65dc`). From here, a decision made on gmktec7 is **`Dgmk<N>`**, counting
from 1. The plain `D<N>` numbers up to D1102 stay as they are and are still
referenced by them. The other machine keeps the plain numbers from D1103, or
takes a prefix of its own. `CLAUDE.md` says so.

## RL1 · What is true today, measured

- **The toolchain is built from this checkout.** The command is the front end,
  Gren compiled to JavaScript (`vendor/gren-lang/compiler/app`, 6.3 MB), run on
  Node; it runs the Haskell backend `vendor/gren-lang/compiler/geng` (37 MB),
  named by `GENG_BIN`. The front end no longer downloads a backend (K10).
- **The version is still Gren's.** `vendor/gren-lang/compiler/package.json`
  says `gren-lang` 0.6.6, and applications ask for `geng = "0.6.0 <= v <
  0.7.0"` (`hangil-collab/spike/beam/server/geng.toml`).
- **`core` is a sibling checkout** (`vendor/gren-lang/core`), found beside the
  front end; the npm package's `files` does not ship it (open item "`core` in
  an install", D307).
- **Every first-party package is in `packages/`** (17 of them, all named
  `github.com/geng-language/<name>`) or `vendor/` (`node` 6.x, `test`,
  Gilbert's ported packages), and the organization has **no repositories**
  (open item "Nothing first-party is published"). Every build reaches them
  through `[sources]` paths.
- **The resolver's `https://` path has no gate.** `harness/resolve.py` serves
  `git://` from a local daemon.
- **The two forks are on Gilbert's account:** `gilramir/gren-compiler` and
  `gilramir/gren-lang-core`, vendored here.
- **The gates take long.** All 19 at once ran past the timeouts of `wire` and
  `scaling` under load on 2026-11-06; alone, `wire` took 615 s and `scaling`
  1230 s.

So an application's CI today would have to clone this tree and both forks at
pinned commits, build the Haskell backend and the front end, and point
`[sources]` at the clones.

## RL2 · How Go does it

Go's standard library is **not a set of modules.** It lives in the main
repository (`go.googlesource.com/go`, under `src/`) beside the compiler, and
both are released as one version:

- **One repository, one version.** The standard library has no version of its
  own; `net/http` in Go 1.23 is whatever `src/net/http` was when `go1.23.0` was
  tagged. Its import paths have no host (`fmt`, `net/http`), which is how the
  tool tells it from a module: a first path element without a dot is the
  standard library.
- **Development on `master`.** Every change, compiler or library, is reviewed
  and lands there. A release cycle is six months: about four months open, then
  a freeze (only fixes), then a release candidate.
- **Release branches.** At the freeze's end `release-branch.go1.N` is cut; the
  release is tagged `go1.N.0` on it, and point releases (`go1.N.1`, …) are
  fixes cherry-picked from `master` onto it. Two releases are supported at a
  time.
- **`golang.org/x/…`** (`x/net`, `x/crypto`, `x/text`, `x/tools`, …) are
  separate repositories and ordinary modules with their own semver tags,
  released on their own schedule. They are where code goes that should not be
  tied to the toolchain's cycle, or that is not ready to be frozen into the
  standard library's compatibility promise; some of it moves into the standard
  library later (`x/exp/slices` became `slices` in Go 1.21).
- **The standard library depends on `x` by vendoring.** `src/go.mod` (module
  `std`) and `src/cmd/go.mod` require pinned versions of a few `x` modules, and
  their code is copied into `src/vendor/` and `src/cmd/vendor/` and renamed
  under `vendor/golang.org/x/…`. Updating them is a commit to the main
  repository, so a released toolchain never fetches anything to build its own
  library.
- **The toolchain is itself versioned per project.** Since Go 1.21 a `go.mod`
  says `go 1.22` (the language and minimum toolchain) and may say `toolchain
  go1.22.3`; an older `go` command downloads the named toolchain, published as
  the module `golang.org/toolchain`, and runs it.

The point for Geng: Go keeps **one repository and one version** for everything
that must move together, and uses **separate repositories only for what must
not**.

## RL3 · The standard library — **DECIDED (Dnene8)**

Most of what Geng would call its standard library already moves with the
compiler, not beside it:

- `core` is tied to one compiler version by `@prim` (C13); K7 already makes it
  the one package without a host.
- The platform packages carry the runtimes' externs, and the runtimes change
  with the backends: `os` with the C runtime embedded as `Geng.C.Runtime`
  (`harness/native.py --embed`), `beam` with the BEAM backend's calling
  convention, `browser` with the JavaScript the front end emits (`source-emit.md`).
- They are developed in this one tree today, changed in the same commits as
  the compiler, and tested by the same gates.

Publishing each as its own repository would split those commits across
repositories and release them in lockstep by hand, which is the friction K2
was decided to avoid. **The proposal is Go's model:**

1. **The standard library ships in the toolchain** and versions with it, as
   `core` does now. Its packages lose the host, as Go's do (§RL3.1 lists
   them). A manifest does not list them under `[dependencies]` (as `core` is
   not listed); the `geng = "…"` range picks them. This narrows **D59**: the
   standard library is privileged in distribution (it comes with the
   compiler) but not in the language (it uses `@extern` like any package).
   K7's rule "a first element with no dot is toolchain-distributed" already
   allows it; only "exactly one such package" changes.
2. **Development stays in this tree**, on `main`, as now.
3. **Packages that need not move with the compiler are ordinary hosted
   packages,** each its own repository with its own tags: Go's `x`. A
   standard library or internal package that depends on one carries a
   pinned copy of it, as Go's `src/vendor/` does, so a released toolchain
   fetches nothing to build itself.
4. **The compiler's own Geng packages are internal:** built into the
   toolchain, not offered to applications.

### RL3.1 · Which packages — **proposed**

The test: a package is standard if it must change in step with the compiler,
because it carries a runtime's externs, because the toolchain writes code
against it, or because another standard package needs it. Anything that
could be released on its own schedule is hosted.

**Standard (14),** shipped in the toolchain:

| Package | Why |
|---|---|
| `core` | tied to one compiler by `@prim` (C13) |
| `node`, `browser`, `beam`, `os` | the platforms; their externs are the runtimes' |
| `stream`, `url` | `node` needs both; Go has `net/url` |
| `log` | OTP's logger on the BEAM, standard error elsewhere; Go has `log` |
| `crypto` | externs per runtime; Go keeps crypto standard |
| `protobuf` | `geng generate protobuf` is in the toolchain and writes code against it, so the two version together (Go keeps protobuf out because its generator is out too) |
| `test`, `test-tasks`, `test-runner-node`, `test-runner-beam`, `test-runner-os`, `test-tasks-node` | Go's `testing` is standard; the runners are per runtime |

**Internal,** built into the toolchain: `beam-backend`, `c-backend`,
`core-wire`, `own`, `refine`, `compiler-common`, `compiler-node`. Go exposes
its parser and syntax tree (`go/ast`, `go/parser`); these could be offered
later for tools, once their shape settles.

**Hosted,** Gilbert's: `gren-toml`, `gren-argparse`,
`gren-civil-time`, `gren-diff`, `gren-format-lib`, `gren-i18next`, and the tools
`gren-unit-node`, `gren-format`, `gren-coverage-node`. The toolchain needs
`gren-toml` (reading `geng.toml`) and carries a pinned copy of it;
applications get these as hosted packages at whatever version they ask for.

`gren-bignum` is not among them. Its `BigInt` and `BigDecimal` moved into
`core` (`m4-refine-wrap.md` §WR35.3, Dgmk30), and on 2026-12-04 its `geng`
branch was retired: its checkout left `vendor/` and the source tarball, so
no Geng project can see two modules named `BigInt` or `BigDecimal`. Its
`main` branch stays a stock Gren package.

**Gilbert, 2026-11-06:** some of his libraries should be standard from the
first release, TOML among them; he will update this list. Go's standard
library has the counterparts of three (`math/big` for bignum, `time` for
civil-time, `flag` for argparse), and a library the toolchain itself needs,
as TOML is, is already tied to its versions.

**`gren-i18next` (Dnene43, 2026-11-10).** Gilbert's port of elm-i18next:
translations as flat dotted keys, `{{name}}` placeholders, and a list of
languages tried in order. Gilbert asked for it to be ported to Geng and
used for puritty's settings window in English and Korean, and in time
added to the standard library. It is vendored as the others are
(`vendor/gilramir/gren-i18next`, branch `geng`, pinned at its `main`).
The port changed one thing in the module: `customReplace` compared two
`CustomTranslationElement a` with `==`, which asks for equality on the
replacement type and which Geng's classes refuse as ambiguous, so it
matches the placeholder by name instead. The suite (`suites` gate,
`i18next`) passes 34 of 34 on node, the BEAM and native, as stock Gren
0.6.6 does. It is hosted until the list above is revised; its examples
are still Gren browser apps and are not built.

What it costs: a fix to a standard library package waits for a toolchain
point release (Go accepts this and makes point releases cheap); the corpus's
manifests and goldens rename every `github.com/geng-language/<std>` once.

The alternative kept in view: one repository per package (flat, today's
names), with a **release manifest** in the toolchain naming the exact version
of each that a toolchain release was tested with, and the tarball carrying them
pre-fetched. It keeps D59 whole, at the cost of tagging up to 12 repositories
per release and of commits that span them.

## RL4 · The toolchain release — **proposed**

- **The version is Geng's own**, starting at **0.1.0** (Dnene9), not
  continuing from Gren's 0.6.6. `core` and the standard library take the
  same number.
- **One tarball per platform**, `geng-<version>-<os>-<arch>.tar.gz` (a `.zip`
  on Windows): the front end, the backend, `core`, the standard library, the
  C runtime's sources and the licences, laid out so the front end finds
  everything relative to itself (which settles D307's open item). A
  `SHA256SUMS` file beside them.
- **Platforms, first:** `linux-x64` only, a toolchain that cross-compiles
  (Dgmk42, amending Dnene11): a Windows program is built from Linux with
  D1062's target, and the toolchain itself on Windows comes later, with
  macOS. `linux-arm64` when asked.
- **Where:** GitHub releases of `github.com/geng-language/geng` (Dnene10),
  tagged `v0.1.0`.
- **Installing:** download, check the sum, unpack, put `bin/` on the path. An
  install script and a devbox or Nix package can come later. An npm package is
  possible (it is how Gren ships) but would have to carry the backend per
  platform.
- **The forks:** a release builds from tagged commits of the compiler and
  `core` forks; they move to the `geng-language` organization when it is set
  up.
- **The toolchain is native applications** (Gilbert, 2026-11-16): what a
  user installs runs natively, not on node, the refinement checker among
  it. Today the CLI is the fork's `app` on node, and the checker runs on its
  worker (`m4-refine-wrap.md` §WR17), about four times slower than the same
  checker built natively: a step of 300 fields and 3,000 names is 6.1 s
  natively and 25 s through the CLI (§WR19). `bench/refine/wide-records/driver`
  is that native checker, reading a build's staged Core, but only the bench
  runs it.

## RL5 · Development and release flow — **proposed**

Go's, scaled down:

- `main` is development. A release is tagged on `main` while there is no
  release branch; the first point release that needs one cuts
  `release-0.1`, and fixes are cherry-picked onto it from `main`.
- No fixed cycle before 1.0. A release when an application needs something,
  as hangil-collab does now.
- Before 1.0 a minor version (0.1 → 0.2) may break; a point release may not.

## RL6 · CI for this tree — **proposed**

- **Every push:** the fast gates, the corpus on every target (`run.py`),
  `core-golden`, `fmt`, `resolve`, `browser`, on Linux.
- **A release tag:** every gate, including `wire` and `scaling`, one at a
  time; then the two platform builds, each running the corpus on its
  platform before it is uploaded. A gate's failure stops the release.
- **A gate for fetching over `https://`** against a real host, before any
  application depends on it (RL1).
- GitHub's hosted runners for Linux; Windows's and macOS's when their
  toolchains come (Dgmk42).

## RL7 · What changes for an application

For `hangil-collab`:

- `geng.toml` says `geng = "0.1.0 <= v < 0.2.0"`, lists no standard library
  package, and has no `[sources]` paths into this tree.
- Its CI downloads `geng-0.1.0-linux-x64.tar.gz`, checks the sum, and builds.
  The version it downloads is written once, in the repository.
- `geng.lock` records the commits of any hosted packages it uses, as K9 has it.

## RL8 · Steps

1. Decide §RL9. *Done but for §RL3.1's list (§RL10).*
2. Make the toolchain find `core` and the standard library relative to
   itself, and build the tarball locally (`scripts/dist.py`), on Linux.
3. Build the toolchain as native applications (§RL4), the refinement
   checker included, so that a release carries no node.
4. Rename the standard library packages (if RL3 is agreed); move the goldens.
5. A gate that installs the tarball into an empty directory and builds a
   corpus program with nothing from this tree on the path.
6. CI: the fast gates on push; the release workflow on a tag, on Linux
   (Dgmk42).
7. The `https://` resolver gate.
8. Tag `v0.1.0` in `geng-language/geng`; hangil-collab's CI uses it.

## RL9 · Questions for Gilbert — **answered (§RL10)**

1. **The standard library in the toolchain (RL3), or one repository per
   package with a release manifest?** Leaning: in the toolchain, Go's way.
2. **Which packages are standard, and which are hosted?** Leaning: §RL3.1's
   lists. Gilbert will move some of his libraries into the standard list,
   TOML among them.
3. **0.7.0 as the first version?** Leaning: yes.
4. **Does the tree move to `github.com/geng-language/geng`, with the two
   forks?** Leaning: yes, when the organization is set up; until then
   releases on `gilramir/geng-lang`.
5. **The first platforms:** Linux x64, macOS arm64, Windows x64? Leaning: yes.

## RL10 · Gilbert's answers (2026-11-06, on nene)

1. **Dnene8 · The standard library ships inside the toolchain** (§RL3), Go's
   way, as leaned. Which packages are in it is not decided: §RL3.1's lists
   stand as the proposal, and Gilbert will move some of his libraries, TOML
   among them, into the standard one.
2. **Dnene9 · The first release is 0.1.0**, not 0.7.0: Geng's numbers start
   again rather than continuing Gren's. Every manifest in this tree and
   puritty says `geng = "0.6.0 <= v < 0.7.0"` (151 of them, counted
   2026-11-06), and the front end's `package.json` says 0.6.6; the release
   moves them all, beside §RL8 step 4's renaming.
3. **Dnene10 · The tree moves to the `geng-language` organization**, most
   likely as `github.com/geng-language/geng`, with the two forks. Releases
   come from there, so §RL8 step 8 waits on the organization.
4. **Dnene11 · The first platforms are Linux x64 and Windows x64**; macOS
   comes later. §RL4 and §RL6 drop macOS from the first release and its CI.
   *Amended by Dgmk42 (§RL11): the first release is Linux x64 alone, a
   toolchain that cross-compiles.*

Open: §RL3.1's final list.

## RL11 · Dgmk42 · The first release is a Linux toolchain that cross-compiles

Gilbert, 2026-11-20, on gmktec7: the first release delivers a toolchain for
`linux-x64` only, one that can cross-compile (a Windows program built from
Linux, D1062). It amends Dnene11's first platforms, which named Windows x64
beside Linux: the compiler on Windows (D1063) and the dev setup there
(D1064) no longer come before the first release. §RL6's release workflow
builds on Linux alone.

The order before it, as Gilbert set it the same day: puritty's latest work,
pushed from nene, is pulled here and built, its build problems fixed and
more of its code refined with what the checker now reads; then the standard
library's contents (§RL3.1) are decided; then §RL8 step 2.

## RL12 · Dnene79 · A source tarball that builds offline on Ubuntu and RHEL

Gilbert, 2026-11-30, on nene: the release includes a source tarball a user
can build, and it must build on Ubuntu and on RHEL 8 and 9. The plan is
flexible; this section is the first experiment, and it works.

**What is in it** (`release/src-tarball.py`, 11.7 MB, 2,660 entries): this
tree's layout, so every `[sources]` path in a manifest resolves unchanged.
Each checkout contributes what git tracks at its HEAD: `packages/` and
`LICENSE` from this tree, the compiler, `core`, `node`, `compiler-common`,
`compiler-node`, `test` and `test-runner-node` forks, and eight of Gilbert's
libraries. Beside them:

- **The seed,** `vendor/gren-lang/compiler/app`. The front end is Geng
  compiled to JavaScript, and only a front end can build it (D134, the
  comment at the top of `build_front_end.sh`). The tarball's build makes a
  new front end with the seed, then makes it again with the new one, and
  `build_front_end.sh` refuses the result unless the two agree byte for byte.
  `build.sh` then says whether the result is the seed. So the script refuses
  a seed the checkout's sources do not build back into itself; the first
  attempt found the local seed two days stale.
- **`hackage/`,** the 44 Haskell packages the backend's plan takes from
  Hackage (GHC supplies 16 more), as their source tarballs, with a
  `constraints` file pinning each version. `build.sh` points cabal at the
  directory as a `file+noindex` repository, through a cabal config naming
  nothing else. cabal's default config names Hackage, and cabal then fetched
  Hackage's index even with the project naming another repository.
- **Hackage's revisions.** 10 of the 44 have a revised `.cabal` on Hackage,
  usually with widened bounds, and the plan was solved against those. The
  original in the tarball does not resolve: `vector-stream` 0.1.0.1 asks for
  a `base` older than GHC 9.10's. The script copies each package's latest
  revision out of cabal's `01-index.tar` and puts it beside the tarball as
  `NAME-VERSION.cabal`, which cabal 3.12 reads in a `noindex` repository.
- **`SOURCES`,** each checkout's commit. **`VERSION`,** `0.1.0-dev` for now.
- **`release/tree/`:** `build.sh`, `README.md` and `examples/hello`.

The tarball's bytes depend only on its contents: names sorted, owners and
times fixed. Two runs gave the same sha256.

**Building** (`build.sh`) needs GHC 9.10, cabal 3.12, Node 22 or later, a C
compiler, and GMP, libffi and ncurses headers. `./build.sh` builds the
backend and then the front end. `./build.sh install PREFIX` copies:
- the two halves to `PREFIX/lib/geng/bin`;
- the library packages beside them, in the same layout;
- a `sources.toml` with one `[sources]` line per library package (`core`
  excepted, since a manifest may not name it);
- the pages `geng help` reads, from the fork's `help/`, to `PREFIX/lib/geng/help`
  (`geng-doc.md` §DC19, Dgmk57);
- `PREFIX/bin/geng`, a shell script setting `GENG_BIN`, `GENG_CORE` and
  `GENG_HELP`.

`./build.sh check PREFIX` builds `examples/hello` for Node and natively, with
clang and with gcc, and runs each.

**Measured** (`release/try.sh`): the 2026-11-30 tarball was built in a fresh
image of each distribution with `--network=none`. Each image holds only the
distribution's packages, plus GHC and cabal from ghcup and Node from
nodejs.org (`release/containers/`). AlmaLinux stands in for RHEL, as puritty's
builds use it.

| Distribution | glibc | build | install and check | front end | hello on Node | native, clang | native, gcc |
|---|---|---|---|---|---|---|---|
| Ubuntu 24.04.5 | 2.39 | 266 s | 17 s | the seed, byte for byte | ok | ok (18.1.3) | ok (13) |
| AlmaLinux 8.10 | 2.28 | 262 s | 16 s | the seed, byte for byte | ok | ok (22.1.8) | ok (8) |
| AlmaLinux 9.8 | 2.34 | 267 s | 15 s | the seed, byte for byte | ok | ok (22.1.8) | ok (11) |

Two notes on these results:
- Each front end was built with Node 22.23.5 against a seed made with the
  devbox's 22.23.2, and every one came out byte for byte the same.
- One image failed to build: Alma 9's `curl-minimal` conflicts with
  installing `curl`, and it provides the command anyway.

**What the experiment turned up for the release:**

1. **An application lists a `[sources]` path for every package it reaches,
   not only its own dependencies.** A Node program needs `stream` and `url`
   too, as `node` reaches them. `sources.toml` stands in for that here. The
   standard library coming with the toolchain (Dnene8, §RL8 step 4) removes
   it for the standard packages.
2. **The installed command is a wrapper.** The front end finds `core` beside
   its `bin/` (D297), but not the backend. §RL8 step 2 makes it find both, and
   the standard library, relative to itself.
3. **`GENG_CC` defaults to `clang`.** A machine with only gcc, the common
   case on RHEL, has to set `GENG_CC=gcc`. Every gcc here, 8 included,
   builds the hello program. The front end could try `cc` when `clang` is not
   there.
   *Fixed by Dgmk84 (§RL22.1, 2026-12-14): clang, then gcc, then cc.*
4. **`--output=hello.js` makes a module that does nothing when run,** and
   `--output=hello` makes a script with a `#!/usr/bin/env node` line but
   without its execute bit.
5. **The hint links still point at `gren-lang/compiler` 0.6.6,** and the
   front end's version is still Gren's (Dnene9).
6. **`~/.cache/geng` keeps one directory per compiler build.** This machine
   has hundreds. A user who upgrades accumulates them, so the release wants
   them pruned.
7. **No BEAM check.** None of the images has Erlang, and the check skips it.
8. **The tarball's library is everything in `packages/`,** internal packages
   included, until §RL3.1's list is decided.

**Next, by this measure:**
- A binary tarball built from the same tree in the AlmaLinux 8 image, since
  glibc 2.28 is the oldest of the three. Whether its backend runs on all three
  depends on the shared libraries GHC links, which is the next thing to
  measure.
- §RL8 steps 2 and 4, which remove the wrapper and `sources.toml`.

## RL13 · Breaking changes before and after 1.0 — **proposed**

Gilbert, 2026-12-03, on nene: after 0.1.0, Geng will keep changing in ways
that break code, and he does not want to spend several major versions doing
it, since 1.0 should mean the first production release. His own step is to
take packages out of the standard library so they version on their own (they
can come back later). This section is what else answers the worry. Nothing
in it is decided; each item becomes a decision when Gilbert agrees to it.

### RL13.1 · 0.x is the time for breaking

Semver gives a 0 major version no stability promise, and §RL5 already says a
0.x minor release may break and a point release may not. So the breaks go
into 0.2, 0.3, … for as long as they are needed, and the major number is not
spent until 1.0. Rust broke its 0.x minors for about three years before 1.0
(2015); Zig is still 0.x.

What makes this work is saying so before anyone asks:
- **The site and the README say it:** each 0.x minor release may break
  programs; a point release does not.
- **Each release's changelog has a *Breaking* section,** one entry per
  break, each with what to change (and the `geng fix` rule for it, §RL13.4).
- **1.0's criteria are written down here,** so 1.0 is a milestone and not a
  mood: which features are settled, which platforms are released, and how
  long a run of releases has gone without a break. To be filled in with
  Gilbert.

### RL13.2 · The `geng` field: the author's range, open by default — **DECIDED and built (Dnene89, Dnene90)**

**Today** an application or package says `geng = "0.6.0 <= v < 0.7.0"`
(`packaging.md` K8, as Gren's `gren-version`), and the front end refuses a
dependency whose range does not hold the running compiler
(`Terminal/PackageInstall.geng`, `PackageInstallIncompatibleCompiler`).
All 201 manifests in this tree and puritty say that one range (counted
2026-12-03). `geng init` writes it: `SemanticVersionRange.compatibleWith
Meta.version`, which for a 0.x compiler is up to the next minor.

**What it costs after a release:** every 0.x release puts every published
package outside its range, whether or not anything it uses changed, so each
one has to be edited and tagged again before any application can move to
the new compiler. Elm's and Gren's ecosystems pay this at every compiler
release.

**Proposed (Gilbert, 2026-12-03): the author decides.** The field stays a
range, and a package says what it knows: `geng = "0.1.0 <= v"` for "written
for 0.1.0, built by anything newer", or `geng = "0.1.0 <= v < 0.3.0"` for
"what I use goes away in 0.3.0". An upper bound is something an author adds
on purpose, when a break that touches the package has been announced. A
newer compiler that does break an open-ended package gives the ordinary
compile error, with the `geng` line saying which version the package was
written for and which `geng fix` rules apply (§RL13.4).

A free choice only answers the worry with three things beside it:

1. **The range syntax accepts an open upper bound.** Today it cannot:
   `SemanticVersionRange` (`compiler-common`) is `{ lower, upper }`, and
   `fromString` wants both. It has to be in 0.1.0's compiler, since a
   0.1.0 compiler cannot read a syntax that comes with 0.2.0. Only the
   `geng` field needs it; whether a dependency's range may be open is a
   separate question, left as it is.
2. **`geng init` writes the open form,** `<this version> <= v`. Most
   authors keep the line `geng init` wrote, so its default is the ecosystem's
   policy in practice: if it keeps writing `compatibleWith`, almost every
   package goes stale at each release, as now.
3. **An application can overrule a dependency's upper bound.** An upper
   bound is a guess about a compiler that does not exist yet, and an author
   may have moved on by the time it is wrong. Haskell has argued about
   upper bounds for a decade; Hackage's metadata revisions and cabal's
   `--allow-newer` exist because cautious bounds blocked builds that would
   have worked. Proposed: `allow-newer = ["<package>", …]` in the
   application's manifest, naming each dependency whose `geng` bound it
   ignores, since the application's author is the one who can test the
   result. A package's manifest may not say it.

Making the change before 0.1.0 is the parser, `geng init`, the override, and
one rewrite of the manifests, which §RL10's renumbering (Dnene9) rewrites
anyway; after release, the open form would be unreadable by every compiler
already installed.

**Dnene89** — 2026-12-03, Gilbert: build parts 1 and 2. Part 3,
`allow-newer`, stays proposed. What was built:

- **`SemanticVersionRange`** (`compiler-common`) holds `upper : Maybe
  SemanticVersion`. `fromString` reads `0.1.0 <= v`, `toString` writes it
  back, `contains` holds every version from the lower bound up, and
  `atLeast` makes one. `upperBound` answers a `Maybe`. `fromString` now
  refuses bounds out of order (`2.0.0 <= v < 1.0.0`), which it used to
  accept as an empty range. `intersect` is now the higher lower bound and
  the lower upper bound. Before, when the left range ended later, it took
  the *lower* of the two lower bounds. Nothing outside its tests called it.
  The suite has seven more cases, 525 in all.
- **Only the `geng` field takes the open form.** `Compiler.Outline` reads
  `geng` with a decoder that allows it. A dependency's range still has to
  have both bounds, and an open one is refused with "is not a version range,
  like 1.0.0 <= v < 2.0.0".
- **`geng init` writes `<major>.<minor>.0 <= v`.** It drops the patch, as
  `compatibleWith` did.
- **The backend carries a package's range as text.** The front end hands the
  backend the outline as `gren.json`, and the backend decoded a package's
  `gren-version` as a `Gren.Constraint`, which has two bounds. It never read
  the value, so `PkgOutline` now keeps it as the string it was given.
- **Measured through the CLI** (`geng make`, Node application, 2026-12-03):
  - An application at `0.6.0 <= v` builds, and so does one at
    `0.6.0 <= v < 0.7.0`.
  - One at `0.7.0 <= v` is refused by the 0.6.6 compiler, with "INCOMPATIBLE
    COMPILER … in the 0.7.0 <= v version range".
  - A dependency written `6.1.3 <= v` is refused when the manifest is read.
  - A package at `0.6.0 <= v` builds, and so does an application depending on
    it through `[sources]`.
  - `geng init` could not be run end to end from the sandbox: it fetches the
    platform package from github.com.

**Dnene90** — 2026-12-03, Gilbert: build part 3, `allow-newer`. What was
built:

- **`allow-newer = ["<package>", …]` goes in `[application]`.** It is read
  into `AppOutline.allowNewer` and written back when the manifest is
  rewritten. Each entry has to be a package identifier, and none may be
  listed twice. A package's manifest refuses the key, since its table takes
  only the keys it knows.
- **The application overrules only the upper bound** (`Terminal.PackageInstall`).
  A package listed there builds with any compiler from its range's lower
  bound up. A package whose lower bound is above the compiler is still
  refused, because it uses something newer.
- **An entry that names no package in the build is refused,** as UNUSED
  ALLOW-NEWER. A misspelled entry would otherwise overrule nothing and say
  nothing.
- **The refusal says how to overrule it.** When an application's compiler is
  past a package's upper bound and not below its lower bound, INCOMPATIBLE
  PACKAGE ends with the `allow-newer` line to add. A package project, and a
  compiler below the lower bound, get no such hint.
- **Gated:** `corpus/resolve/allow-newer` steps through all three: refused
  with the hint, refused as unused while misspelled, and built once it names
  the package. A second dependency in that case has an open `geng` range.
  Checked through the CLI as well: listed twice, not a package identifier, a
  lower bound above the compiler, and the key in a package's manifest are
  each refused.

### RL13.3 · After 1.0: the field becomes the language edition

The same field is where editions go when 1.0 is out: its lower bound
names the edition the package is written in. Rust has broken syntax
three times (2018, 2021, 2024) without a 2.0: each crate names its edition,
the compiler accepts every edition, and crates of different editions link
together. Go uses the `go` line the same way to change semantics per module
(the loop variable in Go 1.22). For Geng the shape would be: after 1.0,
a breaking change to the language is made in a new edition, and the old
one keeps compiling; a breaking change to a standard library package is a
new package or a new module beside the old one, as Go's `math/rand/v2`
was. Nothing is built for this before 1.0; §RL13.2's field is what leaves
room for it.

### RL13.4 · `geng fix` with every break

A break that comes with a rewrite costs a user one command. Go's `go fix`
and Elm's `elm-upgrade` did this. Geng's formatter already parses and prints
every source file (`m1a-fmt.md`), so a fix rule is a
rewrite of the syntax tree it already has. Proposed: a 0.x release that
breaks something either ships a `geng fix` rule for it or says in the
changelog why it cannot be mechanical. Once there are users the
"no users, no migration" rule ends, and this replaces it.

### RL13.5 · Experimental features are opted into

A feature whose shape is still moving (the refinement checker's
annotations, the ownership checker's, a new platform API) can be named in
the manifest to be used: `[experimental] features = ["refine"]`. A change
to it is then not a break of the release, because the user chose it as
something that may change; when it settles, the name stops being needed.
Rust's nightly features are this. It is a choice in the manifest, not a
warning, so it fits the no-warnings rule.

### RL13.6 · Which packages leave the standard library

Gilbert's own step, and the test from §RL3.1 says which can: a package may
leave only if it need not change in step with the compiler.
- **Must stay:** `core` (`@prim`, C13), the platforms `node`, `browser`,
  `beam`, `os` (their externs are the runtimes'), the packages they need,
  `protobuf` (the toolchain writes code against it), and the test runners.
- **May leave:** the pure libraries, which can ship on their own schedule
  with their own versions.

The model is Go's `golang.org/x` (§RL2): the leaving packages are hosted
under one name, say `github.com/geng-language/x/<name>`, each with its own
`<path>/v<semver>` tags (K7), and one moves into the standard library when
its API has settled, as `x/exp/slices` became `slices` in Go 1.21. A library
the toolchain itself needs (TOML) still ships pinned inside it, as §RL3.1
has `gren-toml`; an application asking for it gets the
hosted version it names.

For their version numbers to mean anything, `geng diff` and `geng bump`
(K4) have to work on them before the first is tagged, so that an accidental
break in a minor release is caught by CI and not by a user. §RL4's "core
and the standard library take the same number" then holds only for what
stays.

### RL13.7 · Make the known breaks before 0.1.0

`warts.md` and `open-items.md` already list things that are planned to
change. Each one made before 0.1.0 costs no user anything. The ones left
go into 0.1.0's release notes as *planned for 0.2*, so a user meeting the
break was told.

### RL13.8 · Steps

1. §RL13.2 is built: the open upper bound and `geng init`'s default
   (Dnene89), and `allow-newer` (Dnene90). Still to do: rewriting the
   manifests to the open form, which Gilbert will do when the version moves
   to 0.1.0, with §RL8 step 4.
2. Write 1.0's criteria into §RL13.1.
3. The `x` name and which packages go there (§RL13.6), with §RL3.1's list.
4. `geng diff` and `geng bump` on a hosted package, gated.
5. `geng fix`, with its first rule, before 0.2.0 (§RL13.4).
6. The `[experimental]` table, if §RL13.5 is wanted, before 0.1.0, so that
   the features it covers are marked from the first release.

## RL14 · From checkouts to a released 0.1.0 — **proposed**

Gilbert, 2026-12-05, on nene. puritty 0.4.0 is published, and Story Point
Saloon (`~/prj/story-point-saloon`, `gilramir/story-point-saloon`, running at
`https://hangil.app/saloon/`) is published too, with Geng on both the BEAM and
the browser. The order from here: **(1)** get Geng 0.1.0 ready, **(2)** make
puritty and the saloon build with the released Geng and not with this
checkout, **(3)** release 0.1.0. Before (1) can start, three things need
deciding: §RL3.1's package list, where each piece of code ends up, and what
the names and versions become. This section proposes all three. Nothing in
it is decided until Gilbert answers §RL14.6.

### RL14.1 · What exists, measured 2026-12-05

**Repositories:**

| What | Where | Visibility | Geng work on |
|---|---|---|---|
| This tree (docs, corpus, harness, bench, `packages/`, `release/`) | `gilramir/geng-lang` | **private** | `main` |
| Forks of `gren-lang`: `compiler`, `core`, `node`, `test`, `test-runner-node`, `compiler-common`, `compiler-node` | `gilramir/gren-*` (7 repositories) | public forks | `geng`; `main` is upstream's |
| Gilbert's libraries: `gren-toml`, `gren-civil-time`, `gren-argparse`, `gren-diff`, `gren-format-lib`, `gren-i18next`, `gren-unit-node`, `gren-format`, `gren-coverage-node`, `gren-bignum` | `gilramir/gren-*` (10 repositories) | public, his own | `geng`; `main` is the Gren package |
| `blaix/gren-effectful-tests` (a test dependency) | `gilramir/gren-effectful-tests` | public fork | `geng` |
| The site | `geng-language/geng-language.github.io` | public | `main` |

The `geng-language` organization holds the site and nothing else.

**This tree's tracked files:** 6,087 files; 39 MB packed. The largest are
`harness/core-golden`'s goldens (six files of 26 to 56 MB, uncompressed).
Some files name the machines: `gmktec7` appears in 15, `beelink1` in 8, and
`/home/gram` in 49. No key or private-key header appears anywhere.

**`packages/`** holds 19 packages, all named `github.com/geng-language/<name>`.
`explore` (0.2.0) and `sat` came after §RL3.1 was written.

**What the two applications reach** (their manifests, 2026-12-05):
- **puritty:** `os`, `node`, `test`, `stream`, `url`, `explore`;
  `gren-toml`, `gren-civil-time`, `gren-argparse` (with `/os` and `/node`),
  `gren-i18next`, and `gren-unit-node` (with `/node`). Its own packages
  (`puritty-vt`, `-tmux`, `-ssh`, `-ssh-crypto`, `-text`, `-x11`, `-win32`)
  stay in puritty.
- **Story Point Saloon:** `browser`, `beam`, `gren-i18next`, and its own
  `shared`.

Every one of these is reached through a `[sources]` path into this checkout.

**What the toolchain itself needs:** `gren-format-lib` (`geng fmt`) and
`gren-toml` (`geng.toml`, through `compiler-node`), plus `gren-civil-time`,
which `gren-toml` depends on.

### RL14.2 · The standard library: the final list, proposed

The test is §RL3.1's. A package is standard only if it has to change in step
with the compiler. There is a second aim, from §RL13.6: keep the standard
library small, so that what can carry its own version does.

**Standard (17, or 19 with §RL14.7's two)** ships in the toolchain. Names have no host, and the
version is the toolchain's:

| Package | Why |
|---|---|
| `core` | `@prim` (C13) |
| `node`, `browser`, `beam`, `os` | the platforms; 34 of their modules hold the runtimes' externs |
| `stream`, `url` | `node` needs them |
| `crypto`, `log` | an extern per runtime |
| `protobuf` | `geng generate protobuf` writes code against it |
| `test`, `test-tasks`, `test-tasks-node`, `test-runner-node`, `test-runner-beam`, `test-runner-os` | the test runners are per runtime, and `test` is what they run |
| `compiler-common` | the parser and syntax tree, for programs that read Geng (Dnene93, §RL14.7) |
| `format`, `compiler-node` | proposed with it (§RL14.7) |

**Internal (8)** is built into the toolchain and not offered to
applications: `beam-backend`, `c-backend`, `core-wire`, `own`, `refine`,
`sat`. Beside them are pinned copies of `toml` and `civil-time` (§RL3
item 3). *Amended by Dnene93 (§RL14.7): `compiler-common` is standard, and
`format-lib` and `compiler-node` are proposed as standard; at first this
list had all three internal.*

**Hosted (7)** are ordinary packages under `geng-language`, each with its
own versions. These are Go's `x`, with one repository per package:

| Package | From | Note |
|---|---|---|
| `toml` | `gren-toml` | the toolchain also carries a pinned copy |
| `civil-time` | `gren-civil-time` | `toml` depends on it |
| `argparse` (+ `/node`, `/os`) | `gren-argparse` | |
| `i18next` | `gren-i18next` | both applications use it |
| `diff` | `gren-diff` | |
| `unit` (+ `/node`, `/os`) | `gren-unit-node` | renamed, since it runs on `os` too |
| `explore` | `packages/explore` | pure, no externs, already moving on its own (0.2.0) |

`format-lib` was internal here at first, since only the formatter used it.
§RL14.7 proposes making it standard instead.

**Not carried to Geng:**
- `gren-bignum`, retired (§RL3.1).
- `gren-format`, which `geng fmt` replaces.
- `gren-coverage-node`, the harness's coverage tool (`harness/coverage.py`).
  It moves into the tree as a tool and is not released.
- `gren-effectful-tests`, which only the suites of `core` and `argparse` use.
  It stays vendored for them.

**How this differs from what was said before:** on 2026-11-06 Gilbert wanted
some of his libraries standard, TOML among them (§RL3.1). On 2026-12-03 he
wanted a smaller standard library, so that packages version on their own
(§RL13.6). This proposal follows the later aim: none of his libraries is
standard. TOML still ships inside the toolchain, as an internal copy, and can
become standard once its API has settled, the way Go's `x/exp/slices` became
`slices`.

### RL14.3 · Where the code goes

**Proposed: one public repository, `geng-language/geng`, which is this tree
with the seven forks folded in.** Dnene8 and Dnene10 already point here, and
so does D1065 (the standard library in one repository). A change to the
compiler and `core` becomes one commit and not three. A second machine then
needs one clone instead of `scripts/vendor.sh`.

- **This tree moves** by a GitHub transfer of `gilramir/geng-lang` to the
  organization, renamed `geng`. A transfer keeps its history and issues, and
  the old URL redirects. Whether it becomes public with its whole history is
  §RL14.6 Q3.
- **The forks fold in with their history** (`git subtree add` without
  `--squash`, once per fork), so blame still works and upstream Gren can
  still be merged into each prefix. `scripts/upstream-drift.sh` then reads
  upstream's history against the prefix and not against a separate checkout.
- **Proposed layout:**
  - `compiler/` holds the Haskell backend and the front end, from the
    `compiler` fork.
  - `std/<name>` holds the 16 standard packages.
  - `internal/<name>` holds the 8 internal packages and the three pinned
    copies.
  - `tools/coverage` holds the coverage tool.
  - `docs/`, `corpus/`, `harness/`, `bench/`, `release/` and `scripts/`
    stay where they are.
  - Every `[sources]` path and harness path that names `vendor/` or
    `packages/` gets rewritten once.
- **The `gilramir/gren-*` forks stay as they are.** Their `main` branches
  follow upstream, which is still useful for Gilbert's Gren contributions.
  Their `geng` branches get one last commit pointing at the new home.
- **Gilbert's libraries are not renamed.** Each `gilramir/gren-<name>` repo
  is a published Gren package, and its `main` is that package. Renaming the
  repo would move the Gren package out from under the people who use it.
  Instead, each hosted package gets a **new** `geng-language/<name>`
  repository, created by pushing the `geng` branch as its `main`, which
  keeps the history. The Gren repo keeps its `geng` branch, frozen with a
  pointer, or deletes it.

**The alternative:** keep the seven forks as separate repositories,
transferred to the organization as `geng-language/compiler`, `/core`, and so
on. That costs the multi-repository releases §RL3 rejected.

### RL14.4 · Names and versions

- **Standard package identifiers lose the host:**
  `github.com/geng-language/os` becomes `os`. A manifest stops listing them
  under `[dependencies]` (as `core` already isn't), and their `[sources]`
  lines go away. The corpus's manifests and goldens get renamed once (§RL8
  step 4).
- **Hosted identifiers:** `github.com/gilramir/gren-toml` becomes
  `github.com/geng-language/toml`, and `…/gren-argparse/node` becomes
  `…/argparse/node`.
- **Versions start again at 0.1.0** (Dnene9): the toolchain, the front end's
  `package.json` (today `gren-lang` 0.6.6), and every standard and internal
  package (today `core` 7.4.2, `node` 6.1.3, `url` 6.0.0, `test` 5.0.0,
  `test-runner-node` 7.0.0, `compiler-common` 3.0.0, `compiler-node` 5.0.0).
  The hosted packages start at 0.1.0 too. Their identifiers are new, so no
  earlier number has to be kept, and a 0.x version says the package may
  break along with the language (§RL13.1). After that each one moves on its
  own, and `explore` has its first number again.
- **The `geng` field** in every manifest becomes `0.1.0 <= v` (§RL13.8
  step 1).
- **"Gren" in what a user sees** becomes "Geng": the command's version and
  `--help`, the hint links (§RL12 item 5), and the README. Internal names
  (the Haskell `Gren.*` modules, `gren.cabal`) can wait, since no user sees
  them.

  *Done 2026-12-09* (compiler 9313065c, compiler-common b5d0cc3,
  compiler-node bfd9a0b, core 921c9ae, format 192f48d). The version and `--help` already said Geng, and the
  hints already point at `geng help hint`. What still said Gren and now says
  Geng:
  - the compiler's README;
  - the global a JS program's `main`s are exported under: `Geng.Main.init`
    in a page or a node script, as `geng make` writes them, and the message
    for a page that loads two programs with one module name;
  - the syntax error that pointed at `gren-lang/example-projects`, which
    now points at `geng init` and `geng help language`;
  - the summaries of `compiler-common`, `compiler-node` and `format`;
  - 56 lines of doc comments in the standard packages that call the
    language Gren in the present tense ("parsers for Gren patterns", "a
    Gren `Int`").

  What stays:
  - the lines that compare Geng with Gren ("stock Gren", "where Gren had
    one"), and the help pages for Elm and Gren programmers;
  - names of Gren's own things (`Gren.Kernel.<Module>`, `gren-lang/core`);
  - core's `Process` lost the two paragraphs in which Gren's author hoped
    the Gren community would back a bolder concurrency model. The rest of
    its "Future Plans" was that author's essay too, and Gilbert had it
    dropped (2026-12-09).
  - `Compiler.Backend.downloadUrl` still names
    `github.com/gren-lang/compiler/releases`, but nothing calls it: the
    front end never downloads a backend (`Main.geng`: it is `GENG_BIN` or
    one found beside the front end). It goes with the internal names.

### RL14.5 · The order

**A. Decide** §RL14.6.

**B. In this tree, before any repository moves.** Each step goes through the
gates.
1. The toolchain finds `core`, the standard library and the backend relative
   to itself (§RL8 step 2). Standard identifiers lose the host, and manifests
   drop them (§RL8 step 4).
2. The version becomes 0.1.0, and the manifests say `0.1.0 <= v`.
3. Hosted packages take their `geng-language/<name>` identifiers in every
   manifest. They are still reached through `[sources]` paths at this step.
4. A binary tarball (§RL12 "Next"), and a gate that installs it into an
   empty directory and builds the corpus from it (§RL8 step 5).

**C. The repositories.** Creating, transferring and pushing are Gilbert's
steps: the sandbox has no ssh agent, and `gh` here cannot write to the
forks.
5. Scan the history for anything not meant to be public (§RL14.6 Q3), and
   fix what the scan finds.
6. Fold the forks in, move to the layout above, and rewrite `vendor.sh`,
   `push.sh`, `pull.sh`, `fetch.sh` and `upstream-drift.sh` for one
   repository.
7. Transfer the tree to `geng-language/geng`. Create the seven hosted
   repositories and tag each at 0.1.0.
8. Add the `https://` resolver gate against those real repositories (§RL8
   step 7), and CI on push (§RL6).

**D. The applications.** puritty and the saloon:
9. Drop the standard packages from their manifests and every `[sources]`
   path into this tree, and take the hosted packages by version.
10. Build both with a toolchain installed from the step-4 tarball, not yet
    released, and run their tests.

**E. Release.**
11. Write the release notes (*Breaking*, plus what is planned for 0.2,
    §RL13.7). Tag `v0.1.0`; the release workflow builds and uploads it.
12. Give the site a download page, and point the READMEs and CI of puritty
    and the saloon at the release.

### RL14.6 · Questions for Gilbert

1. **The list (§RL14.2):** are your libraries hosted, with TOML pinned
   inside the toolchain, or are some of them standard? Leaning: hosted.
2. **One repository (§RL14.3):** fold the seven forks into
   `geng-language/geng` with their history? Leaning: yes.
3. **Public with history:** does `geng-language/geng` go public with this
   tree's full history (docs, security reviews, `docs/upstream`,
   machine names), or with a fresh first commit, keeping the history
   private? Leaning: full history, after the step-5 scan.
4. **Hosted repositories:** one per package under `geng-language`, created
   from each `geng` branch, with the `gren-*` repos left as Gren packages?
   And is `gren-unit-node` renamed `unit`? Leaning: yes to both.
5. **Versions:** does everything start again at 0.1.0, the hosted packages
   included? Leaning: yes.

### RL14.7 · Gilbert's answers (2026-12-05, on nene)

**Dnene93 · Programs can parse Geng: `compiler-common` is standard, not
internal.** Gilbert wrote `gren-format` on top of `compiler-common`.
`geng fmt` now does that job, but other people will want to write programs
that parse Geng and work with its syntax tree. This is the same thing Go
offers with `go/parser` and `go/ast`. It still passes §RL3.1's test: the
parser has to change whenever the syntax does, so it ships with the
toolchain and takes its version. Shipping it as a separate package would let
a parser and a compiler disagree about the language. Its 22 exposed modules
are the syntax tree (`Compiler.Ast.Source`), the parsers
(`Compiler.Parse.*`), `Compiler.ModuleName`, `Compiler.PackageName`,
`SemanticVersion` and `SemanticVersionRange`, among others.

Two more pass the same test. They are proposed, not decided:
- **`format-lib`, as standard `format`.** A program that writes Geng source
  wants it printed the way `geng fmt` prints it, as Go's `go/format` does.
  It also has to change with the syntax.
- **`compiler-node`.** A tool can read `geng.toml` and `geng.lock` the same
  way the compiler does (`Compiler.Outline`, `Compiler.Lock`,
  `Compiler.Paths`), as Go's `go/build` does. It runs only on Node, and its
  `Cli.*` modules are the command's own and would be hidden or moved out
  first. It uses `toml` to read the manifest. As far as a first reading
  shows, no TOML type appears in its exposed API, so the toolchain's pinned
  copy of `toml` would stay out of sight. That has to be measured: a
  program that uses `compiler-node` and the hosted `toml` together builds
  with two packages that each have a module named `Toml`.

These stay internal for now, and each can be offered later when its shape
settles: `core-wire` (the Core IR), `refine`, `own`, the backends, and
`sat`. `sat` is a pure solver, and it could be a separate package if anyone
asks for one.

**Dnene94 · The repository goes public with its full history.** The scan
(§RL14.5 step 5) still runs before anything is made public. Machine names
(`gmktec7`, `beelink1`, `nene`) and paths under `/home/gram` may stay. The
scan looks for keys, tokens, passwords, and addresses or details about
people other than Gilbert.

**Dnene95 · Every Geng package starts again at 0.1.0.** That covers the
standard and internal packages and every new separate package. §RL14.4 says
so already; this decides it.

**Still open:** Q2 (folding the forks into one repository), and Q4 (one new
repository per separate package, and `gren-unit-node` renamed `unit`).

### RL14.8 · More answers, and two proposals (2026-12-05, on nene)

**Dnene96 · The seven forks fold into `geng-language/geng` with their
history** (§RL14.3, Q2).

**Dnene97 · Each separate package gets a new repository, created from its
`geng` branch. The `gren-*` repositories stay Gren packages, and
`gren-unit-node` becomes `unit`** (Q4). Where each new repository lives is
proposed below.

**Dnene98 · Geng stops following upstream Gren.** Once the forks are folded
in, no one merges upstream's commits or decides on each of them.
`scripts/upstream-drift.sh` and `scripts/upstream-seen.tsv` are retired with
the fold, and so is `CLAUDE.md`'s "Upstream drift" section. If an upstream
change matters later, someone reads its diff and checks the code by hand
then. Reporting stock Gren's bugs (`docs/upstream/`) is a separate thing,
and it stays.

**Proposed: one TOML, made standard, with `civil-time`.** There are two
copies today: the toolchain's pinned one and the separate package. They are
needed because a standard package (`compiler-node`, which reads
`geng.toml`) cannot depend on a separate package that has versions of its
own, since an application could ask for a different version. The only way
to have one copy is to make `toml` standard. `civil-time` comes with it,
because `toml`'s exposed API uses its `Date`, `Time` and `DateTime`
(`Toml.Ast`, `Toml.Decode`). This is what Gilbert wanted on 2026-11-06, and
Go keeps `encoding/json` and `time` in its standard library too. The cost is
§RL13.6's: a fix to either one waits for a toolchain release, and a break
waits for a minor release. TOML 1.0 is a finished spec, so it is mostly the
API that could still change.

**Proposed: what belongs under `geng-language`, and what stays under
`gilramir`.** A package goes under the organization when the project
promises to maintain it as part of Geng: the site documents it and
recommends it, it goes through the gates, and it would still be kept up if
its author stepped away. That is what Go's `golang.org/x` means. Everything
else is a library that one person wrote in Geng. It stays on that person's
account, as `gilramir/geng-<name>`, which keeps the name apart from the
`gren-<name>` it came from. The test, in order:
1. The toolchain or the standard library needs it: standard (now `toml` and
   `civil-time`, as above).
2. The project points users to it as *the* way to do something the
   standard library does not do: under the organization.
3. Otherwise, under its author's account.

By that test:

| Package | Where | Why |
|---|---|---|
| `explore` | `geng-language/explore` | written for Geng's model checking (`m4-model-check.md`); it gets a user guide before release |
| `argparse` | `geng-language/argparse` | the recommended way to write a command-line program; Go has `flag` in its standard library |
| `unit` | `gilramir/geng-unit` | the standard library's test framework is `test`; `unit` is another style |
| `i18next` | `gilramir/geng-i18next` | a port of a particular library's design |
| `diff` | `gilramir/geng-diff` | a general utility; only the formatter's tests use it |

Moving a package from a person's account to the organization later is a
rename, which 0.x allows (§RL13.1).

### RL14.9 · The breaks to make before 0.1.0: a survey (2026-12-05)

This answers §RL13.7. The survey read `warts.md`, the 271 unchecked items in
`open-items.md` (the bodies of the 45 or so that could touch users),
`syntax.md`, `packaging.md`, `state-of-geng.md` and the fork's `help/`. It
lists each change that is planned or wanted, is not yet made, and would
break programs or manifests if it came after the release. Items 1, 4, 5 and
7 were checked with grep against the tree; the others are as the documents
describe them, not tried against the compiler.

| # | Change | Where recorded | Breaks | Size | Leaning |
|---|---|---|---|---|---|
| 1 | Refuse `exposing (..)` on imports and modules (`Type(..)` stays) | `syntax.md` S6, S7 (D64, D65); `help/language.md` already says a later compiler refuses it | syntax: about 300 import lines in this tree and puritty | medium | before |
| 2 | `Process.spawn` and `kill` leave `core` once structured concurrency exists | `warts.md` X14, D248 | `core`'s API | large | 0.2; say so in its doc comment |
| 3 | `runtimes = [...]` and `[runtime.R]` replace `runtime` and `target`; one lock for every runtime | D519 (`m3-native.md` §NA34); no code yet | manifest, lock, CLI | large | 0.2 |
| 4 | `port_` becomes `port` in `node`'s `HttpServer` and `WebSocketServer` | D279 | `node`'s API | small | before |
| 5 | Delete `Json.Value.foldHost`, which nothing calls | `open-items.md` (core's exposed API) | `core`'s API | small | before |
| 6 | `Json.Value`'s derived `Ord`: give `compare` its own stack, or remove it | D293 | `core`'s API | small to medium | decide before |
| 7 | `Os.Env.setExitCode` and `exitWithCode` take `UInt8`, not `Int` | D509, D534 | `os`'s API | small | before |
| 8 | Reserve the `Ext.*` and `Gren.Kernel.*` module prefixes | `open-items.md` §H15 | module names | small | before, if it is a refusal |
| 9 | Review every command and flag; rename the "Core dump" variables | `open-items.md` (CLI review) | CLI | large | renames before, the rest 0.2 |
| 10 | §RL14.4's names and versions | §RL14.4 | manifest, lock, output | large | before (planned) |
| 11 | Review what `compiler-common`, `format` and `compiler-node` expose: `Cli.*`, `Compiler.Ast.Compare`, `Formatter.Audit.*` | §RL14.7 | the new standard APIs | medium | before |
| 12 | The `[experimental]` table | §RL13.5 | manifest | small to medium | not for 0.1.0 (Dnene100) |
| 13 | `.gren/` (the build directory) and `~/.cache/geng/0.6.6/` take Geng's name and version | the fork's `Main.geng`; `packaging.md` | what users put in `.gitignore` | small | before |

Unsure whether still planned: refusing `Debug` inside a package (S8; only
the `--optimize` check on an application's own modules is built), and
enforcing `Source`'s single reader (`warts.md` X15, D245). Two items in
`open-items.md` look done but are not ticked: "`Source`, `main : Task
Never {}`, `core`'s shrink" and `Time.here`'s fixed offset.

### RL14.10 · Decided (2026-12-05, on nene)

**Dnene99 · One TOML: `toml` and `civil-time` are standard.** Gilbert
left this choice to Claude. Two copies of one library, the toolchain's
pinned one and a separate package, are exactly what §RL3.1's retirement of
`gren-bignum` was meant to prevent. Only one arrangement leaves a single
copy: a standard package (`compiler-node`) reads `geng.toml` with it, so it
has to be standard too, and `civil-time` comes along because `toml`'s
exposed API uses its types. The cost is §RL13.6's: a fix waits for a
toolchain release. TOML 1.0 is a finished spec, so the API is the only
thing that could still change. The separate packages are now `argparse`,
`i18next`, `diff`, `unit` and `explore`.

**Dnene100 · The `[experimental]` table is not built for 0.1.0**
(§RL13.5, §RL14.9 item 12). The 0.x rule, under which a minor release may
break, already covers everything still moving. The table can come back
after 1.0, if breaks then need a way around the promise.

**Dnene101 · §RL14.9's split stands.** Items 1, 4 to 11 and 13 are made
before 0.1.0, and items 2 and 3 are planned for 0.2. Refusing `Debug` in a
package and enforcing `Source`'s single reader are still being discussed.

### RL14.11 · Debug, Source, and one test framework (2026-12-05, on nene)

**Dnene102 · `Debug` is refused inside a package** (`syntax.md` S8; until
now only an optimized build refused it, and only in the application's own
modules). Geng has no publish step, since packages come from git by
version, so the refusal is placed where an author and a user each meet the
package:
- **For the author:** `geng package validate` and `geng package bump`
  refuse it. Those are the commands run before tagging a version, which is
  as close to publishing as Geng gets.
- **For a user:** a dependency reached by version is refused when it is
  built, and the error names the package.
- **While working on a library:** a package reached through a `[sources]`
  path may use it in a development build, so a library can be debugged
  from an application, and an optimized build refuses it there too.

Before the check lands, the packages that use `Debug` today (a few files
in `test`, `crypto`, `test-runner-os`, `core` and the internal backends)
are each looked at and changed. *The three places are proposed; Gilbert
asked where, and this is the answer.*

**Dnene103 · `Source`'s single reader will be enforced by the types, in
0.2.** A source splits into a write end that may be shared and a read end
held to one owner by the ownership checker, which already does this for
`Array.Builder`. It comes with 0.2's structured concurrency (§RL14.9
item 2), because two readers need two concurrent tasks. The 0.1.0 release
notes list it as planned.

**Dnene104 · One test framework: Gilbert's, as the standard `test`.**
There were four: `test` (elm-test's `describe`/`test`/`fuzz`), `test-tasks`
(the same, with tasks and deadlines), blaix's `gren-effectful-tests`, and
`gren-unit-node`. Following Go and Python, the standard library has one,
and other runners build on it rather than replacing it:
- **The base is shared by everything:** `Expect`, `Fuzz`, and one test type
  that is a task, as `unit`'s tests are. A pure test is `Task.succeed`.
  `test-tasks`' deadline comes along.
- **`unit`'s style is the surface:** suites, setup and teardown fixtures,
  `runWith` and permissions, with `fuzz` beside `test`.
- **One runner per platform** (node, native, BEAM), with `unit`'s command
  line and report: timings, `-v`, name filters, JUnit XML.
- **A machine-readable event stream**, one JSON line per event as
  `go test -json` writes, for other runners, editors and CI to build on.
- **`geng test`** (D461) finds the suites, so no one writes a `Main`.
- **The elm-style suites are rewritten:** core, node, compiler-common,
  own, refine, sat, url and explore. `test-tasks`, `test-tasks-node`, the
  `test-runner-*` packages, `gren-effectful-tests` and the separate `unit`
  package then go away. This amends Dnene97's `unit` repository.

### RL14.12 · The plan, as it stands

**What ships:**
- **Standard, in the toolchain**, with no host in the name and versioned as
  the toolchain is:
  - `core`
  - the platforms: `node`, `browser`, `beam`, `os`
  - `stream`, `url`, `crypto`, `log`, `protobuf`
  - `test`, with a runner per platform (Dnene104)
  - `compiler-common` (Dnene93); `format` and `compiler-node` too, as
    proposed in §RL14.7, after their exposed modules are reviewed
  - `toml`, `civil-time` (Dnene99)
- **Internal:** `beam-backend`, `c-backend`, `core-wire`, `own`, `refine`,
  `sat`.
- **Separate packages:** `argparse` and `explore` under `geng-language`,
  and `i18next` and `diff` under `gilramir` as `geng-<name>` (§RL14.8's
  test; confirmed, Dnene105).
- **Not carried over:** `gren-bignum`, `gren-format`, the old test packages
  (Dnene104), and the coverage tool, which moves to `tools/`.

**Repositories:**
- `geng-language/geng` is this tree, with the seven forks folded in with
  their history (Dnene96). It goes public with its full history after a
  scan (Dnene94).
- A new repository for each separate package, made from its `geng`
  branch (Dnene97). The `gren-*` repositories stay Gren packages.
- No more tracking of upstream Gren (Dnene98).

**Names and versions:** everything starts at 0.1.0 (Dnene95), the `geng`
field becomes `0.1.0 <= v`, and "Gren" becomes "Geng" wherever a user sees
it (§RL14.4).

**Breaks made before 0.1.0** (§RL14.9, Dnene101, Dnene102):
- refuse `exposing (..)`
- `port_` becomes `port`
- delete `foldHost`
- decide `Json.Value`'s `Ord`
- `UInt8` exit codes
- reserve the `Ext.*` and `Gren.Kernel.*` prefixes
- the CLI renames
- review the new standard APIs' exposed modules
- rename `.gren/` and the cache directory
- refuse `Debug` in packages
- the names and versions above

**Fixed before 0.1.0** (Dnene120, §RL14.13):
- a race loses nothing a reader took, when the reading branch does more
  than pure work after the read, or the read is in a nested race
- a record a `c` row takes or answers has a promised way in and out
  (Dnene146, §RL14.14)
- from the Windows tool's notes (Dnene147, §RL14.15): building for
  Windows is documented and finds its compiler; a `c` row has promised
  helpers for strings, bytes and arrays, and a written pattern for a
  resource it owns; a symlinked source is followed or named; and `geng
  doc` finds a name without its module

**Planned for 0.2:**
- structured concurrency, with `Process.spawn` leaving `core` and
  `Source`'s read end enforced by the types (Dnene103)
- manifests with several runtimes (D519)
- the full CLI review

**The order:**
1. **In this tree, gated at every step:**
   1. the toolchain finds its standard library relative to itself, and the
      standard names lose their host;
   2. `toml` and `civil-time` move into the standard library;
   3. the test framework is merged and the elm-style suites are rewritten;
   4. the breaks listed above;
   5. a race keeps what its readers took (§RL14.13), surveyed first;
   6. version 0.1.0 and the renames;
   7. a binary tarball, and a gate that installs it into an empty
      directory and builds from there.
2. **The repositories** (Gilbert creates, transfers and pushes):
   1. the history scan;
   2. folding the forks in, the new layout, and the scripts;
   3. the transfer to `geng-language/geng`;
   4. the separate packages' new repositories, each tagged 0.1.0;
   5. the `https://` resolver gate, and CI.
3. **The applications:** puritty and the saloon drop every path into this
   tree, take the separate packages by version, move their suites to the
   one framework, and build with the installed tarball.
4. **The release:**
   1. release notes, with *Breaking* and *Planned for 0.2*;
   2. the tag `v0.1.0`;
   3. the site's download page, the standard library's documentation at
      `packages.geng-lang.org/0.1.0/` (Dnene156), and the page of other
      packages (Dnene157);
   4. the applications' READMEs and CI pointing at the release.

**Dnene105 · The separate packages' homes are confirmed** (Gilbert,
2026-12-05): `geng-language/argparse` and `geng-language/explore`;
`gilramir/geng-i18next` and `gilramir/geng-diff`.

**Dnene156 · The standard library's documentation is a site of its own,
kept by toolchain version** (Gilbert, 2026-12-12, `geng-doc.md` §DC24):

- It is made by `geng generate docs --html` (Dnene155) on every standard
  package, into one tree per toolchain release: `0.1.0/`, `0.1.1/`,
  `0.2.0/`, each with every standard package, since they are versioned as
  the toolchain is. `latest/` is the newest. Every version stays.
- What is committed for a release is what the tree keeps of each package
  (`<package>/package.json`: its manifest's name, version, summary and
  groups, its README, and its `docs.json`), not the pages. The pages are
  written from them when the site is deployed, so a fix to the renderer
  reaches every version, and a diff of a release is the documentation's,
  not thousands of generated files'. The renderer has to keep reading what
  older releases kept.
- It lives at `packages.geng-lang.org`, a repository of its own with GitHub
  Pages and a CNAME at IONOS, not under geng-lang.org: the address can stay
  the same if it ever becomes a service, and the versions' data stays out
  of the home site's repository.
- A search engine should land on `latest/`: each version's pages name the
  latest's as canonical, and an older version says it is older. Both are
  built with the second version, when there is one to link.
- Other people's packages have no central renderer: anyone runs the same
  command and publishes the pages where they like. A service that fetches a
  package by its path and tag and renders it, as pkg.go.dev does, waits until
  there are packages enough to want one; the package paths already allow it.

**Dnene157 · Other people's packages and applications are listed by pull
request** (Gilbert, 2026-12-12): a page on the site, made from a data file
with a row each (path, package or application, runtimes, one line, and a
link to its documentation), and a check on each pull request that the
repository is there and its `geng.toml` says what the row says. The rows are
data so that an index made later can start from them.

**Dnene165 · The documentation stays on GitHub Pages until the service is
built, then moves to a VPS under the same name** (Gilbert, 2026-12-13).
Gilbert thought of a VPS for `packages.geng-lang.org`, serving the static
documentation and, later, the service Dnene156 waits on. Since it is not
yet needed, the decision is:

- **Now:** Pages serves the documentation, as Dnene156 says, and as it
  serves `geng-lang.org`. Pages handles TLS, the CDN, updates and uptime.
  Its limits do not bind: one version of the standard library's
  documentation is 6.6 MB in 292 files (the docs gate's build of 0.6.6),
  so the 1 GB soft cap holds over a hundred releases. `latest/` is a copy
  of the newest version, since Pages has no HTTP redirects.
- **When the service is built:** `packages.geng-lang.org` points at the
  VPS. The same deploy copies the rendered tree there instead of to
  Pages, and the VPS serves the static versions beside the service's
  routes, under the same URLs. `latest/` can become a redirect then.
- **Why not both on a VPS now:** the documentation would depend on a
  machine that has to be kept up, and a service that fails or is broken
  into would take it down too. The documentation is what people and
  `llms.txt`'s readers must always reach. A VPS idle until there is a
  service is upkeep for nothing. Committing only data and rendering at
  deploy time (Dnene156) is what makes the move a DNS change and a
  deploy target.

**Dnene167 · Until a release can be fetched, the site's pages are
committed** (Gilbert, 2026-12-13). Dnene156 renders the pages at deploy
time from what each package keeps. That needs `geng` in the site's
workflow, and no release of it exists to download before 0.1.0. Until one
does, the pages are rendered here and committed.

- **The repository:** `geng-language/packages.geng-lang.org`, checked out at
  `~/prj/packages.geng-lang.org`. `scripts/push.sh` and `scripts/pull.sh`
  list it among the related repositories.
- **The address:** Pages builds from a workflow. The custom domain is set
  in its settings, and IONOS has a CNAME from `packages` to
  `geng-language.github.io`. The org's verification of `geng-lang.org`
  covers the subdomain.
  - Pages' first DNS check failed with `InvalidDNSError`. The repository was
    created at 20:51 UTC and the record a few minutes after. GitHub had
    looked the name up in between and kept the "no such name" answer, which
    the zone's SOA allows for 600 s. Every IONOS nameserver and public
    resolver already answered with the record.
- **Making it:** `scripts/docs-site.py --publish ~/prj/packages.geng-lang.org`
  builds every standard package into one tree. It refuses if any link goes
  nowhere. Otherwise it puts the tree in `site/<version>/`, copies the
  newest version to `site/latest/`, and writes `site/index.html`, which
  lists the versions and sends a reader to `latest/`. `site/404.html` is
  written by hand. The workflow only uploads `site/`.
- **The version:** the tree's directory is named by `Meta.geng`, which
  says 0.6.6, not 0.1.0. The first publish is `0.6.6/`. Setting `Meta` to
  the release's number is the release's own step, and then `0.1.0/` is
  published beside it, or replaces it.
- **Measured** (2026-12-13, nene): `site/` is 14 MB in 586 files, the
  6.6 MB tree twice plus the index and the 404 page. Every link from page
  to page resolves, apart from the 404 page's links, which point at the
  site's root.
- **When a release can be fetched:** the workflow downloads it, the
  repository keeps only each version's `<package>/package.json`, and the
  pages are rendered in the deploy, as Dnene156 says. The committed pages
  then come out of the repository.

### RL14.13 · A race drops what a reader took (2026-12-06, on nene)

**Where it came from.** puritty's window froze over VDI (puritty
`ssh-client.md` SC49, commit c1a944ba). Gilbert's write-up is puritty
`docs/upstream/geng-lang-race-drops-a-reader-at-work.md`.
- **What D377 and D1045 promise:** a process a race kills hands back a
  reader's answer it has not yet stepped.
- **What they don't cover:** once a branch has stepped the answer, the
  item is read. A branch that does anything after its read but pure work
  waits a round, and a sibling that settles in that round kills it with
  the item in it. That includes a branch that emits, as puritty's read
  did.
- **A nested race loses the same way.** The inner race answers the outer
  one with a plain value, with no give-back.
- **What it cost:** puritty's test lost about half of 8 MB this way. In
  use, one lost tmux `%end` froze the window.

**Why it is worth doing before 0.1.0:**
- D1045's name is the promise, "a race loses nothing a branch took", and
  the common shape breaks it with nothing said.
- The loss is silent data loss, and correctness comes first.
- It is on every backend, since `Source`'s give-back (D377) is.

**What to survey,** each measured against puritty's two shapes, a read
followed by an emit and a race nested in a race:
1. **Document the rule** where `Task.race`, `Source.next` and `File.read`
   are documented: a branch that reads should do only the read and pure
   work, and act on the item after the race answers. This is cheap, and
   it is done in any case.
2. **Carry the give-back through a race.** A race whose winning child
   answered straight from a reader, with only pure frames after it, gives
   that answer back when it is killed itself. This covers nested races.
3. **Report the shape** in `geng report proofs`: a task given to `Task.race` in
   which a reader's answer is followed by a binding. It can't be a
   compiler warning, which Gilbert rules out, but it can be a checks row.
4. **Let the first branch to take something win** (not in the
   write-up). Once a branch has stepped a reader's answer, its siblings
   are cancelled and the race waits for that branch. This would cover
   both shapes with no check. The cost to measure is a race that answers
   later than its quickest branch, because a reader settled it first.
5. **Give back from a process at work** (the write-up's fourth option).
   It needs the answer kept until the process settles, and the effects
   already done undone, such as the emit. It is the hardest, and it goes
   to the register unless the survey finds it cheap.

**Dnene120 · It goes on the plan** (Gilbert, 2026-12-06: "if worthwhile,
put it on the pre-0.1.0 plan"). It is step 1.5, after the breaks. 1 is
done in any case; the survey chooses among 2 to 4.

### RL14.14 · Records at a `c` row (2026-12-09, on nene)

From the notes of a Windows tool built on gmktec7 with two packages of `c`
rows (`~/prj/bookmarks/geng-suggestions.md` there, item 4): `Win32.dialog`
passes eight arguments to its row, and `Sqlite.writeAll` two parallel
arrays where it means an array of records, because "records cannot cross
to C".

**Measured.** A record does cross, as nothing. A scratch program whose row
is `recSum : { x : Int, y : Int } -> Int` (`@externPure(c, "rec_sum")`)
compiles and runs. Its kept C (`--debug-info`) has:

```c
struct geng_r_x_I4__y_I4 { int32_t f_x; int32_t f_y; };   /* program.c */
extern int32_t rec_sum(void *);                            /* geng_rows.h */
```

The struct is a monomorphized one with its fields in alphabetical order
(`representation.md`), and it is defined only in `program.c`. The header a
row's C is checked against says `void *`. So a row is handed a pointer it
can keep or hand back, and nothing it may read, and nothing stops it reading
the struct by guessing its name, its field order and where the object's
header is. That would break silently the first time any of them changed.

F2 as D192 amended it does not cover this. Its reason is JavaScript's:
`--optimize` renames every field there from a table built for the whole
program. The native backend renames nothing, and the BEAM already promises
its term shapes to `beam`-only packages (D367).

**Dnene146 · A record at a `c` row gets a promised interface before 0.1.0**
(Gilbert, 2026-12-09). A half-offered contract, a `void *` a package could
read, is what 0.1.0 should not ship.

*Proposed shape:* functions, not a layout. `geng_rows.h`
declares, for each record type a package's rows take or answer, a maker
taking the fields in alphabetical order and a reader per field, as the
embedding API already generates for a library's exports (`m3-embed.md`
§EM18, D630–D633: `gen_Point_new`, `gen_Point_x`). The struct, the header
and the order stay the compiler's, free to change. A custom type whose
module exposes its constructors gets §EM18's tag constants, tag reader and
per-constructor makers and readers too.

*Chosen (Gilbert, 2026-12-10): the makers and readers, with the readers
`static inline`.* The other choice was a promised struct layout: `p->x`, and
a C struct a library already has passed as it is, against freezing the
field order (alphabetical, since a structural record has no other), the
padding and the header word at 0.1.0, and a second promise still needed
for fields that are not scalars and for custom types. Generated `static
inline`, with the struct beside them in the header, the readers cost a load
and promise nothing about the layout.

**Built for records, 2026-12-10.** `Libraries.rowRecords` walks every `c`
row's type, through a type's arguments, a function's and a record's fields,
and keeps each closed record with a field and no type variable, first met
first. Each is spelled as `spell` spells a library's (D628, D630), its
row's own module's aliases first, but with every module but `core`'s, since
one header holds every package's rows. `Print.rowRecordsC` writes the
structs, deduplicated by their C names, and then per record its maker and
readers, before the rows' prototypes:

```c
/* Point = { x : Int, y : Int } */
GENG_UNUSED static inline void *geng_Shapes_Point_new(int32_t f_x, int32_t f_y) { … }
GENG_UNUSED static inline int32_t geng_Shapes_Point_x(void *geng_r) { … }
```

- *The cost is a load.* A row `rows_sum (p) = geng_Main_Point_x(p) +
  geng_Main_Point_y(p)` compiles to two `mov`s and an `add`, no call
  (objdump of the built program).
- *A `Bool` field is a tag*, as at a row (`geng_true`, `geng_false`,
  `geng.h`): `core` declares `True` first, so it is 0, and a test reading
  it as C's `1` read `False`. The header says so.
- *A name two of them spell the same is defined for neither*, with a
  comment naming what wants it: `{ new : Int }`'s reader of `new` would be
  its maker, `geng_rec1_new_Int_new`. The first build made it an `#error`,
  which stopped every C file of the program, the runtime's rows included,
  and so a program whose C never reads that record, which built before.
  Now C that calls the name fails as an undeclared function, and C that
  does not still builds.
- `accept/c-row-records` holds it, on `geng-c`, `geng-c-gc` (the
  collector every 250 allocations, among 300,000 records C made), `geng-c-gcc`
  and `geng-c-windows`.
- *The Windows tool* (`~/prj/bookmarks`, rsynced from gmktec7): its
  `Sqlite.writeAll` row takes `Array Statement` instead of two parallel
  arrays, and `Win32.dialog`'s row one `DialogRow` instead of eight
  arguments. It builds for Windows, its 16 unit tests pass, and its
  end-to-end test under Wine passes all 11 checks, `writeAll` among them.
  The dialog was not seen: Wine runs it headless, and no one was signed in
  to the Windows machine.

**Built for custom types, 2026-12-10.** The walk keeps, beside the records,
each custom type `dataOf` lets a library's host look inside (D631: not the
runtime's, not `Bool`, its constructors exposed) and each enumeration whose
constructors are exposed, and walks a kept type's constructors' fields too,
once, so that a recursive type ends. Each constructor is `ctorAt` at the
type's arguments, the program's own layout, so the header follows its
rules rather than restating them:

- *Tags.* `enum { geng_Shapes_Shape_Circle = 0, … }` and
  `geng_Shapes_Shape_tag(v)`, which reads the tag; a type's only
  constructor has none (Dnene7), and its `_tag` answers the constant.
- *Makers and readers.* `geng_Shapes_Shape_Circle_new(double)` and
  `geng_Shapes_Shape_Circle_0(v)` by position; a flat constructor's
  (D522) by its record's field names, in alphabetical order, so
  `Rect { w, h }` is made by `geng_Shapes_Shape_Rect_new(h, w)`. Flat is a
  constructor whose *declared* field is a record, so `Maybe Point`'s `Just`
  holds a pointer to the point: a test that expected
  `geng_Maybe_Shapes_Point_Just_x` was wrong, and the header right.
- *No field.* A constructor without fields is a static object in the
  program, which a row's C cannot name, so its `_new` allocates one, a tag
  alone. Matching reads the tag and never compares the pointer (the static
  is a union of its siblings only to quiet a gcc warning, §NA24).
- *An enumeration* is an `Int`-shaped tag (`shapeOf`), so it has the
  constants and nothing else: `geng_Win32_Icon_Shield`.

`accept/c-row-records` grew a `Shape` of all three kinds of constructor, an
enumeration, a type of one constructor and `Maybe Point`, each read and
made in C, on the four native targets. The Windows tool's `DialogRow`
carries `Closing` and `Icon` themselves now, and its C compares them with
`geng_Win32_Closing_Cancel` and the rest instead of numbers it had to
agree on with the Geng side; it builds and its Wine test passes.

**Seen on Windows, 2026-12-10.** Started with no arguments on the Windows
11 machine, signed in, the tool showed its dialog as it should: the title,
the information icon (an `Icon` constant), the heading "None of your
bookmarks need changing", the body naming both rules and the two profiles
it looked at (Chrome and Edge, 0 bookmarks each), the "Open the report"
command link from `buttons`, and the Close button that `closing` asks for.
Every `DialogRow` field reached the task dialog through its reader.

### RL14.15 · The Windows tool's other notes (2026-12-10, on nene)

The rest of `~/prj/bookmarks/geng-suggestions.md` (gmktec7's, from the tool
of §RL14.14), item by item against the tree as it stands.

**Dnene147 · Items 1, 2, 3 (as documentation), 5 (symlinks and
`source-directories`) and 7 are fixed before 0.1.0; 6, a finalizer, and a
test build that links only what the tests reach, after** (Gilbert,
2026-12-10). The ones before are where a user who follows the
documentation is misled, or copies internals that become a contract; the
ones after add something, and adding it later breaks nothing.

**1. Building for Windows.** `help/native.md` said an executable runs only
on the machine that built it and that `windows` is "a platform name with
no runtime behind it"; both stopped being true at `m4-windows.md` §WN13 to
§WN15. It has a section "Building for Windows" now: the compiler and
`scripts/windows-toolchain.sh`, what the `.exe` is (static, the UCRT's DLLs
and Windows' own, the manifest of Dnene1), `--platform` and a package's
platform, `libraries` and `subsystem`, and what Wine can and cannot answer.
And a build for Windows runs `x86_64-w64-mingw32-clang` when `GENG_CC`
says nothing (`Terminal.Native.toolchain`), naming it when it is missing.

Measured: the tool's build needed `GENG_CC` and `GENG_LDFLAGS`; with the
toolchain on `PATH` it now needs neither. `GENG_LDFLAGS=-L<mcfgthreads>`
was §WN2's fix for mingw *gcc*, whose thread model asks every link for
`-lmcfgthread`; clang's link does not, and the `.exe` built without it
imports only `KERNEL32`, `ADVAPI32`, `SHELL32`, `USER32`, `WS2_32` and the
UCRT's sets, and its `--dry-run` under Wine wrote its report and ended
with status 0. That
`geng make` finds the toolchain itself, with no script, is step 1.7's,
since the tarball decides where it lives.

**2. Values a row makes.** The tool answered `Bytes` by copying the `os`
package's private `geng_os_bytes_alloc`, setting `pad`, `buffer` and
`block` itself, and filled arrays with `geng_write_barrier` by hand.
`geng.h` has, under "VALUES A ROW READS AND MAKES", promised `static
inline` helpers: `geng_bytes_length`, `geng_bytes_data`,
`geng_bytes_from`, `geng_string_from_utf8` (strict, as `Bytes.toString`;
the check moved here from `geng_prim.h`, which calls it),
`geng_string_from_utf8_trusted`, `geng_array_of_pointers`,
`geng_array_set_pointer`, which applies the barrier, and `geng_array_of`.
Each maker answers NULL past 2^31 - 1 bytes or for a negative length.
`help/native.md` has a table of them, and the collector's two rules: a
value the row holds in a variable is pinned while the row runs (`geng.c`'s
step 1 pins any young object a stack word points into), and a pointer into
one is safe across making another only while the value is still used
after it, since Boehm does not take an interior pointer deep in an object
(D521). The tool's C now uses only these and `geng_rows.h`'s readers: its
build, its e2e checks under Wine, its 16 unit tests and its dialog on the
Windows machine are as before.

**3. A resource a row owns.** Read from the runtime: the nursery copies
only what is in its own range (`geng_young`), and Boehm marks only what is
in its heap, so a pointer `malloc` made, answered as an `Extern.Handle`,
is left alone; nothing runs when Geng drops one. `help/native.md` gives the
pattern `os` follows: a box the collector owns, atomic, holding the
pointer, emptied by `close`, so that a use after it fails, and
`Task.bracket` around the work. A forgotten `close` leaks the resource and
nothing else. A finalizer hook stays for after 0.1.0, in the register.

`accept/c-row-values` holds 2 and 3: strings, bytes and arrays read and
made, a `Maybe String` made with `geng_rows.h`'s makers, a counter in a
box bumped across 300,000 allocations of churn and closed by `bracket`,
then used after `close` (it fails, "closed"), and a raw `malloc` pointer
held across the same churn. It passes on `geng-c`, `geng-c-gc` (nursery
collected every 250 allocations, the heap every 1,000), `geng-c-gcc` and
`geng-c-windows`.

**5. Symlinks and `source-directories`.** `Compiler.Outline`'s
`findSourceFilesHelp` kept a directory and a file and dropped anything
else, so a symlinked module was "MODULE NOT FOUND" with no word of why. A
link is now followed, to a file or a directory, as if its target stood
there. One that cannot be followed is `SourceLinkNotFollowed`, naming the
link and the reason: a link to nothing whose name is a `.geng` module, or
a directory link that leads to a directory holding it. A broken link of
any other name is skipped, since Emacs's lock file `.#Main.geng` is a link
to nothing. Measured on a scratch application: a module linked from
outside `src/` and a linked directory both build and run; a broken
`Gone.geng` and a link `Up -> ..` each fail with their sentence; a lock
file and a broken `notes.txt` are passed over. `source-directories` is now
in `geng help hint init`, and MODULE NOT FOUND's hint names that page.

**7. Small gaps.** `geng doc Bitwise` already listed `Bits`' methods (it
did not at gmktec7's `258b827c`). What was left: `geng doc Bits` and
`geng doc xor` found nothing, since a name with no module was looked up
only as a module. Now it is looked for in every module, and when several
have it the answer lists them by module, `geng doc Basics.xor` and the
others, rather than by package (`corpus/doc/cases/bare-class`,
`bare-modules`, `bare-packages`). `help/language.md`'s table says `Bits`
is `Bitwise`'s. `~/prj/geng-hello`, which nothing links to and is not a
repository, dropped its `os` lines, moved to `Os.Env.setExitCode`, and
builds with the current variables.

**Gates.** All but `fmt-fuzz`, no syntax having changed: 16 of 19 at first
in 3,848 s. `suites` failed because gren-format's `ProjectOutline` matches
every `FindSourceFilesError`, and the new variant was not among them; it
has a branch now, as has gren-coverage-node's `Coverage.Index`, which no
gate builds and which builds again. `docs` held two cases that print the
`native` page's first sentence, which now names Windows; re-recording every
case moved only that line. `scaling` waits for `suites`. The three again:
53 of 53 suites, 50 of 50 doc cases, scaling with 0 failures.

**After 0.1.0**, in the register: 4 is §RL14.14's; 6, a package's
`cflags` and a cache of its objects; a finalizer for a row's resource; and
`geng test` linking only what the test modules reach.

### RL14.16 · The commands are named for what they do (2026-12-10, on nene)

Gilbert, on `geng --help`: every command was a verb but `checks`, and that
bothered him. Asked what the commands and their sub-commands were, he
grouped the two that read reports out of the compiler, and the two that
write files from something else:

**Dnene148 · `geng report proofs`, `geng report decisions`, `geng generate
docs`, `geng generate protobuf`; an unknown command names what was meant.**

| was | is |
|---|---|
| `geng checks` | `geng report proofs` |
| `geng decisions` | `geng report decisions` |
| `geng package docs` | `geng generate docs` |
| `geng protobuf` | `geng generate protobuf` |

`profile` stays: it builds and runs a program, and says where its
instructions go, which is more than a report of what the compiler decided.
"Document" was turned down for `docs` (Gilbert), and `generate docs` taken
over `package gen-docs`. The help topic `checks` is `proofs`, and
`docs/user/checks.md` is `docs/user/proofs.md`. The site's case study moved
to `/docs/proofs-report/`, with the old address kept as a Zola alias, and
its preview image (`og.png`) was rendered again.

There are no aliases, since Geng has no users to migrate yet (the "no
users, no migration" rule, §RL13.4). Instead a command `geng` does not know is answered
with what it may have meant (`Terminal.Unknown` in the fork):

- by meaning: `docs` names `doc` and `generate docs`; `checks`, `check`,
  `proofs` name `report proofs`; `decisions`, `protobuf`, `package docs`
  their new names; `build` and `compile` name `make`, `format` names `fmt`,
  and `install`, `diff`, `bump` and the rest name their `package` command;
- by spelling: a command within two edits (one for a word of four letters or
  fewer), or two neighboring letters swapped, of what was typed, compared
  over the first word and the first two (`geng reprot proofs`);
- a known group with an unknown sub-command lists the group's commands.

What was measured, by hand against the built fork:

| typed | answered |
|---|---|
| `geng docs` | `geng doc`, `geng generate docs` |
| `geng checks Main` | `geng report proofs` |
| `geng mkae`, `geng tset` | `geng make`, `geng test` |
| `geng reprot proofs` | `geng report proofs` |
| `geng generate doc` | `geng generate docs` |
| `geng build` | `geng make` |
| `geng frob` | `geng --help lists every command.` |

A workspace runs `report proofs` over every member as it ran `checks`, now
that its dispatch reads a group's two words as the command (`Main.geng`).
Historical design documents and the simulation track's recordings keep
the old names, as written then.

### RL14.17 · `-h` is `--help` (2026-12-12, on gmktec7)

Gilbert, on the RHEL 9 one-off build: `geng -h` printed "I don't recognize
this command: geng" and "geng --help lists every command", where it should
have listed them. The command line's parser (the fork's `Cli.Parser`) knew
`--help` alone; `-h` reached the commands as an unknown command at the top,
and as an argument after one (`geng make -h` complained of a module name
`-h`). `geng package --help` was an unknown command too: a prefix read its
first word as a sub-command's name whatever it was.

**Dgmk72 · `-h` is `--help` everywhere `--help` is read, and a prefix's
`--help` or `-h` lists its commands.** `-h` is the one short flag: no
command has another, and Geng's commands keep their long names. After
`--`, `-h` is an argument like any other.

Measured against the built fork:

| typed | answered |
|---|---|
| `geng -h` | the same bytes as `geng --help` |
| `geng make -h` | `make`'s help |
| `geng package -h`, `geng package --help` | the `package` commands, as `geng package` |
| `geng package diff -h` | `package diff`'s help |
| `geng make -- -h` | `-h` as a module name, refused as one |

The `cli` suite holds it, 78 tests where it was 76; `help/language.md`
says `-h` is the same as `--help`.

## RL15 · Step 1.1: the standard library beside the toolchain — **survey and design**

§RL14.12's first step, started 2026-12-05 on nene: the toolchain finds its
standard library relative to itself, and the standard packages lose their
host.

### RL15.1 · What is true today, measured

- **Only `core` is found by the toolchain.** The front end takes
  `GENG_CORE`, or else `core` beside the directory it runs from (D297,
  `Main.findCore`). Every other package is found through a manifest's
  `[dependencies]` and `[sources]`.
- **Only `core` may be a bare name.** `PackageName.fromString`
  (`compiler-common`) and `Gren.Package.isValid` (the backend) accept `core`
  or a host with a dot in it, and nothing else. The backend uses two more
  bare names internally, `app` (an application's own modules) and `kernel`,
  and no manifest can write either.
- **The 21 packages §RL14.12 makes standard expose 163 modules, and no two
  of them share a name.** Each one declares its runtime: 11 say `any`, and
  the rest say `node`, `browser`, `beam` or `os`.
- **Hard-coded identifiers:** standard packages are named in 4 places in
  the backend's Haskell (`Gren.Package`'s `browser`, `node`, `beam`), 45 in
  Geng sources, and 30 in the harness and scripts. 108 manifests across this
  tree, puritty and the saloon list one.
- **Seeing a package costs even when nothing uses it.** Measured with a
  hello program on node, built from a clean cache, twice each:

| Dependencies | Cold build | Warm build | Program |
|---|---|---|---|
| `node`, `stream` | 2.3 s, 302 MB | 0.94 s | 62,769 bytes |
| the same plus 11 more standard packages it does not import | 6.9 s, 592 MB | 2.90 s | 62,769 bytes, identical |

- **A module defined both locally and in a visible package is refused**
  (AMBIGUOUS IMPORT). If every standard module were visible to every
  project, each name in the standard library would be reserved, and adding a
  module to it later could break a project that already has one by that
  name. puritty has a `Fuzz` module of its own, for example.

### RL15.2 · The design

1. **Layout.** `std/<name>/` holds each standard package, `core` included.
   In an install it is `PREFIX/lib/geng/std`. In this checkout, until the
   fold (§RL14.12 phase 2) moves the packages there, `std/` at the tree's
   root holds a symbolic link to each one. The front end takes `GENG_STD`,
   or else the `std` beside the directory it runs from. `GENG_CORE` goes
   away.
2. **Names.** A standard package's identifier is its bare name: `os`,
   `test`, `toml`. `PackageName` accepts a single path element as an
   identifier, and the backend's `isValid` does too. A manifest that lists
   a bare name under `[dependencies]` or `[sources]` is refused, with "comes
   with the toolchain; delete this line" as the hint. That is a temporary
   development aid, since there are no users to migrate.
3. **Dnene106 · A build includes the standard packages it imports.** This
   is Go's model. The front end reads the import lines of the project's
   modules and of every package's modules. An import of a module that no
   local module and no listed dependency provides, but a standard package
   does, adds that package. Each package (and the project) is then handed to
   the backend with the standard packages its own modules import as
   dependencies, so visibility stays per package, as it is now. The build
   pays only for what it uses, as in the table's first row. A local module or
   a listed dependency always wins over a standard module of the same name,
   so a module added to the standard library can never break a project.
4. **Runtime.** A standard package is refused if it is imported by a project
   whose runtime it does not fit, with the error a listed package gets today
   (`PackageInstallIncompatibleRuntime`).
5. **The lock** records no standard package, because they come with the
   toolchain's version.

### RL15.3 · What moves

The corpus's printed output should not change. The goldens and byte counts
that contain package names in their emitted, escaped form will change
(`core-golden`, `scaling`'s bytes, `embed`), and each move is explained in
the commit that makes it.

### RL15.4 · Steps

1. `std/` with its links, plus `GENG_STD` and finding it. The harness sets
   `GENG_STD` where it set `GENG_CORE`.
2. Bare names, in `compiler-common` and the backend.
3. Including standard packages by import (Dnene106).
4. Rename every manifest, harness table and hard-coded identifier, and
   update puritty's and the saloon's manifests in the same change, so they
   keep building from this checkout.
5. The gates, with every move explained.

### RL15.5 · Built (2026-12-05, on nene)

- **`std/`** in this tree holds a relative link to each of the 21 standard
  packages, `core` among them. The front end takes `GENG_STD`, or else the
  `std` beside the directory it runs from, and `core` is `std/core`
  (`Main.findCore`). `GENG_CORE` is gone. Every user of it now sets
  `GENG_STD`: the harness (`run.py`, `browser.py`, `refine.py`), the release
  tree's `build.sh`, the source tarball, `build_front_end.sh`, the saloon's
  `bin/env.sh`, 50 of puritty's scripts, and 23 of `bench/`'s. Two `bench/`
  scripts, which build against an old commit of `core` (`beam-json`'s
  `floats.sh` and `check.sh`), and the ones that point `GENG_CORE` at a
  patched copy, are left as they are; they are records of past measurements.
  `refine.py` puts its broken copy of `core` in a standard library of its own.
- **`Terminal.StandardLibrary`** (the fork) reads every standard package's
  manifest into an index of exposed modules, reads each module's imports from
  its header, and adds the standard packages a build needs: for the project,
  for each dependency, and for each standard package it adds in turn. Each
  package is handed to the backend with those packages among its
  dependencies, at a range holding the version the build has.
  `PackageInstall.finish` calls it after resolution. `includeStandard` calls
  it again for a module a command writes after resolving, which is how
  `geng test`'s `GengTest` gets its runner. `geng test` no longer asks for
  `test` or a runner to be listed.
- **The first build after the change, measured:** a node application whose
  manifest lists nothing builds the same 62,769-byte program as one listing
  `node` and `stream`, in the same time (0.95 s warm). A local `Log` module
  wins over the standard `log`. Importing `Os.File` into a node application
  is refused as INCOMPATIBLE RUNTIME.
- **`core` named twice.** On the BEAM, the externs of `core` were collected
  from `context.corePath` and from the resolved dependency table. When
  `GENG_CORE` was a real path, the two were one directory. With `core`
  reached through `std/core`, every `core` extern appeared twice, and three
  reject cases failed on EXTERN MODULES COLLIDE. `Main.beamPackages` and
  `nativeSources` now add `core` by its path only when the table does not
  already have it.
- **`geng help --llm`'s list** of standard packages is read from `std/`
  (`scripts/help-pages.js`). `scripts/standard-packages.txt` is gone.
- **The rename.** Every standard package's manifest has its bare name, and
  every `[dependencies]` and `[sources]` line naming a standard package is
  gone: 958 lines in 181 manifests across this tree, its vendored checkouts,
  puritty and the saloon (`gren-bignum`, retired, is left alone). In the
  backend, `Gren.Package`'s `browser`, `node` and `beam` are bare names, so
  `virtualDom` and BEAM's `owner == Pkg.beam` follow. `beam-backend`'s
  `serverReply` compares against `beam`, and `compiler-common`'s
  `PackageName.browser` and `node` are bare too. `PackageName.fromString`
  and the backend's `Gren.Package.isValid` accept a bare name that is
  standard-shaped, and `PackageName.isStandard` says which a name is.
- **Listing one is refused.** CORE IS NOT A DEPENDENCY became STANDARD
  PACKAGE LISTED, which names the package, and the manifest that listed it
  when that is a dependency's. `reject/core-in-dependencies` is re-recorded
  with the new title and text, and `reject/standard-package-in-dependencies`
  holds the same refusal for `log`.
- **MODULE NOT FOUND no longer suggests `geng package install`** for
  `Browser`, `Html`, `Http` or `Url`. Its table (`Gren.Package.suggestions`)
  named packages that are now standard, which a build includes when imported.
  The hint now says that a standard package is never listed.
- **The front end itself** lists only its internal packages (`beam-backend`,
  `c-backend`, `core-wire`, `refine`, `own`, `sat`); `node`,
  `compiler-common`, `compiler-node`, `format`, `toml` and `civil-time` come
  from `std/`. The bundle went from 8,095,113 to 7,726,833 bytes, because
  identifiers of the form `$gilramir$gren_hformat_hlib$…` became `$format$…`:
  6,403 of the `gilramir$gren…` prefixes are gone. It rebuilt itself byte for
  byte.
- **The harness** lists no standard package. `run.py`'s `LOCAL_PACKAGES` is
  empty, a `packages` entry naming a standard package is dropped from a
  shell's manifest, and `BEAM_PLATFORM_NAME`, `OS_PLATFORM_NAME` and
  `FORK_NODE_NAME` are gone. `suites.py`'s derived projects add nothing,
  `browser.py`'s manifest lists nothing, and `beam.py`'s `-file` roots and
  `docs.py`'s `limitedBy` use the bare names.
- **What still says `github.com/geng-language/node`** is the milestone
  documents (`m1a-*` through `m3-*`, `open-items.md`). They record what was
  true when they were written and are not rewritten. `packaging.md` K7 carries
  an amendment.
- **Classes and instances.** A standard package may declare them, as `core`
  and the `github.com/geng-language/` prefix may (`Gren.Package.isFirstParty`
  now admits a bare name). The saloon found this: `beam`'s `instance Eq Pid`
  was refused once `beam` lost its prefix. A dependency with a bare name is
  refused unless it comes from `std/`. **Open:** a package project of the
  user's own whose `name` is bare would be admitted too; `geng package
  validate` and `bump` should refuse a bare name outside `std/` (step 1.4).
- **The saloon** builds and passes its whole `bin/check` against this tree:
  52 unit tests, both builds, and 20 end-to-end tests.
- **`geng doc` and `geng help --llm` reach every standard package the
  project's runtime can use (Dnene107).** Including by import left them
  seeing only what the project already imports: in a node application whose
  manifest lists nothing, `geng doc Url.Builder` answered that no package the
  project can reach has it, though one `import` would reach it. So in a
  project, the lookup includes every standard package whose runtime fits
  (`PackageInstall.includeEveryStandard`); a build still includes only what it
  imports. `Os.File` stays out of a node application's reach. The index gives a
  standard package a place of its own, **standard**, after the project's direct
  dependencies (`Terminal.Doc.Standard`, by a name with no `/`), so `core` is
  listed as standard too. Outside a project nothing changes: `core` alone.
  `docs.py`'s projects list no standard package, `doc/index` is re-recorded
  with the 15 node standard packages, and `geng help --llm` in a node project
  is 16,086 characters of its 48,000.
- **The gates set `GENG_STD`.** `suites.py`, `oracle.py`, `own.py`,
  `quad.py`, `proto.py` and `refine.py` set `GENG_BIN` by hand and not
  `GENG_STD`, so the front end looked for `std/` beside the fork's checkout,
  in `vendor/gren-lang/std`, and every build there failed on CORE NOT FOUND.
- **A module no entry point reaches may import a standard module of the wrong
  runtime (Dnene108).** `gren-unit-node`'s and `core`'s `bigint_tests`
  native suites failed on INCOMPATIBLE RUNTIME for `node`: their `os` project
  takes `../src` as a source directory, which holds the node runner's `Main`
  too, and the inclusion read every module's imports. Before the change the
  module was never compiled, so nothing looked at it. Now the project's own
  modules that import a standard module of the wrong runtime are set aside
  (`StandardLibrary.Refused`), and `make`, `checks`, `run` and `test` refuse
  the build, with the same INCOMPATIBLE RUNTIME, only when an entry point
  reaches one of them (`PackageInstall.checkEntries`). No entry point means
  every module, as for a package. A dependency's modules are all compiled, so
  one of them importing a package of the wrong runtime is refused as before.
- **`compiler-common`'s suite is 536**, from 525: two bare names accepted,
  six refused, and three tests of `isStandard`.
- **`core-golden` compares a dependency module across the cases that have
  it.** The gate held every case to the first one's dependency Core, which
  was true while the harness listed every package in each case's manifest. A
  case now has the standard packages it imports and no others, so 21 cases
  failed on "dependency Core differs" for modules the first case does not
  have. A module's Core is now held the same in every case that has it, and
  `deps.sha256` is every module any case has. The goldens moved in two ways,
  both re-recorded: the `github.com/geng-language/` prefix is gone from the
  names, and the numbers of generated copies moved (`Dict.foldl$q179` is
  `$q157`), since a build loads fewer packages before the case's own. That
  is all of the 31 cases' diffs, read with both normalized away. The
  per-case dependency tables after the passes (`passed/` and
  `mono/deps.sha256`) are digests, which cannot be read the same way; the
  Core before the passes is unchanged for every dependency module, and the
  digests are re-recorded. The BEAM gate's link goldens are the same
  renames.
- **The sweep's formatter probes** named `compiler-common` and
  `gren-format-lib` in a manifest; both are standard now (`format`). A
  probe's formatter is built against `std/`, and `canary/fmt-wide`, which
  pins both to older commits, gets a standard library of its own with the
  two exported at those commits and their manifests renamed
  (`sweep.fmt_std`).
- **A bare name no standard package has** (2026-12-11, on gmktec7). A name
  with no `/` is a standard package's, and a manifest listing one was told
  it "comes with the toolchain" whatever the name was: a dependency written
  `inventory` was told to delete the line, as if Geng had an `inventory`. The
  report now reads the standard library's directory when it is made, and a
  name that is none of its packages is `NO SUCH STANDARD PACKAGE`: how a
  package from elsewhere is named, and the standard packages there are
  (`reject/bare-name-not-standard`). `STANDARD PACKAGE LISTED` is as it
  was for a name that is one.

## RL16 · Step 1.2: `toml` and `civil-time` move into this tree — **survey and design**

§RL14.12's second step, started 2026-12-05 on nene, after step 1.1 was
committed (geng-lang 6d81ad6c).

### RL16.1 · What step 1.1 already did, and what is left

- **Standard already.** `std/toml` and `std/civil-time` are links, the
  packages have bare names, no manifest lists them, and `compiler-node`,
  puritty and the saloon all read TOML through the one in `std/`. Dnene99's
  "one TOML" holds today.
- **Left: where the source lives.** The links point into
  `vendor/gilramir/gren-toml` and `vendor/gilramir/gren-civil-time`, which are
  checkouts of Gilbert's Gren packages on a `geng` branch. Dnene97 keeps the
  `gren-*` repositories as Gren packages, and the fold (Dnene96, step 2.2)
  covers only the seven `gren-lang` forks. Nothing in the plan brings these
  two into `geng-language/geng`, so this step does.

### RL16.2 · Measured

| checkout | commits on `geng` | past `origin/main` | tracked files |
|---|---|---|---|
| `gren-toml` | 52 | 14 | 52: `src` 13, `tests` 15, `toml-test` 10, `tools` 4 |
| `gren-civil-time` | 20 | 10 | 34: `src` 5, `tests` 13, `tools` 6 |
| `gren-format-lib` | 1,167 | 73 | 916: `tests` 835, `docs` 33, `src` 34 |

- Both TOML checkouts carry the submodule `vendor/toml-test` (toml-lang's
  corpus, at `bc8f2c2`). `civil-time`'s generators read it, and so does
  `toml`'s suite while it runs (`tests/src/Corpus.geng` reads
  `files-toml-1.1.0`; the first gate run here failed on it, which corrected
  this line). The conformance gate runs toml-test's Go binary, which
  `toml-test/conformance.sh` installs into `toml-test/.bin`.
- Their test projects reach `gren-unit-node` and `gren-argparse` as
  `../../gren-…`, which is one level too shallow from `packages/<name>/tests`.
- What names the checkouts and is live: `harness/suites.py` (the `toml`,
  `civil-time` and `toml-conformance` suites and the toml-test binary),
  `harness/fmt.py`'s source list, `release/src-tarball.py`,
  `scripts/vendor-pins.tsv` and `vendor.sh`, `CLAUDE.md`, `harness/README.md`
  and `std/`. Everything else that names them is a record (milestone
  documents, past benches, a corpus comment).
- **`format` (`gren-format-lib`) is in the same place** and was made standard
  in step 1.1. It is not ready to move: its own gates run the `gren-format`
  CLI through `../../gren-format` (the fuzzers, the corpus check, the audit
  scripts), and `fmt-fuzz` reads its tests in place. §RL14.12 retires that CLI,
  so `format` moves once its tests no longer need it.
- **Precedent.** The packages this tree already holds were copied in without
  history (`packages/url` begins at checkpoint 5b). The fold keeps history
  (Dnene96).

### RL16.3 · The design

**Dnene109 · `toml` and `civil-time` come into this tree with their history,
as `packages/toml` and `packages/civil-time`.** `git subtree add` of each
`geng` branch, without `--squash`, so blame and the log reach back through
Gilbert's Gren work, as the fold keeps the forks'. They sit in `packages/`
beside the other standard packages this tree holds, and `std/` links to them.
§RL14.3's layout moves all of `packages/` at the fold. The `gren-*` repositories
stay Gren packages, and their `geng` branches stop here. Their rows leave
`vendor-pins.tsv`, so `vendor.sh` and `push.sh` no longer carry them. Today's
manifest commit on each comes in with the subtree, so nothing is lost by not
pushing it there. The history scan (Dnene94, step 2.1) covers what comes in.
`format` waits, for §RL16.2's reason.

- The `toml-test` submodule is registered in this tree's `.gitmodules` at
  both new paths, and `scripts/vendor.sh` ends by initializing it.
- `tools/templates/` holds Jinja2 templates of generated test modules, which
  are not Geng until rendered (`civil-time`'s `CLAUDE.md` already said never
  to format them). `fmt`'s check of this tree's own sources leaves them out,
  and holds the rendered modules.
- The test projects' paths to the hosted packages are rewritten to
  `../../../vendor/gilramir/…` (step 1.3 replaces `gren-unit-node` with the
  merged `test` anyway).
- The libraries' own `CLAUDE.md` files come in. Each gets a note at the top:
  the package lives here now, commits go to this tree's `main`, and
  `harness/suites.py` is its gate.

### RL16.4 · Steps

1. The two subtrees, `.gitmodules`, the `std/` links and the test paths.
2. The harness, release and scripts references, and `CLAUDE.md`.
3. The gates that read them (`suites`, `fmt`, `docs`, `run`), then all of them.

### RL16.5 · Built (2026-12-05, on nene)

- `packages/toml` and `packages/civil-time` came in by `git subtree add`,
  unsquashed (67838404 and 18b95867), and `std/` links to them. Their
  submodules are registered here and checked out. Their test projects reach
  `gren-unit-node` and `gren-argparse` in `vendor/gilramir/`. Their
  `CLAUDE.md` files begin with where they live now. Their pins left
  `vendor-pins.tsv`, and the source tarball takes them from `packages/`.
- The front end rebuilt byte for byte (7,737,730 bytes): it reads TOML
  through `std/toml` as before, and only the path behind the link moved.
- No corpus case or sweep probe imports `Toml` or `Civil`, so the gates that
  could move were `suites`, `fmt` and `docs`. All three pass: `toml` 291,
  `civil-time` 103 and its probe, `toml-conformance` 214, 214 and 467, as
  before.
- puritty's Windows locks still named `os`, `test`, `toml` and `civil-time`
  by their old identifiers; step 1.1 left them, since no Windows build had
  run. Those entries are gone, and `app/build-windows.sh` builds
  `puritty.exe` with the locks as written.
- The `gilramir/gren-toml` and `gren-civil-time` checkouts stay in
  `vendor/`, untouched and no longer read. Their `geng` branches get nothing
  more, not even a pointer here (Gilbert, 2026-12-05).

## RL17 · Step 1.3: one test framework — **survey and design**

§RL14.12's third step (Dnene104), started 2026-12-05 on nene.

### RL17.1 · What exists, measured

**Four frameworks and six runners.**

| package | what it is | lines of source |
|---|---|---|
| `test` (`vendor/gren-lang/test`) | elm-test's port: `Test` (`describe`, `test`, `fuzz`), `Expect`, `Fuzz`, `Test.Runner`, `Test.Distribution`, `Test.Scaling` | 8,609 |
| `test-tasks` (+ `test-tasks-node`) | `Test.Task`: elm-style tests that are tasks, with a deadline | 379 + 51 |
| `gren-effectful-tests` (blaix) | `Test.Runner.Effectful` | 521 |
| `gren-unit-node` (+ `/node`, `/os`) | Gilbert's: suites, `setUpSuite`/`tearDownSuite`/`setUp`/`tearDown`, tests that are `Task String Expectation`, name and glob selection, `-v` timings, `-l`, JUnit XML | 1,552 + 140 + 141 |
| `test-runner-node`, `-os`, `-beam` | run `test`'s and `test-tasks`' suites on each platform | 189, 145, 354 |

**Who uses which.** The unit style is used by puritty's six suites (vt,
tmux, app, ssh, ssh-crypto, native), the saloon's, and in this tree by
`toml`, `civil-time`, `core`'s `bigint_tests`, `gren-bignum`,
`gren-format-lib` and the `gren-format` CLI. The elm style is used by
the suites Dnene104 names and a few more:

| suite | files | lines | `test` | `fuzz` | `describe` |
|---|---|---|---|---|---|
| `core` | 24 | 4,270 | 762 | 27 | 175 |
| `test`'s own | 11 | 3,774 | 109 | 58 | 131 |
| `compiler-common` | 22 | 9,021 | 483 | 4 | 92 |
| `compiler-node` | 3 | 788 | 76 | 0 | 15 |
| `refine` | 13 | 3,822 | 187 | 20 | 47 |
| `node` | 2 | 305 | 36 | 0 | 8 |
| `sat` | 2 | 778 | 37 | 0 | 8 |
| `url` | 4 | 326 | (a helper) | 0 | 23 |
| `explore` | 2 | 429 | 11 | 0 | 3 |
| `beam-backend` | 2 | 152 | 15 | 0 | 2 |
| `own` | 1 | 17 | 1 | 0 | 1 |
| `diff`, `i18next` (separate) | 5 | 693 | 49 | 3 | 15 |
| `argparse` (separate, effectful) | 4 | 1,520 | 138 | 0 | 23 |
| `core`'s integration tests (effectful, `test-tasks`) | 4 | 3,736 | 121 | 1 | 5 |

That is about 2,000 elm-style tests in 29,000 lines. `harness/geng-test/`
holds `geng test`'s fixtures, in both elm styles. No corpus case imports a
test module.

**`geng test` today** (D461, D463) finds the modules that expose `tests`
or `taskTests`, writes `GengTest`, which wraps them in `Test.describe` and
`Test.Task.describe`, and runs it with the runtime's `test-runner-*`.

**The unit framework depends on `gren-argparse`**, a separate package, for
the runner's command line: four options (`-v`, `-l`, `--junit-xml PATH`,
name patterns). A standard package may depend on standard packages only
(`StandardLibrary.DependsOutside`).

### RL17.2 · Where Dnene104 meets what is measured

1. **The runner packages cannot all go.** A manifest has one runtime until
   D519 (0.2), and a runner uses its platform: the file system for JUnit
   XML, the process for the exit code and arguments. `gren-unit-node`
   already has a runner per runtime (`/node`, `/os`) for this reason. So
   `test` stays `runtime = "any"`, and there is one runner package per
   platform: `test-runner-node`, `test-runner-os`, `test-runner-beam`,
   each rewritten as the unit runner for its platform. What goes away is
   `test-tasks`, `test-tasks-node`, `gren-effectful-tests`,
   `gren-unit-node` and elm-test's `Test.Runner` surface.
2. **Nesting.** A unit suite is flat. The elm-style suites nest
   `describe` up to four deep (`core` has 175 `describe`s for 762 tests),
   and the nesting carries meaning in the test names. A rewrite by hand of
   2,000 tests would take weeks and would be read by nobody. A script can
   do it if the unit surface gains a **group**: a named array of tests
   inside a suite, named `Suite / group / test` in reports, selection and
   JUnit. Go has the same thing as subtests (`t.Run`).
3. **`argparse`.** The runner parses its four options itself, which needs
   no dependency. `argparse` stays a separate package.

### RL17.3 · The design, proposed

- **`test` is the merged framework**, `runtime = "any"`:
  - `Expect` and `Fuzz` as they are, and elm-test's fuzzing engine
    (generation, shrinking, distributions) behind them.
  - `Test`: `Suite`, `Test`, `suite` (unit's record with its four
    fixtures), `test` (`a -> Task String Expectation`), `group`
    (§RL17.2 item 2), `fuzz` and `fuzz2`/`fuzz3`/`fuzzWith`, whose bodies
    are pure (`a -> Expectation`), as elm-test's are, so shrinking does
    not re-run tasks, and `testWith { deadline }` from `test-tasks`.
    `noFixture`, `noSuiteFixture`, `noTearDown`, and `pure` for a test
    whose body is an `Expectation`.
  - `Test.Run`: what a runner needs, selection, the session, the report,
    JUnit XML, and the **event stream**: one JSON object a line, as
    `go test -json` writes (`{"time","action","suite","test","elapsed",
    "output"}`, with `action` one of `start`, `run`, `pass`, `fail`,
    `error`, `skip`, `output`).
- **The runners**, one per platform, each a `Program` with `run` and
  `runWith`, taking `-v`, `-l`, `--junit-xml PATH`, `--json` and name
  patterns: `test-runner-node` and `test-runner-os` from
  `gren-unit-node`'s, and `test-runner-beam` written to match.
- **`geng test`** finds the modules that expose `suites : Array Suite`,
  writes `GengTest` over them, and passes its own arguments to the runner.
- **The rewrite:** a script turns each elm-style suite into the new
  surface (top-level `describe` → `suite` with no fixtures, inner
  `describe` → `group`, `test` → `pure`, `fuzz` kept), and each suite is
  held to the count it had. `test-tasks` and effectful suites are done by
  hand: `core`'s integration tests and `argparse`'s. The unit-style
  suites change their imports only.
- **Where `gren-unit-node`'s code comes from.** It is copied into `test`
  with a commit naming the source commit. Its history stays in
  `gilramir/gren-unit-node`, which remains a Gren package, as gren-toml
  does.

### RL17.4 · Questions for Gilbert

1. **Runner packages:** §RL17.2 item 1, three `test-runner-*` packages
   until a manifest can have several runtimes. Agreed?
2. **Groups:** §RL17.2 item 2, a `group` inside a suite so that the
   rewrite is scripted and the nesting kept. Or flatten every `describe`
   into its suite's test names instead?
3. **Fuzz bodies pure** in 0.1.0, as elm-test's are?

### RL17.5 · Gilbert's answers (2026-12-05, on nene)

**Dnene110 · Three runner packages stay** until a manifest can have several
runtimes (D519): `test-runner-node`, `test-runner-os` and
`test-runner-beam`, each the unit runner for its platform. This amends
Dnene104, which had them go away.

**Dnene111 · A suite's tests may be grouped.** `Test.group name tests` is a
named array of tests inside a suite, reported, selected and written to
JUnit as `Suite / group / test`. The rewrite turns a top-level `describe`
into a suite and an inner one into a group, so the nesting and every
suite's count are kept. A group is a value, so one built once can be used
in several places, which flattening the names would not allow.

**Dnene112 · Fuzz bodies are pure in 0.1.0** (`a -> Expectation`), as
elm-test's are, so shrinking never re-runs a task.

### RL17.6 · Steps

1. `test`'s new surface: `Test` (`suite`, `group`, `test`, `pure`,
   `fuzz`…, `testWith`), with elm-test's `Expect`, `Fuzz` and engine
   kept, and `Test.Run` (selection, session, report, JUnit, events).
2. The three runners, with their own option parsing.
3. `geng test` over `suites`, and `harness/geng-test/` rewritten.
4. The converter script, and the elm-style suites through it, each held
   to its count; `core`'s integration tests and `argparse`'s by hand.
5. The unit-style suites' imports (here, puritty, the saloon).
6. `test-tasks`, `test-tasks-node`, `gren-effectful-tests` and
   `gren-unit-node` leave; the gates.

### RL17.7 · Built (2026-12-05, on nene)

**`test`** (the fork, `vendor/gren-lang/test`) is the one framework:

- `Test`: `Suite`, `suite` with its four fixtures, `test` (a task, 60 s
  deadline), `testWith { deadline }`, `pure`, `group`, `fuzz`, `fuzz2`,
  `fuzz3`, `fuzzWith`, and the distribution functions. `Test.Tree`, not
  exposed, holds the tree and runs a suite. It is `gren-unit-node`'s runner
  from its commit f45e2e2, plus groups, pure and fuzz bodies, and per-test
  fuzz seeds. Each pure or fuzz body runs through `runThunkWith`, so a crash
  is an error and the run goes on. A blank name, or two tests with one
  qualified name, is the suite's error.
- `Test.Run`: option parsing (`-v`, `-l`, `--json`, `--junit-xml PATH`,
  `--seed N`, `--fuzz N`, `--`, patterns), selection by glob, the report,
  JUnit XML, and the `go test -json` events. The summary line is
  `gren-unit-node`'s with the fuzz seed added: `Ran N tests in T ms, with
  fuzz seed S`, then `OK — N passed` or `FAILED — P passed, F failed, E
  errored`.
- Each fuzz test's seed is FNV-1a of the run's seed and its qualified name.
  A failing fuzz test therefore gets the same inputs alone as among the
  others, which `SuiteTests` checks.
- elm-test's `describe`, `concat`, `only`, `skip`, `todo`, its runner
  surface (`Test.Runner.String`, `SeededRunners`, `isTodo`, the `TODO`
  reason) and its seed program are gone. `Test.Runner` keeps what a test of
  the engine needs: `fromTest`, `getFailureReason`, `fuzz`, `simplify`.

**The runners.** Each takes the platform's environment and its `args`:
`test-runner-node`, `test-runner-os` and `test-runner-beam`.
`test-runner-beam` runs each test in a scope of its own (`ExUnit`'s
semantics). They exit 1 when a test fails or errs, and 2 on bad arguments.

**Dnene113 · `geng test` takes the runner's options and patterns**, and
names no modules. It finds every module whose header exposes `suites`,
writes `GengTest` over them, and passes `--verbose`, `--list`, `--json`,
`--junit-xml`, `--seed`, `--fuzz` and the patterns to the runner, after
`-extra` on the BEAM. `geng test Dict` used to name a module and now
selects a suite.

**Dnene114 · Tests that are named after a task answers are run as one test
per scenario.** A suite names its tests before it runs: `--list`,
selection and the duplicate check need the names. `gren-effectful-tests`
named them inside `await`'s callback, after the task. So:

- `argparse`'s seven awaits became suites whose `setUpSuite` runs the
  example program once and whose pure tests look at what it did.
- `core`'s integration tests keep their 3,600 lines as written. A local
  `Effectful` module runs each await that is not under another as one
  test, and its failure names every failed check by path. A shared
  rewrite would have made every upstream change to `Test/Crypto.geng` a
  hand port.
- Their secure context and endianness are the suites' fixtures, with one
  test for each kind of key: 1,022 checks in 23 tests. The checks' total
  was measured (1,022, none failing), and a check made to fail fails its
  test, naming its path and both values.

**The suites, measured** (every count as before unless its row says why):

| suite | tests | |
|---|---|---|
| `core`, `compiler-common`, `compiler-node`, `node`, `url`, `refine`, `sat`, `explore`, `beam-backend`, `own`, `diff`, `i18next` | 1056, 536, 76, 36, 105, 318, 37, 11, 15, 1, 12, 39 | `scripts/convert-elm-tests.py`, then `geng fmt` |
| `test`'s own | 428, was 397 + 1 | the engine's 371 kept; the 26 tests of elm-test's runner and the seed program's 1 replaced by `gren-unit-node`'s 35 and 22 of groups, names, crashes, seeds, deadlines and arguments |
| `core-integration` | 23, was 1,022 | Dnene114 |
| `argparse` | 146 | by hand: the pure modules through the script, `Program` as run-once suites |
| `toml`, `civil-time`, `bigint`, `bigint-native`, `format-cli` | 291, 103 (+3), 208, 208, 91 | imports only |
| `harness/geng-test/*` | 9, 9, 11, 1+3, 2+5 | rewritten, with a `--list` run that selects one test |
| the saloon's `shared/tests` | 52 | imports only |
| puritty's unit gate | vt 253, tmux 167, app 946, ssh 10, 44, 49, 27, 12, 32, on node and Linux | imports only; Windows not run (`--no-windows`) |

**What left.** `packages/test-tasks` and `test-tasks-node`, with their
`std/` links and help entries. The `effectful-tests`, `unit-node` and
`unit-node-native` suites. The `gilramir/gren-unit-node` and
`blaix/gren-effectful-tests` pins, and their rows in `fmt.py` and the
source tarball. The checkouts stay in `vendor/`, no longer read.
`bench/beam-test` (§TT30's survey) builds against that framework, and
says so.

**Found on the way.** `--list` listed every test whatever the patterns said.
It now lists the selected ones, and `geng-test-node` holds it. Also,
civil-time's `tools/templates/Dates.geng` is behind `tests/src/Dates.geng`:
the year-0 tests were written into the generated file only, so
regenerating would drop them. Every other template regenerates its file
byte for byte. This predates step 1.3, and it is left for civil-time's own
next change.

**The gates.** Seventeen of nineteen passed beside each other (fmt-fuzz
left out: no syntax moved). `fmt` failed on five files of this step's,
now formatted. That reformatting moved `Crashes`' `Debug.todo` to line 33,
which `suites.py` now expects. `scaling` failed on `canary/fmt-wide`:
`sweep.fmt_std` keeps a standard library per pinned commit and reused one
made while `test-tasks` was still in `std/`. A copy whose entries differ
from `std/`'s is now made again.

Run again, `scaling` fails on two other series: `source/modules
SHAPE=chain` and `SHAPE=star` `native-make` instructions at 256, ×6.1 to
×7.1 a step against a bound of 6. They are not this step's:

- The full run at 20:39, with every change of this step in place, judged
  both series and failed neither.
- Alone, pinned to two CPUs, and with `test-tasks` put back in `std/`,
  they measure the same ×6.1 to ×7.1.
- Above the build's fixed cost (about 48 billion instructions at 2
  modules), the work grows ×6.1 from 256 to 1,024 modules and ×12.7 from
  1,024 to 4,096. A native build is quadratic in its module count past
  about 1,000, and at 256 it is on the bound.

Step 1.1 (Dnene106, Dnene108) made a build read every module's imports, and
that is where to look first. It is in the register (`open-items.md`, M7) and not yet measured.

### RL17.8 · After: the scaling finding and the Dates template (2026-12-06, on nene)

**The quadratic build was step 1.1's.** A profile of the 4,096-module
`chain` build put the extra work in node, not the Haskell binary: 93% of
the front-end driver's time was in `Terminal.StandardLibrary.include`.
For each of the project's modules, `include` asked `needsModules` for the
standard modules it imports, and `needsModules` rebuilt the set of every
module the project and its listed dependencies provide, n modules each
time. That set is now built once (`provided`) and each module's imports
are checked against it (`importedFrom`). What a build includes is
unchanged.

| `native-make`, instructions | 256 | 1,024 | 4,096 |
|---|---|---|---|
| before, `chain` | 52.5 G | 73.8 G | 370.7 G |
| after, `chain` | 51.2 G | 59.3 G | 91.9 G |
| before, `star` | 51.6 G | 74.0 G | 375.3 G |
| after, `star` | 51.4 G | 60.6 G | 96.3 G |

Above the fixed cost of about 48 billion instructions, the two steps
went from ×6.0–8.1 and ×12.6 to ×3.7–3.8 and ×3.9, so the gate passes
both series again. The 4,096-module build went from 16.5 s to 6.6 s.

**The Dates template.** `tools/templates/Dates.geng` now carries the
year-0 tests that were only in the generated file, and `gen-dates.py`
writes `tests/src/Dates.geng` byte for byte.

### RL17.9 · An extern is not a module to `geng test` (2026-12-12, on gmktec7, Dgmk71)

**Found:** an application in a browser (`hanzi-cards`) kept its pure logic in
`src/` beside a module with a `js` extern, `src/Ext/Sound.js`. Its tests'
project listed `../src` as a source directory, and `geng test` stopped before
any test ran:

    I read each module's header to find the ones that expose `suites`, and
    Ext.Sound's does not parse: ... Expected keyword 'module'

`Outline.findSourceFiles` returns the externs under a source directory's `Ext/`
as well as its `.geng` modules, since the build needs both, and
`Terminal.Test.testModules` read every file it returned as a module header. The
JavaScript has none. `geng format` already kept only `.geng` files from the
same list.

**Dgmk71: `geng test` reads the headers of `.geng` files alone.** The filter is
in `Terminal.Test`, where `geng format` has its own, and not in
`findSourceFiles`, whose other callers (the build, the standard library's
inclusion) need the externs. An extern cannot expose `suites`, so no test is
lost.

**Held:** `harness/geng-test/node` gains `Twice`, whose extern
`src/Ext/Twice.js` begins with a comment as `Sound.js` did. Before the fix
the fixture stopped with "Ext.Twice's does not parse"; after it, its count is
10 passed where it was 9, the tenth the extern's own test. `hanzi-cards`' tests,
with `../src` back in their source directories, pass 12 of 12.

## RL18 · Step 1.4: the breaks before 0.1.0 — **survey**

§RL14.12's fourth step, started 2026-12-06 on nene. It makes the breaks
Dnene101 and Dnene102 put before the release: §RL14.9's items 1, 4 to 9,
11 and 13, and refusing `Debug` in a package. Item 10, the names and
versions, is step 1.5. Every count below was taken with grep over this
tree, `~/prj/puritty` and `~/prj/story-point-saloon` on 2026-12-06.

### RL18.1 · What each break touches, measured

**Item 1 · Refuse `exposing (..)`** (`syntax.md` S6, S7). `Type(..)`
stays, and so does the implicit preamble.

| where | `import X exposing (..)` | `module X exposing (..)` |
|---|---|---|
| standard packages, `core` and `test` among them | 98 | 0 |
| `packages/` (`toml`'s tests and tools, mostly) | 27 | 0 |
| `vendor/gilramir/` | 39 | 0 compiled |
| `harness/`, `bench/` | 1 | 5 |
| puritty | 188 | 1 |
| the saloon, `corpus/` | 0 | 0 |

- **Most of these lines carry nothing.** 121 of the import lines are
  `import Basics exposing (..)`, which the preamble already does. S6 said
  that in `core` "those lines simply delete", and the same holds
  elsewhere.
- **puritty's are its own.** 186 of its lines are in `vt/src`, importing
  `Vt.*` modules from the same package: `Vt.Cell` 24 times, `Vt.Term` 22,
  `Vt.Style` 20, and so on.
- **`vendor/gilramir/`'s are dead.** 27 are in the old `gren-toml` and
  `gren-civil-time` checkouts, which step 1.2 replaced with `packages/`.
  The 74 module headers there are `gren-format-lib`'s formatter fixtures,
  which are parsed but never compiled.
- **The module headers left:**
  - `harness/geng-test/*/src/Quiet.geng`, three of them;
  - two of `bench/memory/transient`'s probes;
  - puritty's `tmux/tests/src/Fixtures.geng`.
- **Nothing in `corpus/` uses either form**, so no golden moves. The
  refusal needs a new reject case of its own.
- **Since step 1.3, a test module exposes one name, `suites`.** That was
  S7's precondition for refusing the module form.

**Item 4 · `port_` becomes `port`** (D279; `corpus/accept/port-is-a-name`
holds `port` as an ordinary name). `node`'s `HttpServer` (5 lines) and
`WebSocketServer` (4), and their integration tests (11 lines) and
`corpus/accept/node-http-server` (21). The survey found one the table
missed: **`url`'s `Url` record has a `port_` field** (10 lines in
`Url.geng`, 5 in its tests). `url` is standard now, so it belongs in the
same change. `toml`'s two lines are a record in a doc example and change
with it. puritty and the saloon use none of these.

**Item 5 · Delete `Json.Value.foldHost`.** Its definition and its line in
the exposing list are its only occurrences in Geng, JavaScript, C, Erlang
and Haskell. Nothing else changes.

**Item 6 · `Json.Value`'s `Ord`** (`open-items.md`; `m1b-test.md`
§TS6.5).
- **What it does now:** D293 made `Ord Value` derive. The derived
  `compare` recurses on the host's stack, where the written `==` keeps a
  stack of its own. Its depth has not been measured.
- **Why it can't simply be removed:** Geng has no way to say a type is
  not ordered, because derivation stops only where an instance is
  written. So of the two ways out, only a written `compare` with its own
  stack can be built today.
- **What else is ordered because of it:** `Json.Decode.Error` holds a
  `Value`, so it derives `Ord` too.

**Item 7 · Exit codes as `UInt8`** (D509, D534). Three platforms have the
same three functions, `exit`, `exitWithCode : Int -> Task x a` and
`setExitCode : Int -> Task x {}`: `os`'s `Os.Env`, `node`'s `Node` and
`beam`'s `Beam`. The table named `os` alone. Their callers:

| where | calls |
|---|---|
| `argparse`'s two `Program` modules | 14 |
| the three test runners | 9 |
| `node`'s integration tests | 14 |
| `corpus/` | 8 |
| `bench/` | 10 |
| the fork's `Terminal.Run` and `Main` | 2 |
| puritty: its app, `ssh`'s and `ssh-crypto`'s tests, the pixel harness | 16 |

- **What `UInt8` costs on Windows:** Windows keeps a 32-bit exit code,
  where POSIX keeps the low 8 bits. A program that wants to exit with an
  `NTSTATUS` could no longer say it, and puritty's Windows build is the
  only Windows program in the tree today.

**Item 8 · Reserve `Ext.*` and `Gren.Kernel.*`** (`m1b-extern.md` §H15).
- **What sits under those prefixes:** across the standard packages,
  `packages/`, the corpus, puritty and the saloon, 332 extern
  implementations: 178 `.c`, 59 `.js`, 61 `.erl` and 34 `.h`.
- **No Geng module does.** Refusing a `.geng` module under either prefix
  breaks nothing in the tree, and it ends the silent replacement §H15
  found.

**Item 9 · The command line.** `geng --help` lists 13 commands, and their
`--help` pages show 57 flags. Each platform added its own:
`--erlc`/`--escript` appear on `make`, `release`, `run` and `test`.
- **What §RL14.9 names for before the release:** only the "Core dump"
  names (`open-items.md`, Gilbert 2026-11-10):
  - the fork's `GENG_DUMP_CORE`, `GENG_DUMP_PROGRAM_CORE` and
    `Core.Dump`;
  - the `core-golden` gate;
  - puritty's `harness/dump/core-dump`.

  The fork reads 75 `GENG_*` variables, ten of them `GENG_DUMP_*`.
- **One more name to change:** `make`'s help still offers
  `--output=assets/gren.js` as its example.

**Item 11 · What the new standard APIs expose** (§RL14.7):
- **`compiler-common`:** 22 modules, the syntax tree and the parsers,
  decided by Dnene93.
- **`compiler-node`:** 9 modules:
  - `Cli.Parser`, `Cli.PrettyPrinter` and `Cli.Report`, which §RL14.7
    says are the command's own;
  - `Compiler.Backend`, `Compiler.Lock`, `Compiler.Outline`,
    `Compiler.Package` and `Compiler.Paths`;
  - `FileSystem.Lock`.
- **`format`:** 12 modules:
  - `Formatter`, `Formatter.Render`, `Formatter.RenderTree` and
    `Formatter.Logical`;
  - four `*.Json` encoders: `Compiler.Ast.Source.Json`,
    `Compiler.Parse.Context.Json`, `Formatter.Logical.LPTJson` and
    `Formatter.RenderTree.Json`;
  - `Formatter.Logical.LiteralFormat`;
  - `Compiler.Ast.Compare`;
  - `Formatter.Audit.DecisionTrace` and
    `Formatter.Audit.PredicateAgreement`, which serve the formatter's own
    audits.
- **Not yet measured:** §RL14.7's question, whether a program can use
  `compiler-node` beside the hosted `toml` when both have a module named
  `Toml`.

**Item 13 · `.gren/` and the cache.**
- **`.gren/`:**
  - The fork names it in 21 places: `Directories.hs`, `Reporting/Exit`'s
    advice, `Terminal.Run`, `Terminal.Test`, `Terminal.Beam` and
    `Main`'s `.gren/release`.
  - Scripts name it in 10 more, here and in puritty.
  - 155 `.gitignore` files here, in puritty and in the saloon list it.
- **The cache:**
  - It is `$XDG_CACHE_HOME/geng/<version>/`, or `GENG_HOME`, and each
    compiler build adds its own key, `0.6.6-geng.<hash>`.
  - On nene it holds 750 such directories, 72 GB in all.
  - Nothing removes an old build's directory.

**`Debug` in a package** (Dnene102). Only two real uses are left.
`crypto`'s `Crypto.geng` imports `Debug` and never uses it. `test`'s
`Simplify` has two logging helpers, `logRun` and `logState`, and one
commented-out `Debug.log`. Every other mention, in `core`, `test`,
`core-wire` and the backends, is in a doc comment or a string of C or
Erlang. The work is the check, in the three places Dnene102 names:
- `package validate` and `bump`;
- a dependency reached by version;
- an optimized build.

### RL18.2 · Questions for Gilbert

1. **`Json.Value`'s `Ord`.** I recommend writing `compare` with its own
   stack, as `==` has. A type can't be marked unordered today, so taking
   `Ord` away would mean building a way to say so first, just for one
   type. If an ordered JSON value is unwanted, that mechanism is the
   alternative, and it is the larger job.
2. **Exit codes.** I recommend `UInt8` on `os` and `beam`, and on `node`
   too, so one portable call has one type. Windows's wider codes would
   then wait for a Windows-only function, if a program ever needs one.
   The alternative keeps `Int` everywhere and documents that POSIX keeps
   the low 8 bits.
3. **The command line before 0.1.0.** I recommend making only §RL14.9's
   renames now. `GENG_DUMP_CORE` and the other dump names would become
   `GENG_DUMP_IR`, `GENG_DUMP_PROGRAM_IR` and so on, and the `make` help
   example would lose `gren.js`. Commands, flags and `--erlc`/`--escript`
   would wait for 0.2's review, as Dnene101 placed it. If you want a
   command or flag renamed before the release, name it here.
4. **What `compiler-node` and `format` expose.** I recommend hiding
   `Cli.*`, which moves into the fork as the command's own. I'd also hide
   `FileSystem.Lock` and `Compiler.Backend`, which belong to the
   compiler's driver. In `format`, I'd hide `Formatter.Audit.*`,
   `Compiler.Ast.Compare`, the four JSON encoders and
   `Formatter.Logical.*`. That keeps `Formatter`, `Formatter.Render` and
   `Formatter.RenderTree` as the API that prints Geng the way `geng fmt`
   does.
5. **The build directory's name.** I recommend `.geng/`, which sits
   beside `geng.toml` and `geng.lock`. The cache would keep its place,
   with `0.1.0` as the version key. A development build's key would keep
   its hash, and `geng paths --cache` would say where it is. Clearing a
   development machine's 72 GB is a cleanup step, not a break, and goes
   in the register.

### RL18.4 · Gilbert's answers (2026-12-06, on nene)

Gilbert agreed with all five recommendations. He asked about Windows
first, which is answered under Dnene116.

**Dnene115 · `Json.Value`'s `compare` gets a stack of its own**, as its
`==` has. `Ord Value` stays.

**Dnene116 · Exit codes are `UInt8` on every platform:** `os`, `node` and
`beam`.
- **Why one type everywhere:** today each runtime passes an `Int` to the
  system as it is. Linux keeps the low 8 bits, so `256` exits as 0, a
  failure reported as success. Windows keeps all 32 bits. `UInt8` makes
  the codes 0 to 255 mean the same thing everywhere, and they reach
  Windows unchanged. Every literal exit code in this tree, puritty and
  the saloon is between 0 and 102.
- **Windows's wider codes come later:** installers use 3010 and 1641, and
  some tools return a Win32 error number. A program that needs one will
  get a Windows-only call that takes the full code, in a module only a
  Windows build can import. It is registered and not built.

**Dnene117 · Only the "Core dump" names change before 0.1.0.**
`GENG_DUMP_CORE` becomes `GENG_DUMP_IR`, its siblings follow, and `make`'s
help loses `gren.js`. Commands and flags wait for 0.2's review.

**Dnene118 · `compiler-node` and `format` expose less.** Hidden:
- in `compiler-node`: `Cli.*`, which moves into the fork,
  `FileSystem.Lock` and `Compiler.Backend`;
- in `format`: `Formatter.Audit.*`, `Compiler.Ast.Compare`, the four JSON
  encoders and `Formatter.Logical.*`.

`format` keeps `Formatter`, `Formatter.Render` and
`Formatter.RenderTree`.
*Amended by Gilbert on 2026-12-06, while it was built (§RL18.5):
`FileSystem.Lock` is deleted, since nothing called it, and `format` keeps
`Formatter` alone, since nothing outside it could build `Render`'s input.*

**Dnene119 · The build directory is `.geng/`.** The cache stays where it
is, under the version key `0.1.0`. A development build keeps its
hash-keyed directory. Clearing the old directories is a cleanup step and
is in the register.

### RL18.3 · Steps, once the answers are in

- **Small changes first, each gated on its own:**
  1. delete `foldHost`;
  2. `port_` becomes `port`, `url` included;
  3. reserve `Ext.*` and `Gren.Kernel.*`, with a reject case;
  4. the "Core dump" names.
- **Next, the user-facing ones that need the answers:** exit codes,
  `Json.Value`'s `Ord`, the exposed modules, and `.gren/`.
- **Then `exposing (..)`:**
  - the 121 `Basics` lines go away;
  - the rest are written out, puritty's `vt` among them;
  - the six module headers get their lists;
  - the refusal lands with an error that lists the names the module
    uses.
- **Last, the `Debug` check,** after `crypto` and `test` are cleaned.

### RL18.5 · Progress (2026-12-06, on nene)

**The four small changes are done** (RL18.3's first list):

1. `Json.Value.foldHost` is deleted, with `Visit`, `Built`, `foldLoop`,
   `take` and `toArray` behind it. `Maybe.isJust` is left.
2. `port_` is `port` in `node`'s `HttpServer` and `WebSocketServer`, in
   `url`'s `Url` record and in the code that names them:
   - `node`'s integration tests;
   - `url`'s and `toml`'s sources and tests;
   - `corpus/accept/node-http-server`.

   `corpus/refine/widths` and `accept/port-is-a-name` keep theirs, since
   they are about the name.
3. A `.geng` module named under `Ext.` or `Gren.Kernel.` is refused as a
   "RESERVED MODULE NAME".
   - The check is in the builder's `crawlFile`, after the name-mismatch
     check.
   - `corpus/reject/module-under-ext` holds it, under the harness feature
     `reserved-module-prefixes`.
4. The dump variables and one help example:
   - `GENG_DUMP_CORE` is `GENG_DUMP_IR`, and `GENG_DUMP_PROGRAM_CORE` is
     `GENG_DUMP_PROGRAM_IR`, in the fork, `bench/` and `harness/`.
   - The history documents and `.patch` files keep the old names.
   - `make`'s help offers `--output=assets/main.js`.
   - **Two names stay, by Gilbert's choice:** `Core.Dump` and puritty's
     `harness/dump/core-dump`. In his words, "the haskell-based compiler
     will disappear later anyway".

**What the gates showed.** Everything that moved has a reason:
- **`core-golden`:** 15 items moved, all from the first two changes.
  - Deleting `foldHost` renumbers the fresh names that come after it
    (`foldlHelp$q396` became `$q364`, for example), and moves the
    dependency hashes of `core`'s modules.
  - Renaming `port_` changes `node-http-server`'s Core and the hashes of
    `HttpServer`, `WebSocketServer`, `Url` and `Url.Parser`.
  - Once the `$qN` numbers are normalized, nothing else differs. The
    goldens were rerecorded.
- **`fmt` and `beam`:** they compare against the same goldens (`beam`
  through `one-constructor-untagged`'s link golden), and failed only
  because of it.
- **Two `run` cases failed under the full run's load and pass alone,
  three times in three:**
  - `os-process-terminal` on `geng-c-gc`, which didn't match its spec;
  - `os-signal-windows` on `geng-c-windows`, which timed out.
- **`scaling`:** `source/module-mesh` reached its front-end point limit
  at 1,024 modules. That limit is wall-clock time, and the run used 36
  core-hours.
- **Rerun together, `beam`, `fmt` and `scaling` pass:** 3 of 3 in 1,128 s,
  and `scaling` has no failures. The other 14 gates passed in the full
  run.
- **`fmt-fuzz` couldn't build the formatter's CLI.** It has looked for
  `std` beside `vendor/gren-lang/compiler` since §RL15 moved it.
  - `fmt-fuzz.py` now sets `GENG_STD`, and the CLI builds.
  - The fuzzers weren't run, since the syntax didn't change.

**Exit codes are `UInt8`** (Dnene116, item 7).
- **The signatures:** `exitWithCode : UInt8 -> Task x a` and
  `setExitCode : UInt8 -> Task x {}` in `os`'s `Os.Env`, `node`'s `Node`
  and `beam`'s `Beam`. Each passes `UInt8.toInt` to the extern it had,
  so no host code changed.
- **Literals need no annotation.** Every caller that passes a literal
  compiles unchanged: the test runners, `node`'s integration tests,
  `corpus/` and `bench/`.
- **The docs point at `UInt8.fromIntChecked`.** `UInt8.fromInt`
  saturates, so a negative `Int` would end a program with 0, which reads
  as success.
- **`argparse`'s `ExitValue` and `ExitMessageValue` carry a `UInt8`.**
- **Two programs pass a status through,** and each now has an
  `exitStatus : Int -> UInt8` that keeps 0 to 255 and makes anything
  else 1:
  - the fork's front end, for a command's status, a child's among them;
  - puritty, for its shell's and the SSH remote's statuses (SSH's is 32
    bits). Its checks list marks the fallback `meant`.
- **The Windows-only 32-bit call stays registered** in `open-items.md`
  M7. Nothing needs it yet.
- **What the checks showed:**
  - `node-process`, `os-env`, `os-exit`, `os-process-terminal` and
    `platform` pass on every target.
  - puritty builds, and its 21 unit runs pass on node, Linux and
    Windows.
  - **The gates:** 17 of 19 passed at first. `core-golden` and `fmt`
    moved only where `node.Node`'s hash changed, and where
    `node-process`'s link gained a binding, `UInt8.toInt`. Rerecorded,
    both pass. The wire report's counts move with the same calls.

**`Json.Value`'s `compare` keeps a stack of its own** (Dnene115, item 6).
- **It answers what the derived instance did.** `accept/json-instances`
  gained 41 order rows covering:
  - every pair of kinds;
  - NaN, `-0` and the infinities;
  - strings past the BMP, prefixes, arrays and objects;
  - `<`, `max` and `Array.sort`;
  - `Json.Decode.Error`'s derived order through it.

  They were recorded under the derived instance, where all 21 targets
  agreed. The written instance gives the same output on all 21.
- **How it works:**
  - A written `instance Ord Value` walks the `Pending` stack that `==`
    already used, in one self-recursive function, `order`.
  - Constructors are compared by their rank in the declaration.
  - An object's member compares its key before its value, as a derived
    record's alphabetical fields did.
- **What it buys: `accept/json-deep-order`.** It orders `json-deep`'s
  100,000-level values four ways.
  - Under the derived instance it runs out of stack on node; native's
    larger stack got through.
  - With the written one it passes everywhere it can run.
  - `geng-hs-nopasses` and `geng-hs-spec` diverge, as in `json-deep`,
    since they leave out the tail-call pass.
  - `geng-c-gc` skips it, as it skips `json-deep`: under stress
    collection it takes four and a half minutes.
  - Stock Gren can't compare a JSON value, so the case requires
    `classes`.
- **The gates:** 16 of 19 passed at first. `core-golden`, `fmt` and
  `beam` failed only on goldens for the two cases. One was new; the other,
  `json-instances`, had new rows whose links reach `Json.Decode.Error`'s
  and `Array`'s `compare`. Rerecorded, all three pass. The wire counts
  move with the new code. The fork's `core-proved` follows core.

**`compiler-node` and `format` expose less** (Dnene118, item 11).
- **`compiler-node`** exposes `Compiler.Lock`, `Compiler.Outline`,
  `Compiler.Package` and `Compiler.Paths`.
  - `Cli.Parser`, `Cli.PrettyPrinter` and `Cli.Report` move into the
    fork's new `cli/` directory, with their 76 tests as `cli-tests/`;
    `suites.py` calls the suite `cli`. They have a directory of their own
    so that `cli-tests` and `gren-format` can compile them without the
    fork's `Main`.
  - `Compiler.Backend` moves to the fork's `src/`, since only the fork
    used it. `Compiler.Paths` imported it without using it.
  - **`FileSystem.Lock` is deleted, with its six integration tests**
    (Gilbert, 2026-12-06). Nothing in the tree called it, so hidden it
    would have been code only its own tests reached. The integration
    tests keep their five on `geng.toml`.
- **`format` exposes `Formatter` alone.** `Formatter.Render` and
  `Formatter.RenderTree` were to stay, but `Render` takes a Logical
  Printing Tree that only the hidden `Formatter.Logical` builds. So
  Gilbert hid both (2026-12-06). Eleven modules are hidden in all:
  - `Compiler.Ast.Compare`;
  - the four JSON encoders;
  - both audits;
  - `Formatter.Logical` and `Formatter.Logical.LiteralFormat`;
  - `Formatter.Render` and `Formatter.RenderTree`.
- **Projects that need a hidden module compile its package's sources as
  their own,** through `source-directories`:
  - the fork, which re-parses and compares every file it formats;
  - `gren-format`, for its dumps and audits, with the fork's `cli/`;
  - `format`'s tests;
  - `bench/native-fmt`, which copies the library's `src/` into the
    project it writes.

  Measured before anything was hidden: a local module takes the place of
  a standard package's module with the same name. `gren-format` built
  all 39 modules with the library's `src/` among its own.
- **The gates:** 17 of 19 passed at first. `docs` and `scaling` failed
  only on what was hidden, and pass after these fixes:
  - `doc/index` listed the hidden modules. It was rerecorded, and only
    their lines went.
  - `scaling`'s formatter drivers, built by `bench/sweep`, imported them.
    They now compile the library from their std's `src/`, which is also
    in the build's key.

  The suites keep `cli` at 76 and `format-cli` at 91, and
  `compiler-node-cli` holds its 5 on `geng.toml`.

**The build directory is `.geng/`** (Dnene119, item 13).
- **In the fork:** `Directories.projectCache`, the advice in
  `Reporting.Exit`, `geng run`'s program, `geng test`'s generated main and
  `geng release`'s staging, with their comments. "CORRUPT CACHE"'s note
  lost its "your the".
- **In the harness and benches:** the paths `native.py`, `wire.py`,
  `core-golden.py`, `cache.py`, `refine.py` and `bench/scaling/survey.py`
  build, and the prose. `fmt.py`'s and `gates.py`'s skip lists keep
  `.gren` and add `.geng`.
- **Elsewhere:** puritty's `fmt.sh` and the format library's
  `corpus-check.py` skip both.
- **`.gitignore`:** 61 files mention the directory, not §RL18.1's 155.
  Each gained a `.geng/` line beside its `.gren/` line: here, in the 13
  vendored checkouts on `geng` that the tree builds from, and in
  puritty. The saloon had both already.
  - `.gren/` stays ignored, since the `stock-gren` target and the
    format library's stock tools still write it.
  - The retired checkouts (`gren-bignum`, `gren-civil-time`, `gren-toml`,
    `gren-unit-node`) and blaix's `gren-effectful-tests` are left alone.
- **Not changed:**
  - The history documents keep `.gren/`.
  - The cache's key becomes `0.1.0` with the version itself (step 1.6).
  - Old `.gren/` directories on disk are build output, and nothing
    deletes them.
- **The gates:** 18 of 19 passed. `run` failed once, on
  `accept/os-write-some` on `geng-c`: "a full terminal: …, then 3584"
  where 0 is expected.
  - It passed three runs in three alone, which I first took for a load
    flake. Gilbert asked for a second look.
  - **CPU load doesn't do it:** 200 of 200 runs pass with 64 busy loops,
    at a load of 36.
  - **Many terminals at once do:** 7 of 256 runs, 32 at a time, every
    one at 3,584.
  - **So does a C program** that writes to a terminal's master with
    `write` until EAGAIN and then writes once more: 1 in 256, also
    3,584.
  - **The cause is the kernel, not Geng's runtime.** A write to the
    master is handed to the line discipline by a worker that can make
    room after the refusal, so the row raced the kernel. After a 20 ms
    pause, a write took more in 511 of 512 runs.
  - **The fix:** the case already had `settled` for this, found for its
    raced row on `geng-c-gc`. The full-terminal row now uses it too.
    512 of 512 runs pass, 32 at a time, as do all four targets that run
    the case.

**A written `exposing (..)` is refused** (Dnene121, item 1; `syntax.md`
S6, S7).
- **The check:** `Canonicalize.Module.canonicalize` refuses a written
  `import X exposing (..)` and a written `module X exposing (..)` before
  anything else, as "EXPOSING EVERYTHING".
  - The implicit imports are `Src.Open` too, and so is a headerless
    module's header, but neither was written. A written import carries
    the parser's exposing comments; a written header carries a name.
  - `Type(..)` is untouched.
- **The import's error lists the names the module uses,** in the order
  `geng fmt` sorts them, so a suggestion copied in is already formatted.
  - The canonicalizer finds them. The module is canonicalized again with
    the import exposing only the names found so far, and each unqualified
    name it can't find that the import's interface exposes is added
    (`Foreign.needFor`).
  - A variant brings its type with `(..)`, a method its class, and an
    operator its parentheses.
  - **A value shadows a method of its name,** and that is the one way a
    closed import can change a name's meaning quietly; any other clash
    is ambiguous.
    - The first version missed it: `core`'s `Test.Array` wrote `append`
      for `Array.append`, the list left it out, and `append` fell to
      `Basics`' `Appendable` method. `core`'s suite caught it, with three
      `pushLast` tests reversed.
    - The rerun now also hides the methods named like the import's
      values, so such a use is "not found" and gets listed.
    - A check over all 261 rewritten imports found no other case. It
      flagged two candidates, both false: `BigInt` defines its own `xor`,
      and `Random` writes only `Bitwise.xor`.
  - A failed lookup can stop an expression before its later names are
    looked up, so this repeats until nothing new turns up. It only runs
    on the way to an error.
  - When the module needs none of the names, perhaps because the
    preamble already gives them, the suggestion is the bare import.
- **The header's error lists everything the module declares:** types and
  classes in the order written, then values, then operators. That is
  what `(..)` exposed, and the note says to keep the names other modules
  use.
- **`core` was S6's exception, not its easy case.** "Those lines simply
  delete" holds everywhere else.
  - `core` is built without the preamble (`Parse/Module.hs`), because
    the defaults import `Maybe`, `Array` and `String`, which `core`
    defines. Its 27 `import Basics exposing (..)` lines were the only
    thing putting `Basics` in scope.
  - Each now lists what its module uses, written from the new error.
    S6 has a note saying so.
- **The rewrite was driven by the error** (a script over each project's
  build). Rewritten:
  - `core`'s 27 `Basics` lines and `Dict`'s `Maybe`;
  - 30 in `core`'s tests and integration tests;
  - 13 in `test`'s tests, one in `gren-i18next`'s;
  - in puritty: 186 in `vt`, one in its tests, one in the app, and 53 in
    the frozen `recut/vtp` probe, which still builds.
  - Four modules already imported the same module more than once. The
    seven duplicate lines went.
- **By hand:**
  - `append` in `Test.Array`'s list, from the first version's miss;
  - `test`'s `PerformanceRegressionTests`, Elm-era code that doesn't
    parse and nothing compiles;
  - the headers, each listing what its importers use: `suites` for
    `gren-i18next`'s `Tests`, `floating` and
    `output` for puritty's `Fixtures`, and the names `Main` reads for
    the two transient probes.
- **Deleted:** 54 `Basics` lines outside `core`'s `src`: 25 in its
  tests, one in `test`, 27 in `packages/` and one in `bench/json`.
- **Left alone:**
  - the retired `gren-toml` and `gren-civil-time` checkouts;
  - `gren-format-lib`'s formatter fixtures;
  - the formatter-only generators (`bench/fmt-comments`, the sweep's
    `wide` and `list`), since the formatter still parses `(..)`.
- **The sweep's `exposing` probe** now lists its N names on both sides,
  one a line. At 16,000 names a single line is past the columns the
  parser counts. It passes at 1,000, 4,000 and 16,000 on every target,
  with no flags.
- **New cases:** `corpus/reject/import-exposing-all` (a written
  `Basics`, an aliased import with a variant and an `append` that
  shadows the method, an unused import) and
  `module-exposing-all`, the names S6 and S7 gave them. The feature is
  `exposing-everything-refused`, which stock Gren lacks.
- **A bug found on the way:** with `GENG_DEP_ERRORS=1`, two dependency
  modules failing at once printed their reports word by word over each
  other. `reportDepError` now holds a lock while it writes.
- **The help pages** (`language.md`, `hint/imports.md`) no longer say "a
  later compiler will refuse it".
- **`geng test`'s `Quiet` fixtures are gone.** They exposed `(..)` to
  check that a module not naming `suites` is left out. That can't be
  written now, and with `exposing (suites)` they ran and failed.
- **The gates:**
  - `run` goes from 10054 case-runs to 10098: the two new cases on 22
    targets, passing on 21 and skipped on stock Gren.
  - `docs`' `doc/help-hint` case holds the new `hint/imports` page.
  - `suites` holds 52/52, `core`'s at 1056 tests.
  - The rest hold as before.

**`Debug` is refused in a package** (Dnene102, the last of RL18.3's
steps; `syntax.md` S8).
- **First the two real uses went:** `crypto`'s unused `import Debug`, and
  `test`'s `Simplify` logging helpers, `logRun` and `logState`, with the
  three commented-out blocks that called them.
- **The three places Dnene102 names:**
  - `geng package validate` and `bump` refuse a version whose own modules
    call `Debug`, as "DEBUG IN A PACKAGE". The published version `bump`
    compares against is not asked.
  - A dependency reached by a version is refused when it is built, as
    "DEBUG IN A DEPENDENCY", naming the package, its version and the
    modules. `Gren.Details.build` asks the artifacts, cached or not, as it
    already asks `targetDrift`, so the answer does not depend on the cache.
  - A package taken from a `[sources]` path may call `Debug` in a
    development build. `--optimize`'s check now reads every dependency's
    Core besides the project's, so it refuses one there, naming the module
    and its package.
- **How a build knows a path from a version:** the front end marks each
  resolved package `local` when its lock origin is a path, and sends it.
  `core` and the standard packages are the toolchain's and are not local.
  A front end that sends no mark, the bootstrap's among them, is read as
  "reached by a version", the strict answer.
- **`Debug` itself is skipped.** Its `log` calls its own primitive and its
  `todo` lowers to a `Todo` crash, so `Nitpick.hasDebugUses` would have
  flagged `core`.
- **Found on the way, not changed:** `--output=/dev/null` skips code
  generation, and `--optimize`'s check with it, so `geng make --optimize
  --output=/dev/null` accepts a program that calls `Debug`. That was so
  before; the cases build to a file.
- **New cases:**
  - `corpus/resolve/debug-in-dependency`: a hosted package that calls
    `Debug` is refused, the same package from a path builds, and
    `--optimize` then refuses it.
  - `corpus/refine/semver/debug-added`: a version that adds a
    `Debug.log`, refused by `bump` and `validate`. The semver harness lets
    `bump` refuse, and compares the refusal like any answer.
- **Measured:** puritty, the saloon and `packages/` call `Debug` nowhere.
  The four mentions in `packages/` are in C and Erlang strings and doc
  comments.
- **The gates:** all 19 but `fmt-fuzz` pass.
  - `resolve` goes from 15 cases to 16, and `refine` from 126 to 127.
  - `oracle` goes from 111 programs to 112, since it runs the semver
    cases too.
  - puritty's app builds.

### RL18.6 · `stream` is `web-streams`, and `Stream` is `WebStream` (Dnene166, 2026-12-13, on nene)

**Where it came from.** Reading the standard library's documentation site
(§DC24), Gilbert found `stream` an odd name: so generic, for what is only
Web Streams.

**What it is.** The package is the WHATWG Web Streams API, JavaScript's
`ReadableStream`, `WritableStream` and `TransformStream`, with gzip and
deflate. It builds only for `js` and `wasm`, and its summary already said
"Web Streams". The name is inherited, not designed: in Gren, `Stream` was
a module of `core`. D34 moved it into a package of its own
(`m1b-source.md` §SO21), and the package took the module's name.
- On the JavaScript side, `node` imports it in 13 files: stdin and stdout,
  files, child processes and HTTP. `browser` and `simulation` import it
  once each, and so do the front end and the formatter, argparse and
  coverage code, which run on node.
- Native and the BEAM never use it. `os` reads and writes whole `Bytes`.
  puritty, the Story Point Saloon and ohnotype import none of it.

**Dnene166:** the package is `web-streams`
(`github.com/geng-language/web-streams`), and its modules are `WebStream`
and `WebStream.Log`. The package's name says what it is, on the
documentation site too. Renaming the module as well leaves `Stream` free
for a stream that every target has, if Geng ever gets one, where a
JavaScript-only binding would otherwise hold the obvious name.
- It is a break before 0.1.0, and there are no users to migrate
  (no-users rule). Gren code that imports `Stream` needs its import
  changed, and Geng already differs from Gren by more than that.
- `Stream.Log` is how a node program prints, so this changes the most
  visible line of the most common program. That is why it is done before
  the release.

**What moved.**
- `packages/stream` is `packages/web-streams`, and `std/stream` is
  `std/web-streams`. `Stream.geng`, `Stream/Log.geng`, `Ext/Stream.js` and
  `Ext/Sim/Stream.js` are `WebStream`'s, and its externs name the JS module
  `WebStream`. The simulation's event labels say `WebStream.read` and so
  on. The module comment now says what Web Streams are, and that a native
  or BEAM program uses whole `Bytes` from `os` and `beam` instead.
- Every Geng source that imports it is changed, in this repository and
  in the forks: `node`, the compiler front end, `compiler-node`,
  `gren-argparse`, `gren-coverage-node` and `gren-format`. `core`'s
  `Console` comment names the new package. 58 sources that were formatted
  before were formatted again, since `import WebStream` sorts elsewhere.
- The corpus's six cases import `WebStream`, and their `requires` tag is
  `web-streams`. `inspect-core-types` prints its own labels, so its
  expected output says `WebStream.Error`. The `stock-gren` target no
  longer has the feature: stock's `core` has the same module as `Stream`,
  and a case written for the fork's name is not stock's to build.
- The harness's package tables (`run.py`, `docs.py`, `fmt.py`,
  `beam.py`, `coverage.py`) and the benches' manifests name `web-streams`.
  `geng help native` and the site's status and FAQ pages list it under
  its new name.

**Left as they are.**
- The retired checkouts. `gren-toml` imports `Stream`, but nothing builds
  it.
- `blaix/gren-effectful-tests`, which nothing builds since §RL17.
  `bench/beam-test/prepare.py` patches a copy of its `Log.geng`, so its
  search strings stay `Stream`, and the manifest it writes names
  `web-streams`.
- Recorded measurements (`bench/own/measure`, `bench/pushlast/census`),
  built JavaScript under `bench/ryu`, the stock runners' templates in
  `run.py`, and the design documents. They describe what was, and say
  `stream`.

**What was measured.** Core goldens were re-recorded. In the top-level
`deps.sha256`, only the modules that import `WebStream` moved. In the
`passed` and `mono` trees, specialized rows such as `core.Time` were
regrouped, because a specialization's name hashes in the name of the
module it came from.

18 of 19 gates ran together (all but `fmt-fuzz`, since no syntax changed),
and 15 passed at once.
- `suites` 53/53, `docs` 54, `core-golden` and `cache` 265 each, `embed`
  192 pass and 8 skip, and `fmt`, `beam`, `refine`, `oracle`, `own`,
  `wire`, `native`, `proto`, `resolve`, `quad` and `scaling` all passed.
- `reject/bare-name-not-standard` lists the standard packages by name, so
  its recording is changed to say `web-streams`.
- `accept/c-native-variables` failed on all four C targets and on
  `--optimize`. That was not this rename. Its header,
  `packages/vars/vendor/include/vars_scale.h`, never reached the
  repository from gmktec7 (Dgmk74), because the root `.gitignore` ignores
  every `vendor/`. The header is recreated with `VARS_SCALE 7`, the value
  the case's `135` implies, and `.gitignore` now excepts that one
  directory.
- `browser` failed one run, WebKit's script shape of
  `navigation-no-links`, with 279 of 280 passing. The case does not use
  Web Streams. It then passed 13 times out of 13: three runs on a quiet
  machine and ten with every core busy. It is counted as a flake.

Both cases now pass on every target that failed them.

## RL19 · Step 1.5: a race keeps what its readers took — **survey; built (Dnene122)**

§RL14.13's survey, made 2026-12-07 on nene, of the options Dnene120 put on
the plan. The probe is `bench/race-give-back/`: a case that reads three
sources of 3,000 items each through a loop of `Task.race` in eight shapes,
and a script that patches two of the options into its JavaScript.

### RL19.1 · Where the item goes

The three schedulers keep one rule, D377's, and they keep it the same way:

- **A kill gives back only an answer that has not been stepped.** It is the
  process's root, and the process is not waiting: `raw_kill` (C),
  `_TaskPrim_rawKill` (JavaScript), `rawkill` (BEAM). Stepping it clears
  the give-back (`step_in`, `_TaskPrim_stepIn`; on the BEAM, `step`'s
  `source_answer` clause).
- **A race answers its waiter with a plain value.** C's `child_succeeded`
  settles with `geng_task_succeed(value)`, JavaScript's `_TaskPrim_race`
  with `_TaskPrim_succeed(res)`, and the BEAM's `scope` the same way. So an
  outer race that kills an inner one has nothing to give back, even when
  the inner race's answer came straight from a reader.
- **The readers with a give-back** are `Source.next` on every backend, and
  natively the rows that call `geng_succeed_giving_back`: `os`'s
  `File.read` and `Net.accept`, on Linux and Windows.

### RL19.2 · puritty's two shapes, counted

Items that arrived, of 3,000 from each source, in the order the sources
were listed:

| shape | `geng-hs` | `geng-beam` | `geng-c` |
|---|---|---|---|
| `plain`, `map` | all | all | all |
| `emit` | 3000 0 0 | 2751 277 2092 | 3000 0 0 |
| `nested` | all | 2905 2981 3000 | all |
| `nested-emit` | 0 0 3000 | 81 1912 3000 | 0 0 3000 |
| `nested-d1` | 0 3000 3000 | 2429 2935 3000 | 0 3000 3000 |
| `nested-d2` | all | 2512 2922 3000 | all |
| `nested-d3` | all | 2400 2932 3000 | all |

- **`emit`, on JavaScript and C:** each branch takes its item in one round
  and waits a round for its emit. The first back settles the race and
  kills the other two, each with an item in it. So two items in three are
  lost, every round, and always from the same two sources.
- **`nested`:** an item is lost only when the outer race's other branch
  settles after the inner race has answered and before the outer branch
  has stepped that answer. That takes the right rounds. On JavaScript and C,
  `nested-d1` has them every time. The BEAM's order differs from run to run
  (a second run: `emit` 2777 255 2073, `nested` 2908 2970 3000), and it
  loses in every nested variant.

### RL19.3 · Each option, measured

1. **Document the rule.** This is not done yet, and it is done in any
   case.
2. **Carry the give-back through a race.** Prototyped in the JavaScript
   (`patch.py carry`): a process keeps the give-back of the last reader's
   answer it stepped until it next waits, and a race answers with its
   winner's.
   - **Results:** `nested` and `nested-d1` to `-d3` lose nothing. `emit`
     and `nested-emit` lose what they did before.
   - **What it changes:** no race answers anything different. Only an answer
     that would have been dropped goes back.
   - **Cost:** one field per process and a store per stepped answer. The C
     and BEAM schedulers have the same three places: the step, the race's
     success, and the kill. Not built in either yet.
3. **Report the shape in `geng report proofs`.** Not prototyped, because it is
   the most expensive of the four:
   - **Tracking:** the branches of a race are task values built anywhere.
     puritty's loop joins six arrays of them (`Main.geng` 1793), made in
     helpers. A check would have to follow task values through functions
     and arrays in Core, and the refinement checker does not do that: it
     asks about fallbacks.
   - **Harmless matches:** it would flag `Os.Process.run`'s `givenUp`,
     which reads `stopped` and then sleeps, and whose loss is harmless, so
     it needs a list of meant ones.
4. **Let the first branch to take something win.** It comes in two forms:
   - **4a, through every race around the take** (the form in §RL14.13).
     It would break `Os.Process.run`. That is read from the code, not run,
     since `os` is native and the prototype is JavaScript.
     - **The output limit:** reaching it runs `stop`, which sends
       `SIGTERM` and emits `stopped`. Meanwhile `finished` reads the pipes
       to their end and answers with what they gave.
     - **What 4a does to it:** `givenUp`'s read of `stopped` would commit
       the outer race (`finished` against `givenUp`) to `givenUp`. That
       kills `finished` with its bytes, and `givenUp` fails with empty
       output a second later.
     - **What fails:** `accept/os-process-run`'s rows "output limit"
       (`stdout more`) and "a duration, a grandchild holding the output it
       wrote to" (`stdout early, stderr late`).
   - **4b, the race directly around the take only.** Prototyped in the
     JavaScript (`patch.py commit`): a reader's answer stepped in a race's
     branch cancels the branch's siblings, and the race answers when that
     branch does.
     - **Alone:** `emit` loses nothing. `nested-d1` still loses all of the
       first source, since an inner race's answer is not a reader's.
       `nested-emit` loses 1: an inner branch at work, killed when the
       outer race commits.
     - **With option 2:** only `nested-emit`'s 1 remains.
     - **What commits:** only a reader's own answer commits a race. An
       answer that option 2 carries out of an inner race gives back, but it
       does not commit the race around it. If it did, 2 and 4b together
       would be 4a for every inner race that is pure after its read, and
       `givenUp` is one. The probe counts the same either way.
     - **What it changes in meaning:** a race whose branch reads and then
       does more no longer answers before that branch does. So `race [ read
       |> andThen work, timeout ]` no longer times out once the read has
       taken something. Concurrent ML's `choose` and `wrap`, and Go's
       `select`, commit at the same point, the communication, and run what
       follows it unraced.
     - **A gap in the prototype:** the commit does not wait for the killed
       siblings' release handlers, and the probe has none. Built for real,
       the race would wait for them, as `settle` does now.
5. **Give back from a process at work.** This goes to the register. The
   runtime can't undo an emit to a reader, or a write to a pipe, in
   general.

The prototypes' run times on the probe are 0.11–0.14 s against
0.11–0.14 s. They are not comparable, since a patched run reads the items
the original loses.

### RL19.4 · The races in this tree

| where | its branches | 2 | 4b |
|---|---|---|---|
| `Os.Process.run`, `givenUp` (`Process.geng` 269) | a sleep and then `stop`; `Source.next stopped` and a map | nothing to give | no change: the reader's branch is pure after it |
| `Os.Process.run` (283) | `finished` and `givenUp` | nothing | no change: no reader is stepped in either branch itself |
| `Os.Process.readUpTo` (324) | `File.read` and a map; `Source.next gone` and a map | already safe | no change |
| `Os.Net.connect` (313) | attempts, which are externs with no give-back, and a sleep | nothing | no change |
| `Test.Beam.receive` (122) | `Source.next` and a map; a sleep | already safe | no change |
| puritty's loop (`Main.geng` 1793–1802) | bare reads and maps since SC49 (`Backend.geng`'s rule) | already safe | no change |
| puritty, `Main.geng` 889 and `SettingsProgram.geng` 380 | a reader and a map; a sleep or the window's events | already safe | no change |

The saloon has no race. In the corpus, 21 cases race and 16 of them race a
reader. The gates would price 2 and 4b against those.

### RL19.5 · Questions for Gilbert

1. **Which options?** Leaning: 1, 2 and 4b, all three schedulers, with the
   probe as a corpus case that requires every item. 3 is not for 0.1.0,
   and 5 goes to the register.
   - **Why:** 2 changes no answer, and it closes the nested shape. 4b
     closes the common shape, a read followed by an action, on every
     backend.
   - **What is left:** a nested race whose inner branch is at work, which
     the documented rule covers.
   - **What 4b costs:** a race no longer interrupts a branch once that
     branch has taken something. That changes when it answers, not what is
     lost, and no race in this tree or in puritty depends on it.
   - **Against 4a:** it breaks `Os.Process.run`.
   - **Against 2 alone:** it leaves puritty's first shape silent, which
     the correctness rule does not accept.
2. **If 4b: is it said as Task.race's rule?** Leaning: yes, as "a branch
   that takes an item from a reader has won", with the timeout form spelled
   out. To time out the work too, race the read against the timeout, then
   race the work against a second one.

### RL19.6 · Gilbert's answer (2026-12-07, on nene)

**Dnene122 · A race keeps what its readers took** (Gilbert, 2026-12-07: "I
accept your suggestions"). Options 1, 2 and 4b, on all three schedulers. 3 is
not for 0.1.0, and 5 goes to the register. `Task.race`'s documentation says
"a task that takes an item from a reader has won", with the timeout form
spelled out. Asked first what 4b does to a timeout: it bounds the wait for an
item, not the work after it, and the documentation shows how to bound both.

### RL19.7 · Built (2026-12-07, on nene)

**The schedulers.** Each does the same three things:

| | JavaScript (`Generate.CoreJS.Prim`) | C (`geng_rt.c`) | BEAM (`geng_rt.erl`) |
|---|---|---|---|
| a stepped reader's answer is held | `proc.held` | `p->held`, the node, its `answer` cleared | `held => {Pid, E}` |
| it commits the race | `proc.commit`, set on a race's branches | `p->race`, `commit()` | `race => Sid`, `commit/2` |
| a race carries it | `giveBack` and `carried` on the answer | `A_CARRIED` | `{carried_answer, Pid, E, V}` |

- **When the hold ends:** the next wait.
- **What commits:** only a reader's own answer. A carried answer gives
  back, and it doesn't commit.
- **The commit:** it cancels the siblings at once. What those
  cancellations leave, their release handlers, is kept in the scope
  (`left`) and runs at the settle, first.
- **A race cancelled from outside:** if it is cancelled after it has
  settled but before it answers, it gives back what its answer carries.
- **The BEAM:** a race's branch can't reach its own process's state, so
  the `sys` frame's unwind hands the hold over in the process dictionary
  (`geng_held`).
- **The embedded copies:** the C and BEAM runtimes are regenerated
  (`native.py --embed`, `beam.py --embed`).

**`accept/source-race-shapes`** is the probe's case with every item
required, and two rows besides:

- **`waited`:** a branch reads, then tells its sibling, which would fail
  as soon as it heard. The race answers the item.
- **`released`:** a sibling inside a `bracket` is cancelled at the commit,
  and it releases before the race answers.

It leaves out `nested-emit`, the register's case, which the bench keeps.

| | `geng-hs` | `geng-beam` | `geng-c` |
|---|---|---|---|
| before | `emit`, `nested-d1` and `waited` fail | `emit`, every nested row and `waited` fail | as `geng-hs` |
| after | passes | passes | passes, and on `geng-c-gc` |

- **How "before" was measured:** on `geng-hs`, by the probe before the
  change (§RL19.2). On `geng-c` and `geng-beam`, by running the case
  before their schedulers were changed.
- **`waited`'s first form failed on the BEAM after the change too.** In
  that form the sibling failed a round later on its own. A BEAM read is a
  message to the source and back, so the sibling had failed before the
  read took anything, and that answer is right. Both backends are now held
  by the signal form, which the old schedulers fail by reading, not by
  running: the sibling hears the signal before the reading branch finishes.

**`Os.Process.run` read its stop signal in a way that won its race.**
The gates found it (run 14):
- **What failed:** `accept/os-process-run`'s two output-limit rows, on
  `geng-c`, `geng-c-gc`, `geng-c-gcc` and `geng-c-windows`, and under
  `--optimize` on `geng-c`. They gave `stdout ` where they should give
  `stdout more`.
- **Why:** `run` races `finished`, which reads the outputs, against
  `givenUp`, which waits for `stopped` and then for the grace periods.
  Without a duration, `givenUp` read `stopped` directly, and under the
  rule that read won the race. The win cancelled `finished`, and with it
  what the outputs had read, so `givenUp`'s empty answer came out. With a
  duration, the read was already inside a race against the timer, and a
  carried answer does not commit, so those rows passed.
- **Why only C failed:** JavaScript and the BEAM passed by timing.
  There, `finished` settled before `givenUp` stepped its read.
- **The fix:** `givenUp` reads `stopped` inside a race of its own in both
  forms (`Task.race told []`). The case then passes on all six targets
  that run it, and five times over on `geng-c`.
- **Nothing else has the shape.** These are every other `Task.race` in
  the packages, core, the compiler and puritty:
  - Most branches read and map, which is the shape the rule is for.
  - `Os.Net`'s race is between connect attempts, which are not readers.
  - The compiler's input copy reads node's `Stream`, which gives nothing
    back.
- **`Task.race`'s documentation** now gives the form: a task that waits
  for a signal without meaning to win reads it in a race of its own.

**The gates** (run 14 with all 20, then `os-process-run` fixed, and
the gates it moved run again):
- **`run`:** 10098 case-runs went to 10120. The new case added 22: 21
  pass, and `stock-gren` skips it. The four failures were
  `os-process-run`'s, above. After the fix, every `os-` case passes on
  the four C targets, apart from the known Wine divergence.
- **`optimize`:** 903 went to 906, the new case on three targets. Its one
  failure was `os-process-run`, which passes now.
- **`core-golden`, `cache`:** 260 items went to 261, with the new case's
  goldens added. `fmt` checks against the same goldens and passes with
  them.
- **`wire`:** its reports count the new case's module, 361 pre-pass
  modules where there were 360 and 956 post-pass where there were 955.
- **`oracle`:** 112/112 programs pass, but the questions went from 14603
  to 427703 and then back. Core's edits moved its fingerprint, and
  `refine`, which proves core and records it in the fork's `core-proved`,
  finished after `oracle`. So every program checked core's goals as well,
  about 4,000 more each. With `refine` run first and the new fingerprint
  committed, `oracle` asks 14603 again.
- **The rest pass unmoved, `fmt-fuzz` included.**
- **puritty**, built against the change, `Os.Process` fix included:
  `app/build.sh` compiles its 92 modules, and all 21 of its unit runs
  pass.

**Documentation:**
- **`Task.race`:** the rule, the timeout's two forms, the nested race's
  limit, and how to wait for a signal without winning.
- **`Source.next` and `Os.File.read`:** a read that took something has
  won.
- **`m1b-bracket.md` §E18.8:** D377's section, amended.
- **The register:** option 5, a nested race's branch at work.


## RL20 · Gren's Windows issues, checked against Geng — **done, 2026-12-08**

Gilbert ran stock Gren on Windows for the first time on 2026-12-04 (Gren
0.6.6, node 6.2.1, core 7.6.1, Node 26) and filed what he found upstream. On
2026-12-08 each row was checked against Geng: the fork's code read, and the
bug reproduced on Linux where it could be (on Wine for `Os.Path`). He asked
for every row Geng still has to be fixed, before ohnotype's wishlist items
5, 7 and 1, in this order: `geng init`, 14, 08, 01, 15; then 03; then the
rest.

| # | Upstream | What | In Geng |
|---|---|---|---|
| 01 | node#80 | `ChildProcess.run` crashes on a synchronous throw | present in `run` (`spawn` catches it); exit 1, not 0 |
| 02 | compiler#385 | a crashing program exits 0 | fixed: `_TaskPrim_runMain` exits 1 |
| 03 | node#79 | a shell joins arguments unquoted | fixed on POSIX (Dnene82); on Windows a `.cmd`/`.bat` under a shell is escaped once, where cmd reads it twice (inferred) |
| 04 | node#81 | a leading `./` depends on the host | present |
| 05, 06 | compiler#402, #403 | the REPL and CRLF, and EOF | no REPL (D410) |
| 07 | compiler#352 | progress and a report interleave | partly: `Compiling ...` is never ended, so a pipe reads `Compiling ...\rDetected problems` |
| 08 | compiler#404 | Windows paths shown with doubled backslashes | present, and on Linux `--output='a\b'` writes a file named `a\\b` |
| 09 | node#82 | `parentPath` splits `a.tar.gz` unlike the parser | present |
| 10 | node#83 | `toPosixString` drops drive letters and UNC roots | present |
| 11 | node#84 | the docs don't say `NoShell` can't run `.cmd` | present, and `Os.Process`'s docs too |
| 12 | compiler-node#20 | color when not a terminal, `NO_COLOR` | stderr's color is decided from stdout; an empty `NO_COLOR` counts |
| 13 | — | `run` passes no arguments | present; the runner already spawns without a shell |
| 14 | compiler-node#21 | `init` fails when `src/` exists | present, after writing `geng.toml` |
| 15 | node#85 | `initializeForHost` is a string prefix | present: another port and another host were reached |
| 16 | node#86 | "fetch failed" drops the cause | present |
| — | core#179 | `Array.takeLast` past the length | fixed (Dnene77, Dnene78) |
| — | node#77, #78 | a bad `Host`, or a header Node refuses, ends a server | fixed (security review L1, L4) |

`Os.Path` has none of 04, 09 and 10, measured on Linux and on Windows under
Wine: it has no per-format parser, filename and extension are taken from the
last component when asked, and a Windows root is kept whole.

The check found one more, not in the table: **`geng init` did not work for
its default platform, browser, or for node.** It listed the platform's
package as a dependency and asked git for `https://browser.git`; with that
answered, the manifest would have been refused, since a standard package may
not be named in one (Dnene106).

### `geng init`, and 14

A new project lists no dependencies. `src/` is made before `geng.toml` is
written, and one already there is kept, so a directory whose sources came
first can be initialized and a failure leaves no manifest behind. Input that
ends at the `[Y|n]` prompt is a "no" ("Ok, I won't do anything."), where it
was a "STREAM ERROR … most likely a bug".

No gate ran `geng init`. Two `resolve` cases do now (a case may have no
`app/`, which starts it in an empty directory): `init-browser`, and
`init-node-with-sources`, whose project then builds. Both ask git for
nothing. `resolve` passes 18 of 18.

### 08: paths keep their backslashes

The front end sends the backend each command as JSON, and the backend read
every path with `Json.string`, which keeps a string's escapes: right for text
written back out as JSON (a doc comment), wrong for a path. So `\` reached
the file system as `\\`. On Windows, where every path is written with `\`,
each report showed it doubled; on Linux, `--output='out\put'` wrote a file
named `out\\put`, and a source directory `b\s` was reported as `b\\s`. The
project path, every output path, a source's path, the outline's source
directories and a `local:` dependency's path are now read with
`Json.stringUnescaped` (`terminal/Command.hs`, `Gren/Outline.hs`).

The `resolve` case `output-path-escapes` builds to `out\put`, `say "hi"`
and `wAz`, made at run time so that no file name in this repository is
one Windows cannot check out, and holds what each build reports.
`resolve` passes 19 of 19, `docs` 47 of 47.

### 01: `ChildProcess.run` fails where node throws

Node throws, rather than calling back, for what it refuses before starting
anything: a NUL in an argument (`ERR_INVALID_ARG_VALUE`), an output limit
below zero (`ERR_OUT_OF_RANGE`), and on Windows a `.cmd` or `.bat` run with
no shell (`EINVAL`). `spawn` caught that; `run` did not, so the program ended
with status 1. `run` now fails with `InitError` and node's code, as `spawn`
does. `accept/node-childprocess` gains the two rows Linux can reach, and the
rows after them run; stock Gren ends at the first with status 0, which its
`divergence.txt` says.

### Dnene129 · A host's permission reaches its scheme, host, port and path, checked on the parsed URL

`HttpClient.initializeForHost base` promised "only … a specific host", and
`send` appended the request's URL to the base and asked nothing more. So
under `http://127.0.0.1` the URL `:38202/x` reached another port, under
`http://localhost` the URL `.localdomain.invalid/x` another host, `@host/`
made the base's host a user name, and a full URL was appended to the base
and could not be parsed (node#85, measured on the fork).

The decision: a URL that is not a full one is still appended to the base, so
every program that worked keeps working, and a full one is taken as written.
Either way the result is parsed (`URL`), and it must have the base's scheme,
host and port, and a path equal to the base's or under it, compared after `..`
and `.` are resolved. Anything else fails with `BadUrl` saying which of the
two it left, and nothing is sent. `resolveForHost` is a pure extern beside
`request` in `Ext/HttpClient.js`; `send` asks it before it builds a request.

Alternatives not taken: resolving the URL against the base as a browser does
(`new URL(url, base)`), which is the usual meaning of a relative URL but drops
the base's last path segment, so `"/users"` under `…/api` would have gone to
`/users`, and changed every program that used a path; and checking the origin
alone, which leaves a permission for `/api` reaching `/admin` by `/../admin`.

`accept/node-httpclient-for-host` asks fourteen URLs under three bases, the
foreign hosts all `.invalid`, and the allowed ones aimed at `127.0.0.1:2`,
where the connection is refused, so the case needs no network. (It first
used port 1, which `fetch` refuses without connecting, as a "bad port":
row 16's cause showed it, and the case moved to 2.) Stock cannot mint a
permission outside `Init`, so it needs the `capabilities` feature. `docs`
passes 47 of 47.

### 03: a batch file under cmd gets its arguments escaped twice

Dnene82 quoted each argument for the shell that reads it, and under cmd that
is cross-spawn's escaping, which the security review measured on Windows 11
with 21 arguments through `cmd /d /s /c` to a program. It held for an `.exe`.
It did not hold for a batch file, which reads its arguments a second time
when it expands `%*`: measured on beelink1 (Windows 11, Node 26.14), a
`.cmd` that hands `%*` to node, as `npm.cmd` does, given `a"&echo PWNED1>f`
received `a"` and ran the `echo`, as did two more of nineteen arguments, each
one holding a `"`. The same nineteen to `node.exe` all arrived whole.

cross-spawn escapes a batch file's arguments for cmd twice, and so does the
fork now. `isBatchFile` reads the command's first word: a batch file by its
extension if it has one, and otherwise as cmd finds it, in the working
directory and then `PATH`, trying each `PATHEXT` extension. With it, all 57
runs (the nineteen arguments to a batch file found by `PATHEXT`, one named
with its extension, and `node.exe`) arrived as given, and none ran anything.
`harness/windows/cmd-quoting/` is that test, to be run on Windows with the
fork's `Ext/ChildProcess.js` beside it; Linux never takes the path, and
`accept/node-childprocess` passes as before.

### 04, 09, 10: `FileSystem.Path` reads and writes paths the same on every host

Three fixes in the node fork's `FileSystem.Path`, none of which `Os.Path`
needed:

- **04.** A leading `./` was kept as a `.` directory only when it was written
  with the host's separator, and then split with the format's, so
  `fromWin32String ".\a\b.txt"` kept the `.` on Windows and dropped it on
  Linux, and `fromPosixString` the reverse. The format's own separators
  decide now (`.\` or `./` for Win32, `./` for POSIX), and the `.` is kept on
  every host, as Linux kept it for POSIX.
- **09.** `parentPath` split the last directory at every dot, so the parent
  of `/a/archive.tar.gz/x` kept `archive.tar.gz` whole and was not equal to
  the parsed `/a/archive.tar.gz`, and `.config` became the filename `""` with
  the extension `config`. It now reads the directory with the parse.
- **10.** `toPosixString` replaced any Windows root with `/`, so `C:\a\b.c`
  was written `/a/b.c`, a share lost its server, and `FileSystem.devNull` on
  Windows would have been `/`. The root is kept with its `\` written `/`:
  `C:/`, `//server/share/`, `C:` for a drive-relative path, `//./nul`.

`accept/node-filepath` gains eight rows. They and `win32 read, posix
written` are where it no longer agrees with stock, whose answers its new
`divergence.txt` records.

### 16: a network failure says why

`fetch` fails a request it could not make with a `TypeError` whose message is
"fetch failed" and whose `cause` is the network's error. The extern kept the
message and dropped the cause, so every network failure read the same. The
detail now ends with the cause, its code and message (each of an
`AggregateError`'s, which node gives when every address of a host failed):
`fetch failed (connect ECONNREFUSED 127.0.0.1:2)`. `Error` keeps its
variants; this is the `UnknownError` text.

The cause showed one more: a URL `fetch` cannot parse was meant to be
`BadUrl`, but the check read `ERR_INVALID_URL` from the error, and `fetch`
puts it on the cause, so it was an `UnknownError`. Both are read now.
`accept/node-httpclient`'s `not a url` row is `BadUrl`, and its new row is a
refused connection; stock's answers to both are in its `divergence.txt`.

### 07: a build's last line ends before its report

The backend wrote its last line, `Detected problems in 1 module.`, with
`putStrLn` and no flush, so to a pipe, which is how the front end reads it,
the line waited until exit. And the front end passed the backend's standard
output and error on concurrently: `geng make` watches standard output for
the staged build's line and holds back what might begin it, so a report
copied as it came landed in the gap. Through a pipe every failed build read
`Compiling ...\rDetected pr-- TYPE MISMATCH ----` with `oblems in 1 module.`
after the report (strace showed the 25-byte write). Now the backend flushes
the line, and the front end reads the backend's standard error as it comes,
so a long report never fills the pipe, but writes it once standard output
has closed (`talkWith`, `talkHeld`). What the backend writes there is
reports and warnings; a question (`bump`, `diff`) goes to standard output.
Five runs through a pipe each gave the line whole, then the report. A warning
such as the bootstrap's `UNCHECKED BUILD` now follows the build's last line
instead of interrupting `Compiling (66)`.

### 11: the docs say what Windows does with a batch file

`ChildProcess.Shell`'s docs say `NoShell` cannot run a `.cmd` or `.bat` on
Windows (node refuses it, `InitError` with `EINVAL`), that `npm` and `npx`
are batch files, and that `DefaultShell` runs one with its arguments escaped
for it (row 03). `Os.Process`'s say a batch file is refused (`Other`,
§OS48), how to run one through `cmd.exe`, and that `cmd` and the batch file
then read the arguments, so text holding `"`, `&`, `|`, `%` or `^` is better
passed another way.

### 12: color is for two terminals, and `NO_COLOR` must say something

The front end decided color from standard output and input being terminals,
and from `NO_COLOR` being present. A report goes to standard error, so one
redirected to a file from a terminal held escape codes, and an empty
`NO_COLOR` turned color off where no-color.org says it should not. Color is
now (`Terminal.Color`, with an extern of the compiler's own, since node's
`Terminal` answers for stdout and stdin): off if `NO_COLOR` is non-empty; on
if `FORCE_COLOR` is non-empty and not `0`; otherwise on when standard output
and standard error are both terminals. Measured on a failed build, escape
codes: at a terminal 12; standard error to a file, 0 in the file; `NO_COLOR=`
12; `NO_COLOR=1` 0; piped 0; piped with `FORCE_COLOR=1` 12, with `0` 0.

### 13: `geng run` passes arguments

`geng run Main -- a b` passes what follows `--` to the program, as `geng
profile` already did (`oneArgThenRest`), and every runner hands them to the
program as an argument array, never through a shell. Measured: `a b`,
`x; echo ran`, `$(id)`, `--flag` and an empty argument each arrived as
written. `geng help hint init` says so, and its manifest is now what
`geng init` writes, with no `node` dependency.

### Closing the batch

The gates were run over the whole batch, nene and gmktec7 together, with
`fmt-fuzz` left out since no syntax changed. `suites` failed one suite,
node's own, whose `FileSystem.Path` tests held the two behaviors rows 04 and
10 changed (node b4e3c03 now expects the `.` and the drive kept). `core-golden`,
`fmt` and `beam` failed on goldens of the cases using the changed node
modules, re-recorded in 87ad38f6. After that, all nineteen pass.
`upstream-drift.sh` lists nothing new. HttpClient's `BadUrl`, found under
row 16, is in stock too, and is written up in
`upstream/node-httpclient-bad-url-is-unknown-error.md`, filed as node#87
on 2026-12-09.

## RL21 · Step 2: the repositories — **plan decided, 2026-12-13, on gmktec7**

§RL14.12's step 2, revisited before it starts.

### RL21.1 · What has changed since §RL14

- `toml` and `civil-time` are already in this tree with their history
  (Dnene109), and the standard names have lost their host (§RL15).
- The test framework is one, the standard `test` (Dnene104), so
  `gren-unit-node` and `unit` are not carried over.
- `gren-format-lib`, the standard `format`, is still a checkout under
  `vendor/gilramir/`; it is a fold like the seven forks.
- `explore` is `packages/explore` in this tree, so its repository is split
  out of this history, not pushed from a `geng` branch.
- `geng-language` holds the site and `packages.geng-lang.org` (Dnene156).
- Measured: no file or commit of this tree or the compiler fork names the
  users whose reports §F9.6–§F9.9 of `ffi.md` answer; they are "the same
  user" throughout.

### RL21.2 · The order

1. **Freeze.** Every machine pushes; no commit in `vendor/` until step 3
   is done. nene is pushed, and no work is done there until it is.
2. **Scan** (Dnene94): the tree and every fork's `geng` branch, with
   gitleaks or trufflehog and a grep for other people's details. Claude
   scans and fixes; Gilbert reads the findings.
3. **Fold, in `gilramir/geng-lang`, still private:** the seven forks and
   `format-lib` with their history (`git subtree add`, unsquashed);
   §RL14.3's layout (`compiler/`, `std/<name>` as directories,
   `internal/<name>`, `tools/coverage`); every `[sources]` and harness
   path rewritten; `vendor.sh`, `push.sh`, `pull.sh` and `fetch.sh` for one
   repository and its siblings; `upstream-drift.sh` and
   `upstream-seen.tsv` retired (Dnene98). Gated; then each machine clones
   again.
4. **Transfer** `gilramir/geng-lang` to `geng-language/geng` (Gilbert's
   step), private.
5. **The separate packages:** `explore` split out with its history;
   `argparse`, `i18next` and `diff` from their `geng` branches (Dnene105);
   each old home gets a last commit pointing at the new one.
6. **The rest of step 1, in `geng-language/geng`:** 0.1.0 and the renames
   (§RL14.12 1.6), and the gate that builds from an installed tarball
   (1.7).
7. **§RL14.12's remaining steps:** the `https://` resolver gate and CI;
   the applications drop their paths into this tree; the tag `v0.1.0`;
   then the repository goes public, and the release.

### RL21.3 · Gilbert's answers (2026-12-13, on gmktec7)

**Dgmk78 · The fold comes before 0.1.0 and the renames.** The renames touch
the compiler, `core`, `node` and the rest: after the fold they are one gated
commit, before it eight, each pushed and backed up apart. §RL14.12's order
put step 1 whole before step 2.

**Dgmk79 · `geng-language/geng` stays private until the release.** The
transfer keeps it private; it goes public with the tag, so the history is
not public while 0.1.0's breaks are being made. Dnene94 stands: it goes
public with its full history, after the scan.

**Dgmk80 · `format-lib` folds into `std/format` with its history**, as
`toml` and `civil-time` did (Dnene109).

**Dgmk81 · puritty and the Story Point Saloon stay on `gilramir`**: they are
applications written in Geng, not part of it.

**Dgmk82 · nene is frozen until step 3 is done.** Everything there is
pushed (Gilbert, 2026-12-13), and no work is done there until the fold
lands and nene clones again.

### RL21.4 · Step 2, the scan (2026-12-13, on gmktec7)

What was scanned: this tree's whole history (1,553 commits, 440 MB of
patches), the commits each of the seven forks' `geng` branches has past
upstream's `main`, and those of `format-lib`, `argparse`, `i18next` and
`diff` past their own `main`. Upstream's history is public already.

- **gitleaks 8:** no finding in the forks or the libraries. In this tree two,
  neither a secret: `RsaPssKey`, a type in `crypto`'s exposing list, and an
  Ed25519 private key in `accept/core-crypto-unreleased`, which is RFC 8032's
  test vector 1.
- **Who:** every commit of all twelve is Gilbert's, as Gilbert Ramirez
  <gram@alumni.rice.edu>. The only other addresses are `noreply@anthropic.com`
  in Co-Authored-By lines and example addresses.
- **Other people:** the GitHub accounts named are public projects' and
  upstream maintainers' (`gren-lang`, `blaix`, `toml-lang`, `nst`, `ivmai`,
  `turboMaCk`, `parapluu`, `erlang`, `llvm`, `WebAssembly`); the dotted
  quads are versions (OTP's 27.3.4.17) and a test's unroutable 10.255.255.1;
  no phone number, no street address, and no private key or token.
- **The users whose reports `ffi.md` §F9.6–§F9.9 answer** are named nowhere,
  nor their projects or paths.
- **Left for Gilbert to judge, Gilbert's own (Dnene94 allows them):**
  `m3-os.md` §OS22 quotes him on colleagues in Korea who use EUC-KR; and 13
  files name his private project `hangil-collab`, its paths
  (`~/prj/hangil-collab/PLANNING.md`, `spike/beam/`) and its data's sizes,
  nothing about anyone in it.

### RL21.5 · Step 3, the fold (2026-12-13, on gmktec7)

The seven forks, `format-lib` and the coverage tool are in this tree with
their history, each by `git subtree add` unsquashed, one merge commit
apiece: `compiler/`, `std/compiler-common`, `std/compiler-node`, `std/core`,
`std/node`, `std/test`, `std/test-runner-node`, `std/format` and
`tools/coverage`. The `std/` links that named them went first; the rest of
`std/` (the twelve packages that lived in `packages/`) moved there with
`git mv`, and so did the seven internal ones to `internal/`. `explore` stays
in `packages/` until step 5, and `argparse`, `i18next`, `diff` and
`gren-format` stay checkouts under `vendor/gilramir/`, pinned in
`vendor-pins.tsv`, whose nine folded rows are gone. `pull.sh`, `push.sh` and
`fetch.sh` read that list, so they need no change of their own.
`upstream-drift.sh` and `upstream-seen.tsv` are removed (Dnene98).

- **Paths:** every slash and segment form of the old ones, outside `docs/`
  and the records under `bench/`, rewritten by a script: 598 in 193 files,
  then by hand what a rewrite cannot see. `compiler/`'s manifest, lock and
  build reach `../std` and `../internal`; `help-pages.js` finds `std/` one
  level up, not three; `refine.py` copies `std/core`, not the compiler's
  sibling; `std/format`'s gates and `tools/coverage` reach `gren-format`,
  `gren-diff` and `argparse` under `vendor/gilramir/`, and the root's
  `.devbox` three levels up, not four; `gren-format`'s `geng.toml`,
  `build.sh` and test runner reach `std/format` and `compiler/`; the sweep's
  pinned formatter commits are exported from the root, since `git archive`
  in a subdirectory keeps only that subdirectory; `release/tree/build.sh`
  and `src-tarball.py` install and pack `compiler`, `std`, `internal`,
  `packages` and `vendor/gilramir`. The toml-test submodules keep their
  names and are at their new paths.
- **Not folded in:** formatting. `fmt`'s check of this tree's own sources
  now reaches the folded trees, which `geng fmt` has never been run over:
  315 of their files are not in its layout, and `std/test`'s performance
  regressions are written with a tuple type. They are left out of the
  check, as they were, until formatting them is decided on its own.
- **The front end** built from `compiler/` is the one built before the fold
  but for one string, the C header's "Generated by internal/c-backend".
- **The gates:** all twenty. Besides the fold's own breakages above, they
  found every recording Dgmk76's wrap had left at 81 columns, re-recorded
  in a commit before this one (ffi.md §F9.8). `accept/string-promoted`
  timed out once on geng-c-gc under the whole set's load and passes alone.
- **The siblings:** puritty's 52 scripts, the Story Point Saloon's
  `bin/env.sh` and the site's `simulation` page name `compiler/`,
  `std/core` and `internal/simulation`. puritty builds and its 998 tests
  pass; the saloon's 57 pass and its web and server build.

The old checkouts are set aside, ignored, as
`vendor/gren-lang.folded`, `vendor/gilramir/gren-format-lib.folded` and
`vendor/gilramir/gren-coverage-node.folded`, and can be deleted once every
machine has cloned again. Their GitHub repositories are left as they are;
what happens to them is step 5's.

### RL21.6 · The folded trees formatted (2026-12-14, on gmktec7)

Gilbert's answer to §RL21.5's question: format them, as a change of its own.
`geng fmt` formatted 142 files: 32 of `compiler/`, 45 of `std/core`, 26 of
`std/test`, 20 of `std/compiler-common`, 14 of `std/node` and 5 of
`std/compiler-node`. `fmt`'s check of this tree's own sources now reaches
them, and leaves out only what is meant to stay as written: `std/format`'s
fixtures (its tests' `testfiles/`, whose `*.dirty.geng` inputs are
unformatted on purpose, and the divergence examples in `example/`) and
`std/test`'s performance regressions, written with a tuple type its suite
never builds.

- **The front end** built after it is the one built before, byte for byte.
- **Core** moved only where it records a position: every dependency module
  of `accept/array-edges`, dumped against `core` before and after, is the
  same with its line and column numbers masked. So the three `deps.sha256`
  digests are re-recorded, `corpus/refine/core`'s 807 goals are re-recorded
  at their new places (the same goals, masked the same way), and
  `compiler/core-proved` names the `core` they prove. `harness/wire/SIZES.txt`
  is 1,332 bytes of encoded Core larger, its positions' digits.
- **The gates:** all twenty pass, but for two timeouts under the whole set's
  load, `accept/string-promoted` on geng-c-gc and scaling's chain of 64,000
  declarations made native, as on the fold's run; both pass alone.

### RL21.7 · Step 4, the transfer (2026-12-14)

Gilbert transferred `gilramir/geng-lang` to `geng-language/geng`, private,
and re-cloned on nene, the only other machine with a checkout. `origin` on
gmktec7 names `git@github.com:geng-language/geng.git`; the `toml` and
`civil-time` READMEs link there. He made the four empty repositories step 5
fills: `geng-language/argparse`, `geng-language/explore`,
`gilramir/geng-i18next` and `gilramir/geng-diff`. 0.1.0 is the version step 6
sets (Dnene95 stands), and `v0.1.0` is not tagged until he has checked it.

### RL21.8 · Step 5, the separate packages (2026-12-14, on gmktec7)

Each is a repository of its own with its history, its work on `main`, and
version 0.1.0; none is tagged yet.

| Package | Repository | Checkout | Made from |
|---|---|---|---|
| `github.com/geng-language/argparse` (with `/node`, `/os`) | `geng-language/argparse` | `vendor/geng-language/argparse` | `gren-argparse`'s `geng` (3.0.0) |
| `github.com/geng-language/explore` | `geng-language/explore` | `vendor/geng-language/explore` | this tree's `packages/explore`, by `git subtree split` |
| `github.com/gilramir/geng-diff` | `gilramir/geng-diff` | `vendor/gilramir/geng-diff` | `gren-diff`'s `geng` (1.0.2) |
| `github.com/gilramir/geng-i18next` | `gilramir/geng-i18next` | `vendor/gilramir/geng-i18next` | `gren-i18next`'s `geng` (1.0.0) |

- **Their names:** every identifier, path, version and range of them, here
  and in puritty, the saloon, the site and `gren-format`, rewritten by a
  script: a range of one is `0.1.0 <= v < 0.2.0`. Their READMEs and notes
  call them by the new names and the language Geng.
- **`packages/` is gone** from this tree; the release scripts and `docs.py`
  read `vendor/geng-language` beside `vendor/gilramir`.
- **`vendor-pins.tsv` has a fourth column,** the branch a build reads:
  `geng` when it is empty, `main` for the four. A row with a branch and no
  backup writes `-` in the backup column, since `read` collapses empty
  tab-separated fields. `vendor.sh`, `pull.sh` and `push.sh` read it; a `main`
  row is cloned and its `main` checked out, with no `geng` cut or restored.
- **The old homes:** `gren-argparse`, `gren-diff` and `gren-i18next` each
  have a last commit on `geng` whose README says where the package went and
  that the branch is not updated; their `main` stays the Gren package
  (Dnene97). Their checkouts stay under `vendor/gilramir/`, out of the pins.
- **The gates:** suites (53 of 53), docs, fmt and fmt-fuzz, the ones these
  packages reach. puritty builds and its 998 tests pass; the saloon's 57
  pass and its page builds.

### RL21.9 · Step 1.6, version 0.1.0 (2026-12-14, on gmktec7)

The compiler, every standard and internal package, and every `geng` field
start at 0.1.0 (Dnene95); nothing is tagged yet, since Gilbert checks
more before `v0.1.0`.

- **The compiler:** `Meta.geng`, `package.json` and `gren.cabal` say 0.1.0,
  and `geng --version` prints it. The cache's key follows it:
  `~/.cache/geng/0.1.0/` and `.geng/0.1.0-geng.<hash>/`.
- **The packages:** the 26 manifests under `std/`, `internal/` and `tools/`
  are 0.1.0. Every `geng` field, here and in puritty, the saloon, the site,
  `gren-format` and the four separate packages, is `0.1.0 <= v`, the open
  form (Dnene89); the templates `geng init` writes, the help page and the
  workspace example say the same. `allow-newer`'s fixture, which needs a
  range the compiler is outside, is `0.0.1 <= v < 0.1.0`, and `cache.py`'s
  local dependency `0.1.0 <= v < 1.0.0`.
- **Left as they are:** the stock Gren 0.6.6 the `stock-gren` backend and
  its notes name, and the history in `docs/`, `CHANGELOG.md` and the
  bench records.
- **Re-recorded, each diff a version, a cache path or a fixture's commit
  id** (a fixture's manifest is in its commit): 18 resolve expectations;
  3 `geng doc` cases; `compiler/core-proved`, since core's version is in
  its fingerprint; and the five recorded-backend projects of
  `harness/simulation/check.sh`, whose stages carry core's modules and
  their hashes. Those recordings were already behind before this step: the
  native link line puts `boehm/gc.o` after the row checks now, and
  `check.sh` is in no gate.
- **`simulate/embed.py` writes what `geng fmt` keeps:** §RL21.6 formatted
  `Terminal.SimulateRunner`, which `embed.py --check` then refused; its
  template now puts the text on the `text =` line, as the formatter does.
- **The gates:** all 20, with `resolve`, `docs` and `cache` re-run after
  the recordings; `browser`'s one WebKit miss, `run`'s
  `accept/string-promoted` timeout on `geng-c-gc` and `scaling`'s
  `declarations` chain at 64000 pass alone, the load flakes of §RL21.5.
  `check.sh` passes, 73 checks. puritty builds and its 998 tests pass; the
  saloon's 57 pass, and its page and server build.

### RL21.10 · `gren-format` folds in as `tools/format` (2026-12-14, on gmktec7)

**Dgmk83 · The `gren-format` CLI is folded into this tree, after 0.1.0.**
Gilbert asked whether its Geng code was still needed, now that `geng fmt`
is the formatter: what it adds is the CLI around the same library
(`std/format`), whose flags (`--show`, `--pre-context`, `--audit-predicates`,
`--remove-unused-imports` and the rest) the formatter's own gates and
fuzzers drive. So it stays, as a tool of this tree rather than a checkout
on a branch of another repository (Gilbert, 2026-12-14).

- **The fold:** its `geng` branch, by `git subtree add` unsquashed, one
  merge commit, as §RL21.5's. Its sources were already in `geng fmt`'s
  layout; its test projects (`tests/testfiles/`) are left out of `fmt`'s
  check, as `std/format`'s fixtures are.
- **Paths:** 89 of the checkout's, in `std/format`'s test scripts, docs,
  `example/run.sh` and `tools/gren2elm.py`, `harness/fmt-fuzz.py` and the
  `format-cli` suite, rewritten by a script; it is at the same depth, so
  only the name changes. Its own `geng.toml`, lock, `build.sh` and test
  runner reach `std/format`, `compiler/cli` and the root one level less
  deep, and argparse and `geng-diff` under `vendor/`.
- **Out of the pins:** its row in `vendor-pins.tsv` is gone. The release
  is unchanged: the source tarball never took it, and `tools/` is not
  installed.
- **The old home:** a last commit on `gren-format`'s `geng` says where the
  CLI went and that the branch is not updated; `main` stays the Gren
  formatter. The checkout is set aside, ignored, as
  `vendor/gilramir/gren-format.folded`.
- **The gates:** suites (53 of 53, `format-cli`'s 91 tests among them),
  fmt, fmt-fuzz and docs, the ones that reach the CLI; `format-cli` and
  `format` pass again with the old checkout moved aside.

## RL22 · Step 1.7: the binary tarball — **survey, 2026-12-14, on gmktec7**

§RL14.12's step 1.7: a binary tarball, and a gate that installs it into an
empty directory and builds from there. It is the last of §RL21.2's step 6.

### RL22.1 · Dgmk84 · A build finds a C compiler on `PATH`

Gilbert asked what the binary tarball contains, and whether clang is in it
(2026-12-14). It is not: the C compiler is the machine's (D496), as Go's cgo
uses the machine's `cc`. But §RL12's finding 3 was still open: with `GENG_CC`
unset a build ran `clang` and nothing else, so a machine with gcc alone, as a
RHEL machine with its development tools is, could not build a native program
until it was told `GENG_CC=gcc`. Gilbert: fix the fallback first.

**Dgmk84 · Without `GENG_CC`, a build for Linux runs the first of `clang`,
`gcc` and `cc` on `PATH`,** and its C++ compiler is that one's family's
(`g++`, `c++`) unless `GENG_CXX` names one (Dgmk73). clang stays first: it is
the compiler the gates hold every program to and the help calls the default.
The search is made before the backend runs, so a machine with none is told at
once, by name, and not after the stage is printed:

```
-- I CANNOT FIND A C COMPILER --------------------------------------------------

A build for the native target compiles C, and none of clang, gcc or cc is on
your PATH. The C compiler is not part of this compiler.

Install one: on Ubuntu or Debian, apt install clang (or gcc); on RHEL, AlmaLinux
or Fedora, dnf install clang (or gcc). Or tell me which compiler to run with the
GENG_CC environment variable.
```

A name is found when a directory of `PATH` holds a regular file of that name,
through links, that the user may execute. A build for Windows is unchanged: it
is a cross-compile, and `x86_64-w64-mingw32-clang` is still its default.

- **The code:** `Terminal.Native.toolchain` keeps `PATH`'s directories when
  `GENG_CC` is unset and the platform is Linux; `findCompiler`, at the start of
  `build`, settles `cc` and `cxx` from them.
- **The gate:** `native.py`'s `check_cc_fallback` builds
  `accept/os-exit-status` with `GENG_CC` and `GENG_CXX` unset and `PATH` a
  directory of `node` and shims, each logging its name and running a real
  compiler: clang, gcc and cc present runs clang; gcc and cc runs gcc; cc
  alone runs cc; and with none the build is refused as above. Each built
  program exits with the case's status. Run against the front end before this
  change, it fails on the three scenarios without clang.
- **The help:** `geng help native`'s *A C compiler* says the order and shows
  the refusal.


### RL22.2 · The survey: §RL12's experiment on the folded tree, and the install carried to other distributions

**What was run** (2026-12-14). `release/src-tarball.py` on this tree at
0.1.0 (12,141 KB, 2,701 entries, 43 Hackage packages, 10 revised); then
`release/try.sh rhel8`, which builds it in the AlmaLinux 8 image with no
network, installs it and checks the install. `try.sh` now also writes the
installed prefix to its `OUT` as `geng-install.tar.gz`: that prefix, built
once, is what a binary tarball would hold. A scratch script then unpacked it,
unchanged, in each of the three images, ran `ldd` on the backend and
`build.sh check`, cut the library down to `std/` and checked again.

| Distribution | glibc | build | install and check | front end | backend runs | `node` hello | native, clang | native, gcc | `std/` alone |
|---|---|---|---|---|---|---|---|---|---|
| AlmaLinux 8.10, built here | 2.28 | 406 s | 29 s | the seed, byte for byte | ok | ok | ok (22.1.8) | ok (8) | ok |
| AlmaLinux 9.9, Alma 8's install | 2.34 | n/a | ok | n/a | ok | ok | ok (22.1.8) | ok (11) | ok |
| Ubuntu 24.04.5, Alma 8's install | 2.39 | n/a | ok | n/a | ok | ok | ok (18.1.3) | ok (13) | ok |

**The first run's check failed, and the toolchain did not.** `build.sh check`
wrote each test project's manifest the old way: the standard package as a
host-named dependency (`github.com/geng-language/node`) and a `[sources]`
line for every library package, from `sources.toml`. Since §RL15 a manifest
names no standard package, and the front end refuses `sources.beam` by name.
`examples/hello`, as shipped, built. The check now writes a manifest with a
runtime and no dependencies, and passes; `range`, which only it used, is gone.

**What the backend links,** built in the Alma 8 image: glibc's `libc`, `libm`,
`librt`, `libutil`, `libdl` and `libpthread`; `libstdc++`, `libgcc_s`; and
`libgmp.so.10`. That is all. The devbox build links libffi, libelf, libdw,
libnuma, zlib, zstd, xz and bzip2 out of `/nix/store`, so it can never be the
one shipped. `libgmp.so.10` and `libstdc++.so.6` are in the stock
`almalinux:8`, `almalinux:9` and `ubuntu:24.04` images, with nothing
installed. Built against glibc 2.28, the backend runs on 2.34 and 2.39.

**What an install holds** (Alma 8's, 17,145,782 bytes as `tar.gz`):

| Part | Size | Needed |
|---|---|---|
| `lib/geng/bin/geng-backend` | 40.2 MB (30.2 MB stripped) | yes |
| `lib/geng/bin/geng.js`, the front end | 8.2 MB | yes |
| `lib/geng/std` | 22 MB, 13 MB of it tests, examples and benchmarks (`format/tests` alone is 10 MB) | `src/`, manifests, READMEs, docs |
| `lib/geng/internal` | 6.4 MB | no: the checks pass without it |
| `lib/geng/vendor`, the four separate packages | 1.2 MB | no: they are packages of their own since §RL21.8 |
| `lib/geng/sources.toml` | 31 lines | no: nothing reads it since §RL15 |
| `lib/geng/help` | 300 KB | yes |
| `bin/geng`, the wrapper | 341 bytes | yes, while the front end runs on Node |

With `internal/`, `vendor/` and `sources.toml` cut it is 15.3 MB as
`tar.gz`, 10.4 MB as `tar.xz`, 1,587 files; without `std`'s tests it would
be smaller again.

**What a machine needs beside it:** Node 20 or later (the front end says so
when it is older; this machine's own `/usr/bin/node` is, and
`src-tarball.py`'s seed check only runs inside the devbox); a C compiler for
native programs, found as Dgmk84 says; Erlang for BEAM programs. No clang
and no GHC: the binary tarball carries none of them, as Go's carries no C
compiler.

**§RL12's findings, again:**

1. `[sources]` for every reached package: **gone** (§RL15). Only `build.sh`'s
   check and `install`'s `sources.toml` still followed it; the check is
   fixed, `sources.toml` is left for the next step.
2. The installed command is a wrapper: **still so**, and it stays while the
   front end is JavaScript (§RL8 step 3). It now sets `GENG_STD`, not
   `GENG_CORE`.
3. `GENG_CC` defaults to `clang`: **fixed**, Dgmk84.
4. `--output=hello` has no execute bit, and `--output=hello.js` makes a
   module that does nothing: **both still so**, measured on this tree's front
   end: `hello` starts `#!/usr/bin/env node`, is mode 644, and `./hello` is
   refused; `node hello.js` prints nothing and exits 0.
5. The hint links and the version: **fixed** (§RL14.4, §RL21.9).
6. `~/.cache/geng` keeps one directory per compiler build: **still so**; this
   machine has 1,199. The key is now `0.1.0-geng.<hash>`, so a user who
   upgrades leaves one per release, and a developer one per build.
7. No BEAM check: **still so**; no image has Erlang.
8. The library is everything: **still so**, and more than before: it now
   takes `internal/` and the separate packages too.

**The source tarball takes the separate packages,** and nothing in the build
reads them: `compiler/geng.toml` names only `internal/` packages, and only
`std/format/tests`, `std/toml/toml-test`, `tools/coverage` and
`tools/format` reach `vendor/`, none of which the tarball's build compiles.

### RL22.3 · Proposed: what the binary tarball is, and its gate

For Gilbert to answer before it is built.

1. **`geng-0.1.0-linux-x64.tar.xz`, built in the AlmaLinux 8 image from the
   source tarball,** by `build.sh` and an install as above: glibc 2.28 is the
   oldest of the three, and its build runs on all of them. Unpacked anywhere,
   it is `geng-0.1.0/bin/geng` and `geng-0.1.0/lib/geng/`.
2. **What it holds:** the backend, stripped; the front end; `std/` without
   tests, examples and benchmarks; `help/`; `VERSION`, `SOURCES`, `LICENSE`;
   the wrapper. **Not:** `internal/`, `vendor/`, `sources.toml`, clang, Node,
   Erlang or GMP. The release notes say what the machine needs: Node 20 or
   later, GMP (there by default on all three), a C compiler for native
   programs, Erlang for BEAM.
3. **The source tarball drops the separate packages,** since its build reads
   none of them.
4. **Fixed before it ships:** §RL12's finding 4 (a script made by
   `--output` is executable; what `--output=x.js` makes runs), and finding 6
   (the cache keeps the current toolchain's directory, and a build removes
   other versions' or tells the user how). Each is small; finding 6 wants a
   rule for which directories are kept.
5. **The gate** (§RL8 step 5): `release/bin-try.sh`, kept from this survey's
   scratch script: the binary tarball unpacked into an empty directory in
   each of the three images, with no network and nothing from this tree,
   `build.sh check` run from there, and one corpus program per runtime
   (`node`, native with clang and with gcc, and BEAM once an image has
   Erlang). It needs the tarball, whose build is seven minutes in Alma 8, so
   it is a gate of the release workflow, run before a tag, and not one of
   the twenty every change runs.

### RL22.4 · Dgmk85 · The release gate runs the commands a user runs

**Dgmk85 · §RL22.3 is agreed, and the release gate does more than build**
(Gilbert, 2026-12-14): it unpacks the binary tarball into an empty
directory and then uses it as a user would, not only `geng make` for each
runtime: `geng init`, and the other commands a user runs, each held to what
it should do.

**A user's first session, measured.** A scratch script ran these, in order,
against Alma 8's install unpacked in the AlmaLinux 9 image, with no network
and a fresh home directory:

| Command | Result |
|---|---|
| `geng --version`, `geng help`, `geng help language` | ok |
| `geng doc Array.map` outside a project | ok: core's |
| `geng init --platform=node` | `geng.toml`, `geng.lock` and an empty `src/`; it prints nothing |
| `geng make Main --output=hello`, then `./hello` | built; `./hello` refused, mode 644 (§RL12 finding 4) |
| `node hello` | ok |
| `geng make Main --output=hello.js`, then `node hello.js` | prints nothing, exits 0 (finding 4) |
| `geng run Main` | ok |
| `geng fmt --check`; on an unformatted file; `geng fmt`; `--check` again | ok, 1, ok, ok |
| `geng doc Array.map`, `geng doc Console` in the project | ok |
| `geng test`, with `geng help testing`'s example module as it is | ok, on node and natively: 3 passed |
| `geng make Bad`, a type error | exit 1, the report |
| `geng paths` | ok |
| `geng init` (browser), `Browser.sandbox`, `--output=index.html` | ok |
| `geng init --platform=os` | refused: `--platform` takes `common`, `browser` and `node` only, and its error says "neeeds" |
| native `geng make`, `./hello`, `geng run` | ok, with `geng.toml` written by hand |
| `geng profile Main` | refused by name: valgrind is not installed, which `geng help profile` says it needs |
| `geng init --package` | `version = "1.0.0"`, `name = "example.com/example/package"`, `exposed = []` |
| `geng package validate`, `geng generate docs` on it | refused: no exposed modules, as they should; `validate`'s report names an `exposed-modules` table that the manifest calls `[modules] exposed` |

**What the session found:**

1. **`geng init` starts nothing that runs.** It writes no module, says
   nothing, and the step after it (`geng make Main`) has no `Main`. It cannot
   start an `os`, native or `beam` project at all.
2. **§RL12's finding 4,** both halves, as §RL22.2 said.
3. **`geng init --package` writes 1.0.0,** where every package of Geng's
   starts at 0.1.0 and §RL13 says why a 0.x number fits a language that still
   breaks.
4. **`validate`'s report names `exposed-modules`,** Gren's key.
5. **`github.com/geng-language/simulation` cannot be had from a release.**
   `geng help simulation` says a project depends on it; it is
   `internal/simulation` in this tree, with a host in its name, so it is not
   standard, and it has no repository of its own, so the resolver cannot
   fetch it. `geng simulate` works today only with a `[sources]` path into a
   checkout.
6. **BEAM needs OTP 27.3.4.3 or later** (`m2-beam.md` §BM27), which none of
   the three distributions packages: Ubuntu 24.04 has OTP 25, and EPEL's is
   older. The release notes have to say where a user gets one, and the gate's
   images need one of their own.

**The gate, as proposed: `release/gate.sh IMAGE TARBALL`,** in each of the
three images, with no network, a fresh home and nothing from this tree but the
script and its fixtures. Each step's exit status and output are held to what
the fixture says, and a step that fails does not stop the rest.

- **The install:** unpacked into an empty directory; `geng --version` is the
  tarball's; `ldd` of the backend names nothing outside the distribution's
  base; `geng help`, each topic, and `geng help --llm`.
- **Per runtime** (`node`, `browser`, native with the machine's compiler, with
  `GENG_CC` unset, and `beam` where OTP 27 is installed): `geng init` for it;
  the module it writes, built by `geng make` and run as a user would (`./app`,
  `node app.js`, the page's HTML, the BEAM program); `geng run`; a test module
  and `geng test`; a type error refused with exit 1.
- **Every runtime:** `geng fmt --check` passing, failing on an unformatted
  file, and `geng fmt` fixing it; `geng doc` of a name, a module and a
  package, inside a project and out of it; `geng paths`.
- **Native:** `geng profile` where valgrind is installed (one image has it);
  `geng run` passing a program's arguments and its exit status on.
- **BEAM:** `geng release` and the release started.
- **Packages:** `geng init --package`, a module exposed, `geng package
  validate`, `geng generate docs`, `geng test` on its `tests/`.
- **Simulation:** `geng simulate` on `geng help simulation`'s example, once
  finding 5 is decided.
- **The help's examples:** each command run as `geng help` shows it, where
  it is a whole program, so the help cannot drift from the release.

Not in it: `geng package install`, `outdated` and `diff`, which reach the
network; they are the `https://` resolver gate's (§RL21.2 step 7).

### RL22.5 · Gilbert's answers (2026-12-14, on gmktec7)

**Dgmk86 · `geng init` starts a project that runs.** It writes a starter
`src/Main.geng` for the runtime asked for, says what it wrote and what to run
next, and `--platform` takes `os` (a native application) and `beam` beside
`node`, `browser` and `common`. The gate holds `init`, `make` and `run` to it
for each runtime.

**Dgmk87 · `simulation` becomes a standard package,** `std/simulation`, with
no host in its name, shipped and versioned with the toolchain: its stand-ins
answer to the compiler's `--simulate`, so it moves with the compiler.

**Dgmk88 · The gate's images build a pinned OTP 27.3.4.x from source,** so
BEAM is checked on all three distributions. The release notes point a user at
kerl, asdf or Erlang Solutions' packages for an OTP 27 of their own.

**The order, from here:**
1. `geng init` (Dgmk86), with `--package` at 0.1.0, `validate`'s report
   naming `[modules] exposed`, and the "neeeds" typo.
2. §RL12's finding 4: a script made by `--output` is executable, and an
   `--output=x.js` runs.
3. `simulation` into `std/` (Dgmk87).
4. The binary tarball (§RL22.3 items 1–3): `install` without `internal/`,
   `vendor/`, `sources.toml` or `std`'s tests, the backend stripped, the
   source tarball without the separate packages, and `release/bin-tarball.sh`.
5. OTP 27 in the images (Dgmk88).
6. `release/gate.sh` (§RL22.4).
7. §RL12's finding 6, the cache, once its rule is decided.

### RL22.6 · Steps 1 and 2: `geng init`, `validate`, and what `--output` writes (2026-12-14, on gmktec7)

**`geng init` (Dgmk86).** `--platform` takes `os` and `beam` beside
`browser`, `node` and `common` (the runtime `any`); an `os` application is
written with `target = "native"`, a `beam` one with `target = "beam"`. An
application gets `src/Main.geng`, a program that says hello (on `browser` a
button that counts its clicks), unless one is there, and is formatted as
`geng fmt` keeps it. Then it says what it made and what to run next:

```
I made geng.toml, an application for node, and src/Main.geng, a program to start
from.

Run it with:

    geng run Main
```

`--package` writes version 0.1.0 and points at `geng package validate`. The
flag's parse error said "neeeds". `geng help hint init` and the site's
*Getting started* say the same.

**Dgmk89 · A package's first version may be 0.1.0 or 1.0.0.** `validate`
took Gren's rule, 1.0.0 and nothing else, which no package of Geng's own
(Dnene95) could pass, and which §RL13.1's reading of 0.x argues against. A
first version of 0.1.0 says the package may still break; 1.0.0 that its API
is meant to stay.

**And a package never published could not be validated at all.** Its
repository has no version tags, which `Git.fetchVersions` answers with
`NoVersions`, an error, as it should for a dependency; `validate` passed it
on as FAILED TO FETCH VERSIONS, so its check of a first version was never
reached. `validate` now takes no tags as nothing published. Its reports name
`[modules] exposed` rather than Gren's `exposed-modules`, wrap as the others
do, and spell "concise".

**What `--output` writes for a node program (§RL12 finding 4).**
- A name without `.js` is a program node runs, `#!/usr/bin/env node` first:
  its owner may now execute it, so `./hello` runs (`terminal/Make.hs`,
  `makeExecutable`).
- **Dgmk90 · A `.js` stays a module, and `geng make` says so** (Gilbert,
  2026-12-14). It is what Elm and Gren write, and `harness/simulation`
  starts its bundles that way. After writing it, a terminal build prints:

  ```
  hello.js is a module, so running it with node starts nothing.
  A script starts it with

      require("./hello.js").Geng.Main.init({})

  or build a program node runs with --output=hello instead.
  ```

  `geng make --help` says it under `--output`.

**The tests.**
- `corpus/resolve`: `init-browser` holds the page it writes and what it says;
  `init-node-with-sources` that a `src/Main.geng` there is kept, and said so;
  `init-os`, new, the native manifest and module; `validate-first-version`,
  new, a package whose repository has no tags passes the version check at
  0.1.0 and at 1.0.0, stopping at the missing local tag, and is refused at
  0.2.0 as BAD VERSION. Before the fix all three of its steps were FAILED TO
  FETCH VERSIONS.
- **`release/session.sh GENG [VERSION]`,** the release gate's session
  (§RL22.4), written now so that these could be held to it: the install's
  help, every topic and `--llm`; `geng init` on `node`, `browser`, `os` and
  `beam`, its module formatted, built, run as a user runs it and by `geng
  run`; `geng help testing`'s example module, as the help shows it, passing
  `geng test`; a type error refused; `init` refused a second time; `geng fmt`
  and `--check` on an unformatted file; `geng doc` of a name, a module and a
  package; `geng paths`; a package from `init --package` to `generate docs`,
  with `validate` refused offline. A runtime the machine has no tools for is
  skipped by name. Run against this tree's compiler, with clang off `PATH`
  (below), it passes 53 and skips `beam` (no `erl` here) and `geng profile`
  (no valgrind). Before these changes it failed `./hello` and `node
  hello.js`.

**Found on the way, not followed: a hello program segfaulted.** In the
devbox, `PATH` reaches `~/.local/share/swiftly/bin/clang` (Swift's clang 21),
which Dgmk84 takes as `clang`; a native program it builds in the nix
environment links nix's glibc and crashes with SIGSEGV at a null address
before it prints; `geng run` passes the 139 on. The same clang outside the
devbox, and the devbox's own clang and gcc, build programs that run. It is not
Dgmk84's: before it, a build in the devbox without `GENG_CC` ran the same
`clang`. What is Geng's to answer, and open, is why the program crashes
rather than failing to build: a compiler that cannot make a working program
should be refused before the program runs.

**Gates.** Every gate but `fmt-fuzz`, with the tree rebuilt, passes 16 of 19 at
once. `docs` failed on `doc/help-hint-list`, the first sentence of
`hint/init.md` as rewritten, now recorded. Two timed out on 16 busy cores:
`run`'s `accept/string-promoted` on `geng-c-gc`, and `scaling`'s
`source/declarations` `SHAPE=chain` `native-make` at 64000. Each passes
alone, and so does `docs`.

### RL22.7 · Step 3: `simulation` in `std/` (Dgmk87; 2026-12-14, on gmktec7)

`internal/simulation` is `std/simulation`, named `simulation`. Like every
standard package it is listed in no manifest: a module that imports
`Simulation` reaches it, and `geng help --llm` and `Help.Standard` list it
(20 packages). Its runtime stays `node`, which the simulation build needs.
As a standard package its documentation is a user's: the docs gate refused
its summary for citing `m4-simulation.md`, and its doc comments now cite no
section or decision; `doc/index` records it among the standard packages.

- `harness/simulation/*/geng.toml` drop its `[dependencies]` and `[sources]`
  lines; `harness/docs.py` has it in `STANDARD` and `NODE_STANDARD`, and its
  guide's examples need no `PAGE_PACKAGES`; `harness/fmt.py` checks its
  sources. `help/simulation.md`, `geng simulate --help`, and the site's
  simulation and status pages say it comes with the toolchain.
- `release/session.sh` runs `geng simulate Main` on `geng help simulation`'s
  lost update, which must fail with `SIMULATION FAILED: two bumps count two`
  and status 1. With `GENG_STD` at a `std/` without it, the step meets MODULE
  NOT FOUND instead. The session passes 55 here.
- `harness/simulation/check.sh`, which no gate runs, found the recorded
  backend's `hello` stale since Dgmk90's note: re-recorded. Its native
  recording holds an RPATH from the environment it was made in, so the script
  is run outside the devbox (it puts the devbox's tools on `PATH` itself);
  inside, `hello-native` differs by that RPATH alone. It also found Dgmk84's
  search refusing the simulated native build, I CANNOT FIND A C COMPILER: the
  simulated world has no `clang` on a `PATH`. Its environment now sets
  `GENG_CC=clang`, the program the recordings ran; `harness/native.py`
  checks the search itself. That `check.sh` is in no gate is how both got
  past the gates: the release gate (§RL22.4) is a place for it.

### RL22.8 · Step 4: the binary tarball (2026-12-14, on gmktec7)

§RL22.3 items 1–3 as proposed.

- `build.sh install` puts the backend in stripped, and `std/` as a user's
  build reads it: each package's `geng.toml` and `src/`, with its `LICENSE`,
  `README.md` and `CHANGELOG.md`, and none of its tests, examples,
  benchmarks or tools. No `internal/`, `vendor/` or `sources.toml`. The
  wrapper finds `lib/geng` from its own path through `readlink -f`, so an
  install may be moved, unpacked anywhere, or reached by a link on `PATH`.
- `build.sh dist OUTDIR` installs into `geng-VERSION/`, runs `check` on it,
  and packs it as `geng-VERSION-linux-x64.tar.xz`.
- `release/bin-tarball.sh SRC-TARBALL OUTDIR` runs the build and `dist` in
  the Alma 8 image with no network.
- The source tarball has no `vendor/`: the toolchain's build reads none of
  the separate packages.
- `README.md` and `build.sh` say which C compiler a build finds (Dgmk84),
  not that gcc needs `GENG_CC`.

From this tree: the source tarball is 12.0 MB. `bin-tarball.sh` takes
423 s, and its check passes with node, clang 22.1.8 and gcc 8. The binary
tarball is 6.6 MB: 30.3 MB of stripped backend, 8.2 MB of front end and
6.1 MB of `std/` unpacked. The backend links only glibc, libstdc++,
libgcc_s and libgmp. Unpacked into an empty directory here (Ubuntu 24.04)
and run through a link in a `bin/` on `PATH`, `release/session.sh geng
0.1.0` passes 55. That run found a bug in `session.sh`: its `geng`
function called `$G`, which is the function itself when GENG is `geng`.
It now goes through `command`.

### RL22.9 · Step 5: OTP 27 in the images (Dgmk88; 2026-12-15, on gmktec7)

`release/containers/otp.sh` builds OTP 27.3.4.17, the version `devbox.json`
pins, from `otp_src_27.3.4.17.tar.gz`. The tarball is checked against the
SHA-256 GitHub publishes for that release asset. It installs into `/opt/otp`,
with `erl`, `erlc` and `escript` linked into `/usr/local/bin`. Each
Containerfile runs it after `prereqs.sh` and installs the OpenSSL headers it
needs: Geng's BEAM output uses `crypto` (`core`'s `Random`) and `geng release`
uses `sasl` and `systools`. wx, the Java interface, ODBC and the GUI tools are
left out. The script ends by loading `crypto` and drawing from it, since a
build without OpenSSL leaves it out with no error. The image builds took
268 s (Alma 8), 222 s (Alma 9) and 402 s (Ubuntu 24.04). The images are about
4.1–4.5 GB.

`session.sh` from the binary tarball (§RL22.8), unpacked in each image with
no network and run through a link on `PATH`: **65 passed, 0 failed** on
AlmaLinux 8.10, AlmaLinux 9.9 and Ubuntu 24.04.5. That includes BEAM's eight
steps: make and `./hello`, `run`, `release`, `test`, the type error, and
`init` again. Only `geng profile` is skipped, since no image has valgrind.

**Found: a BEAM project that `geng init` makes cannot be released as it is.**
`geng release` refuses it with A RELEASE NEEDS A NAME AND A VERSION, since
`init --platform=beam` writes neither `name` nor `version` in
`[application]`. Gilbert answered (§RL22.10, Dgmk91): `init` writes them. The source tarball's README now names OTP 27.3.4.3 or
later for BEAM programs, and where to get it.

### RL22.10 · Dgmk91 · `geng init --platform=beam` names the application (2026-12-15, on gmktec7)

Gilbert asked how `init` could know a name. It knows the directory's, as
`cargo init` and `mix new` do. **Dgmk91: a `beam` application gets
`name`, the project directory's real name made an Erlang atom by
`Terminal.Beam.atomOf`, and `version = "0.1.0"`.** `atomOf` is what a build
without a `name` already uses on its output's name: `my-app` becomes `my_app`,
`2048` becomes `geng_2048`, and an empty name becomes `app`. This keeps D437:
`geng release` refuses to guess a name because one taken from `--output`
would change between builds, and a name written once into `geng.toml` does
not. The user may change either before the first release. Other runtimes,
and packages, are unchanged.

- `Terminal.Init.appIdentity` reads `realPath` of the project directory, for
  `beam` applications only; `Terminal.Beam` exposes `atomOf`.
- `corpus/resolve/init-beam`: `init --platform=beam` in the case's `app/`
  writes `name = "app"` and `version = "0.1.0"`; the other `init` cases are
  unchanged.
- `release/session.sh`: in `beam-app/`, the manifest names `beam_app`, and
  `geng release Main` passes straight after `init`. In all three images, with
  this front end in the binary tarball: 65 passed, 0 failed. With the
  previous front end, those two steps fail (63 passed, 2 failed).
- `help/hint/init.md` and the site's getting-started page say so.

### RL22.11 · Dgmk92 · The standard library's pages are Geng's (2026-12-15, on gmktec7)

Gilbert asked that packages.geng-lang.org have geng-lang.org's favicon, the
"Geng" wordmark in its typeface, and a link back to the main site. Those
pages are what `geng generate docs --html` writes, through
`scripts/docs-site.py`, so the change is in the generator and not in the
pages that are committed there. **Dgmk92: only a tree of standard packages
is branded.** That is the case `Terminal.DocsHtml` already titles "Geng
VERSION standard library". Anyone else's packages, documented with the same
command, get no Geng icon, wordmark or link.

- `Docs.Site.Config` has `brand`. When it is set, the tree carries
  `favicon.svg`, a copy of geng-language.github.io's
  `static/logos/favicon.svg`. Each page links to it, and to geng-lang.org's
  `favicon.ico`, 32-pixel PNG and apple-touch icon by URL, since a tree is
  written as text. The header's name is the wordmark, which is
  geng-language.github.io's `templates/partials/wordmark.html`: Feelfree's
  glyph outlines as SVG, so no font is shipped. It is followed by "0.1.0
  standard library". A "geng-lang.org" link sits by the mode switch, and
  the footer has one too.
- `scripts/docs-site.py --publish`: the version list page links the same
  icons.
- The docs gate's `site` checks that the standard tree has `favicon.svg` and
  that its index and `core/Array.html` have the icons, the wordmark and the
  link. Against the previous front end's tree those checks fail.
  `site_unbranded` documents the doc corpus's `doc-clock` alone, and checks
  that it has none of them and is titled "Package documentation".

The wordmark and favicon are copies: a change to geng-lang.org's has to be
made here too.

Not yet published. packages.geng-lang.org holds 0.6.6, from before the
renumbering to 0.1.0 (§RL21.9). `--publish` would add `site/0.1.0/`, but
`latest/` would stay 0.6.6, since `latest/` is the highest version number.
What the site should hold now is Gilbert's to decide.

### RL22.12 · Dgmk93 · `simulation` is a gate (2026-12-15, on gmktec7)

**Dgmk93 (Gilbert): `harness/simulation/check.sh` runs with the gates every
change runs, not only the release gate.** It caught two regressions that
every gate missed (§RL22.7), and they came from ordinary work, not
packaging. `harness/simulation.py` runs it and sums its lines. `gates.py`
has it as `simulation`, after `geng-hs`'s warm job, since it builds in the
real cache. `CLAUDE.md` and `harness/README.md` list it, so there are
twenty-one gates now. It takes 260 s here and passes 73. With one recording
made stale it fails, 72 passed and 1 failed, naming the recording.

### RL22.13 · Step 6: `release/gate.sh` (2026-12-15, on gmktec7)

`release/gate.sh TARBALL [IMAGE...]` is §RL22.4's gate. In each of the three
images (all three unless some are named) it runs with no network and a fresh
home. Nothing from this tree goes in but `release/session.sh`. It unpacks the
binary tarball into an empty directory and puts `bin/geng` on `PATH` through a
link. Then it checks the install: the tarball unpacks to `geng-VERSION/`
(VERSION is read from the tarball's name); the backend's libraries all
resolve; and they are only glibc's, libstdc++, libgcc_s and libgmp. It names
the image's node, erl, clang, gcc and valgrind, and runs `session.sh geng
VERSION`. Each image's lines go to `OUT/gate-IMAGE.log` (`$GENG_GATE_OUT`, or
a new directory). The gate prints a line per image, with its failures and
skips, and exits 1 if anything failed anywhere.

`session.sh` gained what §RL22.4 listed and it lacked:

- native: `geng run Args -- a "b c"`, a program that prints its arguments and
  sets its status from their number, passes both arguments whole and returns
  status 3;
- BEAM: the release `geng release` makes is started,
  `release/bin/beam_app foreground`, and prints the program's line;
- a package's `tests/`, `geng help testing`'s module, passes `geng test`
  (3 passed, on node for a package of runtime `any`);
- `geng profile`, in the Ubuntu image, which now installs valgrind (its
  Containerfile).

Not added: running every `geng help` example from the release. The docs gate
already compiles each `geng` block of the help pages against this tree
(`help/examples`). From the release, the session runs `geng help testing`'s
and `geng help simulation`'s, the two that are whole programs a user runs.

From this tree's source and binary tarballs (the binary one built by
`bin-tarball.sh` in 442 s, 6.6 MB): **the gate passes.** AlmaLinux 8.10 and
9.9 each have 71 ok and 1 skipped (`geng profile`, no valgrind). Ubuntu
24.04.5 has 72 ok and none skipped. The previous binary tarball, from before
Dgmk91, fails it in AlmaLinux 9: 68 ok and 3 failed, the steps of `init`'s
name and the release. Against the tree, with no `erl` here, `session.sh`
passes 57.

### RL22.14 · Step 7: Dgmk94 · The cache prunes itself (2026-12-15, on gmktec7)

Here the compiler's home, `~/.cache/geng`, held 1,202 build directories and
36 GB. Each is `VERSION-geng.HEX`, named for a fingerprint of the backend
executable (its path, size and modification time), so every rebuild of the
compiler starts a new one and nothing ever removed the old. A median one is
14 MB, the largest 1.8 GB. A user upgrading the compiler leaves one behind a
release; a developer leaves one behind a build. The version directories,
`VERSION/`, which hold fetched packages' sources, pile up the same way, one a
release (`0.6.6/` was left here).

**Dgmk94 (Gilbert): a build removes cache directories nobody has used for
30 days, and `geng cache clean` removes them all now.**

- Each build touches `used` in its own key's directory. At most once a day
  (the home's `pruned` file records when) it removes every other build or
  version directory whose `used` (else the directory itself) is older than
  `GENG_CACHE_KEEP_DAYS` days, 30 by default. `Directories.pruneCache` in the
  backend, which every build passes through.
- Only names of those two shapes are touched, never this build's own or its
  version's, and never a link: a gate's home links the real cache's version
  directories into it (`harness/run.py`'s `geng_home`). A failure to read or
  remove is ignored; pruning never fails a build.
- `geng cache clean` (`Terminal.CacheClean`) removes every build and version
  directory in the home, whatever its age, and says how many.
- Both `devbox.json`s set `GENG_CACHE_KEEP_DAYS=3`, since a developer makes
  a build directory a compiler build.

`harness/cache.py` has two new checks. "The directories nobody used for a
month" builds in a home of its own, with old, recent, recently used,
unrecognised and linked entries, and checks what goes, that a second build
the same day prunes nothing, and that `GENG_CACHE_KEEP_DAYS=3` a day later
takes the five-day-old one. Against the backend from §RL22.8's tarball, which
has no pruning, it fails naming six things. "The cache emptied on request"
cleans such a home, then builds in it and cleans again.

### RL22.15 · Dgmk95 · One home for both halves of the compiler (2026-12-15, on gmktec7)

Asked while pruning: why two caches? Stock Gren's two halves each worked out
their own directory, and the fork kept that. The front end keeps packages'
sources in `<cache>/geng/VERSION/packages/`, where `<cache>` is
`$XDG_CACHE_HOME` or `~/.cache` on Linux, `~/Library/Caches` on macOS and
`%LOCALAPPDATA%` on Windows; it ignored `GENG_HOME`. The backend keeps
compiled dependencies in `GENG_HOME`, else the XDG cache's `geng`, which
Haskell's `directory` package puts in `~/.cache` on macOS too. On Linux
without `GENG_HOME` the two happened to agree. On macOS they did not, and with
`GENG_HOME` set (as every gate sets it) only the backend moved, so the gates'
homes held no packages and `geng_home`'s links into them did nothing.

**Dgmk95 (Gilbert): the front end decides the home and hands it to the
backend.** `Compiler.Paths.cacheRoot` is `GENG_HOME` when it is set, otherwise
the platform's cache directory and `geng`; `cacheHome` is that directory. The
front end starts the backend with `GENG_HOME` set to it (`startBackend`), so
the backend's own lookup is only for running it alone. `geng paths --cache`
names everything the compiler caches, one directory on every platform, and
pruning and `geng cache clean` have one place to look.

`geng paths --cache` also asked for a project it never used, so outside one
it printed an error suggesting `--cache`. It no longer needs one. "The cache
emptied on request" checks that it names a directory in `GENG_HOME`.

`harness/resolve.py` gave each case its own package cache through
`XDG_CACHE_HOME` and shared the compiled dependencies through `GENG_HOME`. With
one home, each case now has its own, `{WORK}/cache/geng` (where the reports
already said the packages were), and the build directory is shared by a link
into it from `.harness-work/resolve-home/`, where the first case to make one
moves it. Without that, five cases failed: every case shared one package
cache, and through `geng_home`'s links that was the real one.

The full gate run also found `reject/bare-name-not-standard`'s recording
still listing the standard packages without `simulation` (§RL22.7); it is
re-recorded.

### RL22.16 · The `https://` resolver gate (§RL21.2 step 7; 2026-12-15, on gmktec7)

`harness/https.py` fetches the four separate packages (§RL21.8) from GitHub
as a user's build does: over `https://`, with no credentials and no git
configuration (so no credential helper and no `insteadOf` to ssh), an empty
`GENG_HOME` and no `[sources]`. It checks:

1. each repository answers `git ls-remote` without credentials and has its
   0.1.0 tags, `v0.1.0`, and argparse's `node/v0.1.0` and `os/v0.1.0` too
   (K7's shape), each naming the commit the checkout in `vendor/` tagged;
2. argparse's `examples/one-level` (node) and `examples/os-no-subcommand`
   (native), with their `[sources]` taken out, build and run, and so does a
   program using geng-diff, geng-i18next and explore;
3. `geng.lock` names each package at 0.1.0 and its tag's commit, and with the
   package cache emptied a build from the lock clones and asks for no tags;
4. `geng package outdated` finds nothing newer, and `geng package install`
   adds geng-diff to a new project at `0.1.0 <= v < 0.2.0`. These are the
   commands §RL22.4 left out of the release gate because they reach the
   network.

It needs the network, so it is not in `gates.py`'s set; it is run before a
release, and by CI.

**The tags.** None of the four had one. Each checkout's `main`, which is
what this tree's gates build (`vendor-pins.tsv`'s fourth column), is now tagged
locally, annotated: argparse `d05234761` (`v0.1.0`, `node/v0.1.0`,
`os/v0.1.0`), explore `6f28175dd`, geng-diff `3291c06a5`, geng-i18next
`b18840a66`. `push.sh` pushes branches, not tags, so they are pushed by
hand. The Gren-era tags still in three checkouts (`1.0.0`, `2.0.1`, …) are
not on the new repositories, and a resolver would not read them anyway:
a version's tag is `v`-prefixed.

**Where it stands.** Against GitHub it fails, as it should until Gilbert
pushes the tags and makes `geng-language/argparse` and
`geng-language/explore` public. It names each: those two answer nothing
without credentials, and geng-diff and geng-i18next have no `v0.1.0`. Its
other checks were rehearsed with a git daemon serving `vendor/`, reached
through a machine `[sources]` entry for `github.com/`: everything passes.
With a `v0.1.1` added to geng-diff and a wrong commit expected for explore,
the rehearsal fails three ways: `outdated` names 0.1.1, `install` refuses
the unreleased 0.1.1 (its manifest says 0.1.0), and the lock check names
explore's commit.

### RL22.17 · The documentation, the release notes, and the release scripts (2026-12-15, on gmktec7)

Gilbert asked for the release notes and the standard library's documentation
tree, then for the compiler's own packages to be documented too, for the
source tarball's gaps to be closed, and to know whether the applications had
been built with a toolchain built from source.

**The documentation.** Every standard package's published pages were read
for what a first release should not say: decision and section references,
paths to this tree's `docs/`, and Gren's history where Geng's present was
meant. Removed from the doc comments of `core`, `node`, `os`, `url`, `test`
and the runners, and from `compiler-common`, `format` and `compiler-node`,
whose doc comments were the compiler developers' notes. The READMEs of
`core`, `node`, `toml`, `civil-time`, `format`, `compiler-common` and
`compiler-node` are rewritten for Geng; `toml`'s and `civil-time`'s notes on
their own tests moved to a `TESTING.md` beside each, which is not shipped.
Comparisons that help a reader who knows Gren or Elm stay. Four docs were
wrong and are fixed: `SemanticVersionRange.of` said it answers `Nothing` for
the opposite order to the one it does; `Compiler.Platform` said `gren.json`
names a platform; `Compiler.Outline.runtimesFor` said `linux` and `windows`
are not built, which `Compiler.Runtime.toPlatform` builds as `node` (its
`built` list, which the refusing messages name, still leaves them out); and
`Compiler.Package` said bundles live in `gren_packages`.

`compiler-common`, `format` and `compiler-node` are now in the site's tree,
which `harness/docs.py`'s `SITE_PACKAGES` names: 20 packages.
`compiler-common` needed `@docs checkStartOfLine`, and `compiler-node`
`@docs NativeFlags, noNativeFlags`. Two fixes in `Docs.Site`:

- A line of indented code that begins with `#` (TOML's comments, in
  `Compiler.Lock`'s example) was taken as a heading for the page's list of
  sections, which linked to an anchor nothing had. Four spaces or a tab
  before it make it code.
- The header stays at the top of the window, the module list fits below it
  (`--top`, the header's height, which `docs.js` keeps as the header wraps),
  and a link clicked in the list is at the same height on the screen when
  its page loads, though each module's page opens that module's contents in
  the list. A page reached another way scrolls the list only as far as it
  must to show the current module. geng-lang.org's sidebar had the same
  fixes. `site_checks` holds the CSS and the script to it; on the pages
  published before, its three checks fail.

Taking four lines out of `BigInt`'s module comment moved two of its refined
signatures, whose positions Core records, so `core-golden`'s three
`deps.sha256` were recorded again; the dumps differ in those two positions
alone.

**The release notes** are `release/notes/0.1.0.md`: how to install and what
a machine needs beside the tarball, what is in the release, the known limits,
and what 0.2 will break. There is no *Breaking* section, since nothing was
released before.

**The scripts.** `release/src-tarball.py` and `release/tree/` already made
and built the source tarball (§RL22.8). What was missing:

- `release/apps.sh BINARY-TARBALL [app ...]`: puritty (`app/build.sh`,
  `app/build-windows.sh`, `app/tests/run.sh`), the Story Point Saloon
  (`bin/build-server`, `bin/build-web`, `bin/test`) and Oh No! Type!
  (`make site`, `make test`), each its committed tree, built by its own
  scripts with the tarball's toolchain. Those scripts run a geng-lang
  checkout's compiler from `GENG_LANG`, so `GENG_LANG` is a stand-in whose
  `compiler/app`, `compiler/geng`, `compiler/help` and `std` are the
  tarball's; Node, clang, mingw-w64, Erlang and rebar3 come from the
  devboxes, as a user's machine supplies them, and the separate packages from
  `vendor/`, where the applications' `[sources]` name them.
- `release/release.sh OUTDIR`: the source tarball, the binary tarball from it,
  `gate.sh` in the three images, `apps.sh`, the sums and the notes. It is what
  a tag's workflow will run; until there is one it runs here.

On this morning's binary tarball `apps.sh` passes everything: puritty's Linux
and Windows programs and its tests, the saloon's server, page and tests, and
ohnotype's game and tests. Its first runs found two things outside the
toolchain: puritty's Linux build needs its devbox's X headers, so it runs
under `devbox run`; and ohnotype's `make test` reads `build/gen/`, which only
`make site` writes, so a fresh checkout's `make test` fails (its Makefile's
`test` target lacks that dependency). `apps.sh` runs `make site` first.

`getting-started` on the site gains "Building from source", and the notes a
paragraph on the source tarball.

### RL22.18 · `Runtime.built` names linux and windows, and ohnotype's tests in a fresh checkout (2026-12-16, on gmktec7)

Two things §RL22.17 found, fixed at Gilbert's word.

**`Compiler.Runtime.built`** listed `any, browser, node, beam, os, host`,
though `toPlatform` builds `linux` and `windows` as `node`, so `isBuilt`
said yes to two runtimes the refusing messages (`builtNames`) did not name.
`built` is now the nine runtimes kept by `isBuilt`, in the tree's order, so
the two cannot part again; `builtNames` reads "any, browser, node, beam, os,
linux, windows and host". Two tests in compiler-common's suite hold it
(547 → 549 in `suites.py`); both failed before the change. No recording
quoted the old sentence, and core-golden's goldens did not move.

**ohnotype's `make test`** needed `build/gen/Locales.geng`, which only `make
site` wrote, so it failed in a checkout that had never built the site. Its
Makefile's `test` target now depends on it (ohnotype `bcce447`), and
`release/apps.sh` runs `make test` before `make site` again, so it holds a
fresh checkout to that.

### RL22.19 · Dgmk96: `Geng` says what built a program, and Unicode's tables stay core's own (2026-12-16, on gmktec7)

**Dgmk96 · `core`'s public `Unicode` module becomes `Geng`, and
`Unicode.Grapheme` is core's own.** Gilbert, 2026-12-16. A full Unicode
library (normalization, general categories, East Asian width, word
boundaries) is wanted one day as a package of its own, and it should own the
name `Unicode` and the modules under it. `core` exposed `Unicode`, one value,
and `Unicode.Grapheme`, which D906 exposed for puritty and which nothing
outside `core`'s tests ever imported; a package's `Unicode` would have taken
the name from `core`'s in the projects that used it (Dnene137), and a later
move of `Unicode.Grapheme` into the package would have been a break of
`core`. A module that says only the Unicode version was also odd. Asked
whether `core` should have something like Python's `platform`, Gilbert chose
a module of what is fixed when a program is compiled, and to leave the
target out until a program asks for it.

What is built:

- `Geng.version`, the release that built the program, which is `core`'s
  version too, and `Geng.unicodeVersion`, the version `String.toUpper`,
  `trim`, the grapheme functions and `inspect` answer from. What a program is
  running on is the platform packages' to say (`Node.getPlatform`), as a
  task; the browser has no operating system to ask.
- `Unicode` is gone; `scripts/unicode-tables.py` writes the version into an
  internal `Unicode.Version`, which `Geng` reads. `Unicode.Grapheme`,
  `Unicode.Lookup` and `Unicode.Tables` are `core`'s own.
- The generator had drifted from what it wrote: the doc cleanup's Gren→Geng
  in `Compiler.Parse.Letters`, the exposing list `geng fmt` sorted, and the
  layout `fmt` gives a one-item array. It writes those now, and `--check`
  passes against every committed table.
- `Test.Grapheme` holds the same rules through `String.graphemes`: 18 tests
  where there were 19, losing `start`'s own test, and the fuzz of a walk
  carried across two pieces becomes a fuzz that the clusters join back into
  the text. `Test.Geng` adds 3 (1056 → 1058). `bench/grapheme-step`, which
  timed `step` for D906, is removed; history keeps it for the package.
- `corpus/accept/unicode-version` prints `Geng.unicodeVersion`.
- `harness/docs.py`'s `core_checks` holds that `Geng` exposes the two values,
  that no `Unicode` module is exposed, and that `Geng.version` is the
  version `Meta.geng`, `compiler/package.json` and `core`'s `geng.toml` say.
  On `core` as it was, two checks fail; with `Geng.version` at `0.1.1`,
  three do. A release that bumps the version bumps `Geng.geng` with them.

A program that imports `Geng` prints "Geng 0.1.0, Unicode 17.0.0", and one
that imports `Unicode.Grapheme` is `MODULE NOT FOUND`.

The gates' goldens move with `core`. `core-golden` records the new case's
name, the module digests and one more link binding. `refine` proves the new
`core` and writes `compiler/core-proved`, and the backend's simulation
recordings are recorded again after that. A recording made before `refine`
had run held a `core` the binary had not seen proved, so its stage also held
`core-unproved` and the full Core of every module. `refine` also found that
761f39c19, the doc cleanup, had moved `BigInt.toInt` and `toIntProven` up
four lines without `corpus/refine/core/expected.txt` following. That gate
had not been run for the doc cleanup, and the six goals' positions are
corrected here. Every case checked `core`'s goals until then, because its
fingerprint was not yet recorded, so 107 of 137 failed. With the fix, all 137
pass. `wire`'s reports count one more module.

Every gate passes. Three of them timed out on a first run while other
builds loaded the machine: simulation's "each way a run ends" (its
`--budget` is wall-clock seconds, and its search stopped at 685 of 729
paths), scaling's three largest sizes, and `run`'s
`accept/string-promoted` on `geng-c-gc`, which collects every 250
allocations and takes two minutes. Run again on a quiet machine,
simulation passes 73 of 73, scaling has no failures, and the case passes.

### RL22.20 · The standard library says its version once (2026-12-16, on gmktec7)

Gilbert, on `packages.geng-lang.org/latest/`: every package (beam, browser
and the rest) showed `0.1.0` beside its name, which read as twenty versions
to choose among. They are one: each standard package is released with the
toolchain and carries its version (Dnene156). He asked for both proposals.

- **The site says it once.** `Docs.Site.Config` has `packageVersions`,
  which `geng docs html` sets off for a tree of the standard library (every
  package named without a `/`). The index's title, "Geng 0.1.0 standard
  library", says the version. The index rows, a package's page (its
  title, crumb and heading), a module's title and crumb, the side bar's
  package heading and `llms.txt`'s package headings say only the name. A
  tree of other packages keeps each one's version.
- **The docs gate holds both.** `core_checks` reads every `std/*/geng.toml`
  and fails on one whose version is not the toolchain's
  (`std_version_checks`). The site check fails when the index's title does
  not name the version, when `index.html`, `core/index.html` or
  `core/Array.html` shows a version span, or when `Array`'s title is not
  `Array · core`. Against the published tree the four page checks fail.
  With `std/log` at 0.2.0 the manifest check says "std/log is version 0.2.0,
  and the toolchain is 0.1.0".

The docs gate passes, 55 of 55. `packages.geng-lang.org` is published again
from this tree.

### RL22.21 · Survey: `argparse` standard, and `geng` on it (2026-12-16, on gmktec7)

Gilbert: argparse began as a copy of Gren's `compiler-node` `Cli.Parser`;
he wants it in the standard library, the first step to a standard library
with batteries included, then `geng.js` moved onto it and `Cli.Parser`
removed, and the tree's own programs using it as `format-lib`'s tests did.
If it is done, it is done before 0.1.0. This is the survey of what that
entails.

**What `cli/` is.** Three modules. Only `Cli.Parser` is the command line's:
`Main` and `Terminal.Parser` import it, and `cli-tests` tests it.
`Cli.PrettyPrinter` and `Cli.Report` render every report the compiler
prints (26 and 25 importing modules), and `tools/format` compiles them
too. argparse's `PrettyPrinter` has moved on from Cli's: it measures a
line's visible width, steps over ANSI escapes, and has no `unbroken`.
Replacing Cli's would move every message the compiler prints, so it is not
proposed: `cli/` keeps the printer and `Report`, and loses the parser.

**The two parsers' interfaces.** `App`, `Command` and `CommandParseResult`
are the same records, and `defineGroup`, `withCommand`, `withPrefix`,
`initFlags`, `noFlags`, `noArgs`, `mapArgs` and `oneOfArgs` the same
functions. They differ in:

- a flag is named by a `FlagName` (`LongOnly`, `ShortOnly`, `Both`), not a
  string;
- a positional is an `Arg`, its `ValueParser` and a line of help, which
  the command's help lists under **Arguments**;
- a `ValueParser` has one `label` where Cli's has `singular` and `plural`.
  That is Gilbert's, on purpose: plural forms differ by language (Russian
  has three), so a library for programs in any language cannot assume an
  English plural;
- `run` takes the arguments first;
- `pathParser` takes the function that makes a path;
- the document in `example`, `intro`, `outro` and `HelpText` is argparse's
  `PrettyPrinter.Document`, so `geng` builds its help with argparse's
  printer and its reports with Cli's, as `tools/format` already does.

argparse adds `optionalArg`, `oneOrMoreArgs`, `requiredFlag`,
`stringParser`, `intParser` and short flags. It lacks `oneArgThenRest`
(used by `geng run` and `geng profile`) and Cli's three compiler-specific
value parsers (`grenFileParser`, `packageNameParser`,
`semanticVersionParser`), which can move into `Terminal.Parser` since a
`ValueParser` is a record.

**Measured.** One command tree in `geng`'s shape (`make` with a module list,
a toggle and two value flags; `run` with a module and the rest; `init` with
a toggle and a value; a `package` prefix with `install` and `validate`),
written once against each parser, built as node programs, and given the
same 31 command lines. The results agree on 23. Where they differ:

| Command line | `Cli.Parser` | argparse |
|---|---|---|
| `make --help`, `make -h` | usage `geng make modules` | usage `geng make [<module>...]`, then an **Arguments** section |
| `make -o x`, `make Main -v` | succeeds, with `-o` and `-v` taken as modules | refuses the unknown flag |
| `make --outptu=x`, `run Main --x` | "I don't recognize this flag" | the same, then: put `--` before an argument meant for a program this command runs |
| `run Main -v` | `-v` given to the program | refuses `-v`; `run Main -- -v` gives it |
| `package install --help` | usage `geng package install <package>` | usage `geng install <package>`: **the prefix is lost, a bug in argparse** |

Identical: no arguments, `--help`, `-h` and `--version` at the top; `--`
before the rest; a missing or repeated flag value; a toggle given a value;
an unknown command, prefix or sub-command; `package`, `package --help` and
`package -h`; too many or too few arguments.

**What `geng`'s port is.** `Terminal.Parser`, 1,493 lines: 23 commands in
one top group and four prefixes, 39 value flags and 19 toggles, each
becoming `LongOnly`; 18 value parsers whose `singular` and `plural` become
a `label`; a line of help for each positional (about 20); `run`'s
argument order in `Main`; the two `oneArgThenRest` uses. `Main` handles
the five results as it does now; Dnene148's unknown-command message reads
the arguments, not the parser.

**Packaging.** The standard library names runners by runtime
(`test-runner-node`, `test-runner-os`), so argparse would be three
packages: `argparse` (runtime `any`), `argparse-node` and `argparse-os`.
Both runners expose `Argparse.Program`, and nothing in `std/` has shared a
module name before. The resolver offers only the standard packages a
project's runtime can use (`usableUnder`, Dnene108), so a build never sees
both. `geng doc`, `geng help --llm`, `Help.Standard` and the docs gate
list modules across runtimes, so whether they handle it is still to be
checked. There is no BEAM runner. argparse is at 0.1.0, the toolchain's
version, so §RL22.20's check holds. It would fold in with its history by
`git subtree add`, unsquashed, as §RL21 folded the forks.

**What else moves.**
- This tree: `tools/format`, `tools/coverage` and `std/toml/toml-test` drop
  their dependency; `suites.py`'s `argparse` suite and its eight examples
  move to `std/`; `https.py` stops fetching argparse (§RL22.16 waits on the
  three other separate packages); `docs.py`'s lists, `fmt.py`,
  `vendor-pins.tsv`, `vendor.sh` and `push.sh`; `cli-tests` loses the
  parser's tests (78 in all since Dgmk72; argparse's own suite covers the
  parser) and keeps the printer's; the separate-packages table and the
  release notes. The standard library goes from 20 packages to 23.
- puritty: argparse in nine manifests, which become standard imports.
- The site: `reference/tooling.md`'s example manifest names argparse.
  `packages.geng-lang.org` gains three packages.

**Questions for Gilbert, with what I would do.**
1. `geng run Main -v` needs `geng run Main -- -v`, as `cargo run` does.
   Accept it: Cli's own usage already says `<module> [-- <argument>...]`,
   and argparse's message says how.
2. Add `oneArgThenRest` to argparse, taking an `Arg`: a program that runs
   another needs it, and argparse's message already speaks of "a program
   this command runs".
3. Keep `Argparse.Program` as the name in both runners, so a program moves
   between node and os with no change, if `geng doc` and the docs gate can
   be made to hold two; otherwise distinct names, as the test runners have.
4. A BEAM runner: later, in the register.
5. `github.com/geng-language/argparse` is archived once its contents are in
   `std/`. That is Gilbert's to do on GitHub.

**The order.** (1) In argparse's checkout: the prefix fix and
`oneArgThenRest`, each with a test, its suite passing. (2) The fold:
`std/argparse` and its runners, every dependent here and in puritty, the
lists, the docs gate and the duplicate-module check. (3) `geng`'s port:
`Terminal.Parser` and `Main` onto argparse, `Cli.Parser` and its tests
deleted, the help's changes shown in the commit. Steps 2 and 3 move the
front end, so each gets the whole gate set, not the quick gates.

### RL22.22 · Steps 1 and 2: argparse fixed, and standard (Dgmk97; 2026-12-16, on gmktec7)

Gilbert agreed to §RL22.21's five answers and to doing it before 0.1.0.

**Dgmk97 · `argparse` is a standard package,** three of them: `argparse`
(runtime `any`, `Argparse.Parser` and `Argparse.PrettyPrinter`),
`argparse-node` and `argparse-os`, both exposing `Argparse.Program`, so a
program moves between node and native with no change to its imports. It is
the first library in the standard library for a batteries-included reason
rather than because the toolchain or a runtime needs it, and `geng`'s own
command line moves onto it (step 3). `github.com/geng-language/argparse` is
no longer a separate package. This supersedes argparse's rows in §RL3.1's
hosted list, §RL14.8's separate-packages table, §RL14.12's plan, §RL21.8's
checkouts and §RL22.16's tags: the
separate packages are `explore`, `geng-diff` and `geng-i18next`.

**Step 1, in argparse's checkout** (`e8e17ac`): `runPrefix` passes
`appName ++ " " ++ prefixName` into the prefix's commands, as Cli.Parser
does, so `geng package install --help` would show `geng package install`;
the test for a prefixed command's help now checks the usage line, and failed
before the fix. `oneArgThenRest : Arg val -> ArgumentParser { first : val,
rest : Array String }`, usage `<label> [-- <argument>...]`, with five tests.
The suite is 151.

**Step 2, the fold:**
- `git subtree add` of argparse's `main`, unsquashed, as `std/argparse`;
  `node/` and `os/` moved to `std/argparse-node` and `std/argparse-os`. The
  manifests take the standard names and list no standard package; the
  packages' locks are gone, as no standard package has one, and the tests'
  and examples' locks name no package, as every standard test program's does
  (`std/civil-time/tests`'s, say). The runners' summaries are new:
  the old ones were over the 80-byte limit `Help.Standard`'s build holds a
  standard manifest to.
- **Dependents:** `tools/format`, `tools/coverage` and `std/toml/toml-test`
  here, and nine manifests in puritty (and its root lock), drop argparse.
- **The harness:** the `argparse` suite and its eight examples build from
  `std/argparse`; `fmt.py` checks the runners' sources, which it had never
  reached in subdirectories; `docs.py` has the three packages in
  `STANDARD`, and `argparse` and `argparse-node` in `NODE_STANDARD`;
  `https.py` fetches the three separate packages only, and the program
  using them carries its lock checks. `vendor-pins.tsv` loses argparse's
  row.
- **Two packages, one module:** the resolver offers a project only the
  standard packages its runtime can use (Dnene108), so `geng doc
  Argparse.Program` in a node project answers argparse-node's and in a
  native one argparse-os's; outside a project `geng doc` shows `core`
  alone, as for every standard package.
- **Recorded output that moves:** `corpus/reject/bare-name-not-standard`,
  whose message lists the standard packages, now lists 23; `corpus/doc`'s
  `index` case, the standard library's index, lists the three new packages.
- **The old home:** a last commit on argparse's `main` (`fb64e22`) says
  where it went; the checkout is set aside as
  `vendor/geng-language/argparse.folded`. `push.sh` no longer reaches it:
  its two commits were pushed by hand, and the repository moved by Gilbert
  (2026-12-17) to `github.com/gilramir/geng-argparse`, kept as a backup and
  out of the organization; the checkout's `origin` names it there.
- **Documents:** the release notes list argparse in the standard library
  and not among the packages released with it; the site's status page lists
  it, and `reference/tooling.md`'s example manifest names geng-diff.

**The gates** (every one but `fmt-fuzz`, all in parallel under `devbox run`,
8939 s): 17 of 20 pass, among them `suites` 53/53 with argparse at 151 from
`std/`, `docs` 58, `cache` 267 and `optimize`. The three failures are not
this change, and each passes on its own:
- `run`: `accept/string-promoted` timed out on `geng-c-gc` under the load;
  alone it passes.
- `scaling`: `source/declarations` `SHAPE=chain` `native-make` at 64000
  timed out; the probe alone judges its 14 counts with no failure, 104 s.
- `simulation`: the recording of `hello-native` differs because the script
  ran inside the devbox, whose RPATH the binary takes (§RL22.7);
  `record.sh` outside it makes the recording again byte for byte, twice.

**puritty** (`harness/units.py`, every suite on node, Linux and Windows on
beelink1, with its fmt and checks steps): its nine manifests built against
`std/argparse-os`; 18 of 21 runs pass as recorded, and the app suite passes
1017 on all three where 1011 was recorded, the six being §35's OSC 52 case
under tmux -CC on each tmux, which puritty's `0509062` added without moving
the count. The count moves in puritty's commit for this step.

### RL22.23 · Step 3: `geng`'s command line on argparse (2026-12-16, on gmktec7)

`Terminal.Parser` and `Main` take `Argparse.Parser` in place of
`Cli.Parser`, as §RL22.21 measured: 19 toggles and 39 value flags become
`LongOnly`, 18 value parsers take a `label`, each positional has a line of
help, and `run` and `profile` take `oneArgThenRest`. `Main` renders the
help, flag and argument reports through argparse's printer, at 80 columns,
without colour when colour is off; `Cli.PrettyPrinter` and `Cli.Report`
stay for everything else. `compiler/cli/Cli/Parser.geng` and its tests are
deleted. The install, uninstall and diff help name geng-diff where they
named argparse, which is no longer a package one installs; install's text
says `import UnifiedDiff`.

**What a user sees change,** on the built `geng`:
- `geng make --help` and every command with positionals: an **Arguments**
  section, each argument with its line, and a usage of `[<module-name>...]`
  where it was `module-names`.
- `geng package install --help`: `geng package install [<package>]`, the
  prefix kept (step 1's fix), the argument optional (`optionalArg`, where
  the port first had a `oneOfArgs` that printed `<one-of>`).
- `geng package diff --help`: `[<version> | <version> <version> | <package>
  <version> <version>]` where `Cli.Parser` printed `<one-of>`. argparse's
  `oneOfArgs` now joins its branches' usages with `|`, in brackets when a
  branch takes no arguments and in parentheses when more than one takes
  some; three tests.
- `geng run Main -v` is refused, "I don't recognize this flag", status 1,
  with the hint that an argument for the program goes after `--`; `geng run
  Main -- --loud World` gives the program its flags (§RL22.21's answer 1).
  `geng run Main -- -h` and `-- --help` are the program's (Dgmk72): argparse
  had no test for that, so two move in from the deleted Cli tests.
- `geng make Main -v` and `-o x`, which `Cli.Parser` took as module names,
  are refused as unknown flags.

**Counts:** the `cli` suite is 24, `Cli.PrettyPrinter`'s, where it was 80;
the parser checks it held are argparse's suite's, now 156 (151, three for
`oneOfArgs`' usage, two for `-h` and `--help` after `--`). Its one check of
a parser `geng` does not use, `grenFileParser` refusing a `.gren` file
(MF10), goes with it.

**The gates** (every one but `fmt-fuzz`, in parallel under `devbox run`,
8910 s): 16 of 20 pass, `run` among them with no failure, `docs` 58 with
`geng help`'s pages, and `suites` 53/53. The four that failed pass on their
own:
- `fmt`: it lists sources with `git ls-files`, and `Cli/Parser.geng`'s
  deletion was not yet staged; staged, the gate passes.
- `browser`: `navigation-no-links` on WebKit, once; alone it passes.
- `simulation`: `hello-native`'s recording took the devbox's RPATH, as at
  step 2, and "each way a run ends" ran out of its budget under the load
  (665 runs within 5 departures, then seeds, where it wants every path's
  729). `check.sh` outside the devbox with nothing else running: 73 pass.
- `scaling`: the same `declarations` `native-make` timeout at 64000 as at
  step 2; alone, 14 counts judged, no failure.

**Correction to §RL22.22:** it said the argparse tests' and examples' locks
were gone; the step 2 commit has them, holding no package, as every
standard test program's lock does. The text is corrected there.

### RL22.24 · A BEAM runner for argparse (Dgmk98; 2026-12-17, on gmktec7)

§RL22.21's answer 4 put a BEAM runner in the register; Gilbert asked for it
now, with what it needs from the `beam` package first: whether each stream
is a terminal, and how wide.

**Measured, OTP 27.3 under escript** (the program `geng make` builds for the
`beam` target):
- `io:getopts(standard_io)` has `stdout` and `stderr` (and `stdin`), each
  `true` exactly when that stream is a terminal: with both on a terminal,
  with standard output piped, and with standard error sent to a file.
- `io:columns/1` and `io:rows/1` give the size of a sized terminal, under
  the escript and under `erl -noshell` and `-noinput` alike (100 by 30 from
  a pseudo-terminal sized so), and `{error, enotsup}` from a terminal nobody
  sized, which is what `os` reports as 0 by 0. A first probe run under
  `script` without `stty cols` read as though escript could never answer
  the width; it was the unsized terminal.
- Neither way round costs a process: `shell:start_interactive({noshell,
  cooked})`, tried for the width, crashed `user_drv` on a terminal and
  printed OTP's banner elsewhere, and `stty` from `os:cmd` has no
  controlling terminal to ask, since the port's child is in a session of
  its own.

**Dgmk98 · The `beam` package says whether standard output and standard
error are terminals, and their size, as `Os.Env` does:**
`Beam.standardOutputTerminal` and `Beam.standardErrorTerminal`, each a
`Task x (Maybe { columns : Int, rows : Int })`, `Nothing` for a pipe or a
file and 0 by 0 for a terminal with no size. The externs in `geng_beam.erl`
answer `Os.Env`'s code (-1, or columns × 65536 + rows) and are
`-geng_direct`. **`argparse-beam`** is the fourth argparse package and the
third runner: `argparse-os`'s `Argparse.Program` with `Beam` where that has
`Os.Env`, the same entry points, `Failure`s and exit codes, colouring and
wrapping each stream by its own answer. Its `runWithContext` examples read
an environment variable where `os`'s acquire a file permission: the BEAM has
no permissions to mint.

**Tests:**
- `corpus/interop/platform-terminal`: both answers `Nothing` when the
  streams are pipes, from the escript and from `erl -s geng_main main`.
- `harness/beam.py`'s new terminal check, in the `beam` gate: the same
  program on a pseudo-terminal of 100 by 30 (both streams, then each with
  the other a pipe) and on one never sized (0 by 0); then
  `std/argparse/examples/beam-no-subcommand`, `no-subcommand` on the BEAM:
  help coloured and wrapped to a 30-column terminal, plain with `NO_COLOR`
  or through a pipe, an unknown flag's report coloured only when standard
  error is the terminal, a `Failure`'s message and status 3, and a
  command's own output. Twelve checks; with the extern answering -1 always,
  seven fail.
- The `argparse` suite builds the example, as it does the others.

**What moves:** the standard list is 24, so
`corpus/reject/bare-name-not-standard` is recorded again and
`Help.Standard` generated again; `corpus/doc`'s cases do not move, their
projects being node's. The release notes and the site's status page say
there is a runner for the BEAM. The register's entry is closed.

**The gates** (every one but `fmt-fuzz`, in parallel under `devbox run`,
8324 s): 16 of 20 pass, `beam` among them with its 35 interop cases and the
twelve terminal checks, and `docs` 59. The four that did not:
- `suites`: `argparse` failed building the BEAM example, its prebuild
  wanting the specializer report a node build writes; a BEAM build writes
  none, so the check is skipped for one. Again with `scaling`, alone:
  53/53.
- `scaling`: skipped, `suites` having failed; after it, 1036 series, 1585
  counts judged, no failure.
- `run`: `accept/string-promoted` timed out on `geng-c-gc` under the load,
  as at step 2; alone, it passes.
- `simulation`: `hello-native`'s recording took the devbox's RPATH, and
  "each way a run ends" ran out of its budget under the load, as at steps 2
  and 3; `check.sh` outside the devbox, alone, passes every check.

### RL22.25 · Third-party notices (Dgmk99; 2026-12-17, on gmktec7)

Gilbert asked whether everything Geng is built from is credited: "I want to be
sure they get credit for their work; Geng is merely building on top of what
they have already done." It was not, all of it.

**What was there:** the root `LICENSE` and `compiler/LICENSE` name Evan
Czaplicki and the Gren contributors, and so does each package that came from
Gren; `std/test`'s names the elm-test contributors, and `argparse`'s the Gren
contributors whose `Cli` library it began as. Boehm's licence sat beside its
source in `internal/c-backend/boehm/`.

**What was missing:**
- three works ported into `core`, with no notice anywhere: Ryu
  (`String.Ryu`, transcribed from Ulf Adams's `d2s.c` and `f2s.c`, Apache-2.0
  or BSL-1.0), fdlibm 5.3 (`Math.Fdlibm` and `Basics`' `pow`, Sun's notice),
  and the Unicode Character Database 17.0.0 (`Unicode.Tables` and the two
  `Parse.Letters` tables, generated from it, Unicode License v3);
- eleven packages without a `LICENSE`: `argparse-node`, `argparse-os`,
  `argparse-beam`, `protobuf`, `simulation`, and `internal/`'s
  `beam-backend`, `c-backend`, `core-wire`, `own`, `refine` and `sat`;
- the backend's Haskell: `geng-backend` links GHC's runtime and 14 of its
  libraries and 32 Hackage packages (the closure of `exe:geng` in the build
  plan, 47 with `system-cxx-std-lib`, which has no code), and no install
  carried their licences, although each asks that a binary reproduce it;
- Boehm's notice did not reach an install, and a native program, which
  links the collector, carried nothing to say so.

**Dgmk99 · Geng keeps its notices as puritty does, and checks them.**
`THIRD-PARTY-NOTICES.md` says what comes from where, and `LICENSES/` holds
each licence as its project gives it: Boehm's, Ryu's Boost licence (Ryu lets
the user choose, and Boost asks only for its notice), fdlibm's two Sun
notices, the Unicode licence, GMP's LGPL-3.0 and GPL-3.0 (GMP is the system's,
loaded and not shipped, listed with glibc and libstdc++), and in
`LICENSES/haskell/` one file a Haskell package. Every licence is BSD or MIT
but those. `scripts/notices.py --update` writes the Haskell table and files
from the build plan: each package's licence from its Hackage tarball (cabal's
copy, or Hackage's for one GHC ships), and `rts`'s from GHC's repository at
`ghc-9.10.3-release`. Without `--update` it checks, with no network: every
`std/` and `internal/` package has a `LICENSE`; every licence file named is in
`LICENSES/` and every one there is named; the ported files the `paths` block
lists are in git; and the table is the plan's closure, package for package
and version for version.
- `core`'s `LICENSE`, which travels with it to `lib/geng/std/core/`, keeps
  the three ported works' notices after its own, and `String.Ryu`,
  `Math.Fdlibm`, `Basics`' `pow` section and `Unicode.Tables` (through
  `scripts/unicode-tables.py`) say where they came from.
- The new `LICENSE`s are `argparse`'s for its three runners and Gilbert's BSD
  3-Clause, `format`'s, for the eight written for Geng.
- `release/src-tarball.py` takes `THIRD-PARTY-NOTICES.md` and `LICENSES/`
  and refuses to make a tarball when the check fails; `build.sh install`
  copies both into `lib/geng/`, and `build.sh check` fails an install
  without them.
- A native program carries Boehm, whose licence asks that its notices be
  kept on every copy: the release notes and the site's platforms page say to
  give `lib/geng/LICENSES/Boehm-GC.txt` with a native program, and the
  register's per-target item has it. The release notes' thanks name the
  works.

**What moves:** `core`'s source text, so its fingerprint: the refine `core`
case proves it again and `compiler/core-proved` is recorded, and the five
backend recordings of the simulation gate are made again (their commands
carry `core`'s sources, their stages its Core). A mock install's
`build.sh install` and `check` pass, the notices among them (52 licence
files).

**The gates** (every one but `fmt-fuzz`, in parallel under `devbox run`,
8164 s): 16 of 20 pass, `suites` 53/53, `browser` 280, `docs` 59, `cache`
267. The four that did not:
- `fmt`: `std/argparse-beam/src/Argparse/Program.geng`, committed at
  §RL22.24 while it was not yet tracked, so the gate did not list it, had its
  `import Beam` out of order. Formatted (nothing else moves), the gate
  passes.
- `run`: `accept/string-promoted` timed out on `geng-c-gc` under the load,
  as at §RL22.24; alone, it passes.
- `simulation`: `hello-native`'s recording took the devbox's RPATH, and
  "each way a run ends" ran out of its budget under the load, as at
  §RL22.24; `check.sh` outside the devbox, alone, passes all 73 checks.
- `scaling`: `source/declarations` timed out at 64000 on `native-make`, one
  failure of 1585 counts judged; the probe alone, 14 counts judged, no
  failure.

### RL22.26 · The front end bootstrapped without a seed (Dgmk100; 2026-12-17, on gmktec7)

Gilbert cloned a fresh checkout on nene and asked how its first `app` comes
about. It did not: `build_front_end.sh` builds `app` with the `app` it
already has, refused a checkout with none ("no ./app to bootstrap from"),
and its comment's advice, stock Gren against a `core` from before classes,
had been dead since `core` declared classes (D134). The source tarball
carried a seed, `compiler/app`, which `release/src-tarball.py` held to the
sources by having it rebuild itself. Gilbert: "i rather don't like
depending on a seed app".

**What a first build needs.** The backend does the compiling; the front
end's part in a `make` is one JSON command on the backend's standard input:
the project's outline, every source as text, and each dependency's outline
and sources. For `compiler/` that means reading `geng.toml` (a small TOML),
following `[sources]` paths and the standard library, adding the standard
packages a module imports (`Terminal.StandardLibrary`), and writing the
outlines as the front end does. It needs no type checking and no parsing of
Geng beyond a module's `import` lines, and the backend's `GENG_BOOTSTRAP`
already takes a first build as unchecked (Dnene64).

**Dgmk100 · `compiler/bootstrap.js` makes the first front end, and nothing
prebuilt is kept or shipped.** A Node script of 355 lines, with no
dependencies: the TOML subset the manifests are written in, the runtimes'
platforms and targets as `Compiler.Runtime` has them, the source walk, the
import scan, the standard index and the outlines. `node bootstrap.js OUT`
runs the backend as `GENG_BOOTSTRAP`'s build; `--command` prints the
command instead. It knows one project, `compiler/`, built for node, and
refuses a manifest it cannot read rather than guessing. `build_front_end.sh`
uses it when there is no `app`, and then, as before, has the new bundle
build itself with every check and agree byte for byte before keeping it.

**Held to the front end.** `bootstrap.js` is a second reader of what the
front end reads, so it can drift. `harness/bootstrap.py` runs
`bootstrap.js --command` and `app make Main` on the same tree, catching the
front end's command with a `GENG_BIN` that keeps a copy of its standard
input, and compares the two value for value but for the output path. The
`resolve` gate runs it after its cases (an unfiltered run), and says so on
its last line. With the `.js` sources left out of the walk on purpose, it
fails and names each `Ext` module only the front end sent. Two things the
catcher had to learn: a pipeline `tee | geng` deadlocks, since the shell
waits on `tee`, `tee` on a standard input the front end holds open for the
`go` of a build held at the refinement cut (`Main.talkHeld`), and the front
end waits on the shell; so the catcher `exec`s the backend and leaves `tee`
behind a FIFO, reading the original standard input through fd 3, since a
background job's standard input is `/dev/null`. And the command is only the
first line: `go` follows it.

**The backend's escapes.** Replaying a captured command re-encoded by
Python's `json.dumps` had the backend refuse `compiler-common`'s
`Compiler.License` for its en dash: `Json.String.fromSnippetUnescaped`
turned `\t`, `\r`, `\n`, `\"` and `\\` into their characters and kept
`\uXXXX`, `\b`, `\f` and `\/` as written, so the parser read the escape. It
is the stock compiler's (`docs/upstream/compiler-json-escapes-in-sources.md`,
filed by Gilbert as compiler#407), and Geng had it too: the front end, like `JSON.stringify`,
writes a control character as `\u0007`, so a string literal holding a raw
BEL was refused as a bad escape. `bootstrap.js` writes with
`JSON.stringify`, so it would meet the same. The decoder now reads every
JSON escape: `\b`, `\f`, `\/`, and `\uXXXX` as its code point in UTF-8, a
surrogate pair as one code point and a surrogate alone as U+FFFD.

**Tests:**
- `compiler/tests/Json/DecodeSpec.hs`: seven cases of `stringUnescaped`, the
  five escapes it always read, `\b` `\f` `\/`, a control as `JSON.stringify`
  writes BEL, a letter outside ASCII in either case of hex, a pair, a
  surrogate alone, and the same text unescaped. The suite had not compiled
  since `Src.ClassMethod` became a 4-tuple: `Parse/ClassSpec.hs`'s pattern
  is fixed, and the suite is 570 examples, 0 failures.
- `corpus/accept/string-raw-controls`: raw BEL, form feed, backspace, U+001F
  and DEL in string literals, and the same escaped, read as their code
  points. It requires `raw-controls-in-strings`, a fork feature in
  `harness/run.py`, since stock refuses the source (BAD UNICODE ESCAPE at the
  BEL). The 22 fork targets pass; the front end sends the BEL as `\u0007`,
  which the backend before the fix kept as six characters.
- `std/format`'s fixture `PatternsAndLiterals/RawControlCharacters`: the
  same controls written raw in strings, a char and a multi-line string come
  back raw from `geng fmt` (D602 leaves a literal as written), and the output
  is a fixed point. With a `\u{0007}` put in the expected file for the raw
  BEL, the suite fails; `suites` holds `format` at 406.
- `harness/bootstrap.py`, in the `resolve` gate: 30 cases and the commands
  equal, 73 s; the check alone takes 11 s.

**End to end.** A copy of what git tracks under `compiler/`, `std/` and
`internal/`, with the built backend and no `app`: `build_front_end.sh` says
it is building the first one with `bootstrap.js`, compiles 82 modules
unchecked, has the result build itself, and keeps it, in 38 s. That `app` is
byte for byte the checkout's.

**The source tarball, as a user builds it.** `release/src-tarball.py` at
9260b0cbc assembles 2700 entries, `compiler/bootstrap.js` among them and no
`compiler/app`. `release/try.sh noble` builds it with no network: the
backend, then `build_front_end.sh` saying there is no `./app` and building
the first with `bootstrap.js` (82 modules), then the front end building
itself and agreeing byte for byte; the install's checks pass (the notices'
52 licences, `geng help`, node, `examples/hello` with clang, native with
clang 18.1.3 and gcc 13), build 396 s and install and check 30 s. Its `app`
is byte for byte the checkout's.

**What moves:**
- `release/src-tarball.py` no longer carries `compiler/app`: `check_seed` and
  `--skip-seed-check` are gone, and the tarball takes `bootstrap.js` with
  what git holds. `release/tree/build.sh` says the front end built itself and
  agrees with its first build, `release/tree/README.md`'s "How the front end
  is built" says how the first is made, `release/try.sh` keeps only `app`,
  and `release/release.sh` no longer speaks of a seed.
- `build_front_end.sh`'s header says how the first build is made; the
  stock-Gren advice is gone.
- The register's pinned-bootstrap item notes that the JavaScript front end's
  first build needs no earlier `app` now; a compiler written in Geng alone
  still needs a first stage, which is that item.

**The gates** (every one but `fmt-fuzz`, in parallel under `devbox run`,
9021 s): 15 of 20 pass, `suites` 53/53, `browser` 280, `docs` 59, `cache`
268, `resolve` 30 cases with `bootstrap.js`'s command the front end's. The
formatter fixture and `format`'s count of 406 came after the run started;
the suite alone passes at 406. The five that did not:
- `core-golden` and `fmt`: `accept/string-raw-controls` had no Core golden
  yet. Recorded, the two gates pass together (1862 s). A filtered
  `core-golden.py --update` rewrites the top `deps.sha256` with only the
  filtered case's modules; that file was restored from git. Since then a
  filtered run checks and updates only its slice of the three deps
  manifests: a filtered check had failed all three, held whole or crediting
  every case with every module. Filtered, the new case's slice passes, a
  digest changed by hand in `deps.sha256` and `passed/deps.sha256` fails, an
  update leaves the files as they were; the whole gate passes (906 s).
- `run`: `accept/string-promoted` timed out on `geng-c-gc` under the load,
  as at §RL22.24 and §RL22.25; alone, it passes.
- `simulation`: `hello-native`'s recording and "each way a run ends", as at
  §RL22.25; `check.sh` outside the devbox, alone, passes all 73 checks.
- `scaling`: `source/declarations` at 64000 on `native-make` and
  `source/records` (update) at 4000 on `native-bin` timed out, two of 1585
  counts judged; the probes alone, 14 and 18 counts judged, no failure.

### RL22.27 · `compiler-common` is `compiler` (2026-12-17, on gmktec7)

Gilbert asked whether the split standard packages could be one package each:
`argparse` and its three runners, `test` and its three, and `compiler-common`
with `compiler-node`. The split comes from K3: a manifest has one `runtime`,
and the runners use their platform (the process, files), so they cannot sit
in a `runtime = "any"` package, while the portable halves must stay `any`
(`std/format` parses with `compiler-common` natively and on the BEAM).
Merging them needs D519's per-runtime source directories extended to
packages, which Dnene110 already waits on for the test runners; both are
left for D519 (0.2), if at all.

The name is the one thing that can change now. `compiler-common` is the
Gren-era name for "the half of the compiler that is not node's", and alone
it reads as a leftover. It is renamed **`compiler`**: `std/compiler-common`
is `std/compiler`, its manifest says `name = "compiler"`, and `compiler-node`
keeps its name. Standard packages are listed nowhere (§RL14.4), so no
manifest changes.

**What moves:** every live reference (the harness, the bench and release
scripts, `bootstrap.js`, comments in the compiler, `std/compiler`, `core`'s
tests and `tools/coverage`, `THIRD-PARTY-NOTICES.md`, the 0.1.0 release
notes, `std/format`'s README and `CLAUDE.md`); the `geng doc` index golden
and `reject/bare-name-not-standard`'s list of standard packages; the site's
FAQ and status pages; and the standard library's documentation site,
regenerated, where `compiler/` replaces `compiler-common/` (it also picks up
4e7fed32a's example package, never published). **What stays:** `docs/`,
`DESIGN.md`, `SEED.md` and the dated bench and coverage records, which name
the package as it was; `gren-lang/compiler-common`, its issue numbers and
versions, which are upstream's; and `std/format`'s design documents and test
comments, which describe upstream's parser. `CLAUDE.md` maps the old name.

**The gates:** `docs` 59, `suites` 53/53, `fmt` and `core-golden` 266
items, `resolve` 30 cases with `bootstrap.js`'s command the front end's
(under `devbox run`; outside it the system's node 18 cannot run the
front end, which needs `String.prototype.isWellFormed`).
`reject/bare-name-not-standard` passes on every target, its wording checked on
`geng-hs`. `scripts/notices.py`: 0 problems.

**The summary follows the name.** "Common functionality of the Geng
compiler" said what `compiler-common` was beside `compiler-node`; it is now
"The Geng compiler's parser, syntax tree, names and versions, on any
platform" (76 characters), as `argparse`'s says "on any platform". The
`geng doc` index golden and `Help.Standard` follow; `docs` 59.

### RL22.28 · The backend's Hackage index is pinned (Dnene171; 2026-12-17, on nene)

Gilbert asked for a one-off test of the release from outside: a source
tarball, the toolchain built from it, and puritty, ohnotype and the Story
Point Saloon cloned from GitHub, built and tested with it. The tarball could
not be made on nene. `release/src-tarball.py` runs `scripts/notices.py`
first, and on nene the check found eight problems. These were four packages at
versions other than the table's: `directory` 1.3.11.1, `file-io` 0.2.1,
`scientific` 0.3.10.0 and `text` 2.1.5, where the table, written from
gmktec7's plan (§RL22.25), has 1.3.11.0, 0.2.0, 0.3.8.1 and 2.1.4.

**Why:** nothing pinned what cabal resolves. `compiler/` had no
`cabal.project`, so the backend's plan was the newest that `gren.cabal`'s
bounds allow in whichever Hackage index the machine last fetched. nene's
was fetched after those four releases (2026-09-27 to 2026-12-14),
gmktec7's before. The two machines built backends from different code, and
a tarball's `hackage/` would have depended on the machine that made it.

**Dnene171 · `compiler/cabal.project` pins the Hackage index.** It says
`index-state: hackage.haskell.org 2026-09-01T00:00:00Z`, a time between
`directory` 1.3.11.0 (2026-05-27), the newest package the table holds, and
`scientific` 0.3.9.0 (2026-09-27), the first upload it does not hold. At that
state cabal resolves on nene exactly the plan the table lists, so the
notices and gmktec7's tested backend stay as they are, and `notices.py`
reports 0 problems. A machine whose index is newer resolves the same plan;
one whose index is older needs `cabal update` first. The tarball's
`build.sh` writes its own `cabal.project` from `hackage/constraints` and
does not read this one. Moving the backend to newer packages means moving
the index-state, then `scripts/notices.py --update`, in one commit.

**Measured with the pin:** the backend builds (`scientific` 0.3.8.1 is
the one package rebuilt; the plan's test suite also moves back, to `hspec`
2.11.17 and `tasty` 1.5.4), and its own tests pass, 570 examples.
`release/src-tarball.py` makes the tarball with its notices check: 10.4 MB,
43 Hackage packages, 14 of them revised. From it, `build.sh` builds the
toolchain (the front end agrees with its first build byte for byte), and
`install` and `check` pass: the notices (52 licences), `geng help`, node,
hello with clang, and native with clang 21.1.8 and gcc 15.3.0.

**The one-off test itself**, run before the pin with the notices check
stepped around: the tarball's toolchain, and fresh clones from GitHub with
their `[sources]` paths into geng-lang's `vendor/` removed, so that explore
and geng-i18next came from GitHub at their `v0.1.0` tags:
- the Story Point Saloon: `bin/test` 57, `bin/check --end-to-end` (the
  locales, the web and server builds, 21 end-to-end checks);
- ohnotype: `make test` 207, `make site`, `make checks` (0 new, 0 gone),
  `make browser-test` (18 rounds, no errors);
- puritty: `harness/units.py --no-windows`, 12 of 12 runs at their counts
  (vt 269, tmux 171, app 1019 on node and Linux, and the ssh suites);
  `app/build.sh` (93 modules); `scripts/checks.sh` (0 new, 0 gone).

It found two things in the projects, both fixed in them with this commit:
their `geng.toml`s still named geng-lang's `vendor/` (now gone: each
`geng.lock` names the tag's commit), and in a fresh puritty clone the unit
gate's checks failed with no message, since `scripts/checks.sh` compiles
against the xcb-imdkit that `app/build.sh` builds (puritty's README, the
script and `harness/units.py` now say to build first, and the script says
so when it has not been).


### RL22.29 · `validate`, `bump` and `diff` find a package as `install` does (Dnene172; 2026-12-18, on nene)

Gilbert published a package from the binary tarball on another machine: a
Bitbucket server reached over ssh, with an `insteadOf` rule in `~/.gitconfig`,
the package in a directory of its repository (`<host>/<group>/<repo>/<dir>`).
`geng package install` found it, and `geng package validate` could not. The
agent that did the work reported what it ran into.

**Why `validate` failed:** D300 (`m1b-manifest.md` §MF4.8) kept `validate`,
`bump` and `diff` on GitHub's shape "until a package is published from
elsewhere": they asked `https://<identifier>.git` alone, read only `v1.2.0`
tags, ran `git` in whatever directory the command started in, and cloned the
previous version into a directory of their own. A package in a directory has
no repository at `<identifier>.git`, so the listing failed, and its report,
`NoSuchRepo`, named neither the URL nor git's message. `geng run --package`
fetched the same way.

**Dnene172 · the package commands find a package's own repository as a
dependency's is found.** `Git.published` asks what `install` asks, in the same
environment and with the same `[sources]` (the project's, its workspace's and
the user's `config.toml`): the root from a `[sources]` entry, a `.git`
element or a well-known host, or else a probe, `https://` and then `ssh://`
for each prefix; its versions are the tags for the package's directory,
`dir/v1.2.0`. A version is checked out into the package cache as a
dependency's is, by `Git.checkoutPublished`, and resolved without writing a
lock there (`PackageInstall.resolve`, since a checkout is checked before every
use). `geng run --package` builds in its own clone of the checkout, under
`run/` beside `packages/` (`Git.workingCopy`), since a build writes its lock,
`.geng/` and program beside the manifest. The GitHub-only functions are gone,
and with them `NoSuchRepo` and `NoSuchRepoOrVersion`: a repository no server
answers for is `NoRepository`, which lists each URL with git's first line.

**`validate` in a directory.** The local tag is the package's directory in
its working copy (`git rev-parse --show-prefix`) and the version,
`dir/v1.2.0`, and "no changes since the tag" looks at that directory alone,
since another directory is another package. Online, the directory has to be
the one the identifier names below the repository's root, or the version is
refused (`PACKAGE IN ANOTHER DIRECTORY`): that is where an installer looks.

**`validate` says what it asks.** Before it lists the tags it says so, with
the URLs it will try in order; `--offline` asks nothing and says which checks
it skips (that the version is new, that a first version is 0.1.0 or 1.0.0, and
that the number matches the API's change). The rest is checked either way.

**A first version's ownership was never checked.** With no previous version,
the binary's first run stops for the ownership checker alone and stages it
under `own/`, which `Terminal.Refine.compareVersions` did not look at: it
found nothing staged, made no second run, and so refused no violation and
printed no verdict. A package's first `validate` that passed said nothing at
all. Now a stage under `own/` alone is checked as `new/` is, and the second
run is the command.

**Where packages come from is a page now.** `geng help packages` says what
the code does, from the report's list of what nothing said: the probe and its
cost, `.git` in a name, tags for a package in a directory, all four
`[sources]` forms, `~/.config/geng/config.toml`, the environment git runs in
and that `~/.gitconfig` and `~/.ssh/config` apply, and the ssh port. `geng
help language` and `geng package install --help` point to it, and the
package commands' examples name a placeholder, `github.com/someone/textdiff`,
not a real package.

**A range from Gren.** `INCOMPATIBLE COMPILER`, for a project whose `geng`
range begins above this compiler, says what `geng init` writes; and for a
range in 0.6 it says that Geng's versions began again at 0.1.0 after Gren's
0.6, so the range is older, not newer (`corpus/resolve/compiler-range-from-gren`).

**Measured:** `corpus/resolve/validate-subdirectory`, a package
`git.test/acme/verific/verific` in `verific/` of its repository, reached only
through a `[sources]` rewrite in the user's `config.toml`: `validate` probes
`acme`, answers at `acme/verific`, clones it once and passes; `diff` reports
the new function as MINOR from the cached checkout, with no clone;
`--offline` runs no git command and ends with its verdict; a change since the
tag is `LOCAL CHANGES`. `harness/resolve.py` makes a case's `app/` a
repository of its own with `"app-git"` (before, `validate-first-version`'s
local tag was looked for in the geng-lang checkout).

The gates this moves, on the final build:
- `resolve` passes 32 cases, `compiler-range-from-gren` being the new one.
- `own` (35) and `refine` (137) pass. Their `insteadOf` is now the prefix
  `https://example.com/refined`, which the URLs the probe asks begin with.
  Their 18 recorded `validate` outputs gained the lines that say what is
  asked, and nothing else changed in them.
- `docs` passes 59. `help-list` and `help-missing` list the new page;
  `outside-not-found` has Dnene173's sentence.

### RL22.30 · A package on gitlab.com, published and installed (Dnene174; 2026-12-18, on nene)

**Where it came from.** After §RL22.29, Gilbert made an empty repository on
gitlab.com, `gilramir/geng-gitlab-test`, to check that Geng works with a host
it knows nothing about. Everything was done as a user would, with the
toolchain from this tree, an empty package cache, and no `[sources]`,
`insteadOf` or `config.toml` unless named.

**What was done, and worked:**
- `geng init --package` in a clone, the name filled in, `Greeting` written.
  `validate` asked gitlab.com (four URLs, 1.4 s), wanted a longer README,
  then the tag `v0.1.0`, then passed. Tag and branch pushed over ssh.
- In a new application, `geng package install gitlab.com/gilramir/geng-gitlab-test`
  (3.4 s), a build, and the program printed `Greeting.hello`'s line. A
  rebuild ran git twice, both local checks of the cached checkout.
  `geng doc Greeting.hello` named the package.
- 0.2.0 added `goodbye`: `diff 0.1.0` said MINOR, `bump` chose 0.2.0,
  `validate` passed, and it was tagged and pushed. The application's
  `outdated` listed 0.2.0, `diff` of the two published versions from outside
  the package said MINOR, and the range moved by hand built 0.2.0.
- A second package in the directory `extras/` of the same repository, with
  the first as a dependency: `validate` asked for the tag `extras/v0.1.0`,
  and after it passed. Installed beside the first, both are locked at the
  one repository, and the program used both.
- ssh alone, through the `insteadOf` rule Go users write
  (`git@gitlab.com:` for `https://gitlab.com/`): the build and `validate`
  went over ssh only, as a logging `GIT_SSH_COMMAND` showed. Each prefix
  probed costs two ssh connections then, since both URLs Geng tries become
  ssh. Through `"gitlab.com/" = "ssh://git@gitlab.com/"` in `config.toml`
  instead, one each: four connections for the cold build of both packages.
- `gitlab.com` stays out of the well-known hosts: a group can hold subgroups,
  so its repositories are not always three elements deep. GitLab answers a
  prefix that is not a repository with a 403 over https in 0.2 s and an
  error over ssh in 0.6 s, so probing costs about a second.

**Two bugs found, fixed (Dnene174):**
- **`yes | geng package bump` failed after changing the version**, exit 1
  and "Something went wrong when communicating with compiler backend:
  Cancelled: Error: write EPIPE"; `diff` the same. The front end copies its
  standard input to the backend's (D109), and the backend exits without
  reading it; a pipe that keeps writing made the copy fail with EPIPE before
  the race with the backend's exit ended, and the failure won. A failed copy
  now ends the copy and nothing else: the backend's exit status is the
  answer. `harness/resolve.py` steps take `"input": "yes"`, and
  `validate-subdirectory`'s `diff` runs with it.
- **A refusal from gitlab.com read `remote:` and nothing else.** The report
  gives each URL the first line git wrote, and GitLab frames its one
  sentence ("ERROR: The project you were looking for could not be found or
  you don't have permission to view it.") in empty `remote:` lines and rules
  of `=`. Lines that say nothing are passed over now. `harness/resolve.py`
  replays a server's recorded answer to a URL (`"git-answers"`), and
  `corpus/resolve/gitlab-refusal` holds what gitlab.com said, byte for byte
  but for the names.

Both cases fail with their fix taken out, and pass with it. The gates the
change reaches pass: `resolve` 33 cases, `docs` 59, `own` 35, `refine` 137.

**Smaller things.** SHORT README now says a README has at least 300 bytes:
twice it was not clear how long was long enough. `geng help packages`, and
the site's page, say why gitlab.com is asked rather than known.

**Left as they are, for Gilbert:**
- `geng init --package` writes the name `example.com/example/package`. In a
  clone it could take the name from the `origin` remote.
- `geng package install` of a dependency already present says to edit the
  range by hand. An upgrade command, or `install` taking a new major range,
  would save that.
- Over https, GitLab answers a repository that does not exist by asking for
  a password, so that row of the report reads "could not read Username …
  terminal prompts disabled". It is git's line and GitLab's way of not saying
  whether a private repository exists.

### RL22.31 · `init` names a package from its clone, and `geng package upgrade` (Dnene175; 2026-12-18, on nene)

**Where it came from.** Two of the three things §RL22.30 left for Gilbert;
he agreed with the suggestions. The third, GitLab asking for a password over
https for a repository that does not exist, stays: it is git's line and
GitLab's choice.

**Dnene175 · A new package is named where `install` will find it, and
`upgrade` moves dependencies to their newest releases.**

- **`geng init --package` in a clone** takes the name from the `origin`
  remote's URL as configured (`git config --get remote.origin.url`, before an
  `insteadOf` rewrites it) and the directory it is run in: `extras/` of a
  clone of `git@gitlab.com:you/tools.git` is `gitlab.com/you/tools/extras`.
  `Git.nameFromUrl` reads `https://`, `http://`, `ssh://`, `git://`,
  `git+ssh://` and the scp form, drops a user, a port and `.git`, and
  lower-cases the host. Outside a clone, with no `origin`, or with a URL that
  is no name (a local path, `file://`), the name is the placeholder as
  before, and `init` now says it is one and what to write. Measured on
  gitlab.com and seven URL forms:

| `origin` | name |
|---|---|
| `git@gitlab.com:gilramir/geng-gitlab-test.git`, in `more/deeper` | `gitlab.com/gilramir/geng-gitlab-test/more/deeper` |
| `https://gitlab.com/gilramir/geng-gitlab-test.git` | `gitlab.com/gilramir/geng-gitlab-test` |
| `ssh://git@bitbucket.example.com:7999/proj/tools.git` | `bitbucket.example.com/proj/tools` |
| `https://user@Git.Example.COM/scm/proj/repo/` | `git.example.com/scm/proj/repo` |
| `git://codeberg.org/someone/toml` | `codeberg.org/someone/toml` |
| `git+ssh://git@sr.ht/~you/thing` | the placeholder: `~` is not in a name (D306) |
| `/home/…/repo.git`, `file:///srv/repo.git` | the placeholder |

- **`geng package upgrade [NAME]`** gives each direct dependency whose newest
  release is past its range's lower bound the range from that release up to
  the next breaking one, as `install` gives a new one, after showing the
  plan; a move to a new major version (or minor, below 1.0.0) is marked as
  breaking, with `geng package diff` named. It edits `geng.toml`'s text,
  keeping comments, and writes the lock. A dependency from a `path` or a
  `{ git, rev }` has no releases and is left. The newest releases are found
  from the names, as `install` finds a new one, not from a resolution: on
  gitlab.com, an application at `geng-gitlab-test` 0.1.0 with `extras` 0.1.0,
  which asks for 0.2.0, did not resolve, so `outdated` could not say
  anything, and `upgrade` moved it to 0.2.0 and it built. At a terminal
  (under `script`), "n" left `geng.toml` and the lock as they were.
  `install` of a dependency already there, and `outdated`, now name it.

**The gate.** `corpus/resolve/package-upgrade` (a name that is not a
dependency; one named; every one, with a comment kept; nothing left) and
`init-package-name` (an scp remote, at the root and in a directory), for
which `harness/resolve.py` gained `"app-remote"`. `package-commands`'
`install-again.txt` and `outdated.txt` were re-recorded with the new
sentences. `geng help packages`, and the site's page, have a section on
installing and upgrading, and say how `init` names a package. `resolve`
passes 35 cases and `docs` 59, `help-list` and `help-missing` re-recorded
for the page's new first sentence; `own` and `refine` were not run again,
since `validate`, `bump` and `diff` did not change.

**For Gilbert: sr.ht and `~`.** D312 lists `sr.ht` with the hosts whose
repositories are the first three elements, and D306 leaves `~` out of a name
("Go's module path rule without its `~`", for D296's escape). Every sr.ht
repository is `sr.ht/~user/name`, so no package there can be named, and the
entry in D312 is never used. Either `~` comes into names (and D296's escape
covers it), or sr.ht comes off the list; nothing was changed.

### RL22.32 · More well-known hosts, and `~` in a name (Dnene176; 2026-12-18, on nene)

**Where it came from.** §RL22.31 found the `sr.ht` entry of D312 unusable,
and Gilbert asked which hosts are known and why there is a list at all. The
list only saves the probe's requests on a first install: for a name on a
listed host, the repository is the first three elements, and nothing else
about the host is special (the same `https://` then `ssh://git@` URLs and the
same tags). Measured, the request it saves: `github.com/gilramir` 0.25 s over
https and 0.59 s over ssh, `bitbucket.org/atlassian` 0.22 s and 0.18 s,
`codeberg.org/forgejo` 0.60 s and 0.72 s. Go keeps a list for the same
reason (`cmd/go/internal/vcs/vcs.go`, `vcsPaths`), first made to tell its
version-control systems apart; for other hosts it reads a `go-import` meta
tag rather than probing, and most fetches go through `proxy.golang.org`.
Cargo has no such question: a git dependency is a whole URL. Gilbert kept
the list, to save the request, and asked for Go's hosts in it.

Go's other hosts, checked: `hub.jazz.net` no longer answers; `git.apache.org`
still serves git, but its repositories end in `.git`
(`git.apache.org/repos/asf/commons-lang.git`), which the `.git` rule already
finds with no request; `git.openstack.org` redirects to `opendev.org`, where a
repository is `opendev.org/namespace/name`; `chiselapp.com` is Fossil, and
`git ls-remote` gets a 403. `sr.ht` was wrong twice: SourceHut's git is on
`git.sr.ht`, and its owners are `~user`, which D306 kept out of names.

**Dnene176 · The well-known hosts are `github.com`, `bitbucket.org`,
`codeberg.org`, `gitea.com`, `opendev.org` and `git.sr.ht`, and a path
element may hold `~`.** That is Go's module path rule whole, as D306 had it
less the tilde. D296's escape gives `~` as `_t`, after `_`, so it stays
injective: `git.sr.ht/~acme/tools` is `git_dsr_dht`, `_tacme`, `tools`. The
host may not hold one. Changed together, since each keeps its own copy:
`Gren.Package` in the backend (`isElement`, the parser's characters,
`escapedSegments`), `Compiler.PackageName` (`isElement`, `escapePath`), the
BEAM backend's `escapeSegment`, and the BEAM runtime's `geng.erl`, whose
`escape` and `unescape` are in `runtime/geng.erl` and, the same text, in
`Runtime.geng`. The C backend escapes any character it has no rule for
(`_x126x`), and needed nothing.

**Measured.** `corpus/resolve/sourcehut-tilde`: an application depending on
`git.sr.ht/~acme/tools`, through a `[sources]` key with a `~` in it (git
daemon serves no `~` path), resolves with one `ls-remote` and one clone and
no probe, and builds. The same package in a `node`, a `beam` and an `os`
application, each run: all three print its label, and its code is in each
program under its escaped name, `$git_dsr_dht$_tacme$tools$$Tools$label` in
the JavaScript, the module `git_dsr_dht@_tacme@tools@Tools` in the escript,
and `g_git_osr_oht_s_x126xacme_stools__Tools__label` in the native binary.
A constant there was inlined into `Main` on the BEAM and checked nothing, so
the fixture's function is recursive. `geng:name/1` gives back
`git.sr.ht/~acme/tools Tools`, and `geng:module/2` the module. The backend's
`Gren.PackageSpec` and `std/compiler`'s `PackageName` tests take a `~` and
refuse one in a host. The gates it reaches pass: `resolve` 36 cases (the two
reports that list the hosts re-recorded, only that sentence changed),
`docs` 59, `beam`, the `compiler` suite at 552 where it was 549, and the
backend's `Gren.PackageSpec`. A name without a `~` escapes as before, so no
golden of any other gate moves.


### RL22.33 · The install ships `core-proved` (Dnene181; 2026-12-18, on nene)

**Found by measuring on NFS hosts** (`geng-doc.md` §DC28). A warm `geng make`
of a two-module application took 1.8 s from the rhel8 tarball's install, and
0.50 s from the tree, on the same machine with the same front end and the
same standard library. The backend alone made the difference: 3.35 s of CPU
on one core against 0.70 s, though both were built from one source with GHC
9.10.3, the same pinned Hackage versions and `-O2`. An unstripped build from
the same container profiled with `Core.Wire.Encode` and the binary encoding
of canonical ASTs, which the tree's never runs.

**The cause.** The backend reads `core-proved` beside itself, the
fingerprint of the `core` that `harness/refine.py` proved (review-2026-11-21
R16, `m4-refine-wrap.md` §WR94): a build whose `core` is not named there
stages `core-unproved`, and the front end checks `core`'s goals itself. The
record's comment says it "is shipped with the binary", and the source
tarball has it, but `build.sh install` copied only the backend, so every
build from every install proved `core` again.

**Dnene181.** `build.sh install` copies `compiler/core-proved` to
`lib/geng/bin/` beside the backend, and `build.sh check` fails when it is not
there or is not the tree's.

**Measured**, the same install with the record copied in by hand:

| | without | with |
|---|---|---|
| warm `geng make`, two-module application, nene | 1.85 s | 0.50 s |

On the NFS hosts of §DC28 the same build took 3.4 s (physical) and 5.7 s (a
VM). With a tarball that ships the record, `geng-nfs-measure.sh` there:

| warm `geng make` | before | after |
|---|---|---|
| nene, local disk | 1.8 s | 0.52 s |
| NFS, a physical host | 3.4 s | 1.00–1.05 s |
| NFS, a VM | 5.7 s | 1.41–1.58 s |

`geng doc` in the same application, which has a dependency and so asks the
binary (§DC28), did not move: 1.65–1.75 s and 1.98–2.13 s there, 0.8 s here.

### RL22.34 · The editor files and a changelog ship (Dnene183; 2026-12-19, on nene)

Gilbert, reading the 0.1.0 notes before the tag: they said there was no
editor support, though `tools/vim` (Vim and Neovim) and `tools/textmate` (a
TextMate grammar, which geng-lang.org highlights with) are in the tree; the
files should be in the binary tarball, where a user can find them; and the
release needs a `CHANGELOG.md`, though it says only that 0.1.0 is the first.

**Dnene183.**

- The source tarball takes `CHANGELOG.md`, `tools/vim` and `tools/textmate`.
- `build.sh install` copies the editor files to `PREFIX/share/geng/editors/`,
  where data files go under a prefix, so `/usr/local` is not given an
  `editors/` of its own, and `CHANGELOG.md` to `lib/geng/` beside `LICENSE`.
  `build.sh check` fails when any of them is not there.
- `tools/vim/README.md`'s install step links the install's directory, found
  from `geng` on `PATH`, rather than a checkout's; `tools/textmate/README.md`
  names where the grammar is.
- The notes list the editor files under the tools, and the known limit is
  now that there is no language server.

### RL22.35 · A missing git is reported as one (Dnene184; 2026-12-19, on nene)

**Found by the release gate.** `release.sh` on 53434a93b failed one check in
all three images: `geng package validate` in a package with no repository
expected `FAILED TO FETCH VERSIONS`, and said instead:

    -- NOT IN A GIT REPOSITORY ---------------------------------------------
    A package is published from a git repository, so I asked git where this
    one is in its repository, so I tried to execute:
        git rev-parse --show-prefix
    But it returned the following error message:
        Exit code: ENOENT

Since Dnene172 (§RL22.29) `validate` asks git where the package is before it
lists the tags, so the first git it runs is a different command. The images
have no git, by design, and the spawn's `ENOENT` was reported as a failure
of the command, under the title of what the command was for: a user
without git was told the package is not in a repository.

**Dnene184.** A git that cannot be started for `ENOENT` is `Git.NoGit`,
reported under its own title whatever command asked:

    -- GIT NOT FOUND --------------------------------------------------------
    A package is published from a git repository, so I asked git where this
    one is in its repository, but I could not find git on your PATH.

    Geng fetches packages, and reads a package's versions, with git. Install
    it from your system's packages, then run this again.

Where a resolver lists what it tried for an identifier, the attempt's
reason is `git is not on the PATH`. The release session's check is now
`geng package validate, no git`, expecting `GIT NOT FOUND`. With git on the
`PATH` and no repository, the report is still `NOT IN A GIT REPOSITORY`,
with git's own message.

**The same run's other failure** was a race in a test:
`corpus/accept/os-process-terminal` asks what is in a terminal's foreground
while `sh` runs `sleep` with job control, and polled until anything was.
The shell's child takes the foreground before it runs `sleep`, so on
`geng-c-gcc` it once answered `sh` (10 runs again: all passed). It now polls
until the foreground is not `sh`, so a program that does report the shell
still fails, at the last of its 40 tries.

## RL23 · 0.1.x: fixes on `0.1_fixes` — **decided, 2026-12-21, on gmktec7**

**Dgmk113** (Gilbert, 2026-12-21). The 0.1.x releases are made on the branch
`0.1_fixes`, which starts at `v0.1.0`: a fix that 0.1 needs is made there and
released from there, 0.1.1 first, before 0.2.0 and the `unicode` package.
The work toward 0.2.0 is on `main`. `main` carries 0.2.0's work
(Unicode 18.0.0, Dgmk108; `std/unicode`, Dgmk110 to Dgmk112), which a point
release may not (U3: a Unicode bump is a minor version). `0.1_fixes` is not
merged into `main` (Gilbert, 2026-12-21).

What is on the branch, in order:

1. **Dgmk109, a name past ASCII on JavaScript** (`unicode.md` U3). `main` made
   the fix in 9a6e683dd together with the Unicode 18.0.0 bump; the branch takes
   only the JS backend's four files, and the corpus case is rewritten with
   17.0's letters, run under an engine at 16.0 (`older-engine`).
2. **Dgmk114, a nested array literal is a table in C** (`m3-sweep.md` §SW46).
   `main` found the cost with `std/unicode` (Dgmk112) and registered it; the
   fix is made here, and `main` does not have it.
3. **Dnene197, the native remembered set's pinned objects** (`m3-remset.md`
   RS21), ported from nene.
4. **`erlc` warns about an update of an inlined literal.** Found on `main`'s
   `terminal` branch (`m4-terminal.md` §TU20.3 there), when puritty's `vt`
   was first built for the BEAM. `{ (plainEntry s) | mods = ctrl }` is,
   once Core's passes inline `plainEntry`, `(#{mods => 0, …})#{mods := 2}`
   in the Erlang. That is right, and `erlc` warns "expression updates a
   literal", which `suites.py` fails a BEAM build for. `run.py` did not, so
   no corpus case could show it. The emitter's preamble now turns that
   warning off too (`nowarn_update_literal`, in OTP 27 as in 28), and
   `run.py`'s `geng-beam` fails a build `erlc` warns about. The case
   `accept/record-update-of-an-inlined-literal` gave the two warnings with
   the compiler before the fix, under the branch's OTP 27.

   Failing a warned build found two more cases that warn, with and without
   `--optimize`, on this branch and on `main`.
   `accept/let-signature-beside-inferred` gives "this clause cannot match
   because a previous clause at line 14 always matches". String equality is
   emitted as a fast path, `when is_binary(A), is_binary(B) -> A =:= B`, and
   then a general clause. Once `erlc` has inlined `inner "s"` it knows both
   sides are binaries, so it calls the general clause dead.
   `accept/case-of-known-constructor-field` (§WR13's) gives that warning and
   "this clause cannot match because of different types/sizes". Both are
   right code that `erlc` sees through, as the literal update is. OTP 27 has
   no switch for them (`nowarn_nomatch` does not turn off the first).

   They are recorded rather than fixed here. A case's `case.json` lists the
   warnings it is known to give (`erlc-warnings`, `harness/README.md`), each
   without its line. `geng-beam` fails one not listed, and one listed that
   no longer comes. The lines `erlc` names in the second case, 42, 55 and 60
   of a 50-line file, are not Geng's. So which of its expressions warn, and
   whether §WR13's fix still holds there, is not yet known.

   Gates for this fix, on the branch: `run` on `geng-beam` (485 runs; the
   two cases failed until recorded, and pass now), `optimize` on
   `geng-beam` (315 runs, the same two), `beam`, and `suites` (52 of 53
   beside the other three gates; `core-integration`'s timed test took
   2616 ms against 2410, and passed alone, 23 of 23).
5. **An accessor whose field is a function crashed Core's lowering.**
   nene's work on the `compiler` branch found it, as `|> .gen` on a record
   whose `gen` is a function. Its report is in `open-items.md` there. The
   program typechecks, and then `geng make` stops with "an accessor is not
   a one-argument function", with 0.1.0 and on this branch. Core's arrows
   are n-ary and flatten a curried one. So `.f` at
   `{ f : Int -> Int } -> Int -> Int` has the type `TFun [record, Int] Int`,
   and `accessor` took only a `TFun` of one argument.

   It is now eta-expanded over the field's arguments, as `ctorValue` is over
   a constructor's: `\$r $0 … -> ($r.f) $0 …`. The read is typed as the
   field's own function and applied to the rest. `Core.Lint` takes that
   `EApp` as any call of a function value.

   `accept/accessor-of-a-function-field` covers:
   - the report's `apply = .f`;
   - a field of two arguments;
   - `|> .gen`;
   - `Array.map .f`, where the accessor's result is a function;
   - an extensible record.

   With 0.1.0's lowering the case crashes. It passes on every ready target,
   and with `--optimize` on `geng-hs`, `geng-beam` and `geng-c`.
6. **Dgmk123, a generalized `let` written in place twice natively**
   (`m3-sweep.md` §SW47). `main`'s `terminal` branch found it: a property
   test of TermUi against puritty's `vt` failed only natively. A `let` like
   `next = { term = Vt.feed bytes run.term, wrong = Nothing }` generalizes,
   and `Core.Pass.Mono` made a `{}` copy of it for `next.term` beside the
   `Maybe String` copy, each feeding the term in place. 0.1.0 has it: the
   case's first row answers `3 pushes, 6 items` with this branch's backend
   at `a30e79ca0`. The fix was made on `main` first, and `Mono.hs` is the
   same file on both. A field read whose field has no open variable now
   takes a copy another use asked for. `accept/generalized-let-written-in-place`
   holds it.

   Gates for this fix, on the branch: `suites` 53 of 53, `native` 13 of 13,
   `core-golden`'s 271 items with `record-nothing-fields` moved as on
   `main`, `run` on `geng-hs-mono`, `geng-c` and `geng-c-gc` (487 case-runs
   each), and `optimize` on `geng-c` (271 pass, 46 skip).
7. **Dgmk132, the backend could die of SIGSEGV making a stable name.**
   nene found it on the `compiler` branch (§SH66 and Dnene220 there, its
   commit `0d124eb0d`): once in a `suites` run, a build of `std/core/tests`
   stopped at module 18 of 25 with no message, and the core dump named
   `compiler/geng`. The fault is GHC's (#28003, open; the 9.12 to 10.0
   branches have the same code as 9.10.3, which we build with).
   `stg_makeStableNamezh` finds an entry's index under the table's lock,
   lets the lock go, and then reads the entry. A thread that fills the
   table in between doubles it with a `realloc`, which can move it, and the
   first reads freed memory. `sharedLowering` in `Core/Lower/Type.hs`
   (D743) makes a stable name for each type it lowers, on every core at
   once, and is the compiler's only caller.

   `Data.StableName` makes every stable name under one process-wide `MVar`.
   Nothing but the primitive runs under it, since `sharedLowering` evaluates
   the value first. On nene the lock cost nothing that shows (cold builds of
   `compiler/` 6.24 s against 6.31 s, medians of 9; puritty 28.01 s against
   27.91 s, of 5). It changes no output.

   The compiler crashes too rarely to test the fix by building with it. The
   report's program, which has nothing of Geng's, races 16 threads at
   `makeStableName` (GHC 9.10.3, `-N8`). On gmktec7, 6 at a time, 51 of
   2,000 runs died of SIGSEGV without the lock, and none of 2,000 with it.
   Gates: `core-golden`, 271 items, unchanged.
8. **Dgmk133, `geng package diff` called a lost instance a PATCH.** nene
   found it on the `compiler` branch (§SH68 and §SH69, Dnene221 there, its
   commit `3944ca374`). With `@derive(Eq, Ord)` taken off a published type,
   every user with it as a `Dict` key no longer builds, and `diff` said "No
   API changes detected, so this is a PATCH change", `bump` wrote 1.0.1 and
   `validate` passed. `packaging.md` K4 says these commands compare a type's
   instances; `diffModule` in `Deps/Diff.hs` never did, nor a package's
   classes.

   A version's instances are now compared by class and type constructor,
   whichever module each is in. One lost, or asking more of its type's
   variables, is MAJOR; one gained, or asking less, MINOR; a class removed
   or changed is MAJOR, added MINOR; and a type with another number of
   parameters is MAJOR. Four smaller faults in the same code went with it:
   `Tag a` to `Tag a b` was a PATCH when no exposed value named the type; a
   class method's own constraint was not in `docs.json`, so neither `geng
   doc` nor the comparison had it; a control character in a doc comment
   made `docs.json` invalid JSON; and `diff` printed `type Thing ` with a
   space at the end. The patch came from nene, not built there on this
   branch; its comments and corpus texts that named §SH69 and Dnene221 name
   this item and Dgmk133. It brings 24 cases, under `corpus/docs/` and
   `corpus/refine/semver/`, and moves three recorded outputs by that space.
   Gates: `docs.py` 81 passed, `refine.py -f semver` 17 of 17, `own.py -f
   semver` 4 of 4.
9. **Dgmk134, five faults of 0.1.0's package commands.** nene found them on
   the `compiler` branch (Dnene225 there), where they are fixed together
   with the compiler's port; the patch is the five alone, on top of item 8.
   - **`validate` approved a first version that `make` refuses**, one with
     an ownership violation and a refinement goal of its own. A first
     version's ownership stage is under `own/`, and `refuseNewVersion`
     looked only under `new/`, which is there only when there is a version
     to compare with. It now looks under `own/` when nothing is under
     `new/`. Case: `corpus/refine/package/ownership`.
   - **`bump` moved to a version already published**: with 1.0.0 and 1.1.0
     out and a checkout of 1.0.0, a MINOR change wrote 1.1.0. It now refuses
     with `VERSION ALREADY PUBLISHED`, naming the latest version. `validate`
     is unchanged, since it is also run on a version already tagged. Case:
     `corpus/refine/semver/already-published`, whose MINOR change is an
     instance gained (item 8); `refine.py` reads its `published.txt`. Stock
     Gren does the same, and it is not filed.
   - **Texts named `geng bump` and `geng diff`**, which do not exist, in
     `bump`'s question and `validate`'s and `diff`'s refusals. This moves the
     semver cases' `versions.txt`.
   - **Two package commands at once could stop each other** with `CANNOT
     CHECK OWNERSHIP`: the ownership checker wrote each record through a
     temporary file named after its stage's directory, always `old`, `new`
     or `own` for `diff`, `bump`, `validate` and `generate docs`. It writes
     through `Terminal.WriteWhole` now, which takes a random name. On nene,
     12 `package diff` at once for 3 rounds failed 18 of 36 times before and
     none after; no case holds it.
   - **A raw control character made invalid JSON** in a source map and in
     `--report=json`. `Json/Encode.hs` writes `\u0001`. Case:
     `corpus/docs/reject/report-control-character`, and `docs.py` reads every
     refused fixture's JSON report.

   Gates: `docs.py` 82 passed, `refine.py -f semver` 18 of 18, `-f package`
   6 of 6, `own.py -f semver` 4 of 4, as on nene. The two commands at once
   were not tried again here.
10. **Dgmk135, four more faults of 0.1.0** (Dnene219 and §SH64 on nene's
    `compiler` branch), agreed by Gilbert on 2026-12-26 for this branch.
    - **A source map's `sourcesContent` encoded each non-ASCII character
      twice** (`café` as `cafÃ©`): `gatherSources` in `Make.hs` turned the
      source's bytes into a `Char` each. It decodes UTF-8 now. Stock Gren
      has it too, as compiler#408.
    - **A package could expose a dependency's module**, which nothing can
      then import from it, and `make` and `generate docs` said Success. Both
      refuse it now with `MISSING MODULE`, and why a module cannot be
      exposed is a type of its own in `Build.hs`, `ExposedProblem`. This
      refuses a package 0.1.0 accepted; a dependency that does it is still
      built, as before.
    - **An executable whose module has no `main`** was refused with the
      HTML text, "When producing an HTML file, ..."; it is told of an
      executable now, and an HTML page with no `main` still gets the HTML
      text.
    - **A package with no externs that declares `target = ["js", "beam"]`**
      was refused and also told that its JavaScript externs serve wasm. That
      paragraph is now only for a package that has an extern with no Geng
      body. Case: `corpus/reject/target-no-externs`.

    The first three have no case: a reject case is an application built
    with no `--output`, so it exposes nothing and is asked for no `main`.
    They were checked by hand on gmktec7, each with this branch's build and
    with `main`'s, which has none of the fixes: an application with `café`
    built with `--sourcemaps` (`main`'s map has `cafÃ©`, this branch's
    `café`), one with no `main` built as an executable (`main` gives the
    HTML text, this branch the executable's), and a package exposing
    `Dict` beside a module of its own (`main` says Success; this branch's
    `make` and `generate docs` refuse it with `MISSING MODULE`, exit 1).

    Gates: `docs.py` 82, `refine.py -f semver` 18 of 18, `-f package` 6 of
    6, `own.py -f semver` 4 of 4, and `run.py -t geng-hs -k reject` 164 pass
    and 7 skip of 171, as on nene.

11. **0.1.1 is cut** (2026-12-26, on gmktec7; Gilbert asked for it to be
    built from this branch and published). The sweep over items 7 to 10
    passed every gate but fmt-fuzz, which no syntax change calls for:
    `simulation` (one every-path search that fell back to seeds) and
    `scaling` (the `declarations` chain at 64000, natively) failed under
    the sweep's load and passed alone, as in §RL21.9. Then the version, as
    §RL21.9 set 0.1.0:
    - **0.1.1:** `Meta.geng`, `package.json`, `gren.cabal`, core's
      `Geng.version`, and the 32 manifests under `std/` and `internal/`
      (the docs gate holds every standard one to the toolchain's, §RL22.20,
      and caught `Geng.version`, which the first pass missed). Every
      `geng = "0.1.0 <= v"` stays: it takes 0.1.1.
    - **`bootstrap.js` ranged a standard dependency from the exact
      version**, `0.1.1 <= v < 0.2.0`, where the front end's
      `SemanticVersionRange.compatibleWith` starts at the series' patch 0,
      `0.1.0 <= v < 0.2.0`. The two agreed at 0.1.0 by coincidence;
      `resolve`'s bootstrap check found eight ranges apart at 0.1.1.
      `bootstrap.js` now ranges it as `compatibleWith` does.
    - **The simulated install's cache path is made from `Meta.version`**,
      where it was written out as `0.1.0`, so the next version does not
      move it; with the old path two of its simulations fail.
    - **Re-recorded, each diff a version or a cache path:** five `resolve`
      reports, three `geng doc` cases, `compiler/core-proved` (core's
      version is in its fingerprint), and `check.sh`'s five backend
      recordings, whose stages carry core's modules.
    - The notes (`release/notes/0.1.1.md`) gain an Install section and
      say what upgrading from 0.1.0 means; the CHANGELOG's heading loses
      "not yet released".
    - **The gates at 0.1.1:** every one but fmt-fuzz. In the sweep, 16 of
      20: `core-golden` and `fmt` failed on `core.Geng`'s digest in the
      three `deps.sha256`, which `Geng.version`'s text moves and which are
      re-recorded; `simulation` and `scaling` failed on the same two load
      checks as before. Alone, `core-golden` 271 items, `fmt` no Core
      changed, `simulation` 74 of 74 and `scaling` 0 failures. In the
      sweep: `run` 10736 case-runs (9079 pass, 64 diverges, 1593 skip),
      `optimize` 951 (757 pass, 4 diverges, 190 skip), `suites` 53 of 53,
      `refine` 145 of 145, `docs` 82, `resolve` 36 and the bootstrap check,
      `cache` 273, `browser` 280, `embed` 196 pass and 8 skip of 204.
      The suites' five test projects' `geng.lock` name the internal
      packages at 0.1.1.
12. **Dgmk136, `Bytes.toStringLossy` ran out of stack on node** (for the
    release after 0.1.1; found and fixed on nene's `compiler` branch,
    `c1dec0770`, and sent as a patch). Of 10,000 bytes in a row that are not
    UTF-8, `Array.repeat n 0xFF` as bytes, a node program stopped with
    `RangeError: Maximum call stack size exceeded`. Reading a binary file as
    text is enough to meet it, and 0.1.0 and 0.1.1 both have it. In
    `std/core/src/Bytes.geng`, `lossyFrom` called `replaced` in tail
    position and `replaced` called `lossyFrom` back. A definition that calls
    itself last becomes a loop, but two top-level definitions that call each
    other do not (`Core.Pass.Mutual` takes only local groups, D479), so each
    replacement was a JavaScript frame.
    - **Dgmk136 · `replaced` answers the builder with its two pieces pushed,
      and `lossyFrom` calls itself.** It is then the only one that recurs,
      and so a loop. The answers do not change.
    - `accept/bytes-to-string-lossy-many` holds it: 100,000 bytes all
      wrong, every other byte wrong, and a character of three bytes cut to
      two. Its `divergence.txt` is for `geng-hs-nopasses` and
      `geng-hs-spec`, which leave the tail call pass out on purpose.
    - Without the fix the case fails 15 of its 22 runs, out of stack in
      `replaced` and `lossyFrom`.
    - Recorded again here: `core`'s refinement goals are all still proved.
      The goals that moved are `lossyFrom` calling itself, where `replaced`
      called it, so `corpus/refine/core/expected.txt` and
      `compiler/core-proved` change. `core-golden`'s fingerprints, the new
      case and the two `link/` goldens that hold `Bytes` change too.
      So do `wire`'s two records, and the five simulation recordings'
      `core.Bytes` Core and the files that depend on it.
    - Gates: 18 of 20 passed in the full sweep (fmt-fuzz left out, since the
      syntax did not change). `run` had 10,758 case-runs, `refine` 145 of 145
      and `core-golden` 272 items. `simulation` failed on the stale
      recordings, and on one search that ran out of time under load.
      `scaling` failed on one native build at 64,000 that timed out under
      load. Run alone after the re-recording, both pass.
    - The fix is not ported to `main`: it comes there from the `compiler`
      branch (Gilbert, 2026-12-27).
13. **A JWK and a Win32 device root read by the engine's release** (`main`'s
   7e1458ac2, `m4-test-gaps.md` §TG6.9 there). Run under Node.js 20.0,
   `crypto`'s `exportJwk` wrote the engine's member order, and
   `FileSystem.Path` read `\\.\nul` as a share's root, as every Node.js to
   22.0 does. A JWK's members are now written in the order of their names,
   and a bare device root keeps no separator after it. `accept/core-crypto`
   holds the JWK's text. Ported with the browser gate's line of the engines
   Playwright ran, and with two doc comments of `Terminal/Own.geng` that
   named `geng docs` (`main`'s 7a4456599; the backend's messages were fixed
   here first). Gates: `core-crypto` and the path cases on `geng-hs`.
14. **Dgmk137, Node.js 20.12 is the floor** (`main`'s 5fe247695,
   `m4-test-gaps.md` §TG6.9 there). 0.1.0's notes promise Node.js 20, but
   `web-streams`' `CompressionStream` with `deflate-raw`, which `core-stream`
   uses, came in 20.12. The runtime's message now names 20.12; its check
   stays on `isWellFormed`, since 20.0 to 20.11 run every program but one
   that compresses so. `Crypto`'s docs say that Ed25519 writes an
   `ExperimentalWarning` on Node.js 20.0 to 20.19.2 and 22.0 to 22.12, as
   Gilbert decided on `main`. The target `geng-hs-node20` runs every accept
   case under Node.js 20.12.2, from `harness/node20`'s devbox: 318
   case-runs, 268 pass and 50 skip. Not ported:
   `main`'s warning policy, which this branch's `release/session.sh` does
   not have, so it has nothing to allow.
15. **A crashed backend stopped the build with no message** (`main`'s
   c1769ab67, `m4-test-gaps.md` §TG3 P7 there). When a signal ended the
   backend, the front end wrote nothing and passed on only the status, which
   is how item 7's race stopped a build with no message. It now writes THE
   COMPILER BACKEND CRASHED, naming the signal and where to report it.
   `corpus/resolve/backend-crash`'s stand-in backend ends itself by SIGSEGV,
   and 0.1.1's front end fails it. `run.py` passed a reject case on any
   non-zero status, so a crash counted as the refusal asked for; a crash now
   fails both kinds of case as one. Gates: `resolve` 37 of 37, `geng-hs`'s
   reject cases 164 pass and 7 skip of 171.
16. **`erlc` warns about an ignored field read** (`main`'s 1e03483f8,
   `m3-sweep.md` §SW52 there). `main`'s generator of well-typed programs
   found it: a field read of a record that holds a function, passed to a
   function that ignores the argument, is `V = maps:get(n, R)` with `V`
   never read, and `erlc` warns "the result of calling map_get/2 is
   ignored". The emitter's preamble turns it off with `nowarn_ignored`,
   which OTP 27 has. `accept/ignored-read-of-a-record-holding-a-function`,
   with its goldens from `main`, failed here on `geng-beam` with that
   warning before. Gates: the case on 22 targets, `geng-beam` 490
   case-runs (397 pass, 89 skip, 4 diverges), `core-golden` on the case.
17. **Three commands that write, run twice at once** (`main`'s bf2218075,
   `m4-test-gaps.md` §TG6.10 there). The simulation gate runs two cache
   cleans, a clean during a build, two `--html` documentations into one
   directory, one package documented twice and two makes against the
   recorded backend, all at once. Two cleans failed on a directory the other
   removed; that is no longer a failure. Two packages documented at once lost
   one to `packages.json`'s read and write; the list is now the directory's
   own, written whole and rendered again until it holds what is kept. Each
   is held by a copy with its fix taken out, which fails. `bump`'s
   `geng.toml` is replaced whole by the backend's `writeBytesAtomic`, from
   reading the code, since no simulation reaches it. Gates: `simulation` 83
   of 84, every check of the three passing; the one failure is the `hello`
   recording, which item 14's floor message made stale and which is
   recorded again with the others after item 22.
18. **Dgmk138, `diff` missed a hidden type's instances** (`main`'s 44ec9507c,
   `m4-test-gaps.md` §TG6.13 and §TG6.14 there). `main`'s semver oracle
   found it: a type of a module the package does not expose, which an
   exposed function returns, has instances a consumer uses, by `==` or as
   a `Dict` key. When it stopped deriving `Eq`, because it came to hold a
   function or its module hid its constructors, or lost an instance its
   module declared, `diff`, `bump` and `validate` called it PATCH, and a
   consumer stopped building. Item 8's comparison reads only the exposed
   modules' docs. The package's docs are now built with each unexposed
   module's too, read leniently, and the instances of a hidden type that an
   exposed signature names are attached to the first exposed module that
   names it (`Build.withHiddenInstances`). `corpus/refine/semver`'s
   `hidden-type-loses-eq`, `hidden-type-made-opaque` and
   `hidden-instance-lost` hold it, with `refine.py`'s `unexposed.txt`. Not
   ported: `main`'s oracle and release set. Gates: `refine` 148 of 148 (was
   145), `own` 35 of 35.
19. **Source maps that credit the wrong module** (`main`'s 3e74fb64f,
   `m4-test-gaps.md` §TG6.3 there). `main`'s outputs gate reads every accept
   case's source map and every reject case's `--report=json` back, strictly,
   and held to their sources. It found five faults. Two were fixed here
   first, items 9 and 10, and are in `main` from them. The other three are
   ported: inlined and FoldSpec code was credited to its caller's module, and
   Specialize's copies to their generic's, at the other module's lines; the
   file tables now reach the JS backend, and a copied built witness takes the
   parameter's span. Two modules named `Dict`, `core`'s and a project's own,
   were one source. A mapping with no position was written as line -1.
   `accept/source-text-past-ascii` is the odd input, and the gate,
   `harness/outputs.py`, comes with the fix as `outputs`, the twenty-second.
   Gates: `outputs` 270 of 270 maps and 164 of 164 reports, the case on 22
   targets.
20. **Dgmk140 and Dgmk141, a large nested literal and the C compiler**
   (`main`'s 920645cf2, `m4-test-gaps.md` §TG6.15 and §TG6.16 there).
   Natively, an array literal of records or constructors holding arrays,
   or a literal three deep, which neither of the C backend's tables takes,
   was written a statement per item into the function it is in, and clang
   took 10.9 to 311 s and up to 3.9 GB on it. Such a literal is now filled by
   cold functions of its own, of about 512 items each (`GENG_COLD` in
   `geng.h`): 4.2 to 16.3 s and under 540 MB on `main`. `scaling` counts the
   written C's largest function by its statements for a compile probe's
   `c_sizes`, and `native`'s `max-c-function` holds a program to a bound:
   `harness/native/nested-literal-fills` to 1000. `main`'s
   `source/nested-literals` probe, its generator in `bench/sweep/source.py`
   and its 42 rows of `harness/scaling/sizes.tsv` come with it, from
   b0fa1f556, so that `scaling` holds the fix here too. Gates: `native` 14 of
   14, `scaling` on the probe 7 series and 0 failures, the largest
   function 158 or 612 statements at every size.
21. **A bracket's release lost to a kill at its edges** (`main`'s 0b9e1387c,
   `m1b-bracket.md` §E19 and §E20, Dnene251 and Dnene252). A kill between
   an acquisition's answer and the body leaked what was acquired, since the
   frame was pushed only by the continuation after `acquire`; BRACKET now
   pushes an ACQUIRING frame before it. A kill while a release handler
   waited abandoned the rest of the handler; a RELEASING frame now stays
   under it, and the kill waits for it to end. On the BEAM, a kill met in a
   wait made in place goes back to the mailbox, and `sched_to_end` takes
   replies and time limits. `accept/bracket-killed-after-acquire` and
   `bracket-killed-while-releasing` failed on all three targets here and
   pass now. With this item the generated files the ports moved are
   recorded again: `core-golden`'s two `deps.sha256`, `core-proved`, the
   wire's counts and the five backend recordings, which items 14 and 19
   moved as well. Gates: the bracket cases 105 pass and 5 skip of 110,
   `beam` and `native` hold, `refine`'s `core` case.
