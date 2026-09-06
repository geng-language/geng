# Both halves of the manager lowering, running

A program the corpus cannot hold. A corpus case is `module Case exposing
(results)` with no effects in it, and reaching an effect manager at all takes a
program with a runtime under it — so nothing in `corpus/` exercises
`docs/m1a-js-on-core.md` §J11 except by accident. `Task`'s manager is linked by
every case, because `Task.execute` is on the path from any `main`; no other one
is.

`src/Main.gren` reaches three:

- **`Random`** and **`Task`**, `command` managers.
- **`Time`**, a `subscription` manager — the only way to make one live is to
  return it from `subscriptions`, so this needs a full `Node.defineProgram`
  rather than a `SimpleProgram`.

It ticks three times, rolls a die on each tick, prints one line and exits. The
subscription goes to `Sub.none` once the ticks run out, so the manager is torn
down and node's event loop has nothing left to wait for — the program ends on
its own rather than being killed.

What it prints says nothing about *which* numbers came out. The point is that
both managers ran, so the observable answer is the same on every path rather
than random.

## Running it

From this directory, with the fork built (`devbox run build` in
`vendor/gren-lang/compiler`):

```bash
export GREN_BIN=../../vendor/gren-lang/compiler/gren
APP=../../vendor/gren-lang/compiler/app

node $APP make Main --output=out-hs                                     # Optimize path
GENG_JS_FROM_CORE=1 node $APP make Main --output=out-core               # Core
GENG_JS_FROM_CORE=1 GENG_CORE_PASSES=case,tailcall \
    node $APP make Main --output=out-passes                             # Core, both passes
gren make Main --output=out-stock                                       # stock 0.6.6
```

Each of those again with `--optimize`, and `node out-*` for all eight:

```
ticks=3 rolls=3 before=2
```

The link summary is the other half of the evidence:

```bash
GENG_DUMP_LINK=link.txt GENG_JS_FROM_CORE=1 node $APP make Main --output=out
```

```
managers 3
  Random cmd gren-lang/core:Random.init, …
  Task   cmd gren-lang/core:Task.init, …
  Time   sub gren-lang/core:Time.init, …, gren-lang/core:Time.subMap
```

and no `missing` line of kind `value`.

## What it cannot show

**An `Fx` manager** — one declaring both a `command` and a `subscription`. No
package in existence has one: eleven `effect module`s across `core` and `node`,
every one of them one or the other. `effect module` is also refused outside the
`gren-lang` organization, so this program cannot declare its own. The `Fx` shape
is unit-tested instead, in `tests/Core/ProgramSpec.hs` in the fork.

**That the five functions are emitted before the entry that reaches them.** True
of every build here, and true because `Core.Program` makes it an edge rather
than a root — which is a property of the graph, so it is a unit test too.
