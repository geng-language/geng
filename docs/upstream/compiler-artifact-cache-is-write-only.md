# The project artifact cache is written and never read

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6, node 22

## Summary

Every build writes compiled artifacts into `<project>/.gren/<compiler
version>/` — a `.greno` per module, a `.greni` per module, and a `d.dat` for the
project — and no build ever reads any of them back to save work. `gren make` has
no incremental build: a rebuild with nothing changed costs the same as a build
from an empty cache, because it *is* a build from an empty cache.

The reader for `d.dat` was removed in `6a8ba651` ("Rewrite
Terminal.Package.Validate, and remove unused haskell code", 2025-06-13) along
with the rest of the Haskell-side package manager. The writer stayed. Because
`d.dat` is what carried the list of already-compiled modules, removing its
reader also cut the ground out from under the `.greni` and `.greno` readers,
which are still in the source but can no longer be reached.

Nothing is wrong with the *output* of a build. What is wrong is that the cache
is a cache in name only, and that three of the files it holds are only ever
written.

## Reproduction

Any project. Build it, then corrupt every file in the cache and build again with
the sources untouched:

```console
$ gren make Harness.Runner --output=app        # populate .gren/0.6.6/
$ for f in .gren/0.6.6/*; do echo garbage > "$f"; done
$ gren make Harness.Runner --output=app        # build again, sources untouched
Success! Compiled 2 modules.

    Harness.Runner ───> app
```

The build succeeds and the output is correct. Only the `.greni` files draw a
complaint, on stderr, and it is this one:

```
+-------------------------------------------------------------------------------
|  Corrupt File: …/.gren/0.6.6/Case.greni
|   Byte Offset: 1
|       Message: not enough bytes
|
| Please report this to https://github.com/gren-lang/compiler/issues
| Trying to continue anyway.
+-------------------------------------------------------------------------------
```

`d.dat` and the `.greno` files are not read at all, so corrupting them is
invisible.

The timings say the same thing. A project of 1201 modules and ~40k lines,
depending on `gren-lang/core` 7.4.2, `gren-lang/node` 6.1.3 and
`gren-lang/url` 6.0.0, on 16 cores:

| build | wall |
|---|---|
| cache deleted (`rm -rf .gren`) | 0.99 s |
| rebuild, nothing touched | 0.84 s |
| rebuild, nothing touched | 0.84 s |
| rebuild after `touch src/M0.gren` | 0.83 s |

A no-op rebuild is not measurably cheaper than a cold one. The same holds for a
two-module project: 0.15 s warm, 0.15 s cold.

The `Compiled N modules` tally counts only the project's own modules. The 44
exposed modules of the three dependencies are recompiled from source on every
build too, and are not counted.

## Cause

The writers, all in `builder/src/Build.hs`:

| line | file | when |
|---|---|---|
| 654 | `.greno` | every compile of every module |
| 666 | `.greni` | when the new interface differs from the one on disk |
| 685 | `d.dat` | `writeDetails`, at the end of every build |

The readers:

| site | file | reachable? |
|---|---|---|
| `Build.hs:655` | `.greni` | yes — but only to decide whether to rewrite it |
| `Build.hs:521` | `.greni` | no |
| `Generate.hs:108` | `.greno` | no |
| `Gren/Details.hs:111,117` | `o.dat`, `i.dat` | no — and nothing writes those two |

`d.dat` has no reader at all. `Gren.Details.load` builds its result directly
from the dependency solution the frontend passes in:

```haskell
details = Details File.zeroTime outline 0 Map.empty foreigns (ArtifactsFresh ifaces objs)
--                                        ^^^^^^^^^ _locals
```

`_locals` is therefore always empty, and `_locals` is the only source of
`SCached`:

```haskell
            else case Map.lookup name locals of
              Nothing ->
                crawlFile env mvar sources docsNeed name source
              Just local@(Details.Local _ deps _) ->
                crawlDeps env mvar sources deps (SCached local)
```

No `SCached` means no `RCached`, which is what makes `Generate.hs:108` and the
`CDep` path into `Build.hs:521` unreachable. `_extras` is always
`ArtifactsFresh` for the same reason, so the `ArtifactsCached` branches that
read `i.dat` and `o.dat` are unreachable as well — and no code writes those two
files, so there would be nothing to read.

That leaves `Build.hs:655`, the one live read. It compares the interface just
computed against the one on disk, and the answer decides `RSame` versus `RNew`:

```haskell
                maybeOldi <- File.readBinary greni
                case maybeOldi of
                  Just oldi | oldi == iface -> …  RSame
                  _                         -> …  RNew
```

Downstream, `RSame` puts the interface in `checkDepsHelp`'s `same` list and
`RNew` in its `new` list. Both lists end at the same place — `compile` — for
every module, because the only branch that could have stopped short is the
`SCached` one. So the distinction saves no work either. The single observable
effect of the entire `.gren/<version>/` directory on a build is whether a
`.greni` file gets rewritten.

Two smaller leftovers from the same removal: `Gren.Details.ArtifactCache` and
its `Fingerprint` type are declared, given a `Binary` instance, and never used.

## Consequences

1. **No incremental build.** Editing one module in a large project recompiles
   every module in it, and every exposed module of every dependency. The
   compiler is fast enough that this is a second rather than a minute today,
   which is presumably why it went unnoticed, but it scales with the project and
   nothing in the cache is going to start helping on its own.

2. **A benign condition reports itself as a compiler bug.** A `.greni` left
   behind by another compiler, or truncated by a full disk, asks the user to
   file an issue for something that is neither a compiler bug nor fatal — the
   build recovers completely, because it was going to recompile anyway.

3. **The directory name is the only guard on the artifact format, and it
   currently guards nothing.** `.gren/<compiler version>/` says an artifact may
   be reused by a compiler reporting that version. That is a claim about the
   compiler *build*, but the version it is keyed on is the language version — the
   one a project's `gren.json` is checked against. Two compilers can agree on
   the language and disagree on the artifacts, which is the normal situation for
   anyone building on a fork: the fork keeps `gren-version` compatibility on
   purpose so that existing projects still compile, and writes different
   artifacts. Today that costs nothing, since the files are never read. It
   becomes a silently wrong build the day one of them is.

## Suggested fix

Decide which way the cache goes, because the middle is the only bad place to be:

- **Restore it** — read `d.dat` back in `Gren.Details.load` and let `SCached`
  happen again. Then `.greni`/`.greno` reuse works and points 1 and 2 go away.
  If this is the direction, key the directory on something that identifies the
  compiler build rather than the language version, so that point 3 does not
  arrive with it.
- **Or stop writing it** — drop `writeDetails`, the `.greno` write, the
  unreachable readers, and `ArtifactCache`. A build then keeps no state between
  runs, which is at least honest, and `.gren/` holds only the output the user
  asked for.

Either way the unused `ArtifactCache` and `Fingerprint` declarations can go, and
`i.dat`/`o.dat` have no writer and can go with them.

## One more removal, which is why restoring the reader is not enough

*Written after the issue was filed and never posted to it.
[`compiler#386`](https://github.com/gren-lang/compiler/issues/386) was closed on
2026-09-06 — known, temporary, and an incremental cache returns in the next
release in a different form — so this section is kept for what it explains about
the tree the fork branched from, not as something owed upstream.*

A month after `6a8ba651` took the `d.dat` reader out, `0e9ad397` ("Avoid
re-compiling files multiple times") took the staleness fields out of
`Gren.Details.Local`:

```haskell
 data Local = Local
   { _path :: FilePath,
-    _time :: File.Time,
     _deps :: [ModuleName.Raw],
-    _main :: Bool,
-    _lastChange :: BuildID,
-    _lastCompile :: BuildID
+    _main :: Bool
   }
```

The `NOTE` above the declaration was left in place and still describes all
three. So the cache does not merely go unread: what it holds could no longer
decide whether a module is stale. A `d.dat` reader put back on its own would
reuse every module it found listed, whatever had happened to the sources —
`_time` is what said otherwise, and `_lastChange`/`_lastCompile` are what caught
the case the `NOTE` describes, where a module's imports moved during a build it
was not part of. Whichever way the first choice goes, that is a second piece of
work sitting behind it.

## What Geng did with it

The fork keys its own project cache on a fingerprint of the backend executable
(`Directories.artifactKey`) rather than on `V.compiler`, which is what point 3
asks for, and keeps `gren-version` reporting `0.6.6` so that every existing
project and every corpus case still compiles.

It has since **restored** the cache on its own side (`docs/m1a-cache.md`,
D96–D100), which was waiting on a serialized form for Core — the fork's backend
reads Core, so a cached module has to carry its Core and not only its interface.
Two things about that fix are worth reporting here even though they are the
fork's:

- **It is keyed on content, not on time.** The fork's frontend solves the
  dependency graph in JavaScript and hands the builder every byte it will
  compile before the build starts, so a module's cache entry records a
  fingerprint of its source rather than a modification time. That is not
  available to stock in the same way, but the consequences are worth knowing:
  `touch` stops invalidating, two edits inside one timestamp tick both
  invalidate, and `containsLocalDeps` stops needing to exist because a
  filesystem-path dependency's sources are fingerprinted like any other's.
- **`File.readBinary`'s message is wrong once anything reads the cache.** Every
  caller of it reads an artifact and every one recompiles what it could not
  read, so a file that will not decode is a recovered-from condition and not a
  compiler bug. That is consequence 2 above, and it only becomes reachable when
  the cache is read — which is to say, it is a bug that arrives *with* the fix
  either way.

The write-only cache is left as it is upstream. Which way it should go is
upstream's decision to make in upstream's shape.
