# Gren's open issues, checked against Geng

Status: **survey, 2026-12-08 on nene; not decided.** Gilbert asked for
gren-lang's open issues to be read for bugs that matter to Geng, some to fix
before 0.1.0 (`releasing.md` §RL14.12) and some later. RL20 did this for the
issues he found on Windows. This survey covers the rest of the tracker.

---

## GI1 · What was read

Every open issue in the gren-lang repositories whose code Geng carries was
listed on 2026-12-08 with `gh issue list --state open`. The site, the book,
the registry, `tree-sitter-gren`, `nix` and the example projects were left
out, since Geng carries none of their code.

| repository | open | already tracked here | left out (§GI2) | measured (§GI3–GI5) |
|---|---|---|---|---|
| `compiler` | 111 | 11 | 67 | 33 |
| `core` | 55 | 15 | 15 | 25 |
| `node` | 19 | 12 | 5 | 2 |
| `compiler-node` | 5 | 3 | 0 | 2 |
| `test` | 4 | 4 | 0 | 0 |
| `compiler-common` | 4 | 1 | 3 | 0 |
| `url` | 7 | 0 | 0 | 7 |
| `parser` | 7 | 0 | 4 | 3 |
| `browser` | 96 | 1 | 64 | 31 |
| **all** | **308** | **47** | **158** | **103** |

"Already tracked" means the issue number is cited in `docs/upstream/README.md` or
`releasing.md`. That covers the reports filed from this project and the
Windows issues of RL20. Each of those already says what Geng does.

Each measured issue was first reproduced against stock Gren 0.6.6, with
`gren-lang/core` 7.6.1, `gren-lang/node` 6.2.1 and node 22, pinned by
devbox as `~/prj/gren-bug-reports` does. It was then ported to Geng and run
there.

## GI2 · What was left out, and why

- **Feature requests, proposals and explorations**, which are not defects.
  Where one would be a breaking change, it is noted in §GI6, because 0.1.0 is
  the cheap time for those.
  - `compiler`: 13, 22, 39, 42, 43, 44, 47, 49, 52, 63, 64, 65, 70, 76, 79,
    80, 81, 89, 103, 119, 120, 136, 172, 193, 209, 213, 218, 219, 220, 222,
    223, 224, 240, 242, 245, 247, 266, 282, 296, 298, 299, 309, 310, 311,
    313, 314, 320, 340, 347, 353, 364, 369, 371, 372, 373, 382, 391, 393,
    394, 395, 396.
  - `core`: 36, 40, 56, 82, 84, 86, 109, 110, 111, 112, 168, 170, 171, 177.
  - `node`: 31, 36, 48, 50, 74.
  - `compiler-common`: 34, 46, 51.
  - `parser`: 2, 8, 18, 19.
  - `browser`: 5, 21, 28, 31, 49, 50, 51, 54, 65, 66, 69, 76, 79, 85, 99, 100,
    101, 102, 104, 105.
- **The REPL and the Docker image.** Geng has no REPL (D410), and its
  compiler is not shipped in Docker.
  - `compiler`: 88, 96, 129, 210, 403.
- **Duplicates of tracked issues.**
  - `compiler`: 86. `^` with a negative `Int` exponent is core#140.
  - `core`: 85. `modBy 0` is covered by core#141.
- **Browser modules Geng does not have** (`docs/browser.md` §BR1, §BR4).
  Geng's browser package has `Browser`, `Html`, `VirtualDom`,
  `Browser.Events`, `Command` and `WebSocket`, and none of the following.
  When one is ported, its issues should be read again.
  - `Browser.Navigation`: 2, 7, 8, 9, 12, 16, 19, 58, 61. *Ported
    2026-12-13 on the Navigation API (`browser.md` §BR23): 2 is fixed by
    `load`'s reload, 7 and 8 by resolving as an `href` does, 9, 12, 19 and 58
    do not arise since the browser decides what navigates (measured in
    three engines, `corpus/browser/navigation`), 16 has no guide to be wrong,
    and 61 (Elm `html` 160, a blur sent to a view that is gone) was not
    measured.*
  - `Browser.Dom`: 10, 15, 20. *Ported 2026-12-13 (`browser.md` §BR20):
    10 is fixed by `NotFocusable`, 15 by `Element`'s field names, and 20
    cannot arise, since a record or error is built in Geng (D192).*
  - `Http`: 32–42.
  - `File`: 43–48.
  - `Svg`: 24, 25, 26, 72, 80.
  - The debugger: 11, 14, 18, 22, 59, 90.
- **Browsers that are gone**, Internet Explorer and old Edge, Safari and
  Chrome: `browser` 3, 52, 56, 94. (33 and 35 are also about IE, and are
  counted under `Http`.)

## GI3 · `compiler`, measured

Each issue was ported to Geng's syntax, and built with stock 0.6.6 and with
`geng`. Every compile was capped at 8 GB. The type checker's outputs are kept
with the work (`stock-tc.txt`, `geng-tc2.txt`). Shapes the issue links to from
elm/compiler were ported as well.

| issue | what | stock 0.6.6 | Geng | when |
|---|---|---|---|---|
| 45 | a JS syntax error in a package's own JS is not reported at build | reproduces | different: there is no kernel code, but a syntax error in an `@extern` file is not reported either. `geng make` succeeds, and `node app` stops with `SyntaxError`. A misnamed extern is reported at load | after: fails loudly on the first run; a parse check of `src/Ext/*.js` is cheap |
| 68 | a one-off "File locked" error | not tried (only a screenshot) | unknown: six builds of a broken package, no lock error | after |
| 90 | closures in a tail-call loop see reassigned variables | reproduces | fixed, and gated (`accept/closure-in-tail-loop`, D580) | — |
| 94 | `type alias Identity a = a` refuses correct code | reproduces | present: the same TYPE MISMATCH | after: refused, not miscompiled |
| 97 | a wrong program with `min`/`max` in a fold | gives a clean TYPE MISMATCH | **present, worse:** no output, and memory grows until it is killed (8 GB in about 15 s; at 4 GB in 13.7 s, confirmed) | **before** |
| 99 | a mismatch prints a type under the wrong import alias | the milder form | the same | after |
| 100 | a local module named like a dependency's crashes | gives AMBIGUOUS IMPORT | fixed (no crash), but a local `src/Url.geng` silently shadows the standard `Url`, even where `HttpServer` uses the standard one | §GI6 decision |
| 101 | `bump`/`diff` fail on a `docs.json` over 65,535 bytes | does not reproduce | fixed: 400 documented functions, 111 KB, diff and bump work (§DC21) | — |
| 102 | continuation-passing recursion overflows the stack | `RangeError` | fixed: prints `120`, also `--optimize` (D580) | — |
| 104 | mutual recursion lets a value change type (unsound) | compiles `eraseType : a -> b` | fixed: TYPE MISMATCH | — |
| 105 | a `let` annotation mistake crashes the compiler ("thread blocked indefinitely in an MVar") | 7 of 7 shapes crash | **present:** 5 of 7 crash (`index out of bounds (3,3)`, `compiler bug … [rank = N]`) | **before** |
| 106 | an extensible-record annotation crashes the error reporter | 3 of 3 crash | **present:** 1 of 3 (`changeNothing "x" {}`: "Used toErrorType on a type that is not well-formed") | **before** |
| 122 | polymorphic recursion refused even when annotated | reproduces | present | after: a feature |
| 147 | a line over 65,535 columns fails to parse | reproduces | present, already recorded (§SW30.2, §SW45.3) | after |
| 187 | a wrong type variable on a `let` inside a lambda crashes the compiler | reproduces | **present:** `compiler bug … b [rank = 2]` | **before** (the same family as 105) |
| 230 | `package validate` accepts a range over several major versions | not tried | present: `1.0.0 <= v < 3.0.0` is "Everything looks good!" | after |
| 235 | a `let` indented too little gives "UNFINISHED DEFINITION" with the wrong advice | reproduces | present, the same text | after |
| 244 | the formatter drops or moves comments over a declaration | no formatter in 0.6.6 | fixed; a `{- -}` block's indented line goes from 2 to 3 spaces, then is stable | — |
| 252 | `validate` calls an older-compiler previous version "corrupted" | not tried | different: "CANNOT INSTALL PREVIOUS VERSION", but every failure is mapped to that with `\_ ->`, so the reason is dropped, where an error should keep its reason | after |
| 261 | a local dependency's compile error is not shown | reproduces | mostly fixed: names the package; `GENG_DEP_ERRORS=1` prints it (§TT37) | after: print it by default for a `[sources]` path |
| 268 | a redundant branch in `when Array.popFirst` crashes (`Map.!`) | reproduces | fixed: REDUNDANT PATTERN | — |
| 271, 390 | `--optimize` crashes (`Map.!`) destructuring a field never constructed | reproduces | fixed: builds, prints `0` | — |
| 272 | a dependency's own path dependencies resolve against the application | not tried | different by design: a dependency's `[sources]` is ignored (packaging K9). But see §GI6 on the silent hang | — |
| 277 | the old `case … of` gives "UNEXPECTED ARROW" | reproduces | present, the same text | no: no `case` code to migrate |
| 281 | `Array.filter` should suggest `keepIf` | reproduces | present | after |
| 286 | `init {}` with an unannotated `main` gives BAD FLAGS | reproduces | not applicable: no flags, BAD FLAGS deleted | — |
| 349 | `make --optimize` accepts `Debug` in a package | reproduces | fixed differently: `package validate` refuses it (Dnene102) | — |
| 365 | closures in recursive calls are shadowed | `RangeError` | fixed: `True`, `kept,kept,0` (D580) | — |
| 366 | two doc comments on one declaration: an unclear error | accepted | accepted silently, and kept by `geng fmt` | — |
| 381 | unreferenced ports are dropped | not tried | not applicable: no ports (D280) | — |
| 388 | `--output=/dev/stdout` silences the error report | reproduces with `--report=json` | **present, worse:** with or without `--report=json`, a failed build exits 1 with 0 bytes on stdout and 0 on stderr (confirmed) | **before** |
| 398 | `package install` demands the new package's dependencies as indirect ones | reproduces | fixed: `geng.lock` records them | — |

Found along the way:

- **`geng package diff PACKAGE OLD NEW` reports the change backwards**, and
  so does stock 0.6.6: `gren package diff gren-lang/core 7.5.0 7.6.0` calls
  7.6.0's additions removed. The backend takes the first package as the new
  one, and `runGlobal` sends the lower version first. Written up as
  `upstream/compiler-package-diff-two-versions-reversed.md`, filed as
  compiler#405 on 2026-12-09. It is a
  two-line fix, made in §GI16.
- **A missing dependency on an unreachable host hangs, silently**, for the
  full five minutes the run was given: `git ls-remote` over `ssh` with no
  connect timeout.
- **`validate`, `diff` and `bump` ignore `[sources]`**: `src/Git.geng`
  always clones `https://<name>.git`.
- **The crash report still sends people to gren-lang's tracker**:
  `builder/src/Reporting.hs:334` and `compiler/src/Type/Solve.hs:303`. The
  first paragraph of the same report names geng-language/geng.
- `geng make --optimize` prints "Success!" before refusing DEBUG REMNANTS.
- The `--help` text of `package diff` and `package install` talks about
  "the Browser package" and "github … Web APIs", then shows `argparse`.
- A cached package clone is not re-checked when its tag moves.

## GI4 · `core`, `node`, `compiler-node`, `url` and `parser`, measured

Many of the `core` issues were copied from elm/core in 2022, so they name
APIs Gren or Geng has since replaced. Each was tested on its Geng
counterpart. Where there is none, the row says what took its place.

| issue | what | stock 0.6.6 | Geng | when |
|---|---|---|---|---|
| core#8, 9, 12, 26, 29, 31 | ports, `Sub`, `Cmd.batch` nesting, the debugger | not tried | not applicable: no ports or `Sub` (D272, D280); `Command.batch` flattens at once | — |
| core#13 | `List.repeat Infinity` runs out of memory | `floor (1/0)` is `Infinity`; out of memory in 8.7 s | different: `floor (1/0)` saturates to 2147483647, and `Array.repeat` of that runs out of memory in 1.6 s | no: an out-of-memory crash in pure code is accepted |
| core#25 | an exception in a port subscriber stops all later effects | not tried | **present in another form**, §GI6 item 1 | **before** |
| core#28 | `Dict.get` with list keys is unreliable under `--optimize` | 0 misses | 0 misses | — |
| core#33 | "weird math because of JS" | `modBy 0` crashes; `2147483647 + 1 = 2147483648`; `round (0/0) = NaN`; `2 ^ -1 = 0.5` | fixed: Int is 32-bit everywhere, total and saturating | — |
| core#42 | `==` on JSON values of different shape crashes or answers True | `TypeError`, and a wrong True | fixed: `Value` is a Geng tree with its own `Eq` (D218) | — |
| core#43 | `==` on decoders | False | fixed: `Decoder` has no `Eq`, so the comparison is a compile error | — |
| core#44, 46 | cyclic or `Object.create(null)` host objects in a `Value` | not tried | not applicable: a `Value` is made only by parsing or encoding | — |
| core#45 | `Decode.index -1` | answers `Ok undefined` | fixed: `Err … Expecting an index of 0 or more` | — |
| core#52, 53, 55 | `Regex` | 52 and 53 reproduce | not applicable: `Regex` left core (D165); for the regex package when it is written | — |
| core#78, 79, 80 | `Time` docs | 79 reproduces | fixed or not present (time-zones.md TZ2) | — |
| core#81 | two `Time.every` with one interval share a timer | present by the code | fixed: each call has its own `setInterval` | — |
| core#83 | `getZoneName` gives `Name undefined` without `Intl` | not tried (IE11) | present in the code but unreachable: every supported engine answers a string | no |
| core#124 | `Time.here` has no eras | Chicago in July: hour 12 | fixed (Dnene88): 13 | — |
| core#178 | `String.endsWith` should use JS's | not tried | different: portable Geng, O(suffix) (D752) | no |
| node#32 | kernel top-level names unprefixed | not present | fixed: each extern file is in its own IIFE | — |
| node#75 | a failed run does not say why | not tried | **present:** a timeout, `SIGKILL` and too much output all give `ProgramError exitCode=-1`, and output cut short looks like a failed program | **before:** the reason goes into `FailedRun`, which is a breaking change |
| compiler-node#6 | the resolver should check the compiler version and platform | not tried | fixed (`reject/runtime-incompatible`, `resolve/allow-newer`) | — |
| compiler-node#18 | a command with no flags prints the flags heading | reproduces | present: `geng package diff --help` | before (cheap) |
| url#1 | only `http` and `https` parse | reproduces | present: `ftp:`, `file:`, `ws:` give `Nothing` | **before:** widening `Protocol` is breaking |
| url#2 | `Url.Parser.parse`'s example misses an import | reproduces | present: `slash` is not imported | after (docs) |
| url#3 | docs say `Url.Builder` encodes paths | reproduces | present: `absolute ["c/d"] []` is `/c/d`, and a `/`, `?` or `#` in a segment changes the URL's shape | before: see url#4 |
| url#4 | are path segments percent-decoded? | not decoded | present: not decoded | **before:** decide the default now; changing it later breaks parsers silently |
| url#5 | `toQuery`'s output in `Url.query` gives `??` | reproduces | present | **before** if `toQuery` drops its `?` (breaking); otherwise a doc line |
| url#6 | `Url.Parser.query` with no path | does not reproduce | the same | — |
| url#7 | an IPv6 host does not parse | reproduces | **present:** `http://[::1]:7272/` gives `Nothing`, and `HttpServer` gives such a request `path = ""` (already noted at m4-refine.md:400) | **before:** a server routes it wrongly |
| parser#1, 6 | `inContext`, `finalizeFloat` | not in 0.6.6 | not applicable: `String.Parser` has neither | — |
| parser#5 | `int` commits on `.` or `e` | does not reproduce | fixed | — |

Found along the way:

- `Json.Value` equality depends on member order in Geng (D218) and not in
  stock: `{"a":1,"b":2} == {"b":2,"a":1}` is False. This is deliberate, but a
  port could be caught by it.
- `String.Parser.int` refuses `99999999999` ("Expecting an integer"), where
  stock answers an `Int` past 2^31. Refusing is right; the message could say
  the number is too large.

## GI5 · `browser`, measured

Geng's `Ext/VirtualDom.js` is stock `browser` 6.0.2's virtual DOM, carried
almost line for line (§BR4, §BR9). So stock's render, diff and patch bugs come
with it. Geng changes one thing: timing. Stock handles a page event's message
and redraws on the next animation frame. Geng runs `update` and the redraw at
once, inside the DOM event's listener.

Each Geng case was built with `geng make Main --output=index.html` and driven
by Playwright 1.64.1 in Chromium, Firefox and WebKit, and the three agree
unless a row says otherwise. Each stock case was built with gren 0.6.6 and
browser 6.0.4 and loaded the same way. `VirtualDom.keyedNode` exists, but no
exposed module offers it.

| issue | what | stock | Geng | when |
|---|---|---|---|---|
| 4 | `keypress` is deprecated | offered | fixed: no `onKeyPress` | — |
| 6, 27 | `getViewport`; `class` on SVG | — | not applicable: no `Browser.Dom`, no `Svg` | — |
| 13 | `onResize` height 0 in Chrome Custom Tabs | not tried | unknown, but the same code | after |
| 55, 82 | `<option value="">`: no `value` attribute, so a `required` select's placeholder passes, and its value is its text | reproduces | **present:** `checkValidity()` is true; picking the placeholder sends the text | **before** |
| 57, 78 | removing one style drops others (`padding` takes `padding-top` with it) | reproduces | **present:** padding-top 0px, expected 5px; borders black, expected red | **before** |
| 60 | removing a `main` node throws | not tried | fixed: four toggles, no errors | — |
| 62 | a range input's `value` set before its `step` | `b=0` | **present:** 0, expected 0.3 | **before** |
| 63 | CSS custom properties (`--x`) not applied | reproduces | **present:** width 1264px, expected 200px | **before** |
| 64, 92, 93 | `type_` on a `textarea` or `select` throws (the property has only a getter) | throws on every frame, and the app goes on | **present, worse:** the program stops (§GI6 item 1) | **before** |
| 67, 87, 88, 89 | `Html.Lazy` and keyed nodes | — | not applicable until `Html.Keyed` is exposed | — |
| 68 | `iframe` children go into the element, not its document | — | the same; that is how the DOM treats them | no: document it |
| 70 | a browser extension or Translate edits the DOM: `replaceData is not a function` | many errors; the page stops counting | **present, worse:** one error and the program stops | **before**, at least so it is not fatal (§GI6 item 1) |
| 71 | `attribute "" ""` throws | reproduces | **present:** nothing renders | **before:** trivial fix; with no `Attributes.none` it is a likely idiom |
| 73 | `Html.map` against no map makes a new input and loses its text | reproduces | present | after |
| 74 | a checkbox's `checked` is reset before `onCheck` reads it | only with `stopPropagationOn` | **present, worse:** any click handler on a parent; the box never ticks | **before** |
| 75, 83 | a reused node keeps `pattern=""`, `href=""`, `for=""` | reproduces | **present:** an input is always invalid; a reused link reloads the page and loses the program's state | **before** |
| 77, 86 | an event from a removed node is delivered tagged with the wrong message type | reproduces from a late `load` | **present, worse:** a real `blur` in Chromium does it too. An `ImageMsg` arrives as a `BlankMsg`: a value of one type delivered as another | **before** |
| 81 | rendering on animation frames makes `<input>` values unreliable | does not reproduce | fixed by the immediate redraw: 54 keys, 54 messages | — |
| 84 | inserting early in an unkeyed list moves state between inputs | reproduces | **present, with no workaround:** a password moves into a plain-text field and shows | **before:** expose `Html.Keyed` (the code is carried), and rebuild an input whose `type` changes |
| 91 | `</script>` in a string breaks a page with the JS inlined | the injected script ran | fixed for Geng strings (security review T4): 7 variants, 3 engines, `--optimize` too | — but see below |
| 95 | a reused node keeps `:focus` | reproduces | present | after: a design question |

Found along the way:

- **An application's own `src/Ext/*.js` is put into the page unescaped**: an
  extern holding `</script><script>…`, even in a comment, closes the page's
  script, and both injected scripts run. It is the author's own code, but a
  JS library holding an HTML snippet breaks `--output=index.html`.
- **The mount element loses its `id`** after a `sandbox`'s first draw, so
  `#app` CSS stops applying. The docs read as if it stays.
- None of the present rows has a `corpus/browser/` case.

## GI6 · What to do, and when

**1. The task queue stops for good after one exception. This comes first.**
`_TaskPrim_enqueue` (the fork's `compiler/src/Generate/CoreJS/Prim.hs`,
line 1385) sets `_TaskPrim_working = true`, runs the queue, and clears the
flag only on a normal return. So a throw out of a step leaves it set. The
rest of that batch is dropped, and every later enqueue returns at once.
- **On node,** D257's handler ends the program with status 1, so the failure
  is loud.
- **In a browser,** the page stays up and nothing runs again. A process due
  50 ms later never ran; a ticking process stopped; clicks did nothing.
- **Both agents found it independently,** from core#25 and from browser#64.
- **What throws:** an extern, a redraw (browser#64, #70, #92, #93), or a
  recursion 10,000,000 deep in pure Geng.

The `finally` is small. What should happen after the throw is Gilbert's to
decide:
- end the program, as on node, with the page showing that it has
 ;
- or drop the failing process and keep the others.

**2. Before 0.1.0, crashes and silence.**
- compiler#388: a failed build that prints nothing.
- compiler#97: a wrong program that eats all memory.
- compiler#105, #187, #106: compiler crashes on ordinary annotation mistakes.
- browser#64, #92, #93: an invalid `type_` throws.
- browser#71: an empty attribute name throws.
- The crash report naming gren-lang's tracker.
- The silent `ssh` hang on an unreachable host.

**3. Before 0.1.0, wrong answers in the browser.**
- browser#55/82, #57/78, #62, #63, #74, #75/83 and #77/86.
- #77/86 delivers one message type as another.
- #84 shows a password in plain text. Its fix needs `Html.Keyed` exposed,
  which is also an API decision.

Each wants a `corpus/browser/` case, as `browser.md` §BR8 has the gate for.

**4. Before 0.1.0, because they break APIs.** These are Gilbert's calls:
- `FailedRun` carries why a run failed (node#75).
- `Url.Protocol` grows beyond `http` and `https` (url#1).
- Whether `Url.Parser` decodes path segments, and whether `Url.Builder`
  encodes them (url#3, #4).
- Whether `toQuery` keeps its `?` (url#5).
- IPv6 hosts (url#7).
- `Html.Keyed` (browser#84).
- Whether a local module may shadow a standard one silently (compiler#100).

**5. Cheap, anytime.**
- `package diff`'s reversed versions (a two-line fix, reported upstream).
- compiler-node#18's empty flags heading.
- The `--help` examples.
- "Success!" before DEBUG REMNANTS.
- url#2's import.
- browser#68's iframe note.
- The mount element's `id` in the docs.

**6. After 0.1.0.**
- compiler#45: parse the `Ext` files at build.
- compiler#94, #99, #122, #147, #230, #235, #252, #261, #281.
- `validate`/`diff`/`bump` reading `[sources]`.
- Re-checking a moved tag.
- browser#13, #73, #95.
- Escaping `</script>` in extern files.

## GI7 · Gilbert's decisions (2026-12-08)

The fix order is §GI6's: the task queue first, then the compiler's crashes
and the build that fails silently, then the browser's wrong answers, each
with a `corpus/browser/` case, then the API changes and the cheap items.
They come before the ohnotype wishlist's items 5, 7 and 1.

- **Dnene130 · A throw out of a task ends the program, everywhere.** The
  browser does what node does (D257): it logs the error and stops every
  process. Dropping only the failing process would leave the program running
  in a state its own code never made: an `update` half done, or a page half
  redrawn. Whether the page should also show that it stopped is left for
  later.
- **Dnene131 · `Html.Keyed` is exposed.** Its code is already carried, and it
  is the only fix for browser#84.
- **Dnene132 · `FailedRun` says why a run failed:** it exited with a code,
  timed out, was killed by a signal, or wrote more than the limit (node#75).
  This breaks the API.
- **Dnene133 · `Url.Protocol` gains `Other String`**, so `ftp:`, `file:` and
  `ws:` parse, and `Http` and `Https` keep their default ports (url#1).
- **Dnene134 · Path segments are percent-encoded by `Url.Builder` and decoded
  by `Url.Parser`'s segment parsers** (url#3, url#4). A segment holding `/`,
  `?` or `#` can no longer change a URL's shape.
- **Dnene135 · `Url.Builder.toQuery` drops its leading `?`**, so what it
  answers fits `Url.query`, and the builders add the `?` (url#5).
- **Dnene136 · A local module still takes its name from a standard one, and
  two dependencies exposing one module name are an error.** This reverses
  §GI6's first proposal to refuse every collision. Standard packages are
  never listed, so every standard module is in sight of every program. A ban
  would let any module added to the standard library later break any program
  that already has one of that name. Go makes such collisions impossible
  with paths (`fmt` against `github.com/you/app/url`), Rust with `std::` and
  `crate::` and an error when a bare name is ambiguous, and Haskell refuses
  them unless an import is package-qualified. Geng already scopes as they do
  for packages: `HttpServer` kept the standard `Url` beside a local
  `src/Url.geng`. So a local module keeps winning for its own project's code,
  and adding a standard module never changes an existing program. This is
  documented in the language guide. A way to name a shadowed standard module
  (a package-qualified import, or a rename in `geng.toml`) waits until
  someone needs it. Neither adds a `Std.` prefix: it would lengthen every
  `import` of `Array` and `String` to avoid a collision local-wins already
  settles. Two dependencies, neither of them the project's own code, that
  expose one module name are an error naming both, and that is checked
  before 0.1.0.

## GI8 · Dnene130 built: a throw ends the program in the browser

`_TaskPrim_enqueue` now runs its queue inside a `try`. A throw sets
`_TaskPrim_ended`, empties the queue, clears `_TaskPrim_working` in the
`finally`, and goes on up the stack. Every later enqueue returns at once.
Away from node, the console first says "The program has stopped: a task
threw, so no task runs again." On node, D257's handler still ends the process.

`corpus/browser/task-throw-ends-program` checks it: plus, then a command
whose extern throws, then plus again.
- Against the unfixed compiler, the count stayed 1 after the second plus,
  and the only trace was `uncaught: an extern threw`. So the case catches
  the old behavior, which also stopped everything, but by accident and
  without a word.
- Fixed, the console line comes before the error. Chromium, Firefox and
  WebKit agree, in both the page and script shapes.

`browser`, `run`, `cache` and `scaling` pass.

## GI9 · Crashes and silence in the compiler, fixed

**compiler#388: a failed build that printed nothing.** With
`--output=/dev/stdout`, `Make.getStyle` chose the silent style, and the silent
style's failure path exited 1 without writing the report anywhere. Now the
silent style still writes a failure's report to standard error, and
`--report=json` is checked before the output, so it gives JSON there too.
Measured on a module with one type error: before, exit 1 with 0 bytes on
stdout and 0 on stderr. After, exit 1, 0 bytes on stdout, and the report on
stderr: 338 bytes, or 539 bytes of JSON with `--report=json`.

**compiler#97: a wrong program whose compile grew until it was killed.**
There were two defects, and each one hung on its own.
- **The unifier recursed forever on a cyclic type.** `Type.Unify` now carries
  the pairs it is in the middle of unifying, and a pair met again inside itself
  is taken as unified. This is coinductive unification: if the rest succeeds,
  the pair was equal. The issue's program, and two reductions of it (`R8`,
  `R9`), then gave their errors at once. Without this change, the check below
  alone still hung on the issue's program.
- **A cycle could close after the occurs check had run.** The occurs check
  asks only about a `let`'s names, right after the `let` is solved. A
  lambda's argument types are checked when its own `let` ends, and its type
  meets the parameter it is passed to afterwards. That cycle sat in an
  expression's type, with no error, and the walk that turns each node's type
  into Core then never ended. Stock 0.6.6 hangs on the same program
  (`R13`: `f (\x -> { low = x }) (\{ low } x -> { low = pick low x })`), so
  this half is compiler#97 and elm/compiler#2241 too, and needs no new report.
  Now every recorded node carries its region (`CNode`). After a solve with no
  errors, and before anything walks a node's type, `Type.Occurs.cyclic`
  searches every node's type for a cycle, sharing one table so that each class
  is walked once. A cycle is reported as INFINITE TYPE at that expression.

Of six reductions, the issue's program and `R8` are a TYPE MISMATCH, as on
stock, and `R9`, `R11`, `R12` and `R13` are INFINITE TYPE, all at once.
`reject/infinite-type-from-a-fold` (the issue's program) and
`reject/infinite-type-after-its-let` (`R12`, with `min`) hold them. Stock
rejects both with a TYPE MISMATCH; it hangs only on `R13`, where `pick` stands
for `min`.

**compiler#105: "index out of bounds (3,3)".** After each unification the
solver gave the variables the unifier made the current rank, as it does a new
variable. One of them may already have been merged into a class of a lower
rank, and setting it raised that class's rank above the pool that held it.
When the pool was generalized, the variables were sorted into a table by rank,
and that rank was past the table's end. The compiler's thread ended, and the
build said "thread blocked indefinitely in an MVar operation". A diagnostic
found the variable each time: a record of rank 3 in the pool of rank 2 (`{ two
: Custom a b }`, from the issue's record update). Now a unifier's variable
keeps the lower of its rank and the current one, and both programs that
crashed this way give the TYPE MISMATCH that Elm 0.19.3 gives for the same
program. Elm fixed it by rewriting record unification (elm/compiler
2d54b7fee), which does not port.

**compiler#105 and #187: an annotation in a `let` more general than its
definition.** `three : Array a` over a parameter of the enclosing function,
or `b : b` over a lambda's argument: the annotation's variable could not be
generalized, and `isGeneric` called `error` with "You ran into a compiler bug",
pointing at gren-lang's tracker. Now it is a report, ANNOTATION TOO GENERAL, at
the annotated name, saying that the definition uses something whose type is
one type for the whole enclosing definition, and that a `let`'s type variable
is a new one. The variable becomes `Error`, so nothing after it reports it
again.

**compiler#106: a crash while writing a report.** `changeNothing : a -> { a |
a : a } -> { a | a : a }` given `"x"` and `{}` makes a record's row a `String`.
Converting that type for the report called `error`. Now a row that ends in
something no record can end in is shown closed, with the fields it has, and the
program gets its TYPE MISMATCH.

Of the eleven programs ported from #105, #106 and #187, ten are reported and
none crash. The eleventh, a pair of mutually recursive functions, is correct
and builds. `reject/record-update-in-a-let-mismatch`,
`reject/let-annotation-too-general`,
`reject/let-annotation-in-a-lambda-too-general` and
`reject/extensible-record-row-and-field-mismatch` hold them. Stock 0.6.6
crashes on all four, which the harness counts as rejected.

**The crash text named gren-lang's tracker.** With `isGeneric` gone, the
remaining two links, the internal-error report in `builder/src/Reporting.hs`
and a record-update hint that sent people to `gren/error-message-catalog`, now
name geng-language/geng.

**The silent hang on an unreachable host.** `git ls-remote` was given ten
minutes, and neither of its transports gives up on a host that drops packets:
ssh waits for the kernel, and git has no connect timeout over `https`, which
gave up after 133 s, the kernel's own limit, measured. A package identifier is
tried at up to four URLs, so the survey's run was still waiting at five
minutes, with nothing printed. Now:
- ssh is run with `ConnectTimeout=15` (unless `GIT_SSH_COMMAND` is set);
- a listing is given 30 seconds;
- the report gives each URL with why it gave no answer, the first line git
  wrote: "no answer in 30 seconds", "ssh: connect to host … Connection timed
  out", "remote: Repository not found.". Before, the reason was dropped.

Measured: `10.255.255.1/x/y` is reported after 90 s, and a repository that is
not there after 1 s, each with its reasons.

All eighteen gates pass over the batch. The first full run failed `scaling`:
the unifier searched its pairs at every depth, and `source/arity` grew 9 times
over a fourfold step; searched at powers of two, it passes. The second run
failed `resolve` once: `source-url-like-an-option`'s report now gives git's
reason under the URL, and was re-recorded. The fork's commit is 13b5c3b5.

## GI10 · The browser's wrong answers, fixed

Every row §GI6 put before 0.1.0 for `browser` is fixed in
`packages/browser/src/Ext/VirtualDom.js`, and `Html.Keyed` is exposed
(Dnene131). Each has a `corpus/browser/` case. A case whose answer is not on
the page, such as a select's validity, a computed style or an input's value,
has a "probe" button whose extern reads it and shows it as text. Against the
unfixed `VirtualDom.js`, in Chromium, all ten cases fail, each showing its bug.
With the fix, the browser gate passes: 132 runs, 22 cases, three engines, both
shapes.

| issue | cause | fix | case | unfixed, measured |
|---|---|---|---|---|
| 55, 82 | facts were set before the children, so an `<option>` with no text yet already answered `""`, and `value ""` was skipped | facts after the children | `option-empty-value` | `valid true, value "-- choose --", attribute false` |
| 57, 78 | removing `padding` cleared `padding-top`, which the diff did not send again | removals first, and a style diff with a removal sends every style | `style-removal-keeps-longhands` | `padding-top 0px`, `border-left 0px none` |
| 62 | facts were set in the view's order, so `value` came before `step` | attributes, then properties with `value` and `checked` last, then styles and events | `range-value-after-step` | `a=0.3 b=0 c=0 d=0.3` |
| 63 | `style["--size"] = …` sets nothing | `setProperty`/`removeProperty` for a name starting `--` | `style-custom-property` | `50px`, the fallback |
| 64, 92, 93 | `textarea.type = …` throws: a getter with no setter | a `TypeError` from setting a property is ignored, as sloppy JavaScript did | `read-only-property` | the program stopped |
| 71 | `setAttribute("")` throws | an attribute with no name is dropped | `attribute-empty-name` | nothing drawn |
| 74 | the immediate redraw in a parent's click listener set `checked` back from a model that had not heard of the click, and `onCheck` read the old value | during a click on the element itself, `checked` is held, and what the latest redraw wanted is set once the click's events are over | `checkbox-under-click-handler` | `check:false` three times |
| 75, 83 | a removed string property was set to `""`, which makes `href=""`, `for=""`, `pattern=""` | a removed property's attribute is removed, if it has one | `removed-property-attribute` | the `<a>` kept `href=""` |
| 77, 86 | `Html.map`'s tagger is patched in place before removed children leave, so their `blur` (or a late `load`) took the new tagger | a subtree's listeners are retired before it leaves the document | `removed-node-delivers-nothing` | `BlankMsg NoOp` delivered from the image part |
| 84 | an unkeyed list reuses elements by position | `Html.Keyed` (`node`, `ul`, `ol`), and an `input` whose `type` changes is drawn anew | `keyed-inputs-keep-their-text` | the password in the plain form's user field |

Two engine differences turned up while recording. Firefox serializes a
`style` attribute set before `id` in another place than Chromium, so styles
are set after properties, which keeps the view's order in the HTML.
And a select's options are text in Chromium's `innerText` but not in Firefox's
or WebKit's, so `option-empty-value` hides its select, which
`checkValidity()` still checks.

`events-forms`'s recording changed: attributes are now set before properties,
so `data-n="seven"` comes before `id`. A check that
sorts each element's attributes finds the old and new recordings the same.

A held `checked` first restored the value of the click's own redraw, and the
box then disagreed with the model on every second click (`check:true`,
`check:true`, `check:false`). A redraw after the click now updates what is
held.

## GI11 · Dnene132 built: a failed run says how it ended

`ChildProcess.ProgramError` has an `ending` in place of `exitCode`, a
`ProgramEnding`:
- `ExitedWith Int`: the program's own status;
- `TimedOut`: the run duration passed;
- `KilledBy String`: a signal the run did not send, named as node names it;
- `WroteTooMuch`: output past `maximumBytesWrittenToStreams`, which is cut
  at the limit.

`describeEnding` gives each as words ("exited with status 3", "was ended by
SIGKILL"), and the compiler's reports use it where they printed a status.

The extern decides in this order: node's code for too much output, then
node's own kill (`killed`), then a numeric code, then a signal. Node's own
kill comes before the code, because a program that handles the timeout's
`SIGTERM` and exits 7 has still timed out. `accept/node-childprocess-ending`
holds the four endings, the handled `SIGTERM` among them. It requires the new
feature `childprocess-ending`, which only the fork has, since stock's
`ProgramError` has `exitCode`. `accept/node-childprocess` no longer prints the
code, so stock still compiles it. Its divergence for node#67 went with the
code, and its record keeps the shell rows.

The users that read `exitCode` read `ending` now:
- the compiler's `Git`, `Terminal.Native` and `Terminal.Profile`;
- node's integration test;
- gren-argparse's and gren-format's tests;
- gren-coverage-node's `join`.

Each one that wanted a status, to compare it with an expected one, takes
`ExitedWith`, and fails on any other ending with `describeEnding`'s words.

**Not done: `Os.Process`.** Its `ProgramError` has the same `exitCode = -1`
for a signal, a run past its duration and output past its limit. Its `run` is
written in Geng over `spawn`, and the reason is lost in two places:
- `collect` does not record whether the duration or a limit stopped the
  child;
- the reaping C turns a signal into -1 (`geng_os_process.c`'s `reap_pid`,
  `WIFEXITED` or -1), on Linux and on Windows. (The BEAM, named here at
  first, has no implementation of either package: §GI15.)

The same `ProgramEnding` there needs both carried through. That is a change
to two C files and the BEAM's prims, so it is a step of its own, and it
breaks `Os.Process`'s API the same way, so it belongs before 0.1.0 too.

Every gate passes. The first run failed four:
- `suites`: node's integration test expected `Error: -1`, and gren-format's
  test support had a second reader of `exitCode`;
- `core-golden`, `fmt` and `beam`: the goldens of the two node cases, which
  were re-recorded.

The commits are node ad7763d, compiler 61b14d24, gren-argparse 2cb8234,
gren-format 66a241a and gren-coverage-node 27a662a.

## GI12 · Dnene133, Dnene134 and Dnene135 built: the `url` package

- **Dnene133 · `Url.Protocol` has `Other String` (url#1).** `fromString`
  reads any scheme before `://`: a letter, then letters, digits, `+`, `-` and
  `.` (RFC 3986 §3.1). It is read without regard to case and kept in lower
  case, so `HTTP://` is `Http`. A scheme other than `http` and `https` may
  have an empty host, as `file:///etc/hosts` does; `http:///path` is still
  refused. `toString` writes `Other "ftp"` as `ftp://`. `Http` and `Https`
  are unchanged, so code that matches on them only gains a branch to write.
- **Dnene134 · Path segments are encoded and decoded (url#3, url#4).**
  `Url.Builder`'s `absolute`, `relative`, `crossOrigin` and `custom`
  percent-encode each segment, so `absolute [ "files", "a/b c" ] []` is
  `/files/a%2Fb%20c`, and a `?` or `#` in a segment no longer starts the
  query or the fragment. `Url.Parser.parse` splits the path at its slashes,
  then decodes each segment before any parser sees it. So `%2F` is a `/`
  within a segment, and `s` compares decoded text. A path with an escape that
  does not decode, such as `/50%`, parses to `Nothing`, where the query's
  parser drops such a pair: a dropped path segment would route the URL
  somewhere else.
- **Dnene135 · `toQuery` has no `?` (url#5).** It answers what a `Url`'s
  `query` holds, and the builders add the `?` themselves.

The url suite grew from 105 to 122 tests, and passes on node, the BEAM and
native. Ten of the new tests are Dnene133's, where one test had refused
`ftp`; seven are Dnene134's; and the `toQuery` tests lost their `?`. Outside
the package, only node's `HttpServer` uses `Url`, through `fromString`, which
is unchanged for its `http://` URLs.

`url-beam` then failed the suites gate on three `erlc` warnings, "this
clause cannot match". `querySuffix`, inlined into a test that passes `[]`,
became `case {} of {} -> <<>>; _ -> ...`: `Core.Pass.Inline` decided a case
of a known constructor or literal, but not of an array written out. Now an
array literal is a known value: a pattern of another length never matches,
and one of the same length matches as a constructor's fields would
(`arrayMatch`). A pattern with a tail is decided only when the array is
shorter than its items. An array argument still counts as opening nothing,
so which calls are inlined does not change. The fold changed no corpus
case's Core. Only the url package's goldens moved: `deps.sha256`, the `wire`
reports, and the link reports of `node-http-server` and `url-percent`, which
reach 12 and 6 more bindings, `fromString`'s scheme check.

## GI13 · Dnene136 built: one module name, one module

Measured on the fork before any change: Dnene136's rule was already the
compiler's, through `Terminal/StandardLibrary.geng` (Dnene106). A build takes
a standard package only for a module that nothing in the project or its
`[dependencies]` provides. So a project's own `src/Url.geng` builds, and the
standard `url` package is left out. Two dependencies that expose one module
are `AMBIGUOUS IMPORT` where the module is imported, and a build that never
imports it succeeds, as Rust and Haskell do. A module of the project's own
and a dependency's with one name are the same error.

What changed is the wording:

- Two dependencies' report lists both packages in sorted order and says to
  keep one, or ask for a rename. It loses stock's note about syntax that
  might come one day, and gains one saying why a standard package is never
  ambiguous in this way.
- The project-and-dependency report says to rename the project's module or
  drop the package. Where the package is `core`, it says only to rename,
  since `core` is in every build.
- `geng help hint imports` has a section, "Two modules of one name".

(Superseded by Dnene137, §GI14: core gives way too, except its eight default
imports.) `core` is the exception to local-wins, and it is measured, not decided: a
local `src/Dict.geng` is an error. `core` underlies the default imports
(`Array`, `String`, `Maybe`), so a local module in their place would change
every module's unwritten imports. The price is that a module added to `core`
later can break a program that has one of its name. That is held to `core`'s
own changes, which the release notes must name.

Four resolve cases hold this: `two-dependencies-one-module`,
`local-module-and-dependency-module`, `local-module-named-like-core` and
`local-module-over-standard`.

## GI14 · Dnene137: a module of your own takes core's name

**Dnene137 · Core's modules give way, except the eight default imports.**
Gilbert, 2026-12-08, choosing the first of four options after §GI13. §GI13
found a local `src/Dict.geng` refused: `core` is in every build, so its 45
module names, `Time`, `Random`, `Process` and `Json.Decode` among them, were
taken from every project. Gren and Elm refuse the same names, measured with
Gren 0.6.6: a local `Dict` that is imported is `AMBIGUOUS IMPORT`, and so is
a local `Maybe` that is never imported, since the default import counts.
Elm's `core` is smaller, with JSON, time and HTTP in packages of their own.

What is built:

- A module of the project's own, or of a package in `[dependencies]`, takes
  the name of a `core` module that is not a default import, as it already
  took the name of any other standard package's (`Build.crawlModule`).
  `Details.givesWay` drops `core` from the packages a name could mean.
- A dependency's own module does the same inside that package
  (`Details.crawlModule`, `gatherForeignInterfaces`). Before, a package with
  its own `Dict` failed to build.
- `Basics`, `Array`, `Maybe`, `Result`, `String`, `Char`, `Debug` and
  `Inspect` keep their names (`Imports.defaultNames`). Every module imports
  them without writing it, so a local one would change every module's
  unwritten imports. That list grows only if the default imports do, and so
  a module added to `core` later never breaks a program.
- With a `src/Time.geng`, the project's own modules cannot reach `core`'s
  `Time`. `core`, and every package that imports `core`'s `Time`, still gets
  it. A way to name the package in an import waits, as Dnene136 says, until
  someone needs it.

The cases: `accept/local-module-over-core`, where a local `Dict` and `Time`
run on every Geng target while `core`'s `Set` runs on `core`'s `Dict`; it
requires the fork-only feature `local-wins-over-core`, since stock refuses
it. `resolve/dependency-module-over-core` is a path package that has its own
`Dict` and exposes a `Time`. `resolve/local-module-named-like-a-default-import`
(a local `Maybe`, still refused) replaces `local-module-named-like-core`.
The reports and `geng help hint imports` say the new rule.

## GI15 · Dnene138: `waitForExit` and `Os.Process` say how a child ended

**Dnene138 · `waitForExit` answers a `ProgramEnding`, in node's
`ChildProcess` and in `Os.Process`.** Gilbert, 2026-12-08. Dnene132 changed
only node's `run`. `waitForExit` still answered an `Int` in both packages,
with -1 for every signal and for a run past its duration, and node's doc
for it still said "as [run](#run) does", which Dnene132 had made untrue.
The other options were a second call beside the `Int` one, or new docs
alone.

What is built:

- **`Os.Process.run`** fails with `ProgramError { ending, stdout, stderr }`,
  as node's has since Dnene132. Its `ProgramEnding` has node's four
  endings, plus `EndingUnknown` for a child the kernel reaped before anyone
  asked, which Linux does when a program ignores `SIGCHLD`.
  - The give-up path (a grandchild holding an output open) learns why the
    child was stopped from the stop itself: `stopped` carries `TimedOut` or
    `WroteTooMuch` where it carried `{}`.
  - Otherwise `run` reads `Time.monotonic` when the child has ended badly.
    A run past its duration is `TimedOut` however the child then ended, as
    node's `run` says whenever its own timer killed the child.
- **`waitForExit`** answers `ExitedWith` a status (0 included), or
  `KilledBy` a signal: node's name from its `exit` event, or Linux's name
  for the number. A spawned child stopped by its `runDuration` is
  `KilledBy "SIGTERM"`, or `ExitedWith` if it caught the signal: only
  `run` keeps track of having stopped it.
- **The C** keeps a kind beside each child's code: exited, signaled,
  unknown, or (Windows) ended by `kill`. A second extern,
  `geng_os_process_ending`, reads the kind. A single `Int` could not carry
  both, because a Windows status is 32 bits: `exit(-1)` arrives as -1,
  which would read as signal 1. On Windows a child `kill` ended is
  `KilledBy "TerminateProcess"`.
- **The compiler's front end** gets `Terminal.Ending.status`: the status a
  shell gives, the program's own or 128 plus the signal's number. `geng
  run` and `geng test` exit with it, where a signal made them exit with -1,
  which is 255. The C compiler's, `llvm-profdata`'s and the BEAM
  toolchain's reports say how the tool ended ("was ended by SIGKILL")
  instead of "exited with status -1".
- **puritty** keeps its backend's `waitForExit : Task String Int`, with -1
  for "no status of its own", through one `exitStatus` helper. Its ssh tests
  print the ending's words for anything but an exit.

**The cases** print the ending's words where they printed -1. `kill` and a
run duration become `was ended by SIGTERM` on Linux and `was ended by
TerminateProcess` on Windows. `os-process-run` gains two rows, a child that
`kill -KILL $$` ends (SIGKILL) and one that `kill -TERM $$` ends (SIGTERM),
and every one of its -1 rows now names the time limit or the output limit.

## GI16 · The cheap items

§GI6's fifth group, in its order.

**`package diff`'s two versions.** `runGlobal` now installs the upper
version first, as `runLocal` puts the project's own code first. The
backend diffs the first against the second. `resolve`'s new
`package-diff-two-versions` diffs `widget` 1.0.0 against 1.1.0, which
adds `size`. It reports "MINOR" and "Added: size". Against the unfixed
compiler it reported "MAJOR" and "Removed: size". `diff` still clones
`https://<name>.git` and reads no `[sources]` (§GI6, after 0.1.0). So the
case gives git its own `insteadOf` in `config/git/config`, which
`resolve.py` now fills in with the daemon's URL as it does geng's files.
The repository is served as `acme/widget.git`, the path the clone asks
for.

**compiler-node#18's empty flags heading.** The compiler's own
`cli/Cli/Parser.geng` printed "You can customize this command with the
following flags:" over nothing for a command with no flags (`package diff`,
`install`, `uninstall`, `bump`). It now leaves the heading out, as
gren-argparse already did.

**The `--help` examples.** `install`, `uninstall` and `diff` spoke of "the
Browser package", "Web APIs", `import Browser` and GitHub, while showing
`github.com/geng-language/argparse`. They now speak of argparse and
`import Argparse.Parser`. A package comes from its git repository, and the
name to give is the whole one, as `geng.toml` lists it.

**"Success!" before DEBUG REMNANTS.** An optimized `make` now holds its
"Success!" line the way a refinement checker's first run does (D844), and
prints it only once `Generate.checkForDebugUses` has passed. Checked on a
`Debug.log` program: the report alone, then a clean build still says
"Success! Compiled 1 module.", and `resolve`'s `debug-in-dependency`, which
had recorded the "Success!" line, no longer has it. Generate's own check runs again later,
which costs one walk over each module's Core.

**url#2's import.** `Url.Parser.parse`'s example imports `slash`.

**browser#68's iframe children.** `Html.node`'s doc says they go in the
`iframe` element, where a browser shows none of them, and to give the page
with `src`. (Geng's `Html` has no `iframe` function; `node "iframe"` is the
way to one.) *Corrected 2026-12-09:* the doc first offered a `srcdoc`
attribute too, a claim not checked. VirtualDom renames that attribute
`data-srcdoc`, since its value is a page of HTML. The new
`corpus/browser/iframe-children-and-srcdoc` holds both facts in all three
engines: the child is in the element and not shown, and the attribute
arrives as `data-srcdoc`.

**The mount element's `id`.** The view takes the mount element's place:
its root becomes the element. A root that does not set the `id` drops it,
as every `corpus/browser/` case's HTML dump shows (`<div><div>…`, where the
page had `<div id="app">`). `Browser`'s module doc says so, and says to set
the id on the root, and `view`, `sandbox` and `element` say "in place of"
where they said "into". The new `corpus/browser/mount-id-kept-by-the-view`
sets it and clicks twice. Chromium, Firefox and WebKit all keep
`<div id="app">`, in both the page and script shapes.

