# The browser package

Status: **survey §BR1–§BR6, written 2026-11-05; §BR5 decided the same day as
D1092–D1098 (§BR7); steps 1 and 2 built (§BR8), step 3 (§BR9, §BR10), step 4
(§BR11, §BR12), step 5 (§BR13), so D1097's scope is built; step 3's
question on events decided as D1099 (§BR9.1). `Svg` is §BR15 (Dnene140). Data
for `init`, and `Browser.Storage`, are §BR16 (2026-12-09, Dnene141);
listeners that prevent the default are §BR17 (Dnene142).** §BR5 had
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
subscriptions written out (the example below). They are D1092 to D1098.

- **D1092** (Q1) — **A browser `main` is `Task Never {}`**, as on `node`.
  `runnableOn` answers it for `P.Browser`; `make` writes a script that starts
  `main` when it loads, and `--output=x.html` the page around it. Amends D273,
  which accepted none on `browser`.
- **D1093** (Q2) — **The package is `packages/browser`**, named
  `github.com/geng-language/browser`, `runtime = "browser"`. The JavaScript
  carried from `gren-lang/browser` keeps its BSD-3 notice.
- **D1094** (Q3) — **`update` answers `{ model, command : Command msg }`.**
  `Command` is opaque, with `none`, `batch` and `perform : Task Never msg ->
  Command msg`; each task's result goes into the loop's `Source`.
- **D1095** (Q4) — **No `Sub`.** A listener is a task that registers on a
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
- **D1096** (Q5) — **The virtual DOM is stock's `VirtualDom.js`, carried** as
  the package's extern file. A diff written in Geng waits for a reason, WASM
  the likeliest.
- **D1097** (Q6) — **The first step's scope** is the browser `main`; `Html`,
  `Html.Attributes`, `Html.Events`; `Browser.element` and `Browser.sandbox`;
  `WebSocket` over `Source`; `Html.foreign` for an element the diff leaves
  alone. `Http`, `File`, storage, navigation, `Svg` and `Html.Lazy` wait.
- **D1098** (Q7) — **A gate, `harness/browser.py`**, builds each
  `corpus/browser/` case and runs it in Playwright's Chromium, Firefox and
  WebKit, holding what the page writes to an expected file.

## BR8 · Steps 1 and 2 built: a browser `main`, and the gate

Built 2026-11-05.

**The compiler** (`Core.Lower.Module`, `Generate.Html`, `Generate`,
`terminal/Make.hs`):

- `runnableOn P.Browser` is `["Task Never {}"]`, and `mainOf` accepts a task
  on every platform that `runnableOn` gives one (`runsTasks`), so `browser`
  and `node` classify `main` by the same rule and the same `BadTask` report
  (D1092).
- `--output=x.js` on `browser`, with one `main`, writes a new shape,
  `BrowserScript`: the bundle and `this.Gren.Main.init({})` after it, a
  classic script since the bundle finds its global through `this`. Before,
  it wrote `Bare`, which starts nothing.
- The page (`index.html`, `--output=x.html`) loses what TEA left: the
  `<pre id="gren">` node it rendered into, the body's zero margin, and
  "Initialization Error" with its comment about bad flags. It calls
  `init({})`; a crash in the task's first slice is thrown inside that call,
  and the page shows it in a `<pre>` and throws it again.

**What §BR1 left open, measured:** the bundle the JS backend writes for `node`
runs in a page unchanged. `_TaskPrim_runMain` already asks whether `process`
exists before it touches it, so in a browser it neither exits when `main`
ends nor installs node's crash and stall handlers. A crash after the first
slice is an uncaught error in the console, as any page's is; a `main` that
ends leaves the page as it is. Whether a browser program should hear that its
`main` stalled (node's `beforeExit`) has no answer in a browser: there is no
point at which nothing else can happen.

**The gate** (`harness/browser.py`, D1098): `corpus/browser/task-main`, a
`main` that writes a line, sleeps and writes another, passes in Chromium and
Firefox in both shapes, 4 of 4.

**WebKit does not start on this machine yet.** Playwright 1.44's build
(`webkit-2003`, already in `~/.cache`) wants Ubuntu 22.04's ICU 70 and libvpx
7, where Linux Mint 22.3 has 74 and 9; 1.64.1's (`webkit-2370`) wants only
`libavif16`, which needs `sudo apt-get install`. Until it is installed the
gate reports `UNAVAILABLE webkit` and fails, and runs with
`-e chromium -e firefox`. Playwright 1.64 needs node 20, so the runner uses
the devbox's node 22, not the system's 18.

## BR9 · Step 3, first half: static `Html`

Built 2026-11-05: `packages/browser`, with `Browser`, `Html` and
`Html.Attributes` exposed and `VirtualDom` behind them.

**The carried virtual DOM** (`src/Ext/VirtualDom.js`, D1096). Stock's render,
diff and patch code is unchanged from `organizeFacts` on, about 1,100 lines.
What changed is listed at the top of the file:

- the kernel splicer's tag constants are plain variables, curried
  `F2`/`A2` calls are plain calls (D194), and the PROD/DEBUG blocks are
  stock's PROD path;
- `init`, the `href` diversion (both `Browser.application`'s) and the
  `lazy` family (D1097 leaves `Html.Lazy` out) are not carried;
- an event handler is `{ passive, run }`, where `run(event)` answers
  `{ message, stopPropagation, preventDefault }` or `null`, in place of
  stock's Json decoder of four kinds, since the Json kernel is gone
  (`m1b-json.md` §O22) and a Geng `Json.Value` does not cross (D192);
- the root event node emits into the program's `Source` (D1095);
- the functions at the end are the rows: pure ones build nodes and
  attributes as host values, `mount` and `redraw` are tasks.

Every Geng value the virtual DOM holds is an `Extern.Handle`, wrapped in
`VirtualDom.Node`, `Attribute` and `View`; `Html.Html` and `Html.Attribute`
are aliases of the first two. A keyed node's kids cross as two arrays, since a
`{ key, node }` record does not.

**`Html`** has `text`, `node`, `map` and 66 element functions with stock's
names (`main_` for `<main>`). **`Html.Attributes`** has `attribute`, `style`,
`property`, `classList` and stock's common ones, `value`, `checked` and the
other state an element shows set as properties. `property` takes a
`Json.Encode.Value` and hands JavaScript its text, which `JSON.parse` reads:
`Json.Value.foldHost` would do it without the text, but `Json.Value` is not
exposed and the register already holds `foldHost` as dead code to delete.

**`Browser.view : String -> Html Never -> Task x {}`** draws a page that does
not change. It is not in D1097's list; it is the smallest program that shows
`Html` working, and what `main : Html msg` was before D273. `mount` takes the
element with the id, or a new `<div>` with it at the end of the body when the
page has none, so a case runs in the page `geng make` writes without HTML of
its own.

**The gate holds the DOM as well as the text.** `run.mjs` prints the body's
text, then `--- html` and its HTML with the scripts and the whitespace beside
them removed, so the page and script shapes compare equal. Measured on the
way: Chromium and WebKit write a `style` attribute after the element's
others when they serialize, and Firefox where it was set, so a case gives a
styled element no other attribute. `corpus/browser/html-static` (elements,
escaped text, an attribute, a property that reflects as `lang`, a style,
Chinese text) passes beside `task-main`: 12 of 12, three engines, two shapes.

**An upstream bug, found in the carrying:** stock's `_VirtualDom_mapHandler`
discards the decoder it maps, so an event attribute through
`Html.Attributes.map` throws on the event and sends nothing. Reproduced against
stock 0.6.6 and `gren-lang/browser` 6.0.2, and still in `main`
(`upstream/browser-mapattribute-drops-the-decoder.md`, not filed).

### BR9.1 · A question for Gilbert: what an event handler decodes

Stock's `Html.Events.on : String -> Json.Decode.Decoder msg -> Attribute msg`
runs a JSON decoder over the live event object, which works because stock's
`Json.Value` *is* any JavaScript value. The fork's is a Geng tree (`m1b-json.md`
D212), and an event is not one: it is large and refers back to itself
(`event.target.ownerDocument…`), so it cannot be walked into a tree whole.

- **A. A decoder of events, over the live event.** `Html.Events.Decoder a`,
  with `Json.Decode`'s names (`field`, `at`, `string`, `int`, `float`,
  `bool`, `succeed`, `fail`, `map`, `map2`, `andThen`, `oneOf`), written in
  Geng over an opaque `Event` handle. Its primitives are pure externs that
  read one property of the live object, handed `Just` and `Nothing` to answer
  with (D192). Only what a handler asks for is read, so a `pointermove` at
  120 Hz costs what its handler reads. A program ported from stock changes an
  import, `Json.Decode` to `Html.Events.Decoder`.
- **B. The event walked into a `Json.Value`,** to a fixed depth and only
  through own and prototype properties that are data, and stock's decoders run
  unchanged. What a handler can see is then whatever the walk took, the cost
  is the whole walk on every event, and the depth is a number nobody can pick
  well (`target.value` is depth 2, `target.files[0].name` is 4).
- **C. No general decoder:** `onClick`, `onInput`, `onCheck`, `onSubmit` and a
  pointer record, each built in JavaScript with builders handed in. Simplest,
  and the first event nobody listed needs a package change.

*Leaning:* **A**, with C's functions written over it as stock's are
(`onInput = on "input" (at [ "target", "value" ] string |> map tagger)`).
`Event` would also carry `stopPropagation` and `preventDefault` as stock's
`custom` does. The question decides step 3's second half.

**Decided 2026-11-05 as D1099: A.** Gilbert took the leaning. An event
handler decodes the live event with `Html.Events.Decoder`, Geng over an opaque
handle, with `Json.Decode`'s names; `onClick`, `onInput` and the rest are
written over it. Since a handler can only be tested by a program that reads
its messages, step 3's second half builds `Browser.sandbox` too, which needs
no `Command`; step 4 is then `Browser.element` and the command type.

## BR10 · Step 3, second half: `Html.Events`, and `Browser.sandbox`

Built 2026-11-05 under D1099.

**`Html.Events`** has stock's handlers (`on`, `stopPropagationOn`,
`preventDefaultOn`, `custom`, the mouse ones, `onInput`, `onCheck`,
`onSubmit`, `onBlur`, `onFocus`) and a `Decoder` with `Json.Decode`'s names:
`succeed`, `fail`, `field`, `at`, `index`, `length`, `string`, `int`,
`float`, `bool`, `nullable`, `map` to `map3`, `andThen`, `oneOf`, `maybe`, and
`targetValue`, `targetChecked`, `keyCode`, `key`. A decoder is Geng,
`Decoder (Handle -> Result String a)`, over the live event; its primitives are
pure externs in `Ext/Events.js` that read one property and answer through the
`Just` and `Nothing` Geng hands them (D192). `int` takes a number only when it
is a 32-bit integer (D2). **`value : Decoder Handle`** is new: the host value
itself, so a handler can hand a pointer event or a `File` to an extern, which
the canvas will need. A handler's `run` answers what `Ext/Events.js`'s
`handled` builds, or `ignored`'s `null` when the decoder fails, and the event
then does nothing. `onInput` stops propagation and is passive; the
`preventDefault` handlers are not passive, as stock's are not.

**`Browser.sandbox`**, `{ node, init, update, view }`, is a task: it mounts
the node, draws, and loops on `Source.next`, drawing after every message. It
draws at once where stock waited for an animation frame, which step 4 can add
when a program sends many messages a frame. **`Html.Attributes.map`** joins,
since it is what stock's bug is about.

**The gate acts on a page:** a case's `case.json` can list `actions` (`click`,
`fill`, `press`, `check`), which `run.mjs` does in order, each once the page
has settled, and what is held is the page after the last.

**Two cases, 24 of 24 with the earlier two, in all three engines and both
shapes:**

- `events-click`: a counter, through `onClick`, `Html.map` and
  `Html.Attributes.map`, reaches 111 from `+1 +1 -1 +10 +100`. The last
  button is the one stock's `mapHandler` breaks.
- `events-forms`: typing `田添 Tiantian` reaches `onInput`; Enter is seen by
  `on "keydown" (map Key key)`; a checkbox by `onCheck`; a button that stops
  propagation is counted and its parent is not, one that does not is counted
  by both, and one whose decoder fails sends nothing while its parent still
  hears the click; `oneOf` falls through a missing `dataset` key to a present
  one. The form is submitted twice, by Enter in its input (the browser's
  implicit submission) and by its button, and the page does not reload,
  which is `onSubmit`'s prevention.

`geng fmt` formats the package and the cases.

## BR11 · Step 4: `Browser.element`, `Command` and `Browser.Events`

Built 2026-11-05 under D1094 and D1095.

**`Command`** is `none`, `batch`, `perform`, and the listeners: `Listener`,
`listener : Task Never {} -> Listener` (a listener that this task removes),
`listen` and `remove`. Its representation is `Command.Internal`, not
exposed: an array of `Source msg -> Task Never {}`, each started by
`Process.spawn` after `update` answers, so a slow command holds up neither
the loop nor the others. `listener` is exposed because an application's own
externs make listeners too (the canvas will), and core's `Time.every` already
has the shape: `Time.every n source Tick |> Task.map (\t -> Command.listener
(Time.cancel t))`.

**Found: Geng cannot emit into a `Source`.** Core's `Source` has `new`,
`next` and `close`, since the host pushes and Geng pulls (`ffi.md` F4, D71).
A command's result has to reach the loop's `Source`, so `Command.Internal`
carries a one-line extern, `emit`, that calls the handle's own `emit`. A
Geng-side `Source.emit` (or `send`) would belong in core, on every target;
registered here, not built, since the browser is the first program to need
it.

**Not built: `Command.map`.** Mapping a command's messages needs a `Source`
whose messages are mapped on the way in, which Geng cannot make, and nothing
in the first program asks for it. It waits for the core question above.
*Both answered by §BR12: core has `Source.emit` and `Source.deliver`
(`source-emit.md`, D1100), the extern is gone, and `Command.map` is built.*

**`Browser.element`**, `{ node, init : { model, command }, update, view }`,
starts `init`'s command once its node is mounted and every `update`'s command
after the update, and draws after every message as `sandbox` does.

**`Browser.Events`**: `onResize`, `onAnimationFrame`, `onVisibilityChange`,
and `onKeyDown`, `onKeyUp`, `onClick`, `onMouseMove`, `onMouseDown`,
`onMouseUp` on the document, each over an `Html.Events.Decoder`. Each is
`… -> Source msg -> Task x Listener`, for `Command.listen`. `Html.Events`
gains `decodeValue`, which they decode with and which an application can use
on a handle it kept. **D1095's example changes shape:** a Gren constructor
takes one argument, so `Resized Int Int` cannot be declared, and `onResize`
hands its tagger `{ width, height }`, built on the Geng side since a record
does not cross (D192).

**The gate's runner** gains `key` (a key pressed with nothing focused),
`resize` and `wait` (until an element exists, so a case can wait for a slow
command without a fixed delay).

**Two cases, 36 of 36 with the earlier four, three runs in a row:**

- `element-commands`: `init`'s command logs `loaded`; a command that sleeps
  2.5 s is started, then a batch of two that sleep 0 and 10 ms, and the log
  ends `fast a, fast b, slow`, so the slow one held up nothing. (600 ms at
  first; with all the gates at once, on 2026-11-06, Playwright's second
  click in Firefox once came after it, and the log began `slow`.)
- `element-listeners`: a resize before `listen` is not seen, two after it are,
  one after `remove` is not; a key listener started by `init` hears `q` and
  `ArrowLeft`.

What step 5 adds is the last of D1097: `WebSocket` over `Source`, and
`Html.foreign` over the carried virtual DOM's custom nodes.

## BR12 · The workaround gone: `Source.emit`, and `Command.map`

Built 2026-11-05, after `source-emit.md` (D1100–D1102) gave core
`Source.emit` and `Source.deliver`.

**`Command.Internal`'s extern is deleted** (`Ext/Command.js` with it). A
command's result reaches the loop with `Source.emit`: one that comes after the
program's source is closed is dropped, since the program has stopped and
nothing is wrong.

**A command's pieces keep what they were made from:** `Run (Task Never msg)`
for `perform`, `Stop (Task Never {})` for `remove`, and `Listen { start,
toMsg }` for `listen`. That is what lets **`Command.map`** turn a command's
messages without a source of its own for anything but a listener: a task is
`Task.map`ped, a stop is unchanged, and a listener gets a source of its own
whose events a forwarding process reads and `deliver`s into the program's with
`f` applied. Removing the listener closes that source too, so the forwarder
drains it and ends; if the program's source is closed first, `deliver` fails
with `Closed`, and the forwarder closes the listener's source and ends rather
than reading it for as long as the listener lives. This replaces §BR11's
sketch, which gave every mapped piece a source.

`corpus/browser/element-command-map`: a part of a program with messages of its
own, whose `init` performs a task and starts a resize listener and whose stop
removes it, mapped into the program by `Command.map` and `Html.map`. The task's
result arrives, two resizes come through the mapped listener, and one after the
removal does not. 42 of 42, three runs in a row.

## BR13 · Step 5: `WebSocket`, and `Html.foreign`

Built 2026-11-05, the last of D1097's scope.

**`WebSocket`** is D1095's listener. `connect url { onOpen, onMessage,
onClose }` is a task for `Command.listen`, and `Command.remove` closes the
connection (code 1000). Three choices the decisions left open:

- **The connection arrives with `onOpen : WebSocket -> msg`**, and `send :
  WebSocket -> String -> Task x {}` takes it. A program has nothing to send
  with until the connection is open, so the browser's `InvalidStateError` for
  a send before open cannot happen. A send after close is dropped, as the
  browser's own is and as `Source.emit` is: the `onClose` says so.
- **Every connection ends with one `onClose`**, `{ code, reason, clean }`,
  unless the program removed it first: after `Command.remove`, nothing more
  arrives, the removal's own close among it. A URL the browser refuses
  (`new WebSocket` throws `SyntaxError`) is a connection that failed, code
  1006 and not clean, after the listener's handle, so a program has one way
  to hear that a connection ended rather than a failed task as well.
- **Text only.** A binary message is not delivered. `Bytes` across the
  boundary is its own question, and the spike's messages are text; the
  collaboration site's CRDT updates will want binary, and that is when to
  build it.

**`Html.foreign tag attributes`** is the carried virtual DOM's custom node
with no model: its render makes the element, and its diff answers no patch,
so the diff keeps its attributes, properties, styles and handlers current and
never looks inside. The render is one function per tag, since the diff
redraws a custom node whose render changed: a changed tag is a new element.
A value reaches the element through `Html.Attributes.property`, which a custom
element takes with a setter, and the element speaks through an event of its
own (`CustomEvent`, decoded with `Events.at [ "detail", … ]`). The element is
also new when the diff no longer finds it in the same place among its
siblings, which a custom element hears through `connectedCallback` and
`disconnectedCallback`; the documentation says to give it a place that does
not move. That is the board's channel for the collaboration site: the canvas
stays JavaScript, a custom element, and Geng hands it the frame and hears its
strokes.

**The gate's runner** gains a WebSocket server of its own, for a case that
asks for it (`"websocket-server": true`): Playwright's `routeWebSocket`, on
`ws://geng.test/`, which echoes each message, closes `/refuse` at once with
4004, and takes `server-send` and `server-close` actions. Only such a case has
it, since Playwright does it by putting a `WebSocket` of its own in the page,
and **found:** that one neither refuses a URL the browser's own refuses nor
reports anything at all for a URL it does not route. `wait` now waits for the
element to be attached, not visible, as its comment always said, so an empty
marker counts. And a case may have **`expected.<engine>.txt`** for an engine
whose page shows something the others' do not. **Found:** WebKit reports a
refused WebSocket URL as an error the page threw, `/geng.test/`, though the
extern caught it; the program's own output is the same in all three.

**Not in the gate:** a connection to a port with no server. Each engine logs a
console error of its own words for it, and one is a blocked-port list rather
than a refusal, so it would be three expected files of browser messages. Its
path is the browser's `onclose`, which `/refuse` already takes.

**Three cases, 60 of 60 with the earlier seven, three runs in a row:**

- `websocket-echo`: the connection opens and the program sends `hello`; its
  echo, a second send, a message from the server, and the server's close
  (4001, `bye`, clean) each arrive once; a refused connection closes with
  4004; a second connection opens and is removed, and a send after the
  removal brings nothing back.
- `websocket-failed`: `ftp://` closes once, 1006, not clean.
- `foreign-element`: a custom element draws inside itself; two redraws with a
  new `frame` property leave its drawing, connected once, showing `frame 2`;
  two clicks on it come back as `stroke` events with their counts; and an
  element whose tag the program changes is made anew, empty.

What is next is D1066's spike itself, in `hangil-collab/spike/beam/`.
*Built the same day: `collab-spike.md`.*

## BR14 · Where `VirtualDom.js` now differs from stock's

The survey of gren-lang's open issues (`gren-open-issues.md` §GI5) found the
carried virtual DOM's render, diff and patch bugs, and §GI10 fixed the ones
it put before 0.1.0. So the file is no longer stock's line for line
(D1096). The differences:
- facts are applied after an element's children, and attributes, then
  properties with `value` and `checked` last, then styles and events;
- a removed style sends every style the view still has, and a style starting
  `--` is a custom property;
- a removed string property removes its attribute;
- an attribute with no name is dropped, and a property with only a getter is
  not set;
- `checked` is held during a click on the element itself;
- the listeners of a subtree the view drops are retired before it leaves;
- an `input` whose `type` changes is drawn anew.

`Html.Keyed` is exposed (Dnene131), over the `keyedNode` the file always
had. `Html.Lazy` still waits.

Since 2026-12-09 there is one more difference: an attribute named
`attributeName` whose value names an `href` or an `on…` attribute is kept as
`data-attributeName` (§BR15).

## BR15 · `Svg` and `Svg.Attributes` (Dnene140)

**Dnene140 · The browser package draws SVG.** Ohnotype's wishlist item 1,
put on the list by Gilbert on 2026-12-07. `VirtualDom` had `nodeNS` and
`attributeNS` all along, but `Html` keeps its node constructor private, so
no package could make an SVG element. Ohnotype drew its shields with HTML
elements, SVG image files, CSS rotations and `cqw` units.

What is built:

- **`Svg`** has `svg`, `g`, `defs`, `title`, `desc`, `use`, `symbol`, the
  shapes (`circle`, `ellipse`, `line`, `path`, `polygon`, `polyline`,
  `rect`, `image`), `text_` and `tspan`, `foreignObject`, and the paint
  servers and masks (`linearGradient`, `radialGradient`, `stop`,
  `clipPath`, `mask`, `pattern`, `marker`). Every element is made in the SVG
  namespace. `node` makes any other element. `Svg msg` and `Attribute msg`
  are aliases of `Html msg` and `Html.Attribute msg`, so a drawing goes in a
  view as HTML does, `foreignObject` puts HTML inside one, and
  `Html.Events` works on SVG elements unchanged. There is no `Svg.Events`.
- **`Svg.Attributes`** has 60 attributes, all strings as SVG writes them,
  plus `attribute` for the rest. Its `class` is an attribute.
  `Html.Attributes.class` sets the `className` property, which an SVG
  element does not have as a string.
- **Safety is HTML's, and one rule more.** `nodeNS` already made a `script`
  a `p`, and `attribute` already refused `on…` names and `javascript:`
  values. The new rule covers SMIL animation. `<animate attributeName="href"
  values="0;javascript:…">` puts a script URL on a link one step later, and
  the value check looks only at the start of the string. So an
  `attributeName` that names an `href`, `xlink:href` or an `on…` attribute
  is kept as `data-attributeName`, and the animation changes nothing.
  Stock elm/svg has no such rule.

**Measured.** `corpus/browser/svg-drawing` draws a circle, a line, a rect
that takes two clicks, text, a link with an `animate` aimed at its `href`,
and a `foreignObject` with a paragraph. All three engines give the same
answers, in both shapes. The `svg` and the circle are in the SVG namespace,
and the paragraph is in XHTML's. Both clicks count. The circle keeps its
`class`. The animation's `attributeName` is null and its
`data-attributeName` is `href`, and the link keeps its own `href`. Firefox's
`innerText` runs the drawing's two text elements together (`clicks 2a link`)
where Chromium and WebKit break the line, so it has an `expected.firefox.txt`
of its own.

## BR16 · Data for `init`, and a survey of `Storage`

Ohnotype's wishlist item 4 says that `Browser.element` has no flags, so
nothing from the page (saved settings, `navigator.language`) reaches
`init`. On 2026-12-09 Gilbert agreed that `element` stays as it is. A
`main` is a task (D273), so a program reads what it needs first and hands
the result to `init`:

    main : Task Never {}
    main =
        Browser.languages
            |> Task.andThen
                (\languages ->
                    Browser.element
                        { node = "app"
                        , init = { model = initial languages, command = Command.none }
                        , update = update
                        , view = view
                        }
                )

Nothing is drawn until the first task finishes. That is what Elm's flags
do, with nothing added to `element`. What the package lacks is the tasks
that read the page. Ohnotype wrote two of its own as externs, `Locale`
(`navigator.languages`) and `Storage` (`localStorage`). This section is
the survey for putting them in the browser package. Its questions are in
§BR16.3, and
§BR16.4 says what Gilbert decided and what was built.

### BR16.1 · What was measured

On 2026-12-09 a page of plain JavaScript was loaded from a `file:` URL by
the gate's runner (`harness/browser-runner/run.mjs`, Playwright's three
engines). That is how every `corpus/browser/` case is loaded.

| | Chromium | Firefox | WebKit |
|---|---|---|---|
| `localStorage` on a `file:` page | works | works | works |
| `getItem` of a missing key | `null` | `null` | `null` |
| a value with NUL and a lone surrogate | comes back equal | equal | equal |
| `setItem` of 2M characters | stored | stored | stored |
| `setItem` of 6M characters | `QuotaExceededError` (a `DOMException`, code 22) | same | same |
| reading `localStorage` in a sandboxed iframe (no `allow-same-origin`) | `SecurityError` (code 18) | same | same |
| `navigator.languages` | `["en-US"]` | `["en-US","en"]` | `["en-US"]` |

Firefox was also started with `dom.storage.enabled` set to false, the
setting that turns storage off. There `localStorage` is `null`, not an
error, so `getItem` throws a `TypeError`. So a page that cannot store looks
like one of three things: reading `localStorage` throws, `localStorage` is
`null`, or a write throws because the storage is full. Ohnotype's extern
catches all three and keeps nothing. Its `get` answers `""` for a missing
key, and its `set` does nothing when it fails.

Neither stock Gren's browser package nor Elm's has storage. Elm programs
use a port.

### BR16.2 · What is proposed

`Browser.languages : Task x (Array String)` answers `navigator.languages`.
When that is empty, it answers `navigator.language`, as a one-element
array. When both are empty, it answers an empty array, and the program picks
its own default. It cannot fail. It goes in `Browser`, since it reads the
browser itself and is a single function.

A module **`Storage`** over `localStorage`:

    get : String -> Task Error (Maybe String)
    set : String -> String -> Task Error {}
    remove : String -> Task Error {}

    type Error
        = Unavailable String
        | Full

`Unavailable` covers the first two shapes in §BR16.1, a throw on access and
a `null` store. It carries the browser's own message, since the reasons
differ (a sandbox, a setting, a private window) and the program may want to
show which one. `Full` is the quota error on a write.

### BR16.3 · Questions for Gilbert

1. **Fail, or keep nothing quietly?** Ohnotype keeps nothing quietly. That
   suits a game, which plays on without storage, but it hides from the
   player that progress will not be kept. The proposal fails with `Error`,
   following "keep error reasons", and a program that wants ohnotype's
   behavior writes `Task.onError (\_ -> Task.succeed Nothing)` once.
   *Leaning: fail.*
2. **`Maybe String` or `""` for a missing key?** All three engines answer
   `null`, which is not the same as a stored empty string. *Leaning:
   `Maybe`.*
3. **Strings or JSON values?** The browser stores strings. JSON values would
   make `get` take a decoder and give the error a third case for a value
   that does not decode, which is the program's own concern. Ohnotype
   stores its own encodings. *Leaning: strings. A program encodes with
   `Json.Encode` itself.*
4. **`sessionStorage` too?** It has the same API and the same errors. It
   could be a second module, or the functions could take a `Local` or
   `Session` argument. Nothing asks for it yet. *Leaning: `localStorage`
   only, and add the other when a program asks.*
5. **Listing, clearing, and other tabs.** `keys` and `clear` are easy to
   add, and the `storage` event, which tells a page that another tab
   changed a key, would be a `Command.listen` listener as `WebSocket`'s
   connection is. *Leaning: none of them now; ohnotype needs only `get`,
   `set` and `remove`.*
6. **The module's name.** `Storage` is ohnotype's own name too, and since
   Dnene136/137 a program's module wins over a package's. So ohnotype
   would keep compiling, and would have to delete its own module to use
   the package's. `Browser.Storage` avoids that and says where it works.
   *Leaning: `Browser.Storage`.*

### BR16.4 · What Gilbert decided, and what is built (Dnene141)

**Dnene141 · The browser package has `Browser.Storage`, over both storage
areas.** On 2026-12-09 Gilbert took the leanings for questions 1, 2, 3 and
6: a task fails with an `Error`, a missing key is `Nothing`, values are
strings, and the module is `Browser.Storage`. He overruled 4 and 5. Ohnotype
asked first, but users should get a more complete package, so
`sessionStorage`, `keys`, `clear` and other pages' changes are all built.

What is built:

- **`type Area = Local | Session`** is each function's first argument, so
  one module serves both areas with one set of names.
- **`get`, `set`, `remove`, `keys` and `clear`**, each a `Task Error`.
  `keys` answers sorted, so a program does not depend on an engine's order.
  Removing a missing key is not an error.
- **`Error = Unavailable String | Full`.** `Unavailable` carries the
  browser's message for a throw, and "the browser has storage turned off"
  for a `null` store, which has no message of its own.
- **`onChange : (Change -> msg) -> Source msg -> Task x Listener`**, for
  `Command.listen`. A `Change` has the area, the key (`Nothing` for a whole
  area cleared), and the old and new values. A page that cannot store
  hears nothing, and registering never fails.
- The externs are `src/Ext/BrowserStorage.js`. A missing value crosses as
  an array of none or one (D192), and an error crosses as a value built by
  the `Unavailable` and `Full` the extern is handed.

**Measured, 2026-12-09.** The `storage` event was first probed in a plain
page: a same-origin `about:blank` frame wrote to both areas, and the page
heard every write in all three engines. Within an area, the events came in
the order of the writes. Across areas they did not: Chromium delivered the
`sessionStorage` change before two earlier `localStorage` ones. The page
heard none of its own writes. A `clear` of an area that was already empty
fired nothing. `onChange`'s doc says all of this.

Two cases hold it. Both give the same answers in all three engines, in
both shapes:

- `corpus/browser/storage-areas` uses both areas and every function.
  Missing keys are `Nothing` and an empty string is `Just ""`. The areas
  are kept apart, and a 6M-character write fails `Full` and keeps nothing.
  A hidden frame then writes to both areas, and the page lists the changes
  per area, in order.
- `corpus/browser/storage-unavailable` replaces `localStorage` with a getter
  that throws a `SecurityError`, and makes `sessionStorage` `null`. Every
  function on both areas then fails `Unavailable` with the reason. These
  are stand-ins for the sandboxed frame and Firefox's setting, which the
  gate's runner cannot start a page in. §BR16.1 measured the real ones.

## BR17 · Listeners that prevent the default, and modifier state (Dnene142)

**Dnene142 · `Browser.Events` listens to any event on the document or the
window, and may prevent its default; `Html.Events.modifierState` reads
`getModifierState`.** This is ohnotype's wishlist item 3, which Gilbert put
first on 2026-12-09. `Browser.Events.onKeyDown` could not prevent a key's
default action (scrolling on Space, find as you type on `/`), and no decoder
could ask whether AltGr was held, since that is a method call. So ohnotype
read the keyboard through an extern of its own, `web/Keys`.

What is built, all of it additive:

- **`type Target = Document | Window`**, with **`on`** and
  **`preventDefaultOn`**. Each takes a target and an event name, and the
  decoder decides per event. A failed decoder ignores the event, and a
  `preventDefault` of `True` prevents its default. `onKeyDown`, `onClick`
  and the other document listeners are now `on Document` with a name. A
  `Window` listener covers the window's own events, such as `blur`,
  `focus`, `online` and `pagehide`.
- **A listener that may prevent the default is registered with `passive:
  false`.** An `on` listener is passive, as `Html.Events.on` is.
- **`Html.Events.modifierState : String -> Decoder Bool`** calls
  `event.getModifierState(name)`. It is the only decoder that calls a
  method. It fails on an event without that method.

**Measured, 2026-12-09.** `corpus/browser/document-keys-prevent-default`
gives the same answers in all three engines, in both shapes:

- A probe listener on the window runs after the program's. It saw `a`,
  Shift and `B` prevented, and `c` typed into an `<input>` not prevented,
  as the program's decoder asked.
- `modifierState "Shift"` was true for Shift+B, and for the Shift keydown
  itself.
- A `Window` listener heard an event dispatched on the window.
- A cancelable `wheel` dispatched on the body was prevented.

With the listener registered under the browser's defaults instead (no
`passive` option), the same wheel was *not* prevented in any of the three
engines, not only in Chromium. That is why `preventDefaultOn` passes
`passive: false`.

`AltGraph` itself cannot be pressed in the gate: Playwright's keyboard does
not make AltGr. `modifierState`'s doc says that Windows reports AltGr as Ctrl
and Alt as well. That is what ohnotype's `Keys` extern was written against,
and it is not measured here.
