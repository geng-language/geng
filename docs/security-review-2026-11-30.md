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
- **T3, the dependency cache's key was FNV-1a, which is not
  collision-resistant.** A project could serve a package's name and version
  from a `[sources]` path with sources tuned to the real release's
  fingerprint (a 2^32 birthday search) and leave its own artifact for every
  later build of the real one. Done after Gilbert's decision (Dnene86):
  `Gren.Fingerprint` is a SHA-256 chain, each run of bytes hashed with the
  digest before it and its length (`cryptohash-sha256` 0.11, the fork's one
  new Haskell dependency), and a cache file's name carries 128 bits of it, a
  2^64 search. Measured on puritty, as the decision asked: every `.geng`
  source a build can feed is 14.4 MB, which SHA-256 hashes in 0.01 s
  (`sha256sum`); three warm builds took 56.28, 54.75 and 54.94 s on FNV and
  57.47, 57.99 and 56.82 s on SHA-256, an hour apart and not interleaved,
  so the 2 s between them is the machine's drift and not the hash. The
  compiler's 561 Haskell examples, `resolve`, `cache` (253 of 253) and
  `core-golden` pass; every cache name changed, so the first build after it
  compiled every package again (78 s for puritty, from a 55 s warm one). The
  specializer and Mono, which name the copies they make by a hash of their
  keys (D456), keep the FNV-1a in a module of their own, `Gren.NameHash`: a
  name needs no defence against a constructed collision, since the pass
  tells two keys apart when their names agree, and so every emitted name,
  and the golden Core of all 253 items, is unchanged.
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

- **L1, one request with a bad `Host` ended any node `HttpServer`.**
  `new URL(request.url, "http://" + host)` threw inside node's request
  listener for `Host: [`, and the process exited 1. Such a request is answered
  400 and delivers nothing. `accept/node-http-server` sends one on a raw socket
  and goes on serving; on the old extern it ended with `TypeError: Invalid
  URL`.
- **L2, `ChildProcess.run` and `spawn` defaulted to a shell and joined the
  arguments unquoted.** `run perm "echo" [ "x; id" ]` ran `id`. Done after
  Gilbert's decision (Dnene82): both default to `NoShell`, and under a shell
  the program's name is the caller's shell text and each argument is quoted
  for the shell, read from its file name: a POSIX shell's single quotes with
  `'` and `\` escaped between them, which sh, bash, zsh, dash and fish 4.9.3
  all read back as given for fifteen awkward arguments (the old `'\''` form
  ran a command in fish); `cmd.exe` as cross-spawn escapes, which on Windows
  11 passed 21 arguments (`&`, `|`, `%PATH%`, `!OS!`, `^`, quotes) through
  `cmd /d /s /c` as given, nothing run; PowerShell's single quotes with `'`
  doubled, under which Windows PowerShell 5.1 ran nothing but changed three
  of eleven arguments holding `"` or a trailing `\` (its own passing to a
  native program, fixed in 7.3; the documentation says to use `NoShell`
  where the exact text matters). `accept/node-childprocess` has three rows
  of an argument a shell would run: under the system's shell, under `bash`
  and by default; stock runs them, recorded in its `divergence.txt`. No
  caller relied on the shell by default: the compiler's spawns already
  named `NoShell`, and gren-argparse's and gren-format's test helpers pass
  plain arguments, now passed exactly.
- **L3, the browser's guards could be walked around.** A `javascript:` URL
  behind a control character, or with a tab or newline inside it, passed the
  check and ran when clicked; `node "SCRIPT"` made a script that ran; `srcdoc`
  was set as given. A URL is now tested as the browser's URL parser reads it,
  a tag without case, and `srcdoc` is kept as `innerHTML` is. The new browser
  case `html-unsafe` holds all of it in Chromium, Firefox and WebKit; on the
  old guards the URLs reached `href`. The `browser` gate passes 60 of 60.
- **L4, a response header node refuses ended the server.** `setHeader` throws
  for a value with CR, LF or a character past U+00FF, and `Response.send`
  cannot fail. Such a response goes out as a 500 with no headers.
  `accept/node-http-server` holds it.
- **L5, request bodies were buffered without a limit.** Done after
  Gilbert's decision (Dnene84): `createServer` takes bodies up to
  `defaultMaxBodyBytes`, 1 MiB, and `createServerWithOptions` names its own
  (`createServer`'s record is unchanged, so stock builds the same cases). A
  declared length past it is answered 413 before a byte is read, a body that
  grows past it when it does, and the connection is closed; nothing is
  delivered. `accept/node-http-server` sends both on a raw socket.
- **L6, protobuf groups nested without a bound.** A few bytes per level
  whatever the schema; natively past the stack, on the BEAM without bound. The
  decoder refuses a group nested past 100 deep with `StackExhausted`, at the
  same offset on every backend; `accept/protobuf-edges` holds 100 and 101.
- **L7, `WebSocketServer` took any Origin and queued without bound.** Done
  after Gilbert's decision (Dnene83): `createServer` takes the new
  `defaultOptions`, and `createServerWithOptions` an `Options` record. A
  connection whose `Origin` names the host it asked for, or has none (no
  browser), or is in `allowedOrigins`, is taken; any other is refused 403. A
  message past `maxMessageBytes` (1 MiB) is closed by `ws` with 1009; more
  than `maxBufferedBytes` (16 MiB) waiting, unwritten to a client that does
  not read or unread by the program, closes it with 1008 and fails the send.
  `connectionHeaders` gives the upgrade request's headers. The
  `node-websocket` suite has four tests more, 17: on the old server another
  origin was let in, and neither oversized case was ever closed.
- **L8, log lines could be forged.** A message was written raw, and a field
  escaped only `"` and newline, so `x\" admin=true` read back as a closed
  value and a second field. A field quotes and escapes backslash, quote and
  every control character; a message's control characters are escaped on
  JavaScript and natively. `accept/log-lines` has the line, on 21 targets.
- **L9, crypto.** A verification Web Crypto refused (an RSA-PSS salt the key
  cannot take) threw from its promise's handler, an unhandled rejection that
  ended the program; it fails as a signature that does not verify.
  `Crypto.constantTimeEqual` is new, and the PBKDF2 documentation says to
  check a password with it rather than `==`. `accept/core-crypto` has both;
  on the old extern it ended with the rejection. That the BEAM has no secure
  random bytes for `Crypto` is noted, not changed.
- **L10, `HttpServer` request headers were case-sensitive and the last
  duplicate won.** Done after Gilbert's decision (Dnene87): a request's
  headers are node's `request.headers`, names in lowercase, the first copy of
  a single-valued header (`Host`, `Authorization` and node's others) and the
  values of any other repeated one joined with `, `.
  `accept/node-http-server` sends a request with two `Host`s, two
  `Authorization`s and `X-GENG` and `X-Geng`.

Stock Gren has L2 too (`gren-lang/node` 6.2.1, on `main`), reported in
`docs/upstream/node-childprocess-arguments-reach-the-shell.md`, not filed;
L5, L7 and L10 are limits and readings to choose, not defects of the kind
the reports are for. Stock Gren has L1 and L4 (`gren-lang/node` 6.2.1), L3 (`gren-lang/browser`
6.0.4) and L9's throwing verify (`gren-lang/core` 7.6.1), each still on its
repository's `main`; none is on the tracker. Reports for them are in
`docs/upstream/`, not filed, each with a reproduction in
`gren-bug-reports` that was run, and the stock fix patched in and run again.
Writing the browser one found a fourth hole, in stock debug builds only:
`property` is handed a value a debug build has wrapped, so its
`javascript:` test never sees the string, and a plain `javascript:` link ran
in all three engines. The fork's `property` decodes the value before testing
it, so it should not have the hole; that is by reading, not run.

## Gilbert's decisions (2026-11-30)

Walked through one by one after the fixes above. L2, L5, L7 and L10 are
built, as their entries above say, and N1 on Windows (`m3-os.md` §OS57:
the old walk lost a victim's files in 2 of 300 raced rounds on Windows 11,
the new one in none of 1,500), and T3 (above).

- **Dnene82, L2:** `ChildProcess.run` and `spawn` default to `NoShell`.
  A caller who asks for `DefaultShell` has each argument quoted for that
  shell, so an argument is never read as shell syntax.
- **Dnene83, L7:** `WebSocketServer.createServer` takes an options record.
  `allowedOrigins` defaults to the server's own host (`Origin` must match
  `Host`); a request with no `Origin`, a client that is not a browser, is let
  in; an app names other origins. A `Connection` exposes its upgrade
  request's headers. `maxMessageBytes` (default 1 MiB) and
  `maxBufferedBytes` per connection (default 16 MiB, outgoing and unread
  incoming): a connection past either is closed, 1009 or 1008, and the app
  sees the reason.
- **Dnene84, L5:** `HttpServer` takes `maxBodyBytes`, default 1 MiB; a
  request past it is answered 413 and never delivered.
- **Dnene85, N1 on Windows:** `removeAll` walks by handle, as Rust's std
  did for CVE-2022-21658: each child opened relative to its parent's handle
  (`NtCreateFile`'s `RootDirectory`, `FILE_OPEN_REPARSE_POINT`), deleted by
  handle (`FileDispositionInfoEx`, POSIX semantics), ntdll loaded at run
  time. Tested under Wine and on beelink1 with a racing probe like Linux's.
- **Dnene86, T3:** the dependency cache is keyed by SHA-256 in the Haskell
  backend (`cryptohash-sha256`), measured on puritty's build first.
- **Dnene87, L10:** request header names are lowercased, and a repeated
  header is taken as node's `request.headers` takes it: the first copy of
  a single-valued one (`Host`, `Authorization`, `Content-Type` and node's
  others), the rest joined with `, `.

puritty's (its `docs/code-review/16-security.md`): F1 refused by default
with a per-host allow; P14 writes taken only from the shown tab of a
focused window, with `[clipboard] osc52_write`; P1 left as it is; P6
surveyed across the tmuxes first, then quoted where text gets through.
