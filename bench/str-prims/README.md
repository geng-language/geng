# What `String` costs on D206's primitives

Two programs, both for `docs/m1b-str-prim.md`.

**`split.js`** is §Z2's model: `String.split` written over C13's original
codepoint-indexed `str_index_of` and `str_slice`, against the same loop over
offsets and against native `split`, on three kinds of string. It is plain
JavaScript and needs no build: `node bench/str-prims/split.js`.

**`src/Bench.gren`** is §Z10's measurement of the port: every `String` function
that was `String.js`, timed on the same three kinds of string, 10,000 words of
nine characters joined by commas. It is built twice: against `core` at the
commit before the port, where the functions are kernel JavaScript, and against
`core` on the primitives. Each twice again, in a development build and under
`--optimize`, because D206 asked what `String.Offset`'s box costs in a
development build.

## Running it

From this directory, with the fork built (`devbox run build` in
`vendor/gren-lang/compiler`):

```bash
export PATH=../../.devbox/nix/profile/default/bin:$PATH
export GENG_BIN=../../vendor/gren-lang/compiler/geng
APP=../../vendor/gren-lang/compiler/app

node $APP make Bench --optimize --output=opt-port && node opt-port
```

For the kernel's numbers, put a worktree of `vendor/gren-lang/core` at the
commit before the port (`git worktree add ../core-kernel dbeee4d`), and build the
same program with `GENG_CORE` naming it. Since `m1b-manifest.md` 5b a manifest
does not list `core`, and the worktree's `gren.json` has to say `"name": "core"`.
Each row prints its name, the kind of string, a check value that has to agree
between the builds, and the milliseconds for the row's rounds. A row's number is
only comparable with the same row in the other build.
