# Every kind of port, running

A program the corpus cannot hold. A corpus case is `module Case exposing
(results)` with no effects in it, and a `port` needs a program with a runtime
under it and a host on the other side of the boundary — so nothing in `corpus/`
exercises `docs/core.md` C18 or `docs/m1a-js-on-core.md` §J12 at all.

It also cannot be exercised by accident, the way `Task`'s effect manager is:
**no package declares a port.** §J7 counted them across `core`, `node` and
`url` and found zero. This program is the only thing `Core.Lower.Port` has ever
run on.

## What it reaches

`src/Main.gren` declares six ports, and between them they reach every branch of
the lowering:

| port | shape | what it covers |
|---|---|---|
| `toHost` | `Out -> Cmd msg` | the encoder: `Int`, `Float`, `Bool`, `String`, `Array`, `Maybe`, `Json.Encode.Value`, and the record that holds them |
| `fromHost` | `(In -> msg) -> Sub msg` | the decoder, the same list, with `Array (Maybe Float)` nested two deep |
| `toHostBytes` | `Bytes -> Cmd msg` | a payload that crosses without JSON, in the direction that **applies** the identity converter |
| `fromHostBytes` | `(Bytes -> msg) -> Sub msg` | the same payload in the direction that never calls it |
| `shout` | `String -> Task Value String` | a task port with an input: an encoder and a decoder on one port |
| `ticks` | `Task Value Int` | a task port with **no** input |

`ticks` is the shape C18 is really about. Its runtime call is
`_Platform_taskPort('ticks', null, decoder, false, false)(null)` — two JavaScript
`null`s, neither of them a Gren value and neither writable in Core. The
declaration carries the absence and the backend spells it, and `run.js` checks
that the handler really is called with `null`.

Neither `Bytes` payload owns its buffer. `toHostBytes` sends `"abc"` as a
`Bytes.Decode.bytes` slice of `"--abc"`, and `run.js` sends `[7, 8, 9, 10]` as
a window onto six bytes. A port that copies the buffer rather than the window
prints `toHostBytes 5` and makes `note` `"6"`. Stock does exactly that
(`docs/upstream/core-port-bytes-carry-the-whole-buffer.md`,
`docs/m1b-protobuf.md` §Q15).

A `Bytes` payload is only sound at the top level of a port. Inside a record its
encoder would have to produce a JSON value and `Basics.identity` does not, so
there is no `Bytes` field in `Out`.

## Running it

`Platform.worker` on the `browser` platform, so that the only dependency is
`gren-lang/core` and what runs is the port machinery rather than node's runtime.
Ports work on the `node` platform too, as long as `--output` names a `.js`
file — the default and `--output=app` wrap the bundle in a launcher that calls
`init({})` and discards the result, and `app.ports` is on that result. Nothing
here touches the DOM, so `node` loads the bundle unchanged.

`run.js` is the host: it registers the two task-port handlers at `init`,
subscribes to both outgoing ports, and sends one value into each incoming one.
From this directory, with the fork built (`devbox run build` in
`vendor/gren-lang/compiler`):

```bash
export GENG_BIN=../../vendor/gren-lang/compiler/geng
APP=../../vendor/gren-lang/compiler/app

node $APP make Main --output=out-core.js                                 # the fork
GENG_CORE_PASSES=none \
    node $APP make Main --output=out-nopasses.js                         # the fork, no Core passes (D169)
gren make Main --output=out-stock.js                                     # stock 0.6.6
```

`gren.json` pins the published `core` 7.4.2, which is stock's. To run the
fork's own `core`, point `gren-lang/core` at
`local:<repo>/vendor/gren-lang/core` in a copy of the project.

Each of those again with `--optimize`, and `node run.js out-*.js` for all six.
Every fork build prints this line:

```
toHost {"count":2,"extra":"e","label":"hello","note":null,"ok":true,"ratio":1.5,"tags":["a","b"]} | toHostBytes 3 [97,98,99] | ticks input=null | toHost {"count":3,"extra":{"deep":[1,2]},"label":"AGAIN:7","note":"4","ok":true,"ratio":3.25,"tags":["world"]}
```

Stock prints it with `toHostBytes 5 [45,45,97,98,99]` and `"note":"6"`, the
two places the port defect above shows.

Every field of the second `toHost` came back through a port: `count` and `ratio`
out of the decoded array, `extra` is a raw `Value` that made the round trip,
`note` is the length of the `Bytes` the host sent, `tags` holds the decoded
`name`, and `label` is the two task ports' answers.

The link summary is the other half of the evidence:

```bash
GENG_DUMP_LINK=link.txt node $APP make Main --output=out.js
```

```
ports 6
  Main.fromHost in json
  Main.fromHostBytes in bytes
  Main.shout task json -> json
  Main.ticks task () -> json
  Main.toHostBytes out bytes
  Main.toHost out json
```

That is link order, not alphabetical: `toHostBytes`'s converter is
`Basics.identity` and `toHost`'s pulls in half of `Json.Encode`, so the one with
less under it is ready first. And there is no `missing` line of kind `value`: a
port used to be one line each, and closing them is the half of §J3 item 5 that
§J11 left open.

## The upstream bug this found

`src/Ordering.gren` is a second, tiny program, and it is here rather than in
`corpus/` for the same reason `Main.gren` is: it has to be a whole program.
Stock 0.6.6 emits its port's `var` above the kernel `var _Platform_effectManagers
= {}` that the port registers itself in, so *loading* the bundle throws before
anything calls `init`:

```bash
gren make Ordering --output=ordering-stock.js
node -e "require('./ordering-stock.js')"   # TypeError: Cannot read properties of undefined
```

`browser-check/` is the same thing in a browser, which is what upstream will
want for a `browser`-platform application: `./build.sh` compiles `Ordering` with
both compilers, and `index.html` loads each bundle with a literal `<script
src=…>` — a `window` error handler above it, the page's own script below it —
and shows the two side by side.

```bash
cd browser-check && ./build.sh && python3 -m http.server 8000
# then open http://localhost:8000/
```

Serve it rather than opening the files directly: over `file://` a browser mutes
a script's error message to `Script error.`, so the failure still shows but the
message and line number do not.

What the left frame reports, in Firefox 153, is that the throw happens while the
bundle is being *evaluated* — `TypeError: can't access property "inp",
_Platform_effectManagers is undefined (ordering-stock.js:2113)` — and that
`window.Gren` is therefore never assigned, so `Gren.Ordering.init({})` cannot
run. The page's own script *does* run: a classic script's uncaught exception
aborts that script and nothing else, which is how the page is able to report at
all.

The fork does not fail, on either path.
`docs/upstream/compiler-a-port-is-emitted-before-its-kernel.md` is the report,
and `~/prj/gren-bug-reports/2026-09-06-port-emitted-early` is the standalone
copy that goes upstream — the same fifteen lines with a `devbox.json`, a bare
`index.html`, and a `run.sh` that builds and serves it so the throw shows in the
browser's own console;
the fix is one edge in the graph. `Main.gren` does not need it, and neither does
the same port on the `node` platform — both reach the kernel chunk down some
other edge long before the port. That is exactly why the bug had not been
noticed, and it is also why the reproduction has to be this small and on this
platform.

## What it cannot show

**That the two pipelines emit the same JavaScript.** They do not, in one place:
a `Maybe` payload decodes with `Json.Decode.nullable` on the Core path and with
`oneOf [ null Nothing, map Just d ]` inlined on the `Optimize` path. `core`
defines `nullable` as exactly that expression, so it is the same value —
`GENG_DEPS_GAP` measures the difference and finds nothing else — but §J4 already
says byte-identical JavaScript is not the gate, and this is the shape of thing
it meant.
