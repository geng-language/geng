# M3 native survey: the census scripts

Four measurements for the M3 (native C backend) survey, each one a script that
can be rerun. None of them edits anything outside this directory and
`.harness-work/native-census/`.

| script | measures | needs |
|---|---|---|
| `corpus.py` | every `corpus/accept` and `corpus/interop` case: its `requires`, shape, imports sorted by package, the `core` effects it names, the host externs `geng-hs` links for it (read from `harness/core-golden/link/`), and a class: `portable`, `own-extern-no-c`, `package-no-c`, `js-only`, `beam-only` | nothing (it only reads files) |
| `externs.py` | every `@extern`/`@externPure` in `core`, `node`, `stream`, `crypto`, `log`, `url`, `protobuf`, `beam`, with its row languages and whether it has a Geng body | nothing |
| `prims.py` | which live primitives each accept case's emitted program reaches (`GENG_DUMP_PRIMS`, D337), summed by `Core.Prim` group | the fork built (`devbox run build` in `vendor/gren-lang/compiler`) |
| `sizes.py` | lines per primitive group in `Generate/CoreJS/Prim.hs` and `geng_prim.erl`, the two schedulers (`taskHelpers`/`sourceHelpers`, `geng_rt.erl`), and the spike's C kernel | nothing |

```bash
./bench/native-survey/census/corpus.py            # the summary
./bench/native-survey/census/corpus.py --cases    # one line per case
./bench/native-survey/census/corpus.py --json     # everything, for further slicing
./bench/native-survey/census/externs.py
./bench/native-survey/census/sizes.py
systemd-run --user --scope -p MemoryMax=8G -q ./bench/native-survey/census/prims.py -j 4
```

`prims.py` compiles all 144 accept cases with the `geng-hs` target (it compiles
them and never runs them) in four workspaces under `.harness-work/native-census/`,
which took 74 s on 2026-09-27. It writes `.harness-work/native-census/prims.tsv`,
one `case<TAB>primitive` row per primitive reached, and prints the per-group
totals. `-f name` narrows it to the cases whose name contains `name`.

## What the classes mean

`corpus.py` gives each case the first class that applies:

1. `beam-only`: an interop case (every one is an Erlang driver or a `beam`
   program), or a case that imports the `beam` package.
2. `js-only`: the case `requires` one of the six features `geng-beam` drops as
   JavaScript-only (`extern-js`, `node`, `stream`, `crypto`,
   `crypto-unreleased`, `filehandle-metadata`; `harness/run.py`, `GengBeam`),
   or it imports `node`, `stream` or `crypto`.
3. `own-extern-no-c`: the case declares an extern with no Geng body and no `c`
   row, so a native target would need the case's own C.
4. `package-no-c`: the case imports a package whose externs have `js` and
   `erlang` rows and no `c` row (`log`, `url`).
5. `portable`: none of these. Its host effects are `core`'s alone.

The effect scan is lexical, over the case's own sources, so it finds what a
case *names* (`Time.every`, `Task.race`). The link goldens list what the
linker actually *reached*, so `corpus.py` reports both. The generated
`Harness.Runner` adds `Console.write` to every accept case.
