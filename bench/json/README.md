# What `Json` would cost as Geng source

Measurements for `docs/m1b-json.md`, the survey of `Json`'s primitive group.
Nothing here is `core`'s code. `Proto.gren` is a prototype of `Json` over
D206's `str_` primitives, written to be timed and checked against `Json.js`, and
the programs build it into a copy of `core` because only `core` may declare a
primitive.

| file | what it measures | survey |
|---|---|---|
| `src/Bench.gren` | parse, decode and encode, kernel against prototype, on three inputs; and `String.fromFloat` on its own | §O4 |
| `intrinsic.js` | `JSON.parse` followed by a walk into the tree a Geng `Value` would be, which is what an intrinsic would cost | §O4 |
| `depth/src/Depth.gren` | how deep an array nests before each reader or writer runs out of stack | §O6 |
| `suite/` | JSONTestSuite through both, verdict and value | §O5 |
| `fast/` | a prototype of JavaScript's fast path as an application extern: where it gives up, whether it agrees with the Geng parser, and what it costs; and the differential that holds `core`'s fast path to the Geng parser over generated documents | §O16, §O22 |
| `built/` | the same rows against `Json` as built, beside `Json.js` and `JSON.parse` + tree, as medians of five runs; and `==`; since step 3 with the fast path, and `bodies` without it | §O15, §O21 |

## Setting it up

From the repository root, with the fork built (`devbox run build` in
`vendor/gren-lang/compiler`). The copy of `core` is a worktree under
`.harness-work`, not under `vendor/`, where the scripts would take it for a
fork:

```bash
git -C vendor/gren-lang/core worktree add --detach ../../../.harness-work/core-json 997af27
cp bench/json/Proto.gren .harness-work/core-json/src/Json/Proto.gren
# list "Json.Proto" after "Json.Encode" in .harness-work/core-json/gren.json
```

Since `m1b-manifest.md` 5b no manifest lists `core`: every project has the one
beside the compiler, or the one `GENG_CORE` names. So the directories built
against this copy (this one, `depth/` and `suite/`) are built with
`GENG_CORE=$PWD/.harness-work/core-json`, and the copy's own `gren.json` has to
say `"name": "core"`, which a worktree at `997af27` does not until it is edited.
`port/` is the same with `.harness-work/core-json-port`.

`997af27` is `core` with `String` on the primitives and `Json.js` whole, which
is what §O4's numbers were taken against.

## Running it

```bash
export PATH=$PWD/.devbox/nix/profile/default/bin:$PATH
export GENG_BIN=$PWD/vendor/gren-lang/compiler/geng
APP=$PWD/vendor/gren-lang/compiler/app

cd bench/json
node $APP make Bench --optimize --output=opt && node opt
node $APP make Bench --output=dev && node dev
node intrinsic.js

cd depth && node $APP make Depth --output=depth && node depth 1352 proto-parse

cd ../suite
git clone https://github.com/nst/JSONTestSuite.git JSONTestSuite
git -C JSONTestSuite checkout 1ef36fa01286573e846ac449e8683f8833c5b26a
python3 gen.py
node $APP make Main --output=suite && node suite
```

Each `Bench` row prints its name, a check value that has to agree between its
`kernel` and `proto` rows, and the milliseconds for 20 rounds. The three
"round trip agrees" lines say the prototype re-encodes each input to exactly
the text `Json.Encode.encode 0` wrote, number layout included.

## Against the port

`port/` builds the same `src/Bench.gren` against a copy of `core` with `Json` as
Geng (`m1b-json.md` §O12), so that its `kernel` rows time the port and its
`proto` rows still check it. The copy is `vendor/gren-lang/core`'s working
tree, not a worktree, with `Proto.gren` added the same way, and `PATH`,
`GENG_BIN` and `APP` set as above:

```bash
rsync -a --delete --exclude .git --exclude gren_packages --exclude .gren --exclude tests \
    vendor/gren-lang/core/ .harness-work/core-json-port/
cp bench/json/Proto.gren .harness-work/core-json-port/src/Json/Proto.gren
# list "Json.Proto" after "Json.Encode" in .harness-work/core-json-port/gren.json

cd bench/json/port
node $APP make Bench --optimize --output=opt && node opt
```

## Against `Json` as built

`built/` is §O8 step 5 (`m1b-json.md` §O15). It needs no copy of `core`: its
`Bench.gren` is `src/Bench.gren` without the prototype, built against
`vendor/gren-lang/core` itself. `run.sh` runs this directory's `opt` (the
`Json.js` rows), `built/opt`, `built/dev`, `built/bodies` and `intrinsic.js` one after another,
five times over, and prints each row's median and whether every run printed the
same check value. With `PATH`, `GENG_BIN` and `APP` set as above, and
`.harness-work/core-json` set up as in "Setting it up":

```bash
cd bench/json && node $APP make Bench --optimize --output=opt
cd built && node $APP make Bench --optimize --output=opt && node $APP make Bench --output=dev
GENG_EXTERN_BODIES=1 node $APP make Bench --optimize --output=bodies
./run.sh
```

`bodies` is `opt` with every extern that has a Geng body compiled as its body,
so its `decodeString` never takes JavaScript's fast path (D225, §O21). `opt`
and `dev` take it; built before §O20, they were the Geng parser.

JSONTestSuite and the nesting depth are in the corpus now, as
`accept/json-test-suite` and `accept/json-deep`, so `suite/` and `depth/` stay
as §O5's and §O6's record of the prototype.

## The fast path's prototype

`fast/` is §O8 step 7's prototype (`m1b-json.md` §O16), built against
`vendor/gren-lang/core` like `built/`. `src/Suite.gren` is a copy of
`corpus/accept/json-test-suite/src/Suite.gren`. `run.sh` prints the inputs on
which the fast path gave up or disagreed, then each timing row's median of five:

```bash
cd bench/json/fast && node $APP make Fast --optimize --output=opt && ./run.sh
```

## The differential

`fast/differential.js` is §O16.6 step 5 (`m1b-json.md` §O22, D226): generated
documents through `decodeString` with `core`'s fast path and without it, compared
line by line. **Run it by hand whenever `core`'s `src/Ext/Json.js` changes.** It
is not a gate; a document that differs has to become a corpus row. With `PATH`,
`GENG_BIN` and `APP` set as above:

```bash
cd bench/json/fast
node $APP make Differential --optimize --output=diff-fast
GENG_EXTERN_BODIES=1 node $APP make Differential --optimize --output=diff-geng
for s in 1 2 3 4 5 6 7 8 9 10; do node differential.js --seed $s --count 20000; done
```

Rebuild `diff-fast` after every change to `Ext/Json.js`; `diff-geng` does not
read it. `--show N` prints the first N documents that differ, and `--keep FILE`
writes the documents out.
