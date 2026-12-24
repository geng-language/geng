# The browser package

Status: **survey §BR1–§BR6, written 2026-11-05; §BR5 decided the same day as
D1092–D1098 (§BR7); steps 1 and 2 built (§BR8), step 3 (§BR9, §BR10), step 4
(§BR11, §BR12), step 5 (§BR13), so D1097's scope is built; step 3's
question on events decided as D1099 (§BR9.1). `Svg` is §BR15 (Dnene140). Data
for `init`, and `Browser.Storage`, are §BR16 (2026-12-09, Dnene141);
listeners that prevent the default are §BR17 (Dnene142). `HttpClient` is
§BR18: the survey, then built as Dnene143 (§BR18.4). `Browser.Dom` is
§BR20: the survey, then built as Dnene158 and Dnene159 (§BR20.4,
2026-12-13). The gate builds with `--optimize` too, in Chromium (§BR21).
`focusWithoutScrolling` is §BR22 (Dnene160). The page's address is §BR23,
the survey, then built as Dnene161 (§BR23.4, 2026-12-13). The title, language,
clipboard, text selection and media queries are §BR24 (Dnene162).** §BR5 had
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
  `BrowserScript`: the bundle and `this.Geng.Main.init({})` after it
  (`Gren` until 2026-12-09, §RL14.4), a classic script since the bundle
  finds its global through `this`. Before, it wrote `Bare`, which starts
  nothing.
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
the loop nor the others. *Amended by Dnene158 (§BR20.4): started after the
view of `update`'s model is drawn, where they were started before it.* `listener` is exposed because an application's own
externs make listeners too (the canvas will), and core's `Time.every` already
has the shape: `Time.every n source Tick |> Task.map (\t -> Command.listener
(Time.cancel t))`.

*Moved by Dgmk122 (§BR25): `Command` is `core`'s now, with `run` exposed for
a loop.*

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

## BR18 · A survey of HTTP

Ohnotype's wishlist item 2 asks for "a task over `fetch` for text and
JSON, so `locales/*.json` can be loaded when the page needs them". Until
then, ohnotype builds every language into `game.js`. Its one request, a
word book, goes through `web/Fetch`, an extern of its own. That extern
answers `""` when the file cannot be had, whatever the reason.

`node`'s `HttpClient` is already built on `fetch` (`Ext/HttpClient.js`,
undici's), so the question is how much of it the browser can share. This
section is the survey. Its questions are in §BR18.3.

### BR18.1 · What was measured

On 2026-12-09, plain JavaScript was run in Playwright's three engines, the
gate's runner's. The page was served by a node `http` server on
`127.0.0.1:8771`. A second server on port 8772 played another origin, and
only its `/cors` answered with `Access-Control-Allow-Origin: *`.

**What is the same in all three:**

- **Responses.** Status, status text (a 404 sent as "Not Here" reads "Not
  Here") and the body of a bad status are all readable. A 302 is followed:
  `redirected` is true, and `url` is the final one.
- **Headers.** A repeated header is joined with ", ", as `x-dup=a, b`.
  `set-cookie` is hidden.
- **Request bodies.** A string, a JSON string under its own content type,
  and a `Uint8Array` all arrive byte for byte. A string body is sent as
  `text/plain;charset=UTF-8` unless a content type is given.
- **Methods.** A custom method (`PURGE`) is sent. A lowercase `patch` is
  sent lowercase, and node's server refused it. `GET` with a body and
  `TRACE` throw a `TypeError` before anything is sent.
- **Response bodies.** `response.body` can be read a chunk at a time.
  `json()` of a body that is not JSON throws a `SyntaxError`.
- **Text is always UTF-8.** `text()` decodes as UTF-8 whatever the
  charset: a body sent as `text/plain; charset=euc-kr` came back as
  replacement characters. `arrayBuffer()` gives the bytes.
- **Credentials in a URL.** `http://u:p@host/` throws a `TypeError`.
  `new URL` accepts it, so a check made with `new URL` must also look at
  the user name and password.
- **Forbidden headers are dropped quietly.** A `Host` header was not sent,
  and nothing reported it.

**Failures:**

| what failed | Chromium | Firefox | WebKit |
|---|---|---|---|
| a URL that does not parse (`http://[::1`) | `TypeError`, "Failed to parse URL …" | `TypeError`, "… is not a valid URL." | `TypeError`, "URL is not valid or contains user credentials." |
| connection refused, unknown host, an `ftp:` URL, CORS refused | `TypeError`, "Failed to fetch" | `TypeError`, "NetworkError when attempting to fetch resource." | `TypeError`, "Load failed" |
| `AbortSignal.timeout(300)` on a slow answer | `TimeoutError` (code 23) | `TimeoutError` (code 23) | **`AbortError`** (code 20) |
| `abort()` before the answer, or while its body is read | `AbortError` | `AbortError` | `AbortError` |
| a header name with a space | `TypeError`, "Invalid name" | `TypeError` | `TypeError` |
| a header value `한` (beyond Latin-1) | `TypeError` | `TypeError` | `TypeError`, "Type error" |
| a header value `é` (Latin-1, not ASCII) | sent as the byte E9 | sent as E9 | **sent as UTF-8, C3 A9** |
| a request body that is a `ReadableStream` (HTTP/1.1) | `TypeError` | **sent as the text `[object ReadableStream]`** | `TypeError` |

So **a network failure cannot be told from a CORS refusal**, by the spec's
design, and each engine words it its own way. **A timeout must be the
program's own timer**: WebKit reports `AbortSignal.timeout` as a plain
abort. `node`'s extern already uses a timer of its own and an abort with a
reason of its own, so that part carries over as it is.

**CORS stops reading, not sending.** A cross-origin `POST` with a
`text/plain` body reached the other server with its 6 bytes in all three
engines, and only then was the answer refused. One with
`content-type: application/json` sent only the `OPTIONS` preflight. So a
library that may make requests can send a page's data anywhere, and that is
the reason `node`'s `HttpClient` needs a permission. It holds in the
browser too.

**A `file:` page** (how every `corpus/browser/` case is loaded):

| `fetch` from a `file:` page | Chromium | Firefox | WebKit |
|---|---|---|---|
| a file beside it | `TypeError` | works | `TypeError` |
| a server without CORS | `TypeError` | `TypeError` | `TypeError` |
| a server answering `Access-Control-Allow-Origin: *` | works | works | works |

**The gate cannot use Playwright's `page.route` for HTTP**, as it does for
WebSockets (§BR13). A routed answer without
`Access-Control-Allow-Origin`, and one to a request that needs a preflight,
were both read by the page in all three engines, from an `http:` page and
from a `file:` page. So routing skips CORS entirely. A case that is to
show a refused request needs a real server in the runner.

### BR18.2 · What is proposed

**`HttpClient` in the browser package, with `node`'s API.** The same
`Permission` and `@capability initialize` and `initializeForHost`. The
same `RequestConfiguration`, `get`, `post`, `request`, `withTimeout`,
`withHeader`, `withDuplicatedHeader` and bodies. The same `expect…`
functions and `send`, `Response`, `Error`. A program, or a library that
runs on both, then reads the same on either side. Two things differ:

- **No `withStreamBody`.** No engine sends a streamed request over
  HTTP/1.1, and Firefox sends the wrong body without failing.
  `expectStream` stays: reading a body a chunk at a time works in all
  three. The browser package would then depend on `stream`, as `node`
  does.
- **`Method` is `HttpClient`'s own.** `node` takes it from `HttpServer`,
  which the browser does not have. The constructors stay the same.

**Each failure is told apart before `fetch` is called where it can be**,
so the error does not depend on the engine's wording:

- `BadUrl` with why: the URL does not parse against the page's address,
  or it has a user name or password.
  `initializeForHost`'s check is `node`'s `resolveForHost`, which already
  uses `new URL`.
- `BadHeaders`: a name that is not a token, or a value that is not
  printable ASCII, so that WebKit's UTF-8 is never reached. A forbidden
  name such as `Host` is refused here too, rather than dropped quietly.
- `Timeout` comes from the extern's own timer, as in `node`.
- A `GET` or `HEAD` with a body fails before sending, with the reason.

What is left is a `TypeError` from `fetch` itself. That is a refused
connection, an unknown host, a CORS refusal or the page going offline,
and the browser will not say which. Today `node` reports its version of
these as `UnknownError`, whose doc says "You should probably report this
if you see it in the wild". In the browser it is the everyday failure.

**The gate** grows a second server option: a case with `"http-server":
true` is loaded from a node `http` server in the runner on `127.0.0.1`,
with a second port as another origin. Both have fixed paths, such as text,
JSON, bytes, a 404 with a body, a redirect, a slow answer and an echo of
the request, and the other origin also has one with CORS and one without.

**Ohnotype** then drops `web/Fetch` and asks
`HttpClient.get path |> HttpClient.expectString |> HttpClient.send permission`,
with its `?v=` still added by the game. A word book that cannot be had
becomes an error with its reason, not `""`.

### BR18.3 · Questions for Gilbert

1. **A `Permission` in the browser?** `node` needs one, and §BR18.1
   measured why it matters in the browser too: CORS lets a request's body
   out before it refuses the answer. `WebSocket` and `Browser.Storage` take
   no permission today, and a WebSocket can send data anywhere as well.
   *Leaning: yes for `HttpClient`, as in `node`. Whether `WebSocket` should
   gain one is a separate question, for later.*
2. **A `NetworkError String` constructor, in both packages?** It would
   hold the engine's or undici's own message, and the method and URL. The
   alternative is to keep `UnknownError` and fix its doc. Adding a
   constructor changes `node`'s `Error`, which is our fork's to change.
   *Leaning: add it to both, so that code handling a failure reads the
   same on both sides.*
3. **Refuse what the browser would quietly change?** That is non-ASCII
   header values and forbidden header names, as `BadHeaders`. `node` sends
   both. *Leaning: refuse them in the browser. Leave `node` until undici is
   measured.*
4. **`expectStream` now, or later?** It costs the browser package a
   dependency on `stream`, and nothing asks for it yet. *Leaning: now, so
   the two APIs stay the same.*
5. **Ohnotype's locales.** Converting `web/Fetch` is mechanical. Loading
   `locales/*.json` on demand, and dropping `tools/embed-locales.py`, is a
   change to how the game starts: the menu would wait for its language to
   arrive. *Leaning: convert `Fetch` now. Ohnotype decides the locales
   separately.*

### BR18.4 · What Gilbert decided, and what is built (Dnene143)

**Dnene143 · The browser package has `HttpClient`, with `node`'s API under
a permission. Both packages' `Error` gains `NetworkError String`. What the
browser would refuse or quietly change is refused before `fetch` is
called.** Gilbert agreed to all five leanings in §BR18.3 on 2026-12-09:

1. A `Permission`, from `@capability initialize` or `initializeForHost`, as
   in `node`.
2. `NetworkError String` in both packages.
3. Non-ASCII header values and forbidden header names are refused as
   `BadHeaders` in the browser. `node` stays as it is until undici is
   measured.
4. `expectStream` now.
5. Ohnotype's `Fetch` is converted now. Its locales are its own decision.

**`packages/browser/src/HttpClient.geng`** is `node`'s module with these
differences:

- **`Method(..)` and `methodToString` are its own**, with `node`'s
  constructors.
- **There is no `withStreamBody`.** `expectStream` gives the response's
  `ReadableStream`, read with the `stream` package as in `node`.
- **A body that is not JSON is `UnexpectedResponseBody`**, as one of the
  wrong shape is. `node` parses the text in JavaScript first, so there it is
  `UnknownError` with the engine's `SyntaxError` (row "json that does not
  parse" in `accept/node-httpclient`).
- **What `fetch` would refuse or change is checked first**
  (`Ext/HttpClient.js`), so the error does not depend on the engine's wording:
  - The URL is resolved against `document.baseURI`. One that does not
    parse, or that holds a user name or password, is `BadUrl` with why.
  - A header name that is not a token, a value outside tab and `0x20`–`0x7E`,
    and the Fetch standard's forbidden names and `Sec-` and `Proxy-`
    prefixes are `BadHeaders`.
- **`BadHeaders` carries no reason**, since it is `node`'s constructor. The
  extern computes one, and `errorFromHost` drops it.
- **A `TypeError` from `fetch` is split two ways.** When the request is one
  `fetch` refuses before sending (a `GET` or `HEAD` with a body, `CONNECT`,
  `TRACE`, `TRACK`), it is `UnknownError`. Anything else is `NetworkError`.
  Each holds the method, the URL and the engine's own message.
- **`Timeout` comes from the extern's own timer**, as in `node`.

**`node`'s `HttpClient`** has `NetworkError` too. It is undici's
`TypeError("fetch failed")`, with its cause, as `causeOf` already wrote it,
after the method and the URL. `accept/node-httpclient` runs on stock Gren too,
which has no such constructor, so its `describe` names neither `UnknownError`
nor `NetworkError` and prints `errorToString` for both. Its expected output and
its divergence moved with that.

**The standard library can hold one module name twice** (compiler
`Terminal/StandardLibrary.geng`). Its index kept one package per module, the
last one read, so `import HttpClient` in a browser program found `node`'s and
was refused with `INCOMPATIBLE RUNTIME`. The index now keeps every package
that exposes a module. An import goes to the first one whose runtime the
project can use, and only when none fits to the first one, for the build to
refuse as before. No build can have both packages, since no runtime can use
both, so packaging's rule that two packages in a build may not expose the same
module still holds.

**The gate** has `"http-server": true` (§BR18.2; `harness/README.md`).
`corpus/browser/http-client` has 28 rows. In all three engines and both
shapes, each row answers the same:

- every `Expect`, with a stream;
- a string, a JSON and a bytes body, a custom method and a header, as the
  echo saw them;
- a 404 as `BadStatus` with its 4 bytes;
- a redirect followed;
- a 200 ms timeout on a 3 s answer;
- the two bad URLs and four bad headers, refused;
- a `GET` with a body and `TRACE` as `UnknownError`;
- a refused connection and a CORS refusal as `NetworkError`;
- CORS allowed;
- a host's permission reaching its own host, and refusing another port.

The case has an expected file for each engine, because the engines log
their network failures as `console.error`, each in its own words. WebKit
also reports the CORS refusal as an uncaught error, though the program caught
it, as it does a refused WebSocket (§BR13). Two runs gave the same output.
Port 1 is not used for the refused connection: Chromium refuses it as unsafe
(`net::ERR_UNSAFE_PORT`) without trying, so the case uses 8783, where nothing
listens.

**Ohnotype** (`~/prj/ohnotype`):

- `web/Fetch` is gone. Its version tag is read by `Page.version`.
- `main` gets the permission with `HttpClient.initialize` and hands it to
  `init`, and the model keeps it.
- A word book's message carries a `Result HttpClient.Error String`, and the
  debug log says why a book was not had.

## BR19 · A script before the page's own, and an expected file per shape (2026-12-11)

`m1a-js-on-core.md` §J19 (Dgmk69) has every program check, before anything
else runs, that its runtime has `String.prototype.isWellFormed`. To see
that check fail, a case's page must lack the method from the start, before
any of the program loads, so an extern cannot do it. A case's `case.json`
can now give `before`, a script that `run.mjs` runs in the page ahead of the
page's own (Playwright's `addInitScript`). `corpus/browser/runtime-floor`'s
is `delete String.prototype.isWellFormed;`.

The two shapes then show different things. The `index.html` that `geng make`
writes catches an error thrown while its script loads, shows it in a `<pre>`,
and throws it again. A bare script page shows only the uncaught error. So a
case may have an `expected.<shape>.txt`, `expected.page.txt` or
`expected.script.txt`, used where there is no `expected.<engine>.txt`.
`runtime-floor` has an `expected.page.txt`, and both shapes pass in all three
engines.

## BR20 · A survey of `Browser.Dom`: focus, scrolling, and where things are (2026-12-13)

Fixing the documentation site's links (`geng-doc.md` §DC24.4) took Elm's
`Browser.Dom.focus` out of `Task`'s list of common tasks, since `browser`
has no `Browser.Dom`. Gilbert asked whether it should have one. Without
`focus`, a program cannot be made properly usable from the keyboard or
with a screen reader. It cannot move focus into a dialog that opens, put
it back on the button that opened it, move it to a row that was just
added, or follow a skip link. `Html.Attributes.autofocus` acts only when
an element is inserted. This section is the survey; its questions are in
§BR20.3.

### BR20.1 · What was measured

**What Elm and Gren have.** Elm's `Browser.Dom` is `focus`, `blur`,
`getViewport`, `getViewportOf`, `setViewport`, `setViewportOf` and
`getElement`. Its one `Error` is `NotFound String`. Gren's (`browser`
6.0.3, `src/Browser/Dom.gren`) is the same with `{}` for `()`, and adds
`slideViewport` and `slideViewportOf`, which scroll smoothly. Both run
every task inside `_Browser_withNode`, which waits for an animation frame,
so that the view drawn for the model the command came with is in the page
first.

**Their open issues.** `docs/gren-open-issues.md` lists three Gren
`Browser.Dom` issues to read again when one is ported. Each is a copy of
an Elm issue:

| Gren | Elm | what | in this design |
|---|---|---|---|
| 10 | 106 | `focus` on a disabled button answers `Ok`: Elm checks the element exists, not that it took the focus | `focus` checks, and fails with `NotFocusable` (§BR20.2) |
| 15 | 86 | `getElement` answers the document's scene and viewport, where the issue expected the element's | `Element` says which is which in its field names and doc |
| 20 | 63 | with `--optimize`, `Browser.Dom.NotFound` is `undefined` when the kernel builds it | does not arise: the extern is handed its error constructors, as `Browser.Storage`'s are (§BR16) |

Elm's other `Browser.Dom` issues: `getViewport` answering 0 for `y` in an
`onpopstate` handler (101), a viewport height equal to the scene's on a
tall page (118), the scene's height differing between Safari and Chrome on
a short page (8), no `offsetTop` to scroll a container to an element (38),
and no `getBBox` for SVG (115). Gren's `browser` 87 and 95 (Elm
`virtual-dom` 178 and 170) are about the virtual DOM losing or carrying
focus when it reuses or reinserts a node. They are already in
`gren-open-issues.md` as a design question, and `Html.Keyed` is the
answer for lists today.

**What users say.** The complaint that comes up most on Elm's Discourse
and mailing list is timing. A `focus` on an element the same `update`
adds fails with `NotFound` when the animation frame is missed. The
workarounds are a `Process.sleep` of 30 to 200 ms before the task, a
retry on `onAnimationFrame`, or a port. Scrolling an element into view
has no `Browser.Dom` task at all, and packages such as `elm-scroll`
compute it from `getElement` and `setViewport`. The web platform's own
answer is `element.scrollIntoView()`, and `focus({preventScroll: true})`
when the program scrolls for itself.

**When a command runs, measured.** A probe case (since removed) gave
`Browser.element` an extern task that looks an id up and focuses it.
`init`'s command probed an element `init`'s view draws. A click's
`update` added two inputs, and probed one at once and one after a
microtask. In all three engines and both shapes:

| probe | found | focused |
|---|---|---|
| `init`'s command, its element in `init`'s view | no | — |
| `update`'s command, its element in that model's view | no | — |
| the same, one microtask later | yes | yes |

So Geng is worse off than Elm here. A command's task starts **before**
the redraw of the model it came with, because `element` and `elementLoop`
run `Command.Internal.run` and then draw. `Process.spawn` steps the new
process at once, as far as its first wait. A `focus` on a new element
would fail every time, not now and then. With the order changed, drawing
first and then starting the command, every probe found its element and
focused it, in every engine. The other 31 browser cases passed
unchanged: 186 of 186, with the probe's 6 failing only because it had no
expected output. The change was then put back, since it is §BR20.3's
first question.

**Whether `focus` took, measured.** With that order, `update` added a
disabled button, a plain `div`, a `div` with `tabindex="-1"`, an input
with `display: none` and one with `visibility: hidden`, and focused each.
Every one was found. Only the `tabindex` `div` was
`document.activeElement` afterward, in all three engines. So checking
`document.activeElement` after `focus()` is the way to tell Elm 106's
case from a focus that worked.

### BR20.2 · What is proposed

A module `Browser.Dom`, under the name Elm and Gren users will look for:

```
module Browser.Dom exposing
    ( focus, blur, scrollIntoView
    , getViewport, getViewportOf, setViewport, setViewportOf
    , getElement
    , Error(..), Viewport, Element
    )

focus : String -> Task Error {}
blur : String -> Task Error {}
scrollIntoView : String -> Task Error {}

getViewport : Task x Viewport
getViewportOf : String -> Task Error Viewport
setViewport : { x : Float, y : Float } -> Task x {}
setViewportOf : String -> { x : Float, y : Float } -> Task Error {}

getElement : String -> Task Error Element

type Error
    = NotFound String
    | NotFocusable String

type alias Viewport =
    { scene : { width : Float, height : Float }
    , viewport : { x : Float, y : Float, width : Float, height : Float }
    }

type alias Element =
    { element : { x : Float, y : Float, width : Float, height : Float }
    , page : Viewport
    }
```

- **Every task sees the view of the model its command came with.** That
  is §BR20.3's first question: draw, then start the commands, in `init`
  and in every `update`. Then nothing in `Browser.Dom` waits for a frame,
  and a program needs no sleep or retry.
- **Every error names the id**, so a failure says what it was looking
  for. `focus` fails with `NotFocusable id` when the element is found but
  `document.activeElement` is not it afterward: it is disabled, hidden or
  not focusable. `blur` fails only with `NotFound`.
- **`scrollIntoView`** is `element.scrollIntoView({ block: "nearest",
  inline: "nearest" })`. It scrolls every container the element is in, and
  only as far as needed: the usual need for a list moved through by
  keyboard, and Elm 38's. It and `setViewport` scroll the way the page's
  CSS `scroll-behavior` says. A program that wants smooth scrolling sets
  that in CSS, where `prefers-reduced-motion` can turn it off, so Gren's
  `slideViewport` is not carried over.
- **`setViewport` takes a record** where Elm takes two `Float`s, so `x`
  and `y` cannot be swapped.
- **`Element` says what is what.** Its `element` is the element's box in
  page coordinates, and its `page` is the page's own `Viewport`, which is
  what Elm 86 found confusing under the names `scene` and `viewport`.
- **`Viewport` is read from the root element**, `scrollWidth`,
  `scrollHeight`, `clientWidth`, `clientHeight` and `scrollX`/`scrollY`,
  in the standards mode Geng's page is always in. Elm 8 and 118 are cases
  for the gate to measure in three engines, on a short page and a tall
  one.
- **Left out for now:** `focus` with `preventScroll` (*added as
  `focusWithoutScrolling`, Dnene160, §BR22*), selecting an input's
  text, and SVG's `getBBox`. Each is one more task if a program asks for
  it. Elements inside a shadow root are not found by id, which the doc
  says.

The gate case: `corpus/browser/dom-focus`, which focuses an element the
same `update` adds, focuses a disabled one and expects `NotFocusable`,
blurs, scrolls a long list's last item into view and reads its
`getElement` back, and reads the viewport of a short page and a tall one.

### BR20.3 · Questions for Gilbert

1. **Draw before starting the commands?** It changes `Browser.element`
   for every command, not only `Browser.Dom`'s. A command's task then
   starts after the redraw of its model, which is one synchronous patch
   later than today. Nothing measured depends on the current order. Elm's
   documentation promises no order, and its `Browser.Dom` tasks wait for a
   frame to get the same effect. *Leaning: yes. Without it, every DOM task
   needs a wait of its own, which is what Elm users complain about.*
2. **`NotFocusable`, or `Ok` as Elm answers?** A focus that did not take
   is almost always a bug, such as a disabled button or a hidden panel.
   *Leaning: fail, since a program that does not care writes
   `Task.onError` once.*
3. **`scrollIntoView` with only `nearest`?** The alternative is a
   parameter for where the element should land (start, center, end,
   nearest). *Leaning: `nearest` only, until a program asks for more.*
4. **Smooth scrolling through CSS only?** That means no `slideViewport`.
   *Leaning: yes, for `prefers-reduced-motion`.*

### BR20.4 · What Gilbert decided, and what is built (Dnene158, Dnene159)

Gilbert answered yes to all four of §BR20.3's questions on 2026-12-13.

- **Dnene158: `Browser.element` draws, then starts the commands.** This
  holds for `init`'s command and for every `update`'s. `elementLoop` now
  takes `update`'s whole answer. It draws the model, runs
  `Command.Internal.run` on the command, and then waits for the next
  message. A command's task therefore sees the view of the model it came
  with. `Browser.element`'s doc says so.
- **Dnene159: `Browser.Dom` as §BR20.2 has it.** It is `focus`, `blur`,
  `scrollIntoView`, `getViewport`, `getViewportOf`, `setViewport`,
  `setViewportOf` and `getElement`, with `Error = NotFound String |
  NotFocusable String`. `focus` fails with `NotFocusable` when
  `document.activeElement` is not the element afterward (question 2).
  `scrollIntoView` scrolls to `nearest` only (question 3). Smooth
  scrolling is the page's CSS, and there is no `slideViewport`
  (question 4).

**Found while building: a record cannot cross an extern** (D192, since
`--optimize` renames its fields), and the compiler refuses a record in an
extern's type. §BR20.2's first draft had the externs answer `Viewport`
and `Element` objects. Instead, each extern is handed a Geng builder,
`viewport` with six `Float`s or `element` with four and a page. It answers
what the builder makes, typed as a variable (`Task x v`). This is Elm
63's and Gren 20's bug, avoided by the type checker rather than by luck.

**Measured** in `corpus/browser/dom-focus`, which passes in all three
engines and both shapes, and in all three engines when built by hand with
`--optimize`. The browser gate does not build with `--optimize`. In the
case, one click's `update` adds an input, a disabled button, a plain
`div`, a 100 px list of 20 items and a 3000 px spacer, and then:

- focuses the new input (`ok`);
- focuses the disabled button (`NotFocusable disabled`), the plain `div`
  (`NotFocusable plain`) and a missing id (`NotFound missing`);
- blurs the input, and a missing id;
- scrolls the last item into view, checks with `getElement` that its box
  is inside the list's, and scrolls the list back with `setViewportOf`;
- scrolls the page to 500, and past its end, where it stops at the end.

`init`'s command reads the viewport of the short page. The scene's height
equals the window's in all three engines, so Elm 8's Safari difference
does not appear when the root element is read in standards mode, which
both of the gate's page shapes use.

The browser gate passes 192 of 192 over 32 cases, where it was 186 of 186
over 31. Dnene158 moved no other case. The docs gate passes 51 of 51.
`Task`'s list of common tasks has `focus` back, linked to
`Browser.Dom#focus` (core), the line §DC24.4 had taken out.

## BR21 · The browser gate builds with `--optimize` too (2026-12-13)

Gilbert asked why the browser gate does not build with `--optimize`, and
whether another gate is needed. No reason was ever recorded. §BR8 set the
gate up with two shapes, and neither of them was optimized. The `optimize`
gate runs the accept cases on geng-hs, geng-beam and geng-c, never
`corpus/browser/`. Yet `--optimize` renames record fields and numbers
constructors, which breaks an extern that reads or builds a Geng value by
name (D192), and the browser package is mostly externs. This is the bug in
Elm 63 and Gren 20 (§BR20.1), which `dom-focus` was checked for by hand.

**Measured first.** All 32 cases were built with `--optimize` and loaded in
all three engines against their own expected files. All 96 runs passed, in
271 s.

**What is built: a third shape, not another gate.** `browser.py` builds
each case's page a third time, with `--optimize`, from a copy of its own,
since it is also `index.html`. It loads that page in Chromium alone
(`OPTIMIZED_ENGINE`). What `--optimize` changes is the JavaScript, which
is the same in every engine, and the other two shapes already hold the
engines to each other. The shape takes the same expected file as `geng
make`'s page: `expected.<engine>.txt`, then `expected.page.txt`, then
`expected.txt`. With `-e` leaving Chromium out, the shape is skipped.

The gate passes 224 of 224: the 192 it had, and 32 optimized. It took 677
s on nene, where the previous version took 538 s in the same hour, so the
shape costs 139 s, a quarter more. Most of that is the 32 extra builds.

## BR22 · `focusWithoutScrolling` (Dnene160, 2026-12-13)

§BR20.2 left out focusing without scrolling until a program asked for it.
Gilbert asked whether to add it, and then to add it with a measurement and
a test.

**Measured first**, with a probe case (since removed) in three engines.
The probe had a 100 px list of 20 items of 20 px, each with
`tabindex="-1"`, and an input at 2000 px down a 3000 px page, in a
720 px window. It read the scroll position at once, and again 100 ms
later:

| | Chromium | Firefox | WebKit |
|---|---|---|---|
| `focus` item 10 (200–220), list at 0 | 160, at once | 160, at once | 0 at once, 160 after 100 ms |
| `focus` the input at 2000, page at 0 | 1653, at once | 1653, at once | 0 at once, 1304 after 100 ms |
| `focus` item 17 (340–360), then `scrollIntoView` | 300 | 300 | 260 |
| `focus({preventScroll})` item 17, then `scrollIntoView` | 260 | 260 | 260 |
| `focus({preventScroll})` the input, 100 ms later | 0 | 0 | 0 |

So `focus` scrolls differently in each engine. Chromium and Firefox center
the element, in a scrolled box and on the page, before `focus()` returns.
WebKit centers it in a scrolled box but brings it only to the page's
nearest edge, and it scrolls after the task has answered, so a read made
straight after `focus` sees nothing moved. Followed by `scrollIntoView`,
`focus` leaves the list at 300 in two engines and at 260 in the third.
Focusing without scrolling and then calling `scrollIntoView` leaves it at
260 in all three. That is the case for the function: the same scroll in
every engine, which `focus` alone cannot give.

**Dnene160: `focusWithoutScrolling : String -> Task Error {}`.** It is
`focus({ preventScroll: true })`, with `focus`'s errors and check
(`NotFound`, and `NotFocusable` when `document.activeElement` is not the
element afterward). It is a function of its own rather than an options
record on `focus`, so the common call stays `focus id`. Its doc gives the
`focusWithoutScrolling` then `scrollIntoView` pattern, and `focus`'s doc
now says how the engines differ. `preventScroll` is in Chrome 64, Firefox
68 and Safari 15, so the function needs no fallback.

**Tested in `corpus/browser/dom-focus`.** The list's items take
`tabindex="-1"`. Item 15 is focused without scrolling, and the list is
still at its top 100 ms later, which waits out WebKit's late scroll.
Then `scrollIntoView` brings the list to exactly 220, item 15's bottom
edge. Focusing the disabled button without scrolling fails with
`NotFocusable disabled`, and a missing id with `NotFound missing`. All
seven runs show the same, in three engines, both shapes, and the
optimized page (§BR21).

## BR23 · A survey of the page's address (2026-12-13)

The Story Point Saloon carries five externs that `browser` has no answer for.
They read the room code from `?room=` in the address, write it there so that
a reload returns to the room, build an invite link and the WebSocket URL from
the page's own address, and read the browser's languages (`Browser.languages`
now covers that one). Elm's answer is `Browser.Navigation` and
`Browser.application`. Gren's `browser` copies both. Gilbert asked for this
survey before anything is built. Its questions are in §BR23.3.

### BR23.1 · What was measured

**What Elm and Gren have.** `Browser.application` takes over the whole
`<body>`. It takes `onUrlRequest`, which is called with `Internal url` or
`External string` for every link clicked, and `onUrlChange`, which is called
after the address changes. It hands `init` a `Navigation.Key`. Without that
key, `pushUrl`, `replaceUrl`, `back`, `forward`, `load` and `reload` cannot
be called, so a `Browser.element` cannot change the address. The runtime
finds links by listening for clicks on `<a>` elements, and for Back and
Forward it listens to `popstate`.

**Their issues.** `docs/gren-open-issues.md` lists nine Gren issues against
`Browser.Navigation`. Every one copies an Elm issue, and every one comes from
finding links by their clicks:

| Gren | Elm | what |
|---|---|---|
| 2 | 128 | `load` of a URL with `#` does not load the page, though its doc says it always does |
| 7, 8 | 113, 108 | `pushUrl` of a path without a leading `/` throws at run time; the doc does not say a path is allowed |
| 9 | 107 | a link with `target="_self"` is loaded rather than handed to the program |
| 12 | 102 | `back` sends `onUrlChange` twice |
| 16 | 84 | the guide's sample for an element listens for `popstate` on `document`, where it never fires |
| 19 | 64 | a link with `download=""` is handed to the program as `Internal` instead of downloading |
| 58 | 55, 34 | an `<a>` with no `href`, or `href=""`, is handed to the program as `External`, which the guide's code loads |
| 61 | `html` 160 | Back in Chrome sends an `onBlur` to a view that has gone |

Elm also has 39 (a link to `#fragment` counts as `Internal`, and the
guide's `pushUrl` does not jump to the anchor), 74 (a link's click cannot
be prevented in `application`), 105 (prerendered links are not caught),
119 (`onUrlChange` cannot tell Back and Forward from a click), and 121 (a
screen-reader extension adds nodes to `<body>`, which crashes the
program).

**What users say.** On Elm's Discourse, the complaints that come back
are these:

- `application` takes over `<body>`, so browser extensions that add nodes
  there (Grammarly, screen readers) crash the program. The body
  restriction is by design. Teams patch the compiled JavaScript to mount
  on a `<div>` instead.
- `Navigation.Key` cannot be made in a test, so an `update` that keeps one
  in its model cannot be tested.
- A program embedded in a larger page with `Browser.element` has to do its
  routing through ports. Gren's guide `navigation-in-elements.md` exists
  for that.

**The Navigation API.** The web now has its own answer. It is
`window.navigation`, whose `navigate` event fires for every navigation of
the page: a link, a form, Back and Forward, `history.pushState`, and a
script's `navigation.navigate`. The handler can `intercept()` the
navigation, which makes it a change of address within the document, with
no load. The API is Baseline Newly Available since 2026-01-13: Chrome 102,
Firefox 147 and Safari 26.2 have it.

**Measured in the gate's engines**: Playwright 1.64.1's Chromium 156,
Firefox 157 and WebKit 27.2. The probe was a page served over HTTP whose
`navigate` handler intercepted every event with `canIntercept`, no
`hashChange` and no `downloadRequest`, and logged each event:

| action | Chromium | Firefox | WebKit |
|---|---|---|---|
| `window.navigation` | yes | yes | yes |
| click a same-origin link | `push`, intercepted | same | same |
| click `#part` | `push`, `hashChange`; `popstate` and `hashchange` follow | same | same |
| click an `<a>` with no `href` | nothing | nothing | nothing |
| click `href=""` | `push` to the address shown | same | nothing |
| Ctrl-click a link | nothing; a new tab | same | same |
| click `target="_blank"` | nothing; a new tab | same | same |
| click `target="_self"` | `push`, intercepted | same | same |
| click a `download` link | `downloadRequest = ""`, downloads | the same, then a **second** event without `downloadRequest`, which the probe intercepted, so nothing downloaded | as Chromium |
| submit a GET form | `push` to `/search?q=hi`, intercepted | same | same |
| `history.pushState` | `push`, `sameDocument` | same | same |
| `history.replaceState` | `replace` | same | same |
| Back, Forward | one `traverse`, then one `popstate` | same | same |
| click a link to another origin | `canIntercept = false`; the page is left | same | same |
| `userInitiated` on a click | true | true | **false** |
| `userInitiated` on `pushState` | false | false | **true** |

So, with the API:

- Elm 34, 55 and 58 (no `href`), 107 and Gren 9 (`_self`), 102 and Gren 12
  (two changes), 64 and Gren 19 (`download`), and 39 (fragments) do not
  arise. The browser decides what is a navigation, and a handler that
  leaves alone `hashChange`, `downloadRequest` and `!canIntercept` does
  the right thing. Ctrl-click and `_blank` never reach it.
- Firefox's second event for a `download` link is the one exception. It
  was seen in Playwright's Firefox only and not checked by hand. A handler
  that also leaves alone a `sourceElement` with a `download` attribute
  avoids it.
- `userInitiated` reads opposite ways in WebKit and the other two engines,
  so nothing should depend on it.
- `history.pushState` fires `navigate` too. So a runtime that changes the
  address itself sees its own change come back, which is one path for
  every change rather than two.
- `intercept()` restores the scroll position on Back and Forward once its
  handler's promise resolves (`scroll: "after-transition"`). A runtime
  that resolves that promise after drawing the new view gives Elm 119's
  use case its scroll back without any code in the program.

**What Geng already has.** `url`'s `Url.fromString` reads any scheme. A
`file:` page's address parses, with `Other "file"`, and so does a `ws:`
address. `about:blank`, which a `srcdoc` frame has, and an address with
user information do not parse. Programs mount on a node of their own, not
on `<body>` (§BR8), so extensions that add nodes elsewhere in the page do
not touch them, and nothing here should change that.

### BR23.2 · What is proposed

A module `Browser.Navigation`, built on the Navigation API, for
`Browser.element` as it is. There is no `application` and no `Key`.

```
module Browser.Navigation exposing
    ( address
    , pushUrl, replaceUrl, back, forward, load, reload
    , onChange, Change, How(..), Links(..)
    , Error(..)
    )

address : Task Error Url

pushUrl : String -> Task Error {}
replaceUrl : String -> Task Error {}
back : Task x {}
forward : Task x {}
load : String -> Task Error Never
reload : Task x Never

type Links
    = AllLinks
    | LinksUnder String
    | NoLinks

type How
    = Pushed
    | Replaced
    | Traversed
    | Reloaded

type alias Change =
    { url : Url
    , how : How
    }

onChange : Links -> (Change -> msg) -> Source msg -> Task Error Listener

type Error
    = NotAUrl String
    | OtherOrigin String
    | Unsupported
```

- **`address`** reads the page's address as a `Url`. It fails with
  `NotAUrl` when the address does not parse, such as `about:blank`. The
  saloon's room code is `Url.Parser.Query` over it, and its invite and
  WebSocket links are `Url` updates.
- **`pushUrl` and `replaceUrl`** take a string, resolved against the page's
  address the way a link's `href` is. So `"?room=AB12"`, `"/rooms"` and a
  full URL all work: Elm 113's missing `/` is a relative path. A URL of
  another origin fails with `OtherOrigin`, where `history.pushState`
  throws `SecurityError`. Neither function changes the model. The change
  comes back through `onChange`, as Elm's `onUrlChange` does, so a
  program's routing is in one place.
- **`load` and `reload`** leave the page, so they answer `Never`. `load` of
  a URL that differs only in its fragment really loads, which fixes Elm
  128.
- **`back` and `forward`** are `navigation.back()` and `forward()`. Their
  change comes back as `Traversed`, once.
- **`onChange`** is a listener, as `Browser.Events`' are. It sends a
  `Change` for every change of the page's address: the program's own, a
  link's, a form's, Back and Forward, and a fragment. `Links` says which
  same-origin links it takes over, so that they change the address with
  no load. `AllLinks` takes them all. `LinksUnder "/app/"` takes those
  under one path, leaving the rest of a site's pages to load as pages.
  `NoLinks` only watches. It never takes a fragment, a download, another
  origin, or a form that posts. Without the Navigation API it fails with
  `Unsupported`. A program can then go without it, since every link
  still works as a normal link when the server serves the program at
  every path.
- **The scroll position is restored on Back and Forward** once the view
  of the model that the `Change` produced is drawn: the runtime resolves
  the intercept's promise after that draw. **The focus** is the
  browser's default after an intercepted navigation, which moves it to
  the document, as a page load would.
- **There is no `Key`.** Any program, element or not, may change the
  address. A test of `update` needs nothing it cannot make.

The gate needs the runner's HTTP server to serve a case's page at any path
under it, so that a reload or a pushed path still finds the program. It
also needs `back`, `forward` and `reload` among its actions. The case
would click a taken link, a link outside `LinksUnder`, a fragment and a
download link, push, replace, go back and forward, and check the scroll
position after Back.

### BR23.3 · Questions for Gilbert

1. **The Navigation API only, with `Unsupported` where a browser lacks
   it?** The alternative is a fallback that finds links by their clicks
   and listens to `popstate`, which is Elm's way, with its bugs, kept for
   Safari before 26.2 and Firefox before 147. *Leaning: the API only. Links
   still work without it, only as page loads, and the fallback would be
   the code the issues above are about.*
2. **`pushUrl` changes nothing in the model; the `Change` comes back
   through `onChange`, as in Elm?** The alternative is for the program to
   update its own model when it pushes, with `onChange` reporting only
   what it did not do. *Leaning: Elm's way, one path for every change.
   Every `navigate` event fires anyway, the program's own included.*
3. **`Links` as three choices?** The alternative is a function from `Url`
   to `Bool`, which is more general. But the decision is made inside the
   browser's event, before Geng can run, so a function would have to be
   compiled to JavaScript or applied at once in the extern. *Leaning: the
   three choices. A path prefix covers the cases seen: a program that is
   the whole site, a program under one path, and a page that only reads
   its address.*
4. **No `Browser.application`?** Elm's `application` takes over `<body>`,
   which is what crashes with extensions. Here every program is an
   `element`, and links are taken over page-wide by `onChange`, inside its
   node or out. *Leaning: no `application`.*
5. **Forms.** The probe showed that a GET form is a navigation the handler
   can take over. Should `onChange` take forms that get, as it takes
   links? A form that posts is always left to the browser. *Leaning: yes,
   under the same `Links` rule, since a search form whose results the
   program shows is the case.*

### BR23.4 · What Gilbert decided, and what is built (Dnene161)

Gilbert answered yes to all five of §BR23.3's questions on 2026-12-13.

**Dnene161: `Browser.Navigation`, on the Navigation API, for
`Browser.element`.** There is no `Browser.application` and no `Key`
(question 4). `pushUrl` and `replaceUrl` change no model; the change comes
back through `onChange` (question 2). `Links` is `AllLinks`,
`LinksUnder path` or `NoLinks` (question 3). Forms that get are taken under
the same rule as links (question 5). The module is `address`, `pushUrl`,
`replaceUrl`, `back`, `forward`, `load`, `reload`, `onChange`, `supported`,
`Links`, `Change`, `How` and `Error`.

**What building changed from §BR23.2:**

- **No `Unsupported`; `supported` instead.** `Command.listen` takes a
  listener whose task cannot fail, so `onChange` cannot fail. In a browser
  without the API it succeeds, hears nothing and takes no link over, so the
  program's links load pages. That is question 1's answer, reached without
  an error. `supported : Task x Bool` tells a program which case it is in,
  if it cares.
- **`Refused String`** is added to `Error`, for a browser that throws when
  the address is changed (as some do for `file:` pages), with its reason.
- **`How` is `Pushed`, `Replaced` or `Traversed`.** `Reloaded` is gone: a
  reload is never taken over, so the program it would be sent to is gone.
- **The program's own changes are not taken over.** A `navigate` event that
  `pushUrl` or `replaceUrl` causes is reported and not intercepted, since
  intercepting it would scroll the page to the top. A flag set around
  `history.pushState` tells it apart, since `navigate` fires within that
  call. `userInitiated` cannot tell it apart: it reads the other way in
  WebKit (§BR23.1). A fragment is reported and not intercepted, so the
  browser jumps to its anchor. A same-document traversal is intercepted, for
  its scroll. A traversal to another document, a reload, a download (by
  `downloadRequest` or the link's `download` attribute, for Firefox's second
  event), a post, and another origin are left alone.
- **The scroll waits for the draw.** `VirtualDom.js`'s `redraw` runs what is
  waiting under `globalThis[Symbol.for("geng.browser.drawn")]`, so no extern
  names another. The intercept's promise is resolved there. **Found while
  testing:** the wait has to begin in the `navigate` listener, before the
  change is sent. `intercept` calls its handler later, after the program has
  already drawn the change, so a wait begun in the handler ended one draw
  late. The page then scrolled for the change before, in all three
  engines.
- **`load`** of a URL that differs from the page's only in its fragment
  replaces the address and reloads (Elm 128, Gren 2). Any other URL is
  `location.assign`. Both set a flag so that `onChange` leaves the
  navigation alone.

**The runner** serves a case's page at every path under `/app/` (and
`main.js` beside it, for the script shape), so a reload at a pushed address
finds the program, and serves a plain page at `/elsewhere`. It has the
actions `back`, `forward`, `reload` and `scroll` (`harness/README.md`).

**Measured in three cases**, served over HTTP:

- `navigation`, under `LinksUnder "/app/"`, logs to session storage so the
  log survives its last step, a reload. Clicking a link scrolls to the top
  once drawn. Scrolling to 600 and clicking another link: top. Back: 600,
  restored. `Browser.Navigation.forward`: top, as that entry was left. At
  600, `pushUrl "/app/pushed"` and `replaceUrl "?r=2"`: still 600. `#part`:
  pushed with its fragment and scrolled down to the anchor. A download link
  and an `<a>` with no `href`: nothing. `pushUrl "http://example.com/"`:
  `OtherOrigin http://example.com/`. `pushUrl "http://["`: `NotAUrl`. A form
  that gets: pushed `/app/search?q=hi`, top. Reload: the program starts
  again and reads `/app/search?q=hi` from `address`.
- `navigation-no-links`, under `NoLinks`: a link to `/app/next` loads the
  page there, and the program starts again. `load "#part"` loads the page
  again. `supported` is true.
- `navigation-elsewhere`, under `LinksUnder "/app/"`: a link to
  `/elsewhere` is left to the browser, which loads it.

All three agree in three engines, both shapes, and the optimized page
(§BR21). The browser gate is 35 cases and 245 runs. In one full run, the 32
cases other than these passed with `VirtualDom.js`'s change. The three, which
were changed during that run, then passed 21 of 21 on their own. The docs
gate passes 51 of 51, and `url`'s suites pass 122 on JS, the BEAM and
native. `url`'s `Url` and `Url.Parser` docs name
`Browser.Navigation.address` and `Change` beside `HttpServer.Request`,
where §DC24.4 had taken out Elm's `Browser.application`.

## BR24 · Title, language, clipboard, text selection and media queries (Dnene162, 2026-12-13)

These are the small group from the list of what `browser` should have
next. The list came from the externs ohnotype and the Story Point Saloon
carry. The saloon sets its tab's title and its page's language, and copies
an invite link to the clipboard, with a hidden text area where the
clipboard API is missing. Ohnotype reads `prefers-reduced-motion`. A field
whose text is meant to be copied or typed over needs selecting. Gilbert
asked for all five to be built without a survey first. What each is, and
what was measured, is below.

**Dnene162:**

- **`Browser.Document`**: `setTitle : String -> Task x {}` (`document.title`)
  and `setLanguage : String -> Task x {}`, which sets the `lang` of
  `<html>`. A screen reader picks its voice by that, and the browser
  hyphenates and offers translation by it. Direction (`dir`) is left out
  until a right-to-left translation asks for it.
- **`Browser.Clipboard`**: `copy : String -> Task Error {}`, with
  `Error = Refused String`, the browser's reason. On a secure page it uses
  `navigator.clipboard.writeText`. On a page without the API, which is
  plain `http:` to another machine, as a game on a home network is, it
  selects a hidden text area and calls `execCommand("copy")`, which every
  engine still does. That was the saloon's fallback. It does the same when
  the API refuses, as below. Reading the clipboard is left out, since it
  asks the reader's permission.
- **`Browser.Dom`'s text tasks**: `select`, `setSelection` and
  `getSelection`, on an `input` or `textarea`, with a new `Error`
  constructor, `NotText id`. Places are counted in code points, as
  `String` counts them. The browser counts UTF-16 units, so the extern
  converts both ways, and an emoji is one character to the program. A
  place past the end is the end.
- **`Browser.Media`**: `matches : String -> Task x Bool` and
  `onChange : String -> (Bool -> msg) -> Source msg -> Task x Listener`, on
  `matchMedia`. A string that is not a media query parses as `not all` and
  never matches. Styling needs none of this, since CSS's `@media` does it.
  The module is for what a program draws or does itself.

**Measured.** Five cases, each passing in three engines, both shapes, and
the optimized page:

- `document-title-language` sets the title and the language in `init` and
  again on a click (`방 AB12 · 살롱`, `ko`), and reads both back through a
  probe extern of its own.
- `dom-selection`, on `héllo 👋 wörld`: `select` gives 0..13. The emoji is
  6..7, and `String.slice 6 7` of the value is `👋`, in an `input` and in a
  `textarea`. `wörld` is 8..13, a cursor after the emoji is 7..7, and
  50..60 is 13..13. An `email` input and a `div` fail with `NotText`, and
  a missing id with `NotFound`.
- `media-queries`: at first `(prefers-color-scheme: dark)` and
  `(prefers-reduced-motion: reduce)` are no, `(min-width: 1px)` is yes and
  `garbage((` is no. The runner's new `media` action
  (`Page.emulateMedia`) turns dark on, and the listener hears yes. It
  turns dark off with reduced motion on, and the listener hears no. Asked
  again, reduced motion is yes.
- `clipboard`, served over HTTP from `127.0.0.1`, which is a secure page:
  a click copies `the room: AB12 · 방 👋`, and Ctrl+V into a text area
  pastes exactly that.
- `clipboard-without-api`: the same, with a `before` script that makes
  `isSecureContext` false, so the hidden text area copies. The paste is
  the same in all three engines.

**Found: headless Chromium refuses the clipboard API.** It reports the
`clipboard-write` permission as `prompt` and rejects `writeText` at once
with `NotAllowedError`, measured with a page of its own. Granting the
permission to the context makes it resolve. A headed Chrome grants the
permission to a focused tab by itself, but no headed Chrome can run here
to confirm that. So the runner is left as it is, and `copy` falls back to
the hidden text area when the API refuses as well as when it is missing.
So in `clipboard`, Chromium copies through the fallback, and Firefox and
WebKit through the API. The fallback runs after the rejection's promise,
within the click's user activation.

The browser gate is 40 cases and 280 runs. One full run passed 273. The
other 7 were `dom-focus`, whose `when` over `Browser.Dom.Error` needed a
`NotText` branch; with it, they pass. The docs gate passes 51 of 51.

## BR25 · `Command` moves into `core` (Dgmk122, 2026-12-23)

`Command` and `Command.Internal` move from `std/browser` to `std/core`,
since nothing in them is the browser's: they import `Process`, `Source` and
`Task`. What they do is unchanged. They gain the imports `core`'s modules
spell out, which get no default ones (`Array`, `Basics`'s `Never`, `Maybe`),
and "the page" in `Command`'s documentation becomes "the program". The terminal framework, `TermUi`, needs the same
`Command` for its `update` (`m4-terminal.md` §TU25, Dgmk122, on the branch
`terminal`). A copy there would have made two `Command` types, and a shared
library could not return both.

- `core` exposes `Command`, in its "Effects" group; `browser` no longer does.
  Every program depends on `core`, so no program's imports change.
- **`Command.run : Source msg -> Command msg -> Task Never {}`** is exposed.
  It is what `Browser.element`'s loop called as `Command.Internal.run`, and
  a loop in another package has no way to reach an unexposed module.
  `Command.Internal` stays unexposed.
- `Browser.element` calls `Command.run`.

The gates on the change (2026-12-23): `run` 9511 pass, 66 diverges (the
known ones), 1647 skip, no failure; `browser`, `wire`, `cache` and `docs`
pass, and so do `fmt` and `core-golden` with the goldens updated. The two new `core` modules add a line each to the three
`deps.sha256` manifests of `harness/core-golden/` (six lines, nothing else
moved), and `wire`'s `COVERAGE.txt` counts 388 pre-pass and 998 post-pass
modules where it counted 386 and 996, with `SIZES.txt` up by their nodes.

