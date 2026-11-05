# The browser package

Status: **survey §BR1–§BR6, written 2026-11-05; §BR5 decided the same day as
D1072–D1078 (§BR7).** Building starts at §BR6 step 1. §BR5 had
seven questions for Gilbert, each with a leaning.

This is the first step of **D1066** (`open-items.md`): the collaboration site,
with its server in Geng on the BEAM and its front end in Geng in the browser.
Its plan (`~/prj/hangil-collab/PLANNING.md` §3.17) starts with a spike that
puts a small shared model on both ends of a WebSocket. Gilbert chose, on
2026-11-05, to build a minimal browser package first rather than drive the
spike's page from hand-written JavaScript, since the page is where Geng has
least.

Governing decisions: **D24** (the runtime hierarchy, `browser` in it),
**D271** (no TEA in `node`; TEA as a library goes with the browser package,
with "a command type of its own" to be checked against real programs),
**D272** (no ports: `@extern` and `Source` instead), **D273** (a task is the
only `main`, and none is accepted on `browser`), **F1/F2** (an extern returns
a `Task`; marshalling is the identity on JavaScript), **D77/D318** (a package's
`target` follows its extern rows).

---

## BR1 · What is true today, measured

**No browser program can be built.** A `runtime = "browser"` application with
`main : Task Never {}` and one `@extern(js, …)` is refused:

```
-- BAD MAIN TYPE ---------------------------------------------- src/Main.geng
I cannot handle this type of `main` value:
...
But I only know how to handle these types:
```

and the list is empty. `runtime = "any"` is refused the same way. The list is
`Core.Lower.Module.runnableOn`, where `P.Browser -> []` and only `P.Node`
answers `["Task Never {}"]`. That is D273 as written ("none on `browser`").
Probed with compiler `a8cbdba3`.

**The rest of the path is still there.** `terminal/Make.hs` already sends a
`browser` application with one `main` to `Generate.HtmlPage`, written as
`index.html`, and `--output=x.html` to the same shape
(`MakeHtmlOnlyForBrowserPlatform` refuses it elsewhere). `Html.sandwich` wraps
the bundle. None of it has run since D273, so whether the bundle the JS
backend writes today starts a task `main` in a page, without node's globals,
is not known. It is the first thing step 1 measures.

**Events already have a shape.** `node`'s `WebSocketServer` takes a
`Source msg` and a function that makes the `msg`, and its JavaScript delivers
with `l.events.emit(l.build(connection))` (`node/src/Ext/WebSocketServer.js`
line 38). A DOM event, a WebSocket message and an animation frame are the same
shape: a listener registered by a task, delivering into a `Source`, removed by
its handle.

**Stock Gren's browser package** (`gren-lang/browser` 6.0.2, BSD-3, from
Elm's): 8,050 lines of Gren and 2,417 of kernel JavaScript, of which
`VirtualDom.js` is 1,491. It stands on what the fork removed:

| part | stands on | in the fork |
|---|---|---|
| `Browser.sandbox`, `element`, `document`, `application` | `Platform.Program`, `Cmd`, `Sub` | deleted (D271–D278) |
| `Browser.Events`, `Browser.AnimationManager`, `Http` | `effect module` | refused (D272) |
| `Browser.js` (438 lines) | 19 uses of `_Platform_`/`_Scheduler_` | `Platform.js` is 159 lines; no mailbox |
| `VirtualDom.js` (1,491 lines) | its own names (187), `Json` (11), `Debug` (2), `Platform` (1), `Utils`, `Result` | `Json.js` deleted (`m1b-json.md` §O22); `Json.Decode` is Geng |

So the **virtual DOM is nearly self-contained** and could be carried as an
extern file, with its 11 uses of `Json` replaced by a call to a Geng decoder
passed in (a Geng function is a JavaScript function under F2). The
**architecture around it is not portable** and has to be written again over
tasks and `Source`, which is D271's registered item.

**Browsers to test in are on this machine.** Playwright's Chromium 1117,
Firefox 1449 and WebKit 2003 are in `~/.cache/ms-playwright`; Edge and Firefox
are installed. WebKit matters: the first user teaches in Safari as well as
Chrome.

## BR2 · What the first program needs

The collaboration site's front end, from its plan (`SCOPE-V1.md`, §3.8):

- **Now, for the spike:** a page that starts a task `main`; DOM built from
  Geng values and updated when they change; click, pointer and key events;
  a WebSocket client (open, send, messages in, close); a timer.
- **Soon after:** an element the virtual DOM leaves alone, for the board's
  canvas, which stays JavaScript for speed (§3.8 of the plan) and talks to Geng
  through externs; `requestAnimationFrame`; pointer events with pressure,
  tilt and coalesced points; the clipboard and file drop; a text overlay for
  input methods; local storage.
- **Later:** HTTP, navigation and URLs, audio recording (JavaScript the app
  already has), web push.

The UI around the canvas (toolbars, panels, the frame list, chat) is where a
TEA-shaped program fits. The canvas is not, and must be able to live inside one
without the diff touching it.

## BR3 · The program's shape: TEA over tasks and `Source`

Stock Gren's `Browser.element` is a record of `init`, `update`, `view` and
`subscriptions` handed to the runtime. Without `Program` it becomes a **task**
that runs the loop itself:

```gren
main : Task Never {}
main =
    Browser.element
        { node = "app"
        , init = init
        , update = update
        , view = view
        }
```

and `Browser.element` is ordinary Geng: make a `Source msg`, render
`view model` into the node, wait on `Source.next`, run `update`, render again,
start the update's tasks. The virtual DOM's event handlers emit into the same
`Source`. What D271 left open is **what `update` hands back besides the
model**, and **what becomes of `subscriptions`**.

- **The command.** Three shapes:
  1. `{ model : model, command : Command msg }`, an opaque `Command` with
     `none`, `batch` and `perform : Task Never msg -> Command msg`. Stock's
     shape with a new name; each task's result goes into the loop's `Source`.
  2. `{ model : model, tasks : Array (Task Never msg) }`, with no new type. As
     plain as it gets, and an empty array is `none`.
  3. `update` is itself a task: `msg -> model -> Task Never model`. Simplest,
     but a slow task (a WebSocket send waiting, an HTTP request) holds the loop,
     and nothing is drawn until it ends.
- **Subscriptions.** Stock's `subscriptions : model -> Sub msg` is re-read after
  every update and diffed, which needs the effect managers D272 removed. Over
  `Source` a listener is a task that registers it and answers a handle to
  remove it, as `WebSocketServer.onConnection` does. So a program could
  subscribe in `init` or `update` through a command, and keep the handle in its
  model. That drops `Sub` entirely, at the price of the program removing what
  it added.

## BR4 · Where the virtual DOM comes from

- **Carry stock's `VirtualDom.js`** as the package's extern file: `Html msg` is
  an opaque JavaScript value made by `@externPure` constructors, and `render`
  and the diff are externs. 1,491 lines proven over Elm's and Gren's years; the
  changes are the `Json` calls, the one `Platform` use, and the event handler's
  way back, which becomes `source.emit`.
- **Write the diff in Geng.** All of it in Geng, with only DOM calls as
  externs, so it would also run under WASM later. More work, and the place where
  stock's years of fixes (input fields, keyed nodes, `Html.Lazy`) would have to
  be found again.

## BR5 · Questions for Gilbert

1. **A browser `main`.** Leaning: `Task Never {}` on `browser`, as on `node`
   (`runnableOn`); `make` writes a script that starts `main` on load, and
   `--output=x.html` the page around it as today. Amends D273.
2. **Where it lives.** Leaning: `packages/browser` in this repository,
   `github.com/geng-language/browser`, `runtime = "browser"`, beside `beam`
   and `os`; stock's licence notice kept for the carried JavaScript.
3. **The command type** (§BR3). Leaning: shape 1, an opaque `Command msg`
   with `none`, `batch` and `perform`. It keeps stock's programs recognizable,
   and the type is where a later kind of command would go.
4. **Subscriptions** (§BR3). Leaning: no `Sub`. Listeners are tasks that
   answer a handle, started through `Command.perform`; the program removes what
   it added. To revisit if real programs leak listeners.
5. **The virtual DOM** (§BR4). Leaning: carry `VirtualDom.js`. A Geng diff can
   come with WASM, when there is a reason.
6. **The first step's scope.** Leaning: the browser `main`; `Html`,
   `Html.Attributes`, `Html.Events`; `Browser.element` and `Browser.sandbox`;
   a `WebSocket` client over `Source`; `Html.foreign`, an element the diff
   leaves alone, for the canvas. Not yet: `Http`, `File`, storage,
   navigation, `Svg`, `Html.Lazy`.
7. **Testing.** Leaning: a gate, `harness/browser.py`, that builds each
   `corpus/browser/` case and runs it in Playwright's Chromium, Firefox and
   WebKit, comparing what the page writes to an expected file, as `run.py`
   does for the other targets. Real engines rather than jsdom, since WebKit is
   one the first user depends on.

## BR6 · Steps, once §BR5 is answered

1. **A browser `main`** (Q1): the compiler change, and one corpus case that
   writes to the page from a task, run in the three engines. Measures §BR1's
   open point, whether today's bundle runs in a page at all.
2. **The test gate** (Q7), so every later step lands with its cases.
3. **`Html` over the carried virtual DOM** (Q5): static pages first, then
   events into a `Source`.
4. **`Browser.element` and `Browser.sandbox`** with the command type (Q3, Q4).
5. **`WebSocket`** and **`Html.foreign`** (Q6), the last two things the
   collaboration spike needs.
6. Then the spike itself, in `hangil-collab`, and what it finds comes back
   here.

## BR7 · The decisions

Gilbert took all seven leanings on 2026-11-05, after seeing §BR3's
subscriptions written out (the example below). They are D1072 to D1078.

- **D1072** (Q1) — **A browser `main` is `Task Never {}`**, as on `node`.
  `runnableOn` answers it for `P.Browser`; `make` writes a script that starts
  `main` when it loads, and `--output=x.html` the page around it. Amends D273,
  which accepted none on `browser`.
- **D1073** (Q2) — **The package is `packages/browser`**, named
  `github.com/geng-language/browser`, `runtime = "browser"`. The JavaScript
  carried from `gren-lang/browser` keeps its BSD-3 notice.
- **D1074** (Q3) — **`update` answers `{ model, command : Command msg }`.**
  `Command` is opaque, with `none`, `batch` and `perform : Task Never msg ->
  Command msg`; each task's result goes into the loop's `Source`.
- **D1075** (Q4) — **No `Sub`.** A listener is a task that registers on a
  `Source` and answers a `Listener`, and the program removes it:

  ```gren
  Command.listen : (Source msg -> Task Never Listener) -> (Listener -> msg) -> Command msg
  Command.remove : Listener -> Command msg

  Browser.Events.onResize : (Int -> Int -> msg) -> Source msg -> Task x Listener
  ```

  `Command.listen` hands the loop's own `Source` to the task and sends the
  handle back as a `msg`, so the program keeps it in its model. A WebSocket
  connection is a listener of the same shape (`WebSocket.connect url
  { onOpen, onMessage, onClose }`), closed by `Command.remove`. Its costs,
  accepted: a listener the program forgets stays, and the handle arrives one
  message after the command, so a program that must not start two keeps a
  "starting" state.
- **D1076** (Q5) — **The virtual DOM is stock's `VirtualDom.js`, carried** as
  the package's extern file. A diff written in Geng waits for a reason, WASM
  the likeliest.
- **D1077** (Q6) — **The first step's scope** is the browser `main`; `Html`,
  `Html.Attributes`, `Html.Events`; `Browser.element` and `Browser.sandbox`;
  `WebSocket` over `Source`; `Html.foreign` for an element the diff leaves
  alone. `Http`, `File`, storage, navigation, `Svg` and `Html.Lazy` wait.
- **D1078** (Q7) — **A gate, `harness/browser.py`**, builds each
  `corpus/browser/` case and runs it in Playwright's Chromium, Firefox and
  WebKit, holding what the page writes to an expected file.
