# A security review of Geng and puritty (2026-11-30)

Gilbert asked, on 2026-11-30, for a review of all of Geng's and puritty's
source for security problems, and for the ones that need no decision of his to
be fixed. Five reviewers read the code, each in one area, with the earlier
reviews (`review-2026-11-21.md`, puritty's `docs/code-review/`) as what was
already known. Every finding was checked against the code before it was
fixed, and most were reproduced first: what "by reading" says below is the
exception.

The areas:

1. Geng's native runtime: the `os` package's C and the C backend's runtime.
   `m3-os.md` §OS56 has its findings, N1 to N9.
2. The compiler and toolchain, T1 to T8, below.
3. The other libraries and the BEAM runtime, L1 to L10, below.
4. puritty's terminal side, puritty `docs/code-review/16-security.md`.
5. puritty's SSH client, puritty `docs/ssh-client.md` SC47.

## The compiler and toolchain

- **T1, a BEAM build ran a dependency's Erlang code.** D413's checker,
  `geng_check.erl`, put the build's `ebin` on its code path and loaded each
  module an extern row names, which runs its `-on_load`; `geng_appfile.erl`
  loaded the supervisor module the same way. A JavaScript or a native build
  never runs a dependency's code. Both now read a build module's exports from
  its `.beam` with `beam_lib:chunks`, which runs nothing, and `ebin` never goes
  on their code path; only OTP's own modules are loaded to be asked. A probe
  application whose `src/Ext/evilext.erl` writes a file in `on_load`: the old
  checker wrote it during `geng make`; the new one does not, and the program
  runs as before. The `beam` gate and the `geng-beam` extern cases pass.
- **T2, `geng run` passed the program's path through a shell.** For a node or
  browser application it spawned `node PATH` with node's default shell, so a
  project in a directory named `x$(touch y)` ran `touch`, and a path with a
  space broke. It spawns with no shell, as its native and BEAM branches did.
  A browser application is opened with `explorer` on Windows (`start` is
  `cmd`'s own, and `cmd` reads `&` in a path as a command), `open` on macOS,
  and `xdg-open` elsewhere: Linux's `open` is `openvt`, so it never opened a
  page there. Every other spawn in the front end was already `NoShell`.
- **T3, the dependency cache's key is FNV-1a, which is not
  collision-resistant: not done.** A project could serve a package's name and
  version from a `[sources]` path with sources tuned to the real release's
  fingerprint (a 2^32 birthday search) and leave its own artifact for every
  later build of the real one. A fix needs a cryptographic hash in the Haskell
  backend, which has none among its dependencies, or path-sourced packages
  kept out of the shared cache. Both change the cache's format and cost, so
  they are Gilbert's to decide, measured first.
- **T4, a string literal could close a page's script.** A browser build
  pastes the bundle into an inline `<script>`, and the JavaScript writer left
  `<` as it was, so a literal holding `</script>` ended the script and ran what
  followed as the page's own. `<` is written `<` in every string literal;
  the value is the same. Checked: a program printing
  `</script><script>alert(1)</script> <!-- a < b` prints it, and the built
  JavaScript holds no `</script`.
- **T5, a `c` extern's name was written into C as it was.** The `js` and
  `erlang` rows were held to their languages' names; a `c` row now must be a C
  identifier that is not a keyword, the new error `EXTERN C NAME`.
  `reject/extern-c-name` holds it: its row is a declaration, an attribute and a
  constructor function, which the C backend would have written into the
  program.
- **T6, `geng.lock` was believed.** A lock's `commit` became a cache
  directory and an argument to git, and its `repository` could point a package
  at another host's repository, which a diff of `geng.lock` hides. A commit is
  now 40 or 64 lowercase hexadecimal digits or the lock is refused, and a
  lock's repository is used only when it is a prefix of the package's own
  identifier. The `resolve` gate passes 13 of 13.
- **T7, git could run remote helpers.** `GIT_ALLOW_PROTOCOL` is
  `file:git:http:https:ssh` for every git the resolver runs, unless the user
  set it, so a source URL cannot name `<helper>::` or `fd::`.
- **T8, the check that a cached checkout is unchanged skipped ignored
  files.** `git status` is run with `--ignored` too.

## The libraries and the BEAM runtime

Recorded with their fixes in the next commit.
