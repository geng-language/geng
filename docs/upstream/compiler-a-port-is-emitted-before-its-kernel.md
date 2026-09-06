# A port's definition can be emitted before the kernel code it calls

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, node 22

## Summary

A `port` compiles to a `var` whose initializer calls `_Platform_incomingPort`,
`_Platform_outgoingPort` or `_Platform_taskPort`. All three read module-level
`var`s that live in the same kernel chunk — `_Platform_effectManagers` and
`_Platform_taskPorts` — so that chunk has to have run first.

Nothing makes it run first. `Optimize.Module.addPort` records only the
*converter's* dependencies on the port's graph node:

```haskell
Can.Incoming _ payloadType _ ->
  let (deps, fields, decoder) = Names.run (Port.toDecoder payloadType)
      node = Opt.PortIncoming (Port.isBytes payloadType) decoder deps
   in addToGraph (Opt.Global home name) node fields graph
```

`deps` is what `Json.Decode.string` and friends need. The kernel `Platform`
module — which `Generate.JavaScript.generatePort` is about to emit a call
into — is not in it, so `Generate.JavaScript` is free to emit the port's `var`
before the chunk that defines what the call reads.

Whether it does depends on the rest of the program, because the emission order
is a traversal of the dependency graph and the port is being ordered against
edges it has no place in. When it goes the wrong way the program does not
start:

```
TypeError: Cannot read properties of undefined (reading 'inp')
    at _Platform_checkPortName (min.js:2113:31)
    at _Platform_incomingPort (min.js:2189:3)
    at min.js:1790:32
```

`--optimize` makes no difference; the graph is the same.

## Reproduction

`gren.json` is a `browser` application depending only on `gren-lang/core`
7.4.2 — see below for why the platform is `browser` and not `node`. The file is
kept in this repository as `bench/ports/src/Ordering.gren`; with the module
renamed it is:

```gren
port module Main exposing (main)

import Platform


port inp : (String -> msg) -> Sub msg


main : Program {} {} String
main =
    Platform.worker
        { init = \_ -> { model = {}, command = Cmd.none }
        , update = \_ model -> { model = model, command = Cmd.none }
        , subscriptions = \_ -> inp identity
        }
```

```console
$ gren make Main --output=min.js
Success! Compiled 1 module.

$ node -e "require('./min.js')"
TypeError: Cannot read properties of undefined (reading 'inp')
```

Loading the bundle is enough; nothing has to call `init`. In the emitted file:

```console
$ grep -n "incomingPort('inp'\|^var _Platform_effectManagers" min.js
1790:var $author$project$Main$inp = _Platform_incomingPort('inp', $gren_lang$core$Json$Decode$string, false);
1877:var _Platform_effectManagers = {};
```

The port's `var` is 87 lines above the assignment it depends on. The `2113` in
the trace is a third line — `if (_Platform_effectManagers[name]) {` inside
`_Platform_checkPortName`, which is where the read happens. The `var` at 1877 is
hoisted, so the name exists by the time line 1790 runs; it has just not been
assigned, and `undefined[name]` throws.

The bug is not universal, because the order is a traversal of the whole
program's graph and a bigger program is likely to reach the kernel chunk down
some other edge first. Which way it goes is not the port's to choose either way.

Three programs that do **not** trip it, for that reason:

- the same program with an outgoing port instead — `port out : String -> Cmd
  msg`, sent from `init`;
- `bench/ports/src/Main.gren`, which has six ports in it;
- **the same port on the `node` platform.** `Node.defineProgram` reaches a great
  deal of `core` and `node` before it reaches the port, and the chunk comes out
  first by a wide margin: `var _Platform_effectManagers = {}` at line 667 and the
  port's `var` at line 3185.

That last one is why the reproduction is a `browser` application. It is not a
browser-specific bug — nothing here touches the DOM, and `Platform.worker` is
`gren-lang/core`'s — it is that a program small enough to trip the ordering is
only reachable on the platform where `Platform.worker` is the entry point. Two
further reasons the `node` platform would hide it even if the order went the
other way: `gren make` on that platform wraps the whole bundle in `try { … }
catch (e) { console.error(e) }` (`Generate.Node.sandwich`) unless `--output`
names a `.js` file, so a load-time throw is printed and the process still exits
0; and the wrapper calls `init({})` and discards the result, so `app.ports` is
unreachable and nobody writes such a program in the first place.

### In a browser

Loading the bundle under `node` is only a convenient way to show the throw; an
ordinary `<script>` tag fails the same way, at the same line. `bench/ports/browser-check/`
in this repository is that page, and
`~/prj/gren-bug-reports/2026-09-06-port-emitted-early` is the standalone,
upstream-facing copy of the whole reproduction — fifteen lines of Gren, a
`devbox.json` and a `run.sh` that builds and serves it — the same `Ordering.gren` compiled twice, each
bundle loaded by a literal `<script src=…>` with a `window` error handler
installed above it and the page's own script below it:

```
error while evaluating the bundle   TypeError: can't access property "inp",
                                    _Platform_effectManagers is undefined
                                    (ordering-stock.js:2113)
window.Gren after the bundle        undefined — the bundle never reached its last line
Gren.Ordering.init({})              TypeError: can't access property "Ordering",
                                    window.Gren is undefined
```

(Firefox 153, served over HTTP. Over `file://` the message is muted to `Script
error.`, as it is for any cross-origin script; the other two rows are
unaffected.)

**What the page does not show, and an earlier draft of this file wrongly
claimed, is that the page stops.** It does not: a classic script's uncaught
exception aborts *that* script and nothing else, so every later `<script>` on
the page still runs — which is how the page above is able to report at all. What
is lost is `Gren` itself. The bundle's last statement is the
`_Platform_export({…})` that assigns it, evaluation never reaches that line, and
so nothing on the page can start the program.

## The fix

Record the kernel module the generated call lands in, alongside the converter's
dependencies. In `compiler/src/Optimize/Module.hs`:

```haskell
withPlatform :: Set.Set Opt.Global -> Set.Set Opt.Global
withPlatform = Set.insert (Opt.toKernelGlobal Name.platform)
```

and wrap the `deps` of all four `addPort` branches in it. With that edge in the
graph the chunk is emitted first, the reproduction above loads, and the ports
work.

`Opt.Manager` has the same shape of omission — `generateManager` emits calls to
`_Platform_leaf` and `_Platform_createManager` and the node carries no
dependency on the kernel `Platform` module either. It has not been observed to
misorder, because a manager is only ever reached through `core` code that names
that module anyway, but the edge is missing there for the same reason and adding
it would cost nothing.
