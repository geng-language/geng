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
