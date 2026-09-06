# A `main` whose flags are worth decoding

`docs/core.md` C19 makes a module's `main` a Core declaration, and for a
`Program flags model msg` the declaration carries the flags decoder as ordinary
Core. `docs/m1a-js-on-core.md` §J14 is the work; this is the program that runs
it.

**The corpus cannot.** A case is `module Case exposing (results)` with no
effects in it, and `harness/run.py` wraps it in a `Node.SimpleProgram`, whose
flags are `{}`. So the decoder every corpus run exercises is
`Json.Decode.succeed {}` — which would pass whatever it had been lowered to.
That is the same argument `bench/ports` makes about ports: what was missing was
a program, not a reason.

## What it reaches

`src/Main.gren` takes ten flags, and between them they reach every branch of
`Core.Lower.Port.toDecoder` — which *is* the flags decoder, because
`Optimize.Port.toFlagsDecoder` is defined as `toDecoder` and the Core lowering
mirrors it:

| field | type | what it covers |
|---|---|---|
| `count` | `Int` | `Json.Decode.int` |
| `ratio` | `Float` | `Json.Decode.float` |
| `ok` | `Bool` | `Json.Decode.bool` |
| `label` | `String` | `Json.Decode.string` |
| `tags` | `Array String` | the array branch |
| `note` | `Maybe String` | the `Maybe` branch, **present** |
| `missing` | `Maybe Int` | the `Maybe` branch, **null** |
| `inner` | a record | the record branch, nested |
| `rows` | `Array Inner` | a record inside an array |
| `raw` | `Json.Encode.Value` | the branch that decodes nothing |

`note` and `missing` are the pair that matters. `Maybe` is the one place the two
lowerings deliberately differ — `core` defines `Json.Decode.nullable` as the
expression stock inlines, and a per-module lowering cannot know `Maybe`'s
constructor tags (§J12) — so both sides of it are taken by something that runs
rather than only by a golden.

The program sends what it decoded straight back out through one port, and
`run.js` compares that against what it sent. A field decoded into the wrong
shape is a diff, not a silent success.

## Running it

From this directory, with the fork built (`devbox run build` in
`vendor/gren-lang/compiler`):

```bash
export GREN_BIN=../../vendor/gren-lang/compiler/gren
APP=../../vendor/gren-lang/compiler/app

node $APP make Main --output=out-hs.js                                   # Optimize path
GENG_JS_FROM_CORE=1 node $APP make Main --output=out-core.js             # Core
GENG_JS_FROM_CORE=1 GENG_CORE_PASSES=case,tailcall \
    node $APP make Main --output=out-passes.js                           # Core, both passes
gren make Main --output=out-stock.js                                     # stock 0.6.6
```

Each of those again with `--optimize`, and `node run.js out-*.js` for all eight.
Every one prints the same line:

```
same {"count":42,"inner":{"deep":7,"tag":"in"},"label":"hello","missing":null,"note":"here","ok":true,"ratio":1.5,"raw":{"anything":[1,"two",null]},"rows":[{"deep":1,"tag":"a"},{"deep":2,"tag":"b"}],"tags":["x","y"]}
```

`--output` has to name a `.js` file, for the reason `bench/ports/README.md`
gives: the default and `--output=app` wrap the bundle in a launcher that calls
`init({})` and discards the result, and `app.ports` — and the flags — are on
that result.
