# Survey: terminal programs — the sequences, and a TUI's loop

Status: **surveyed 2026-12-20 on gmktec7, on the `terminal` branch.** Gilbert
asked for it: puritty handles a great many terminal control sequences, and
Geng programs should be able to be written as TUIs. There are two parts. The
first is the sequences: what a program writes, what it reads back, and what it
can learn about the terminal it is in. The second is the loop: whether a TUI is
a TEA program, given that bubbletea's TEA leaves too much work to the app
writer. Decisions are in §TU12 (Dgmk107, Dgmk115). §TU11's questions are answered;
§TU13 surveys layer 3, the terminal device, and its §TU13.5 has the next
questions; §TU16 looks again at the BEAM and Windows, and its §TU16.6 asks
Q9 to Q11, which §TU16.7 answers (Dgmk117); §TU17 builds layer 3 on the
BEAM, and §TU17.2 answers its Q12 (Dgmk118); §TU18 builds it on Windows.
§TU19 surveys layer 1, measures §TU11's Q4, and asks Q13 to Q15; §TU19.6
answers Q13 and Q14 (Dgmk119). §TU20 builds layer 1's decoder, with Q15
answered (Dgmk120), §TU21 its writer, and §TU22 its probe. §TU23 surveys
layer 2, the screen, and asks Q16 to Q19, which §TU23.7 answers (Dgmk121).
§TU24 builds layer 2. §TU25 surveys layer 4, `TermUi`, and asks Q20 to Q24,
which §TU25.8 answers (Dgmk122). §TU26 builds layer 4, §TU27 its
first three leftovers, and §TU28 its property test against `vt`.
Section numbers are §TU*n*.

A new git repository is named by Gilbert before it is made (2026-12-20); this
document proposes no names.

---

## TU1 · The question, and where the work is

A terminal program does five things, and only one of them is drawing:

1. **It puts the terminal into a state and takes it out again**: raw input,
   the alternate screen, mouse and paste reporting, the keyboard protocol.
   That is the operating system's tty (termios) plus a set of DEC private
   modes.
2. **It writes the screen**: cursor movement, erasing, styles, colours,
   hyperlinks, images, through CSI, OSC, DCS and APC sequences.
3. **It reads input**: keys, mouse, paste, focus, resize, and the replies to
   its own queries, all interleaved on one byte stream. This is a parser, and
   it is the harder half (§TU5).
4. **It learns what the terminal can do**, by asking it (§TU5.3). Terminfo
   does not describe the features that matter now (the kitty keyboard
   protocol, synchronized output, OSC 52).
5. **It decides what to draw**: layout, widgets, focus, and where a click
   lands. Here a browser does most of the work and a terminal does none
   (§TU7, §TU8).

Items 2 to 4 are pure functions over bytes and can be shared by every Geng
program, a TUI or a plain command-line tool that wants colour. Item 1 needs
the runtime. Item 5 is a framework.

puritty sits on the other side of the same wire. Its `vt` package
(`~/prj/puritty/vt`, `github.com/gilramir/puritty-vt`, 45 modules) **parses**
what programs write and **encodes** keys (`Vt.Keys`, `Vt.Mouse`, `Vt.Paste`).
A TUI library **writes** sequences and **parses** keys. So the code is not
shared, but the data is: `Vt.KeyTables`, the kitty key codes, and the
`Vt.Width` tables. And `vt` can be the terminal a TUI library is tested against
(§TU10).

## TU2 · What Geng has today, measured

Read from the tree on 2026-12-20.

| | node | os | beam |
|---|---|---|---|
| is standard output a terminal, and its size | `Terminal.describe`, `Terminal.initialize` | `Os.Env.standardOutputTerminal` (`isatty`, `TIOCGWINSZ`) | `standardOutputTerminal` (`io:getopts`, `io:columns`, `io:rows`) |
| raw input | `Terminal.setStdInRawMode` | **none** | **none** |
| reading standard input | `stdin` in `Node.Environment`, a `WebStream.Readable Bytes` | `Os.File.standardInput`, `Os.File.read` | not checked |
| resize events | `Terminal.onResize` | **none**: `Os.Signal.Signal` has `Hangup`, `Interrupt`, `Quit`, `Terminate`, `User1`, `User2`, no `SIGWINCH` | not checked |
| suspend and resume (`SIGTSTP`, `SIGCONT`) | none | none | none |
| a pseudo-terminal for a *child* | none | `Os.Process` `TerminalOptions`, `resize`, `foreground` (puritty's) | none |

So `os` can *host* a terminal, which puritty does, but a program cannot put its
*own* terminal into raw mode. `os` has a tty in its C (`geng_os_process.c:362`
sets a child's modes with `tcsetattr`), but not for the program itself. Erlang
has `shell:start_interactive({noshell, raw})`; **not measured here**. `erl` is
not on gmktec7's `PATH` outside devbox.

**Geng has no TEA runtime.** D271 (`m1b-source.md` §SO19.1) took
`Node.defineProgram` out. A program is `main : Task Never {}`, and events
reach it through a `Source` it reads in a loop (`core` `Source`: "the host and
Geng push, and Geng pulls"). TEA is a library where it is wanted:
`Browser.sandbox` and `Browser.element` take `{ init, update, view }` and
return a `Task Never {}`. A TUI framework has the same shape available, with
no compiler privilege (§TU8.4).

**Width.** `core` has UAX #29 grapheme clusters (`Unicode.Grapheme`, at the
`Geng.unicodeVersion`, 17.0.0) but no table of how many cells a character
takes. puritty's `Vt.Width` (9,676 lines, generated by `vt/gen-width.py`) is
libghostty-vt's table, from UCD **18.0.0**. Two Unicode versions in one
program would disagree about some characters (§TU6).

## TU3 · What a crash leaves behind, measured

The failure users notice most in TUIs is being left with a broken terminal:
no echo, the alternate screen still up, every mouse movement printing
garbage. Measured on gmktec7 with node 18.19.1 under `script(1)`. A program
sets raw mode, writes `CSI ? 1049 h` (the alternate screen) and
`CSI ? 1000 h` (mouse), then ends:

| how it ended | termios afterwards | what node wrote on the way out |
|---|---|---|
| an uncaught exception | restored (`icanon echo`) | nothing |
| `process.exit(3)` | restored | nothing |
| `SIGTERM` | restored | nothing |
| `SIGKILL` | **left raw** (`-icanon -echo`) | — |

node puts termios back (libuv resets the tty at exit) but knows nothing of the
modes the program set. **The terminal was left on the alternate screen with
mouse reporting on** every time. On `os` nothing would be restored: there is no
raw mode to undo, and `Os.Signal`'s own documentation says a signal the program
does not listen for ends it at once, "and no `Task.finally` runs".

What the other libraries do:

- **ratatui** (0.30.2): `ratatui::run(f)` is `init`, the closure, and `restore`.
  `init` installs a panic hook that restores before the panic is printed
  (`ratatui/src/init.rs:635`).
- **bubbletea** (v2.4.1): `restoreTerminalState` puts both the input's and the
  output's termios back (`tty.go:36`). The modes are part of the view
  (§TU7.2), so the renderer knows which ones to undo.

So a Geng TUI runtime has to undo **the modes it set, and termios**, on every
ending it can see: return, a failed task, and the signals it must therefore
listen for (`Terminate`, `Hangup`, `Interrupt`, `Quit`). In raw mode Ctrl-C is
a byte, not a `SIGINT`. Only `SIGKILL`, and a crash of the runtime itself,
escape. That is the same line node draws.

## TU4 · The sequences a program writes

Grouped by what they are for. Every one is a value in a library, never a
string literal in a program.

- **Cursor and screen.** CUP, CUU/CUD/CUF/CUB, ED, EL, ECH, ICH/DCH, IL/DL,
  DECSTBM scroll regions, SU/SD, DECSC/DECRC, DECSCUSR (cursor shape), DECTCEM
  (`?25`, cursor shown).
- **Style.** SGR: bold, faint, italic, blink, inverse, invisible, strike,
  overline; underline styles (`4:0` to `4:5`) and their colour (`58`); 16, 256
  and 24-bit colour for foreground and background. A style is a record, and the
  library writes the *difference* between the current one and the next, which
  is what keeps a redraw small.
- **Modes (DECSET/DECRST).** `1049` alternate screen; `1000`, `1002` and `1003`
  mouse tracking with `1006` SGR coordinates and `1016` pixel coordinates;
  `2004` bracketed paste; `1004` focus; `2026` synchronized output; `2027`
  grapheme clustering; `2031` colour-scheme reports; `7` autowrap. And the
  keyboard: kitty's `CSI > flags u` and `CSI < u`, and xterm's
  modifyOtherKeys (`CSI > 4 ; 2 m`).
- **OSC.** `0`/`2` title; `4`, `10`, `11`, `12` palette, foreground,
  background and cursor colour, set and queried; `7` working directory; `8`
  hyperlinks; `9`, `99`, `777` notifications; `22` pointer shape; `52`
  clipboard; `133` prompt marks (a shell's, not a TUI's). bubbletea v2 adds
  OSC 7501 (program status) and 7577 (resume after a terminal restart).
- **Queries.** DA1 (`CSI c`), DA2, XTVERSION (`CSI > 0 q`), DECRQM
  (`CSI ? n $ p`), CPR (`CSI 6 n`), kitty's `CSI ? u`, XTGETTCAP (`DCS + q`),
  XTWINOPS `14t`, `16t`, `18t` (sizes in pixels and cells), `CSI ? 996 n`
  (colour scheme).
- **Images.** Kitty graphics (APC `G`), sixel (DCS), iTerm2's OSC 1337. puritty
  decodes all three (`Vt.Kitty`, `Vt.Dcs`, `Vt.Iterm`), so it can check what a
  library sends.
- **Under tmux**, an OSC 52 or an image has to be wrapped in tmux's
  passthrough (`DCS tmux ; … ST`) or tmux keeps it. puritty already handles
  this from tmux's side (`packages/tmux`).

### TU4.1 · Which terminals do which, read from source

Read on 2026-12-20 from the sources vendored in puritty (`~/prj/puritty/vendor`):
alacritty `v0.3.3-1253-g54214706`, with its parser in the `vte` 0.15.0 crate;
ghostty `tip-5-gd8619f1bc` (1.3.2-dev); wezterm `vtparse-0.7.0-287-ge2a98e1b8`;
PuTTY `0.85-31-g7507c54b`; and puritty's `vt`. Each *yes* has a file and line
for the code that handles it. That list is long and is not copied here, but four
were checked by hand: alacritty's and wezterm's DECRQM for 2026, ghostty's
OSC 777, `vt`'s XTGETTCAP. *Not found* means that the parser and handlers were
searched and nothing was found. It does not prove the feature is absent.

| feature | alacritty | ghostty | wezterm | PuTTY | puritty `vt` |
|---|---|---|---|---|---|
| kitty keyboard (push, pop, `?u`) | yes | yes | yes | not found | yes |
| 2026 synchronized output | yes | yes | yes | not found | yes |
| DECRQM's reply for 2026 | always 2 (reset) | the real state | always 2 | — | the real state |
| 2027 grapheme clustering | not found | yes | yes | not found | answered, not used: clustering is always on |
| 2031 and `CSI ? 996 n` | not found | yes | not found | not found | yes |
| 2004 bracketed paste | yes | yes | yes | yes | yes |
| 1004 focus | yes | yes | yes | not found | yes |
| 1006 SGR mouse / 1016 pixels | yes / not found | yes / yes | yes / yes | yes / not found | yes / yes |
| OSC 8 hyperlinks | yes | yes | yes | not found | yes |
| OSC 52 set / read | yes / off by default | yes / asks by default | yes / ignored | not found | yes / off by default |
| OSC 10/11 query | yes | yes | yes | not found (OSC 4 only) | yes |
| SGR `4:3` and `58` | yes | yes | yes | not found | yes |
| XTVERSION | not found | yes | yes | not found | yes |
| XTGETTCAP | not found | yes | yes | not found | not answered, on purpose (`Vt/Dcs.geng:134`) |
| DECRQM in general | yes | yes | yes | not found | yes |
| kitty graphics | not found | yes | yes | not found | yes |
| sixel | not found | not found | yes | not found | yes |
| OSC 9 / 777 / 99 | not found | yes / yes / yes | yes / yes / not found | not found | yes / yes / yes |
| modifyOtherKeys | parsed, not acted on | yes | yes | not found | yes |
| OSC 22 pointer shape | parsed, not acted on | yes | not found | not found | not found |
| DECSCUSR cursor shape | yes | yes | yes | not found | yes |
| `14t` / `16t` / `18t` | yes / not found / yes | yes / yes / yes | yes / yes / yes | yes / not found / yes | yes / yes / yes |

What it means for the library:

- **Only bracketed paste is everywhere.** Each of the rest has a terminal
  without it, so every feature needs a fallback, and the probe (§TU5.3) is
  what picks it.
- **DECRQM's 2 means "known and reset", not "set".** alacritty and wezterm
  answer 2 for 2026 whatever its state, and 0 means not recognized. So
  2026 is detected by "the answer is not 0", not by the answer being 1.
- **XTGETTCAP cannot be the main probe.** alacritty, PuTTY, tmux (§TU5.3)
  and puritty itself do not answer it. DECRQM, kitty's `?u` and XTVERSION
  cover more terminals.
- **OSC 52 reads are mostly refused**, which is right: a program cannot
  count on reading the clipboard, only on setting it.
- **PuTTY is the floor.** It has paste, SGR mouse, `14t` and `18t`, OSC 0 to 2
  and 4, and none of the newer protocols. A library that works well there and
  better elsewhere has its fallbacks right.

Not covered: VTE (gnome-terminal), xterm, kitty itself, Windows Terminal (its
source is vendored too, `vendor/terminal`, and not read here), and tmux beyond
§TU5.3.

## TU5 · The sequences a program reads

### TU5.1 · One stream, many kinds of event

Standard input carries, interleaved: text; keys in the legacy encodings,
modifyOtherKeys, or kitty's `CSI … u`; mouse reports (X10, SGR, SGR pixels);
bracketed paste (`CSI 200 ~` … `CSI 201 ~`, which can be megabytes); focus in
and out; colour-scheme changes; and the replies to every query in §TU4. The
decoder is a pure state machine:

    feed : Bytes -> Decoder -> { decoder : Decoder, events : Array Event }

A read can end in the middle of a sequence, so the decoder carries the
unfinished prefix to the next `feed`. A sequence it does not know comes out as
`Unrecognized Bytes`, not dropped, so a program can say what it got (keep
error reasons).

### TU5.2 · A lone ESC

`ESC` is the Escape key and the first byte of almost every sequence. A
decoder that has seen `ESC` and nothing after it cannot tell which it is until
the next byte comes or does not. Two answers:

- **Kitty's protocol with its "disambiguate" flag** sends Escape as
  `CSI 27 u`, so a bare `ESC` is always a sequence's start. Where the
  terminal has the protocol, there is no ambiguity.
- **Elsewhere, a timeout.** A pure decoder has no clock, so it reports that it
  holds a prefix (`pending : Decoder -> Bool`), and the loop calls `flush`
  when no byte has come within its timeout. bubbletea's reader
  (`charmbracelet/ultraviolet`, `terminal_reader.go:26` in the copy in
  gmktec7's Go module cache, from 2025-10-17) uses `DefaultEscTimeout = 50 *
  time.Millisecond`. bubbletea v2 also always asks for kitty's
  disambiguate flag (`cursed_renderer.go:1276`, "always enable basic key
  disambiguation"). The value is the loop's to choose (§TU11 Q4).

### TU5.3 · Asking the terminal what it does, measured against tmux

Every terminal answers DA1. A program can therefore send its queries, then
DA1, and when DA1's reply arrives, treat every query still unanswered as
unsupported. It does not have to wait out a timeout per query. Measured
2026-12-20 against tmux 3.4: a private server (`-S` socket, `TMUX`
unset, no client attached), 100 × 30, each query followed by DA1.

| query | tmux 3.4's reply |
|---|---|
| DA1 | `CSI ? 1 ; 2 ; 4 c` |
| DA2 | `CSI > 84 ; 0 ; 0 c` |
| XTVERSION | `DCS > \| tmux 3.4 ST` |
| CPR | `CSI 1 ; 1 R` |
| `14t`, `16t`, `18t` | `4;960;1600`, `6;32;16`, `8;30;100` |
| DECRQM `2026`, `2027`, `2004`, `1004`, `1006`, `2031`, `1049` | **none** |
| kitty `CSI ? u` | none |
| OSC 10, OSC 11 | none |
| XTGETTCAP `RGB`, `Smulx` | none |
| `CSI ? 996 n` | none |

What that shows:

- **The DA1 sentinel works**: every unanswered query was settled by DA1's
  reply within the read, with no timeout reached.
- **"No reply" is not "not supported"** under a multiplexer. tmux 3.4
  answered no DECRQM at all, not even for `1049` and `2004`, which it
  implements. A probe that trusts DECRQM alone would turn off bracketed paste
  inside tmux. The capability record needs three values, *yes*, *no* and
  *unknown*, and a program's defaults for *unknown*.
- **tmux makes up pixel sizes** when no client is attached (16 × 32 cells).
  Pixel sizes are a hint, never the truth, for anything that places an image.
- The OSC 10/11 answers come from the outer terminal when a client is
  attached; with none attached there is none. Measuring tmux with a client,
  and gnome-terminal (VTE, installed, needs a display), is left for the
  prototype.

## TU6 · Width

A TUI draws into cells, so it must know how many cells a string takes. If it
disagrees with the terminal about one character, everything after it on that
row is in the wrong place. Three sources of disagreement:

- **Unicode versions.** `core` is at 17.0.0; puritty's table is at 18.0.0, and
  its own notes record a change between versions (`gen-width.py`: U+4DC0 to
  U+4DFF became wide in Unicode 16). The library's table must be at
  `Geng.unicodeVersion`, generated with `core`'s tables, or the two halves of one
  program disagree.
- **Clusters.** Terminals without mode 2027 give width to each code point, not
  to each grapheme cluster, so a family emoji is several cells there and two
  in a terminal with 2027. The library has to know which (§TU5.3) and lay out
  the same way.
- **Emoji presentation.** VS15 and VS16 change a character's width; puritty's
  table carries the `Extended_Pictographic` ranges for exactly that.

## TU7 · What ratatui and bubbletea do, read from source

Shallow clones on 2026-12-20: ratatui `87dd4e3` (0.30.2), bubbletea `5fa6015`
(v2.4.1).

### TU7.1 · ratatui

- **Immediate mode with two buffers.** `Terminal::draw(|frame| …)`
  (`ratatui-core/src/terminal/render.rs:81`) runs the app's closure once per
  frame. Widgets render into a `Buffer` of `Cell`s inside a `Rect`
  (`Widget::render(self, area, buf)`, `ratatui-core/src/widgets/widget.rs:73`).
  Then `Buffer::diff` (`ratatui-core/src/buffer/buffer.rs:737`) compares the
  frame with the last one, and only changed cells are written.
- **Layout** splits a `Rect` by constraints with the `kasuari` Cassowary
  solver (`ratatui-core/Cargo.toml:73`).
- **Widget state** that outlives a frame, such as a list's selection and
  offset, is a `StatefulWidget`'s `State`, which the app owns and passes in.
- **No event loop and no model.** The app writes `loop { terminal.draw(…);
  handle_events() }` itself, reading crossterm's `event::read()`. Its own
  example in `ratatui/src/init.rs` is exactly that loop. Backends are crossterm,
  termion, termwiz and termina.

### TU7.2 · bubbletea v2

v2 has changed what this survey's question assumed of it:

- **The renderer is a cell buffer with a diff** (`cursed_renderer.go`, over
  `charmbracelet/ultraviolet`'s `ScreenBuffer`), as ratatui's is.
- **But the view is still a string.** `View.Content` "holds styled strings …
  encoded as ANSI escape codes" (`tea.go:97`). Layout is still string-joining
  with lipgloss and measuring the result.
- **Mouse hit-testing is still the app's.** `View.OnMouse`'s own documented
  example finds a word with `strings.Index` over the content, and compares
  the click's `X` and `Y` with that index by hand (`tea.go:111`).
- **The terminal's modes are part of the view**: `AltScreen`, `MouseMode`,
  `ReportFocus`, `KeyboardEnhancements`, `WindowTitle`, colours, cursor,
  images, progress bar. The runtime diffs them as it diffs cells, and knows
  which to undo at exit. This is a good idea and §TU8 takes it.
- **Composition is still nested TEA**: a child component's `Update` and
  `View` are called by its parent, and its messages are forwarded by hand.

So the complaint is not about TEA itself. It is that bubbletea's view has no
structure the runtime can use. A browser's `Html msg` gives the browser
layout, hit-testing, focus and the inner state of form controls. A string gives
the runtime none of them.

## TU8 · The design proposed

### TU8.1 · Layers

1. **The sequences, pure.** Writing sequences (typed: `Style`, `Mode`,
   `Color`, `Osc`); `Decoder`, `feed`, `flush`, `Event`; a capability probe
   with *yes*, *no* and *unknown* (§TU5.3); and widths (§TU6). Of use without
   any TUI: `geng help`'s colours, a progress line, a test runner.
2. **The screen, pure.** `Buffer`, `Cell`, `Rect`, constraint layout, and
   `render : Capabilities -> Buffer -> Buffer -> Bytes`, the diff, inside
   synchronized output where the terminal has it. This is ratatui's level. A
   program that wants its own loop, a game for instance, stops here.
3. **The tty, in each platform package.** Raw mode, the program's own
   terminal size and its changes, `SIGTSTP` and `SIGCONT`, and **restoring on
   every ending** (§TU3). On node, `Terminal` has most of this. On `os`, it
   needs termios for the program itself and `SIGWINCH`, `SIGTSTP` and
   `SIGCONT` in `Os.Signal`. On the BEAM it is to be measured (§TU2).
4. **The framework.** `Tui.element`, in `Browser.element`'s shape (§TU8.4),
   with a small set of widgets.

### TU8.2 · The view is a tree the runtime understands

`view : Model -> Ui msg` returns layout, widgets and handlers, not a string:

- **Layout and drawing are the runtime's.** It lays the tree out, draws it
  into a `Buffer`, and diffs (layer 2).
- **Hit-testing is the runtime's.** It knows which `Rect` each node got, so
  `onClick`, `onScroll` and `onHover` turn a mouse report into the `msg`
  directly. Nothing like bubbletea's `strings.Index`.
- **Focus is the runtime's.** It keeps a focus ring. Tab and Shift-Tab move
  along it, keys go to the focused node's handler, and a top-level `onKey`
  takes the program's shortcuts.
- **The terminal's modes are declared in the view**, as bubbletea v2 does:
  `{ altScreen, mouse, focus, keyboard, title, cursor }`. The runtime sets the
  difference between frames, and at exit undoes everything it set.

### TU8.3 · State outside the model

The DOM keeps a text field's cursor and a div's scroll offset, and Elm's model
never sees them. The app reaches them only through `Browser.Dom`'s tasks
(`focus`, `getViewport`, `setViewport`), which can fail with `NotFound id`.
The proposal copies that:

- **What the runtime keeps**, per stateful widget, keyed by an id: focus (one
  id for the whole screen), scroll offsets, a text field's cursor and
  selection, a list's highlight when the app does not control it. The rule:
  **if the app would ever read it to decide something, it is in the model; if
  only drawing needs it, it is the runtime's.** A field's *value* is the app's
  (`onInput`).
- **Ids are explicit**, never a widget's position in the tree. State keyed by
  position moves when the view is reordered, which is React's key problem, and
  it fails silently. A stateful widget cannot be built without an id. A frame
  that uses one id twice is reported with both places.
- **Lifetime is the DOM's.** After each frame the runtime drops the state of
  every id the frame did not draw. An id marked `keep` (a hidden tab's
  scroll position) survives.
- **Controlled or uncontrolled, per property.** A value the view gives
  (`scroll = Just model.offset`) wins, and the runtime only reports changes;
  one it does not give is the runtime's. When the app changes a field's value
  itself, the cursor is clamped to the new length.
- **The app reaches it through tasks**: `Tui.focus id`, `Tui.scrollTo id n`,
  `Tui.viewport id : Task NotFound Viewport`. `update` stays pure.
- **The runtime is itself a pure function**:

      step : Input -> Ui msg -> Runtime -> { runtime : Runtime, messages : Array msg, buffer : Buffer }

  Only the shell around it touches the tty. A test feeds keys and clicks and
  checks the messages and the cells, with no terminal (§TU10).
- **The kinds of state are a closed set**: scroll, text, list, focus. A
  widget from another package builds on those, or keeps what else it needs in
  the model, or is a closure record (Dgmk107, §TU12).

### TU8.4 · The loop, in Geng's terms

Since D271, TEA is a library. `Browser.element`'s signature is the template:

    Tui.element :
        { init : { model : model, command : Command msg }
        , update : msg -> model -> { model : model, command : Command msg }
        , view : model -> Ui msg
        }
        -> Task Never {}

It runs in `main`'s task. It reads input, resize events and signals from one
`Source` (fan-in is free, as `Source` says). It holds the tty in a
`Task.bracket`, so returning and failing both restore it, and it listens
for the signals that would skip the bracket (§TU3). A `Tui.view : Ui Never
-> Task x {}` draws once and returns, like `Browser.view`, for a command-line
tool that prints a table.

A program that wants no framework uses layers 1 to 3 and writes its own loop
with `Source.next`, as ratatui's users do.

## TU9 · Where each layer lives

The test from `releasing.md` §RL3.1: a package is standard if it carries a
runtime's externs, if the toolchain writes code against it, or if another
standard package needs it. Anything that could be released on its own schedule
is hosted. Any package may declare externs (`ffi.md` §F7), so the tty's place is
a judgement, and it is made in §TU3's terms. The platform runtime already owns
standard input, restoring needs the runtime's exit path and its signals,
and the runtimes change with the backends.

| layer | where | why |
|---|---|---|
| 3, the tty | **standard**, in `node`, `os`, `beam` | the runtime's own standard input and exit; §RL3's reason for the platform packages |
| 1, the sequences | **hosted to begin with, standard later?** (§TU11 Q1) | pure, so §RL3.1 says hosted; but argparse went standard on usefulness (Dgmk97), `geng help` could use it, and its width table must follow `core`'s Unicode version (§TU6) |
| 2, the screen | **hosted** | its API will move while layer 4 is designed |
| 4, the framework | **hosted** | the most churn, and the standard library's promise would fix it too early |

Go draws nearly the same line: raw mode and terminal size are in
`golang.org/x/term`, outside the standard library, and Go has no TUI
framework. Geng's differs in layer 3 only, because there the externs belong to
the platform runtime.

## TU10 · How it would be tested

- **puritty's `vt` is the terminal under test.** Feed what layer 2 writes into
  `Vt.feed`, read the screen back (`Vt.rowTexts`, `Vt.dump`), and compare
  it with the `Buffer` that was meant. It is pure Geng, so it runs on every
  target. It checks the diff renderer, which is where these libraries'
  bugs tend to be: a style left on, a wide character's second cell, a
  scroll region.
- **The decoder against `vt`'s encoder.** `Vt.Keys.encode` turns a key into
  bytes, the way Ghostty does (puritty's `docs/phase3-input.md` V47). Decoding them
  back must give the same key, for every key, modifier and mode `vt` knows.
  That is a round trip over a table, and a fuzzer over the same.
- **The runtime as a pure function** (§TU8.3) is tested with no tty at all.
- **The simulator** (`m4-simulation.md`) can drive a TUI with recorded input
  and replay a failing session.

## TU11 · Questions for Gilbert

*Answered 2026-12-21: Q1 to Q3 as leaned, with one new repository,
`geng-language/terminal`; Q5 by `std/unicode` on `main`; Q4 waits for its
measurement. §TU12, Dgmk115.*

- **Q1. Layer 1, standard from the start or hosted until it settles?**
  Leaning: hosted, and promoted once its API has had a real program against
  it. That is the path argparse took before Dgmk97.
- **Q2. Where the hosted packages live.** A repository of their own or
  several, named by Gilbert, or directories under this one for now, as
  `tools/` holds tools. Leaning: one repository for layers 1, 2 and 4 while
  they move together, split later if they need to.
- **Q3. The order.** Leaning: layer 3 for `os` and node first, then layer 1's
  decoder with the `vt` round trip, then layer 2 with the `vt` gate, and only
  then the framework, against one real program. puritty's own settings or
  picker, run in a terminal, would be a candidate, or a small new example.
- **Q4. The lone-ESC timeout's default.** bubbletea's is 50 ms (§TU5.2).
  Over ssh the bytes of one sequence may arrive further apart than that.
  That is not measured, and it should be, over a real link, before the
  number is chosen.
- **Q5. Width.** Move a width table into `core` beside `Unicode.Grapheme`, at
  `Geng.unicodeVersion`, so puritty and the library share one? Or keep it in
  layer 1? `core` is where the version is kept in step.

## TU12 · Decisions

- **Dgmk107 · Widgets from other packages are closure records; Geng gets no
  existential types for now** (Gilbert, 2026-12-20). A widget whose state the
  runtime's closed set (§TU8.3) does not cover is a record of functions that
  close over its state, such as
  `type Widget = Widget { handle : Event -> Widget, draw : Size -> Cells }`.
  What that gives up: the state cannot be inspected, compared or recorded for
  replay, and reconciling with new properties is a function the widget
  supplies. Existential types (`exists s. (Widget s, Inspect s) =>
  AnyWidget s`) would keep the state a value. They are held in the register
  (`open-items.md`, "Existential types"), with the design sketched and what
  they need first.
- **Dgmk115 · Layer 3 is built first, in the platform packages; layers 1, 2
  and 4 are hosted, together, in `geng-language/terminal`** (Gilbert,
  2026-12-21; §TU11 Q1 to Q3). The order is bottom up: layer 3 for `os` and
  node, then layer 1's decoder with `vt`'s round trip (§TU10), then layer 2
  with `vt` as the terminal under test, and only then the framework, against
  one real program. Layer 1 is hosted until such a program has used its API,
  as argparse was before Dgmk97, and is promoted then if it earns it. The
  three hosted layers share one repository while they move together, and
  split later if they need to.
  Q5 is settled on `main`: the width table is `std/unicode`'s
  `Unicode.Width` (`m4-unicode.md` UN7, Dgmk110), at `core`'s Unicode
  version, so layer 1 depends on `unicode` rather than carrying a table.
  Q4, the lone-ESC timeout's default, is measured over a real ssh link
  before a number is chosen, when layer 1's decoder is built.
- **Dgmk116 · Layer 3 is `Os.Terminal` and node's `Terminal`, a restore the
  runtime owns, and restore bytes the program hands it** (Gilbert,
  2026-12-21; §TU13.5 Q6 to Q8). `os` gets a module of its own, `Os.Terminal`,
  and `Os.Env.standardOutputTerminal` stays. While the terminal is raw, a
  terminating signal nobody listens for (`Terminate`, `Hangup`, `Interrupt`,
  `Quit`) restores the terminal and then ends the program, always, with no
  call to turn it on; a program that never makes its terminal raw is
  unchanged. What undoes the program's modes is a byte string layer 3 writes
  as it was given, so layer 3 does not grow with layer 1's vocabulary.

## TU13 · Layer 3, the terminal device: survey, 2026-12-21

Dgmk115 builds layer 3 first, in `os` and node. This section measures what
each has for a program's **own** terminal, and what has to be added for §TU3's
rule: undo termios and the modes the program set on every ending it can see.
Read from the `terminal` branch after main's merge (8b67a4d42), and measured
on gmktec7 through a pseudo-terminal that a Python script opens, types into
and reads (no tmux).

### TU13.1 · What there is

| | node | os | beam |
|---|---|---|---|
| is it a terminal, its size | `Terminal.initialize`, `describe` (stdin *and* stdout must be ttys) | `Os.Env.standardOutputTerminal`, `standardErrorTerminal` (`isatty`, `TIOCGWINSZ`, packed columns × 65536 + rows) | `Beam.standardOutputTerminal` (`io:getopts`, `io:columns`, `io:rows`) |
| raw mode | `Terminal.setStdInRawMode`, `process.stdin.setRawMode` | **none**; the only `tcsetattr` is a child pty's (`geng_os_process.c:362`) | **none** |
| reading the terminal | `stdin`, a `WebStream.Readable Bytes` over `process.stdin` | `Os.File.standardInput`; a standard handle waits in the scheduler's `poll` before it reads (`geng_os_file.c:505`), so a read never holds the program | **none**: `Beam.Environment` is `{ args, argsAsBytes }` |
| resize | `Terminal.onResize` (`process.stdout.on("resize")`) | **none** | **none** |
| signals | `Node.onSignalInterrupt`, `onSignalTerminate` only; the extern takes a name (`Node.js:104`) | `Os.Signal`: `Hangup`, `Interrupt`, `Quit`, `Terminate`, `User1`, `User2`, by number, through one signalfd the scheduler polls (`geng_os_signal.c`) | **none** |
| `--simulate` | `Terminal` is "not a terminal" and stdin is empty and closed (§SM19) | — | — |

**Measured, node raw input through Geng.** A program that calls
`setStdInRawMode` and reads `stdin` (devbox node 22.23.2), typed `a`, Ctrl-C,
Up and Return, `b` in one write: it read `61031b5b410d62` in one piece. Ctrl-C
is the byte 03 and did not end the program; Ctrl-Z is the byte 1a. After the
program ended, termios was `icanon echo` again: libuv's own reset, as §TU3
found on node 18.

**Measured, the BEAM** (OTP 27, devbox). `shell:start_interactive({noshell,
raw})` answers `ok` and termios is `-icanon -echo` while it runs, but three
ways of reading gave no byte in 4 s: `io:get_chars("", N)`,
`io:get_chars(user, "", N)` (the eval's group leader is `user`), and
`file:read(standard_io, N)`; `io:setopts([{binary, true}])` first changed
nothing. Without `start_interactive`, Ctrl-C reached the emulator's `BREAK`
menu. Geng's BEAM programs start as an escript (`-escript main geng_main`) and
a release's `foreground` with `-noinput` (`geng_release.erl:271`). So the BEAM
is left for after `os` and node; what it would need is not known yet.

### TU13.2 · What runs at each ending

`Task.finally` is not a way to restore. **Measured:** `Node.exitWithCode 3 |>
Task.finally release` and `Os.Env.exitWithCode 3 |> Task.finally release` each
end with status 3, and the release never runs. Both platforms end a program by
exiting the process: node's `_TaskPrim_mainEnd` and `exitWithCode` call
`process.exit()` (`Prim.hs:1235`, `Node.js:90`); on `os` `geng_exit` and the
crashes (`geng_crash`, `geng_crash_todo`) call `exit()` (`geng_rt.c:1248`,
`geng.c:1862`), the exhausted stack's handler writes its message through `geng_sys_die`,
which calls `_exit(1)` (`geng.c:1794`, `geng_sys.c:98`, D489), so no
`atexit` handler runs there.

| ending | node: termios | node: modes | os: what could restore |
|---|---|---|---|
| `main` completes, `exit`, `exitWithCode` | libuv restores | nothing | an `atexit` handler |
| a crash (`Debug.todo`, a kernel crash) | libuv restores | nothing | an `atexit` handler |
| the stack exhausted (`os`) | — | — | the fault handler, before `_exit` |
| `SIGTERM` not listened for | libuv restores (§TU3) | nothing | a handler, then the default action |
| `SIGHUP`, `SIGINT`, `SIGQUIT` not listened for | not measured | nothing | the same |
| one listened for | the program decides | the program decides | the program decides |
| `SIGTSTP` (a raw terminal sends none for Ctrl-Z, measured above; `kill -TSTP` can) | not measured | nothing | a handler: restore, stop, re-enter on `SIGCONT` |
| `SIGKILL` | left raw (§TU3) | nothing | nothing can |

### TU13.3 · What is proposed

**A restore the runtime owns, and the bytes the program gives it.** Each
platform keeps the termios it found and a byte string the program sets: what
undoes the modes it turned on (`CSI ? 1049 l`, `CSI ? 1000 l`, `CSI ? 2004 l`,
the kitty keyboard's pop, a shown cursor). Layer 3 does not know what the
modes mean; layer 1 writes the string and layer 4 keeps it current. At every
ending in §TU13.2's table, the platform writes the bytes and puts termios back.
On `os` that is one async-signal-safe C function (`write`, `tcsetattr`) called
from `atexit`, from the stack fault handler and `geng_sys_die`, and from a
handler for each of `Terminate`, `Hangup`, `Interrupt` and `Quit` while the
terminal is raw and no listener holds it, which then restores the default
action and raises the signal again. `Os.Signal`'s `take` and `give_back`
already keep and restore the disposition they replace, so a listener that
stops gives the signal back to this handler. On node it is a
`process.on("exit")` handler writing with `fs.writeSync`, and the same four
signals' handlers re-raising with `process.kill`.

**The surface,** shaped alike on both so that layer 4 can be written once:

- `os`: a module `Os.Terminal`: `initialize : Task x (Maybe Permission)`
  (standard input and output are terminals); `raw : Permission -> Task Error
  {}` and `restore : Permission -> Task x {}` (`cfmakeraw`'s flags;
  `OPOST` off, so a newline is written `\r\n`);
  `setRestoreBytes : Permission -> Bytes -> Task x {}`; `size`;
  `onResize : Permission -> Source msg -> (Size -> msg) -> Task x Listener`,
  `SIGWINCH` through the signalfd `Os.Signal` already has; `suspend :
  Permission -> Task x {}`: restore, stop the process (`SIGSTOP`), and on
  `SIGCONT` put the raw mode and the bytes' inverse back, answering when it
  has. `Os.Signal` gains `Suspend` (`SIGTSTP`) and `Continue` (`SIGCONT`), so
  a program can listen for them; one that does not gets the default handler
  above.
- node: `Terminal` gains `setRestoreBytes` and `suspend`, and `Node` gains
  `onSignalHangup`, `onSignalQuit`, `onSignalSuspend` and `onSignalContinue`
  beside the two it has. `setStdInRawMode` and `onResize` stay as they are.
- `--simulate`: stand-ins that keep the bytes and the raw flag, so a
  simulated run can say what an ending would have left.
- Windows (`m4-windows.md`): the same surface over `SetConsoleMode` and
  `ENABLE_VIRTUAL_TERMINAL_INPUT`, after the first release, which is Linux
  only (`releasing.md` §RL11, Dgmk42).

### TU13.4 · How it would be tested

A harness piece that runs a program on a pseudo-terminal, as this section's
measurements did, for each ending in §TU13.2's table, and checks two things
afterwards: termios is what it was before (`icanon echo`), and the last bytes
the program wrote are its restore bytes. Every ending is one row, on node and
on `os`, so removing any one of the `atexit`, fault or signal calls fails a
row. The raw bytes are checked as here: Ctrl-C, Ctrl-Z and an escape sequence
arrive as bytes. Resize is a `TIOCSWINSZ` on the master, which the kernel
turns into `SIGWINCH` for the program. Suspend is `SIGTSTP` from outside, then
`SIGCONT`, with termios read in between. It never uses the user's terminal or
tmux.

### TU13.5 · Questions

*Answered 2026-12-21 as leaned: §TU12, Dgmk116.*

- **Q6. `Os.Terminal` a module of its own,** or these in `Os.Env` beside
  `standardOutputTerminal`? Leaning: its own, since it has a permission and
  listeners of its own, and `standardOutputTerminal` stays where it is.
- **Q7. The default handlers.** While the terminal is raw, a signal nobody
  listens for restores and then ends the program, where today it ends it at
  once. Leaning: yes, always while raw, since it changes no program that does
  not make the terminal raw, and the alternative is §TU3's broken terminal.
- **Q8. The restore bytes in layer 3.** Leaning: a byte string, not a set of
  typed modes, so that layer 3 does not grow with layer 1's vocabulary.

## TU14 · Layer 3 on `os`, built, 2026-12-21

§TU13.3's proposal for `os` on Linux, as Dgmk116 took it. node's half, the
`--simulate` stand-ins and Windows' console are still to come; BEAM's layer 3
waits for §TU13.1's finding (no raw reads) to be answered.

**`Os.Signal`** gains `WindowChange` (`SIGWINCH`, 28), `Suspend` (`SIGTSTP`,
20) and `Continue` (`SIGCONT`, 18). `Suspend` listened for does not stop the
program: it is the program's to act on, with `Os.Terminal.suspend`. On Windows
each is refused by name, as `Quit` and the user signals are.

**`Os.Terminal`** (`std/os/src/Os/Terminal.geng`) is the surface §TU13.3
gave, with two changes made while writing it. `raw` is `makeRaw`, since the
name is a verb beside `restore`. `onResize` is `Task Error Listener`, not
`Task x`, since it opens `Os.Signal`'s signalfd, which can fail as
`Signal.listen` can. A resize listener is one of `Os.Signal`'s listeners
(`geng_os_signal_listen_resize`), whose message is made of the size read when
the signal is read, so changes close together arrive as one with the last
size.

**The restore** is `geng_os_terminal.c`'s `restore_now`: the restore bytes,
copied outside the heap, written to standard output, then the termios
`makeRaw` first found put back, with `write` and `tcsetattr` only. It is
called:

| ending | from |
|---|---|
| `main` completes, `exit`, `exitWithCode`, a crash | `atexit`, registered by the first `makeRaw` or `setRestoreBytes` |
| the stack exhausted | `geng_dying`, a hook the runtime gained: `geng_sys_die` calls it before `_exit` (`internal/c-backend/runtime/geng.h`) |
| `SIGTERM`, `SIGHUP`, `SIGINT`, `SIGQUIT` while raw, unlistened | a handler that restores, gives the signal its default and raises it again, so the status still says the signal |
| `SIGTSTP` while raw, unlistened | a handler that restores, stops the process, and makes the terminal raw again when it is continued |

A signal the program was started with ignored keeps its `SIG_IGN`: the
handler is not put in. While a listener holds a signal, the handler is kept
in `Os.Signal`'s `before`, which `give_back` puts back when the last listener
stops (`geng_os_signal_fallback`). `restore` takes the handlers away with the
raw mode; the restore bytes are still written at the end, raw or not.

**Tested** by `corpus/accept/os-terminal`, whose program starts itself again
on a pseudo-terminal of its own (`Os.Process`'s `Terminal`), under `sh -c`,
with the ending as its argument, and has python3 wait for it and print its
status, then `stty` print the terminal's modes. Eighteen rows: the eight
endings above; a listened `SIGTERM`, which is the program's; a listener
stopped, which gives `SIGTERM` back to the restore; `SIGHUP` ignored from the
start, which stays ignored; `suspend` and an unlistened `SIGTSTP`, each
continued by a shell the program started, with the modes raw again after;
a resize to 100 by 30 read as `onResize`'s message; Ctrl-C, Ctrl-Z and Up
typed, read as the bytes `031a1b5b41`; `restore`; the size; and
`initialize` on pipes, `Nothing`. Each row's output shows the restore bytes,
`<R>`, where the platform wrote them, and `icanon echo` after. The shell
does not wait for the child itself because its message for a child ended by
`SIGQUIT` adds "(core dumped)" or not as the machine has cores taken, which
was measured here with `ulimit -c 0`.

Each path was taken out in turn and the case run, and each failed rows:
without the `atexit` call, the return, `exitWithCode`, crash, listened,
ignored, suspend, `SIGTSTP`, resize, bytes and size rows end raw with no
`<R>`; without `geng_dying`, the exhausted stack's; without the ending
handlers, the four signals' and the stopped listener's; without the
`SIGTSTP` handler, `SIGTSTP`'s, which stops with no `<R>` first; and with a
started-ignored `SIGHUP` given the handler anyway, that row ends by 129. The
case ran ten times in ten on `geng-c`, and passes on `geng-c-gc` and
`geng-c-gcc`.

`os-signal` gains a row in which the three new signals are listened for and
read back, and `os-signal-windows` a row in which they are refused. The row
sends each and reads it before sending the next. Its first version sent all
three in one shell. It hung on all three native targets in the harness, and
ran to its end once by hand and five times under strace: the kernel drops a
pending `SIGCONT` when a stop signal is sent, and a pending stop signal when
`SIGCONT` is. So a program that listens for both can miss one that comes
while the other waits to be read. That is the kernel's, and a terminal
program acts on whichever came last.

## TU15 · Layer 3 on node, built, 2026-12-22

§TU13.3's node half, in `std/node`. `Terminal` gains `setRestoreBytes` and
`suspend`; `Node` gains `onSignalHangup`, `onSignalQuit`, `onSignalSuspend`
and `onSignalContinue` beside `onSignalInterrupt` and `onSignalTerminate`.
`setStdInRawMode` stays the raw switch, so `setStdInRawMode False` is node's
`restore`. Each new extern has its `--simulate` stand-in
(`Ext/Sim/Terminal.js`), which does nothing, since a simulated program has
no terminal (§SM19).

**The restore** is `Ext/Terminal.js`'s. An `"exit"` listener writes the
restore bytes with `fs.writeSync`. `main`'s end, `exitWithCode` and a crash
all come to `process.exit` (§TU13.2), and libuv puts the modes back after
it. While stdin is raw, a listener for each of `SIGTERM`, `SIGHUP`, `SIGINT`
and `SIGQUIT` writes the bytes, calls `setRawMode(false)`, takes itself and
its kin away and sends the signal again, which with no listener left ends the
program by it. It does nothing when the program has a listener of its own
(`process.listenerCount` above one). `SIGTSTP` is handled the same way, by
`suspend`'s body: the bytes, `setRawMode(false)`, `SIGSTOP` to itself, which a
process takes before `kill` returns, and raw again once it is continued.

**Measured, node's own behaviour** (devbox node 22.23.2), which fills
§TU13.2's two "not measured" cells:

- With the listeners taken out of `Ext/Terminal.js`, node by itself puts
  termios back at `SIGTERM` and `SIGINT`, but not at `SIGHUP` or `SIGQUIT`,
  which leave the terminal `-icanon -echo`. Once a `SIGTERM` listener has been
  added and removed, it does not put it back at `SIGTERM` either.
- node gives every signal its default as it starts, but for `SIGPIPE` and
  `SIGXFSZ`, which it ignores. A node started with `SIGHUP` ignored has
  `SigIgn: 0000000001001000` in `/proc/self/status` and is ended by a
  `SIGHUP` it sends itself, as a Geng program is. So `os`'s rule, a signal
  started ignored stays ignored, cannot be kept on node: the program never
  sees the ignore. A first version read `SigIgn` to keep it, and read
  nothing.
- A program waiting for nothing but `Terminal.onResize` is ended with "main
  cannot complete": a resize listener keeps nothing running. That is
  `onResize` as it was before this work. A program that reads stdin, as a
  terminal program does, is kept running by the read.

**Tested** by `corpus/accept/node-terminal`, `os-terminal`'s twin, on every
`geng-*` node target. `stock-gren` skips it, by the new `terminal-restore`
feature, and so does `geng-hs-sim`, since it starts a program. node's
`ChildProcess` has no pseudo-terminal, so the case starts itself through
`driver`, a few lines of python3 that open one of 80 by 24, run the child on
it as its controlling terminal, resize it or type into it when the child
writes `ready`, and print the child's output, status and the terminal's
modes. The driver holds the terminal's other side open until the child is
waited for. That way the modes it reads with `tcgetattr` are the ones the
child left, and not those of a terminal the kernel made new once its last
side was closed. Seventeen rows, `os-terminal`'s less the exhausted stack,
which on node is the crash: V8's `RangeError`, whose trace lines the driver
leaves out. Two rows read differently from `os`: output keeps `\r\n` (libuv's
raw mode keeps `ONLCR`), and `SIGHUP` ignored from the start ends by 129.

Each path was taken out in turn and the case run, and each failed rows:
without the `"exit"` listener, nine rows end with no `<R>`; without the
signal listeners, the four signals', the removed listener's and the
started-ignored `SIGHUP`'s, four of the six left `-icanon -echo`; without the `SIGTSTP` listener, `SIGTSTP`'s;
and with the program's own listener not looked for, the listened row writes
`<R>` while the program goes on. The case ran ten times in ten on `geng-hs`.

Two gates move. `core-golden` gains `node-terminal`'s Core and its slice of
the deps manifests, and `node.Node` and `node.Terminal`'s hashes change with
the new functions. And `simulation`'s recording of `hello-native` is made
again: its linked `app` differs from the one recorded only by §TU14's
`geng_dying`, which the runtime now carries (the new binary has the symbol,
the old has not). §TU14 moved it and its gates did not run `simulation`.

What layer 3 still lacks: Windows' console (`SetConsoleMode`, after the
first release), and the BEAM, whose raw reads §TU13.1 found do not arrive.

## TU16 · Layer 3 on the BEAM and on Windows: a second look, 2026-12-22

Gilbert asked for both to be looked at again, and for the BEAM, whether any
program already does what layer 3 does. Everything in this section was
measured on gmktec7 (the BEAM) and on beelink1 (Windows 11, build 26300), with
the probes in `bench/terminal-layer3/`, unless it says it was read in source.
Two surveys read the sources of the projects named below (cloned 2026-12-22).

### TU16.1 · The BEAM: why §TU13.1's reads were empty

**`shell:start_interactive({noshell, raw})` came in OTP 28.0** (erlang/otp
PR #8962, "Implement lazy-read and noshell raw mode"). Before it, the function
has no clause for the tuple. Read in OTP 27.3.4.17's `shell.erl` and
`user_drv.erl`: the tuple is taken for the name of an initial shell, so
`user_drv` makes the terminal raw (`prim_tty:reinit`), prints the banner and
starts a new `group`, which becomes the current one. `group:start_shell`
answers `ok` for a shell it does not know, so no shell runs, and typed bytes
go to that group, never to `user`. That is why OTP 27 printed the banner under
`-noshell`, answered `ok`, and gave no byte to any read. **The answer `ok` cannot
tell 27 from 28**; only `erlang:system_info(otp_release)` can.

The same `erl -noshell -eval` program, typed `abc` on a pty:

| OTP | `io:get_chars("", 3)` |
|---|---|
| 26.2.5.6 | nothing in 6 s, banner printed |
| 27.3.4.17 (the devbox pin, `devbox.json`) | nothing in 6 s, banner printed |
| 28.5.0.5 | `"abc"` |
| 29.0-rc1 | `"abc"` |

### TU16.2 · The BEAM on OTP 28

Measured on 28.5.0.5. The reads also work from an escript (`-escript main`,
as Geng's programs start) and under `-noinput` (as a release's `foreground`
starts, `geng_release.erl:271`). `start_interactive` reads again even then.

- **While raw**: `-icanon -echo -opost`, but **`isig` and `iexten` stay on**
  (`prim_tty_nif.c` clears only `ICANON ECHO ICRNL ISTRIP OPOST`, read in
  source). So Ctrl-C is a signal: under `erl`, the `BREAK` menu; under escript,
  the program dies by `SIGINT` (status −2 from python). Output needs its own
  `\r\n`.
- **Ctrl-C as a byte.** `os:cmd("stty -F /proc/" ++ os:getpid() ++ "/fd/0
  -isig -iexten")` after `start_interactive` gave `[3,26,28]` for Ctrl-C,
  Ctrl-Z, Ctrl-\. `os:cmd`'s child has no controlling terminal
  (`erl_child_setup` calls `setsid`), so `stty < /dev/tty` fails with "No such
  device or address", and the device has to be named.
- **Put back by the VM at every ending measured**: return, `halt(3)`, a crash,
  `SIGTERM` (status 0), `SIGHUP`, `SIGQUIT`, and `SIGKILL` (read a second
  after the kill, `icanon echo`). It also restores what `stty -isig` changed:
  the VM restores the modes it saved at boot (`erl_child_setup.c` when the
  beam's socket closes, `sys_tty_reset` at halt, read in source). §TU16's
  first run read the modes at once after `SIGKILL` and saw `-icanon -echo`;
  a second later they were back, so that was a race with `erl_child_setup`.
  `SIGTSTP` stops the program with the terminal left raw while stopped.
- **Resize**: after `SIGWINCH`, `io:columns()` and `io:rows()` answer the
  new 100 and 30. On 28, `prim_tty` has already called `os:set_signal(sigwinch,
  handle)`, so a handler added to `erl_signal_server` gets `sigwinch` (read
  in Termite's source and measured by the survey). OTP 27's kernel has no
  `sigwinch`.
- **Both standard input and output must be terminals**: with stdout piped,
  `start_interactive({noshell, raw})` answers `{error, enotsup}` (survey,
  measured).
- **OTP 27 can still be raw**, without `start_interactive`:
  `os:cmd("stty -icanon -echo min 1 -F /proc/<pid>/fd/0")` and then
  `io:get_chars("", 1)` read `"x"`, and the VM put the modes back at `halt()`.
  Under `-noinput` the survey read it with `open_port({fd,0,1}, [in, binary,
  stream])`. Neither gives `sigwinch` on 27.

### TU16.3 · What BEAM programs do

| project | OTP | raw | reading | resize | Ctrl-C, putting back |
|---|---|---|---|---|---|
| OTP's own guide, "Creating a terminal application" | 28+ | `start_interactive({noshell, raw})` in an escript | `io:get_chars("", 1024)` | — | `{noshell, cooked}` in `after` |
| Termite (Breeze builds on it) | 26+ | on 28, `start_interactive`; before, the private `prim_tty:init`, with record layouts per OTP version | a reader process, `IO.getn("")` | `os:set_signal(sigwinch, handle)` and `erl_signal_server` | none of its own |
| etui (Gleam) | 28+ | `start_interactive`, then `stty -ixon` | a registered reader process, `io:get_chars("", 128)` | polls `io:columns` | `{noshell, cooked}`, `stty sane`, and a `/bin/sh` watchdog |
| TermUI | 28; `stty` before | `start_interactive` and `stty` anyway | a task around `io:get_chars("", 1)` | `sigwinch` handler | cooked, and a saved `stty -g` |
| Tela | 28 | `start_interactive` | `io:get_chars("", 1024)` | `io:columns` | cooked |
| ExRatatui, Orange | 26+ | a Rust NIF, crossterm's `enable_raw_mode` | a dirty-IO NIF | crossterm's resize event | ExRatatui parks OTP's own `user_drv_reader`, since two readers split the bytes |
| ex_termbox (Ratatouille) | older | a C NIF, termbox (clears `ISIG` too) | a NIF thread that sends messages | termbox's `SIGWINCH` | `tb_shutdown` |
| Garnish | — | none: an `:ssh` server channel, the client's pty is raw | ssh data messages | ssh `window_change` | the ssh client |

So on 28 and later, the BEAM's TUI libraries converge on `start_interactive`,
one reader process, and `sigwinch` through `erl_signal_server`. None of the
libraries the surveys read turns `isig` off. etui's comment says it is off,
which on Linux it is not (measured above).

### TU16.4 · Windows: what the libraries do

Read in source (libuv `src/win/tty.c`, crossterm, golang.org/x/term,
bubbletea with ultraviolet, prompt_toolkit, Textual, microsoft/terminal's
`src/host`, and Microsoft's console docs):

- **Raw** is `SetConsoleMode` on input without `LINE`, `ECHO` and
  `PROCESSED`, and with `ENABLE_VIRTUAL_TERMINAL_INPUT` (libuv, x/term,
  bubbletea, prompt_toolkit, Textual; crossterm does not set VT input). Output
  adds `ENABLE_VIRTUAL_TERMINAL_PROCESSING`, and bubbletea also adds
  `DISABLE_NEWLINE_AUTO_RETURN`.
- **Reading**: every library but x/term reads `INPUT_RECORD`s with
  `ReadConsoleInputW`, even with VT input on, taking each key-down record's
  `uChar` as one UTF-16 unit of the VT stream. Microsoft's docs say why:
  `ReadFile` and `ReadConsole` drop the size events ("Applications that must
  be aware of window size changes will still need to use ReadConsoleInput").
- **Resize** is `WINDOW_BUFFER_SIZE_EVENT`, sent only with
  `ENABLE_WINDOW_INPUT`. It carries the buffer's size, and on the classic
  console that is the scrollback, not the window. Libraries treat it as a
  notice and read the window from `GetConsoleScreenBufferInfo`. libuv also
  watches `EVENT_CONSOLE_LAYOUT`, and prompt_toolkit polls every 0.5 s.
- **No job control.** Ctrl-Z is a character, and bubbletea's
  `suspendSupported` is false.
- **Putting back**: only on a normal exit (libuv's `uv_tty_reset_mode`,
  x/term's `Restore`, ratatui's panic hook). No library installs an exception
  filter, so a crash or `TerminateProcess` leaves the console as it was.
- **Control events** (`SetConsoleCtrlHandler`): `CTRL_BREAK` is always a
  signal, even when raw. `CTRL_CLOSE` gives the handler 5 s. `CTRL_LOGOFF`
  and `CTRL_SHUTDOWN` reach only services.
- **Wine is no stand-in**: its conhost stores `ENABLE_VIRTUAL_TERMINAL_INPUT`
  and ignores it. It turns the Unix tty's bytes into VK records, with `uChar`
  0 for the arrows. It never turns a pty resize into a size event, and it does
  not parse VT output (wine 8233e7e's `programs/conhost`). So the harness's
  `geng-c-windows` cannot test layer 3. A real machine has to, through ConPTY,
  as `bench/windows-kit` already does.

### TU16.5 · Windows, measured on beelink1

`host.exe` ran each child on an 80 by 24 pseudo console (ConPTY), and the
child set input to `ENABLE_WINDOW_INPUT | ENABLE_VIRTUAL_TERMINAL_INPUT`
(`0208`) and added `VT_PROCESSING | DISABLE_NEWLINE_AUTO_RETURN` to output.
Before it, input was `01f7` and output `0007`.

| case | what the child read or did | modes the next program saw |
|---|---|---|
| typed `a`, Ctrl-C, Up | key records with `uChar` `0061`, `0003`, `001b 005b 0041`; Ctrl-C was a byte, not an event | — |
| resized to 100 by 30 | one size event, `100x30`, and the window `100x30` (a pseudo console's buffer is its window) | — |
| restored, then exited | — | `01f7` / `0007`, as before |
| exited without restoring | — | `0017` / `000f` |
| crashed (access violation, `c0000005`) | — | `0017` / `000f` |
| `TerminateProcess` | — | `0017` / `000f` |
| under `cmd /c`, without restoring | — | `01f7` / `0007` inside cmd, right after: cmd puts both back |
| under `powershell -Command` (5.1), without restoring | — | **`0208`** / `0007` inside PowerShell: input left raw for the next program |
| the console closed while raw | the handler got `CTRL_CLOSE_EVENT` (2) | — |

Two things only measurement showed. The console does not fully keep a mode
left behind: input came back as `0017` (line, echo, processed, mouse; VT input
gone). Whether the pseudo console or the next attach does that is not known.
But output kept `DISABLE_NEWLINE_AUTO_RETURN`, so the next program's `\n`
does not return the cursor. And PowerShell 5.1 does not put the input mode
back between the programs it runs, as cmd does, so a program that crashes
while raw leaves PowerShell's next program reading a raw console. That is
what github/copilot-cli#1424 reports.

### TU16.6 · What it means, and the questions

**For the BEAM**, layer 3 is buildable on OTP 28 the way the BEAM's own
libraries do it. That means `start_interactive({noshell, raw})`, one reader
process, `sigwinch` through `erl_signal_server`, and `{noshell, cooked}` as
`restore`. The VM already puts the terminal back at every ending measured,
`SIGKILL` included, which neither `os` nor node does; only the restore bytes
need writing, at `init:stop` and in the crash path. Two things differ from
`os` and node:

- `isig` stays on. For Ctrl-C to be a key, as it is on `os` and node, the
  runtime runs `stty -F /proc/<pid>/fd/0 -isig -iexten`. That path is
  Linux-only (macOS has no `/proc/<pid>/fd`), and the VM undoes it at exit.
- `SIGTSTP` stops the program raw. A handler in `erl_signal_server` can put
  the terminal back before stopping, as on `os`. Measuring that is left for
  the build.

**For Windows**, the shape is the libraries', with the endings `os` already
has on Linux:

- raw: `SetConsoleMode` (`0208` in, plus VT processing out);
- reading: `ReadConsoleInputW` once the console is raw, the key records'
  `uChar`s as UTF-8 bytes, and the size events as `onResize` (the window read
  from `GetConsoleScreenBufferInfo`);
- putting back: an `atexit` handler, `geng_dying`, and an unhandled-exception
  filter for the crash, which the measurements show leaves output wrong. Then
  a console control handler for `CTRL_BREAK` and `CTRL_CLOSE`;
- `suspend` refused, as `Suspend` and `Continue` already are (§TU14).

The harness cannot run it under Wine, so its test would be a
`bench/windows-kit` probe on beelink1.

**Q9. Which OTP does the BEAM's layer 3 need?**
- (a) Move the devbox pin to OTP 28 and refuse `Beam.Terminal` below 28,
  read from `otp_release`.
- (b) Also support 26 and 27 through `stty` on the process's own fd 0, with
  no resize events.

Proposed: (a). It is what the BEAM's libraries settled on, and (b) is a
second path, Linux-only and with no resize. The pin moves everything the BEAM
target builds, so the move would land as its own commit with its gates.

**Q10. On the BEAM, does Ctrl-C become a key, through `stty -isig`?** The
choice is between the same behaviour as `os` and node, and a mechanism that
is Linux-only, a `stty` child, and outside OTP's own raw mode. Proposed:
yes, on Linux. Where `/proc` is missing, `makeRaw` keeps `isig` on and says so
in its docs.

**Q11. Windows' layer 3: now, or after the first release as §TU13.5 had
it?** Proposed: now, since beelink1 can test it and the shape is known.

### TU16.7 · Decided

**Dgmk117.** Gilbert took the three proposals, 2026-12-22:
- **Q9:** the devbox pin moves to OTP 28. On the BEAM, `makeRaw` refuses
  below 28 and says why, reading `otp_release`, since 27 answers `ok` to the
  call.
- **Q10:** Ctrl-C is a key on the BEAM, as it is on `os` and node.
- **Q11:** Windows' layer 3 is built now, and tested on beelink1.

The pin is 28.5.0.11 since 2026-12-31, for `erlc +deterministic`
(`open-items.md`, "`geng_rt.beam` is not the same"), with a nixpkgs of its own
in `devbox.json`. It was 28.5.0.6 (`beam28Packages.erlang` in the nixpkgs
`devbox.json` already named, and `release/containers/otp.sh` from its source tarball). The
minimum for BEAM output stays 27.3.4.3, or 28.1 or later on the 28 line
(m2-beam.md §BM27), but only 28 is tested now.

**The gates on 28.5.0.6**, every one but `fmt-fuzz`, nothing in Geng's
syntax having changed. `run` 9530 pass, 66 diverge (the known ones), 0
fail, as on 27; `optimize` the 4 known divergences; `beam` with `dialyzer`
passes. Three failed in the full run and were run again alone:
`simulation`'s "each way a run ends" stopped at 721 of 729 paths under
load and passed alone, as before; `scaling`'s
`source/declarations SHAPE=chain native-make` at 64,000 timed out beside
the rest and passed alone. `resolve` failed three cases, alone too, and
not for OTP: a report header holds the case's work directory, which this
worktree's path makes nine characters longer, and the front end breaks a
long header where the path's length puts the break, so `{WORK}` hid the
path but not the break. It passes from `/home/gram/prj/geng-lang`, and
fails from `geng-lang-0.1_fixes` too. `harness/resolve.py` now compares
such a header as one line (`unwrap_headers`), on both sides, so the
expectation files are unchanged; a changed path and a changed title in
`package-name-mismatch`'s still fail it. `harness/wire`'s two reports move
by the modules §TU14's and §TU15's cases added, the first `wire` run since.

## TU17 · Layer 3 on the BEAM, built, 2026-12-22

§TU16.6's BEAM half, as Dgmk117 took it, in `std/beam`: a new module,
`Beam.Terminal`, `Os.Terminal`'s twin, with `initialize`, `makeRaw`,
`restore`, `setRestoreBytes`, `size`, `suspend`, and `onInput`, `onResize`
and `stop`. `onInput` is the BEAM's own: there is no other way for a BEAM
program to read its terminal a key at a time, so the reader is here, a
process looping on `io:get_chars(standard_io, "", 1024)` that emits each
piece into the program's `Source`. Its Erlang is
`Ext/geng_beam_terminal.erl`.

**Raw** is OTP's `shell:start_interactive({noshell, raw})`, then `stty raw
-echo -iexten` on `/proc/<pid>/fd/0` (§TU16.2), and `SIGHUP`, `SIGQUIT`,
`SIGTSTP` and `SIGCONT` set to `handle`. Below OTP 28 `makeRaw` fails with
"a raw terminal needs Erlang/OTP 28 or later, and this is OTP 27", read from
`otp_release`, as Q9 asked; that path is not run by any gate, since the
devbox has only 28. `restore` is OTP's `{noshell, cooked}`, and the four
signals back at `default`. OTP's cooked mode sets the whole of the modes it
read when it started, `stty`'s changes too: with a mode printed for each,
`isig`, `iexten`, `ixon`, `icrnl` and `opost` all came back without
anything of `stty`'s kept, so the draft's `stty -g` save, which a mutation
showed changed nothing, was taken out.

**The endings.** `geng_rt` gains `on_ending/1` and `ending/0`, a list of
functions in a `persistent_term`, run once: by `run_main/3` when it has
the status, so after a crash's report, as on `os` and node, and by
`geng_beam:exit_with_code` before it halts or stops the release.
`Beam.Terminal` registers its restore there, which writes the restore
bytes with `io:put_chars` and puts the modes back. The signals go through a
`gen_event` handler of the module's own in `erl_signal_server`, added once.
`gen_event` calls the handler added last first (measured: `[ours,
erl_signal_handler, prim_tty_sighandler]`, and ours ran before OTP's halt),
so:

- `SIGTERM`: the restore, then OTP's handler ends the program with
  `init:stop()`, status 0, as an escript always does, with OTP's "SIGTERM
  received" report on standard error.
- `SIGHUP` and `SIGQUIT` while raw: the restore, the signal set back to its
  default and sent again, so the program ends by it, 129 and 131. An escript
  leaves both at their defaults, so before `makeRaw` and after `restore`
  they are the program's as they were (§TU16.2 measured `SIGQUIT` at status
  0 under `erl -noshell`, whose default is OTP's handler; an escript is
  killed by it). A `SIGHUP` ignored from the start, as `nohup` leaves it, is
  not kept ignored while raw: Erlang cannot read a signal's disposition.
- `SIGTSTP` while raw, and `suspend`: the restore, and `kill -STOP` of the
  process. Making the terminal raw again once continued is not done there.
  At `SIGCONT`, OTP's `prim_tty_sighandler`, after ours, sends `user_drv` a
  message, and `prim_tty` sets its own modes again, `isig` on; a `stty` from
  the stopped process raced it, and the first run of the case read `isig`
  after `SIGTSTP`. So at `SIGCONT` our handler queues an event of its own to
  `erl_signal_server`, handled after OTP's has sent its message, and makes
  the terminal raw from there; its call reaches `user_drv` from the same
  process, so after. `suspend` waits to be told, 2 s at the most.
- `SIGINT` is the VM's own, and Ctrl-C typed while raw is a byte (Q10).

**What is typed is decoded.** `geng_rt:setup_io` makes standard input
`unicode`, so OTP decodes what `prim_tty` read as UTF-8, and a piece that is
not all UTF-8 as Latin-1, every byte of it: `FF FE` and a UTF-8 `é` typed
together arrive as `C3 BF C3 BE C3 83 C2 A9`. With the device `latin1`, an
escript's own default, the same read gives the bytes as typed, `[255, 254,
195, 169, 65]`, but the encoding is the device's, output's too. A terminal's
keys are ASCII escape sequences and UTF-8 text, which arrive as typed, but
a terminal in another encoding, EUC-KR, does not (D546's rule, bytes first,
is not kept here). That is Q12 below.

**Tested** by `corpus/accept/beam-terminal`, on `geng-beam` only, by a new
feature, `beam`. It is the first case with a package of Erlang rows of its
own, `packages/beam-pty`: a program run through a port, the escript's path,
the OS pid and the modes read through `/proc`, since a child of `os:cmd` has
no controlling terminal. `driver` is node-terminal's, with the time in an
OTP report written `(when)`, and the modes after are `icanon`, `echo`,
`isig` and `iexten`. Fifteen rows: a return, `exitWithCode 3`, a crash,
`SIGTERM`, `SIGHUP`, `SIGQUIT`, `SIGHUP` after `restore` (status 129 and no
`<R>`), `suspend`, `SIGTSTP`, a resize, Ctrl-C, Ctrl-Z, Ctrl-\ and Up typed
(`031a1c1b5b41`), the bytes that are not UTF-8, `restore`, the size, and
`initialize` on pipes. Lines written after a restore end `\r\r\n`: the
terminal adds its `\r` again.

The first runs found three faults in the draft: `filelib:is_file/1`
answers `false` for a device, so `stty` was never run and Ctrl-C ended the
program by `SIGINT`; `SIGQUIT` ended it with no `<R>`, an escript's default;
and the `SIGCONT` race above. Each path was then taken out in turn, and
each failed rows: the restore bytes not written (every row's `<R>`), no
`stty` (`isig` on in three rows), `-iexten` left out, no OTP cooked mode
(`restore` and `SIGHUP` after it), no `SIGTERM` restore, `SIGHUP` not
handled while raw, the signals not set back at `restore`, no raw again at
`SIGCONT`, raw again at once rather than queued (`isig` on after both
stops), no resize sent, `exitWithCode` running no ending, and `run_main`
running none (five rows). The case ran ten times in ten before the row of
bytes that are not UTF-8 was added, and five in five after.

The gates, with the case: `run` 9531 pass, 66 known diverges and none
failed (one more pass than §TU16.7's 9530, the new case on `geng-beam`).
`optimize` failed the case at first, since its crash row is a `Debug.todo`
and `--optimize` refuses one; the case now says `"debug": true` and is
skipped there, as the other cases that need a crash are. `optimize` then
had its four known diverges. `core-golden`, `docs`, `beam` with `dialyzer`,
`embed` (199 pass), `native`, `suites` (54 of 54) and `scaling` (0
failures, run alone) pass, and so do the other gates.
`simulation`'s "each way a run ends" failed under the full run's load, as
in §TU16.7, and passed alone.

What layer 3 lacked then was Windows, now §TU18. Q12 is answered in §TU17.2.

### TU17.1 · Question

- **Q12. Bytes typed on the BEAM.** `onInput` gives what OTP decoded, which
  is what was typed only for UTF-8. Proposed: leave it, documented, and keep
  the row that holds it, since the way to bytes is the device's encoding,
  which is the whole program's output too: `latin1` would make
  `Console.write`'s UTF-8 binaries be written through as Latin-1
  (`geng_rt:setup_io`'s comment). The alternative is to read the terminal some other
  way than through OTP's `user_drv`, which `shell:start_interactive` owns.

### TU17.2 · Decided

**Dgmk118.** Gilbert took Q12's proposal, 2026-12-22: `onInput` on the BEAM
stays as it is, what OTP decoded, documented in `Beam.Terminal`, and
`beam-terminal`'s row of bytes that are not UTF-8 keeps holding it, so a
change in OTP's decoding is seen.

## TU18 · Layer 3 on Windows, built, 2026-12-22

Dgmk117's Q11: `Os.Terminal` on Windows, in the shape §TU16.6 gave, tested
on beelink1 (Windows 11 build 26300) through `bench/windows-kit`.

**Raw** (`std/os/src/Ext/windows/geng_os_terminal.c`). `makeRaw` keeps the
console's input and output modes the first time, then sets input to
`ENABLE_WINDOW_INPUT | ENABLE_VIRTUAL_TERMINAL_INPUT` and nothing else
(`0208`, §TU16.5), and adds `ENABLE_VIRTUAL_TERMINAL_PROCESSING` and
`DISABLE_NEWLINE_AUTO_RETURN` to output, so a new line is `"\r\n"` as on
Linux. `restore` puts both modes back. `size` is the console window
(`srWindow`), not its buffer. `suspend` answers at once: Windows has no job
control (§TU16.4).

**Reading** (`geng_os_file.c`). While the console is raw, standard input is
read with `ReadConsoleInputW`, as every library §TU16.4 read but x/term does.
A key-down record's `uChar` is one UTF-16 unit of the VT stream, repeated
`wRepeatCount` times, made UTF-8 as `read_console` makes `ReadConsoleW`'s
units (Dnene2), and its held high surrogate is shared. Ctrl-C reads as 03 and
Ctrl-Z as 1A, which ends nothing. Records with no unit are read past. A
read is still one at a time on a thread of its own, as before.

**Resizes** (`geng_os_signal.c`). `onResize` is a signal listener here too,
as on Linux, for a bit of its own (28, `WindowChange`'s number) that no
console event raises. The reader raises it when it reads a
`WINDOW_BUFFER_SIZE_EVENT`, from its thread, through the same `pending` and
posted operation the control handler uses, and the listener's message is the
window's size then. `Os.Signal.listen` still refuses `WindowChange`. The
console's handler is installed only while a control event is listened for.
A size record is read only while something reads standard input, so a
program that listens for resizes and reads nothing is not told. A TUI reads
throughout, so this is documented in `onResize`, not worked around.

**Endings.** `restore_now` writes the restore bytes with `WriteFile` and puts
the modes back. It is called from `atexit` (a return, `exit`, `exitWithCode`
and Geng's crash), from `geng_dying` (an exhausted stack), from an
unhandled-exception filter that then calls the one that was there (an
access violation), and from a console control handler for an event
`Os.Signal` does not listen for (`geng_os_signal_takes`), which then answers
`FALSE`, so the system's handler ends the program as before. The first
ending to run puts back and the others do nothing, since the system's handler
may call `ExitProcess` after the control handler ran. The bytes are kept
outside the heap and swapped under an SRW lock, since the control handler
runs on a thread of the system's. `TerminateProcess` runs nothing.

**The handlers' order matters.** The system asks the handler added last
first. When `Os.Signal`'s was added after `Os.Terminal`'s, a listened
Ctrl-Break never reaches `Os.Terminal`'s. When it was added before, as when
a program listens and then makes the console raw, `Os.Terminal`'s is asked
first and has to leave the event alone. The case has a row for each order.

**The case**, `accept/os-terminal-windows`, is `os-terminal`'s twin. Each row
starts the program on its own 80 by 24 pseudo console as a wrapper, which
starts it again on the same console as the child and then reads the modes the
child left through a probe package (`console-probe`, C: the modes as flag
names, Ctrl-Break raised with `GenerateConsoleCtrlEvent`, a write through a
null pointer, `TerminateProcess` on itself). A console redraws what it
writes, so a row keeps only the words it needs: whether `<R>` was written,
the child's last `read`, `resized`, `during`, `got` and `not ended`, and the
wrapper's `status` line. A row whose console has not ended in 20 seconds
answers so, and its wrapper is killed. There are fifteen rows: a return,
`exitWithCode 3`, a crash, the stack exhausted, an access violation (status
`c0000005`), a Ctrl-Break nobody listens for (ended by it, `c000013a`, with
`<R>` and the modes back), a Ctrl-Break listened for after and before
`makeRaw` (the program's, still raw), `TerminateProcess` (no `<R>`, the
console left raw), `suspend`, a resize to 100 by 30, Ctrl-C, Ctrl-Z and Up
typed (`031a1b5b41`), `restore`, the size, and `initialize` on pipes.

After `TerminateProcess`, the wrapper read input as `vt` alone, without line,
echo or processed, and output as `DISABLE_NEWLINE_AUTO_RETURN`: the child's
modes exactly. §TU16.5's next program saw `0017` instead. The difference is
not known: there, the next program attached to the console anew; here, the
waiting wrapper was already on it.

**Under Wine** (`geng-c-windows`) the case diverges in five rows, which its
`divergence.txt` records. Ctrl-Break on a pseudo console reaches no handler:
the child that does not listen is ended with status 0 and no exit handler
run, and the two that listen wait until their 20 seconds are up. The resize
fails, `E_NOTIMPL`. Wine ignores `ENABLE_VIRTUAL_TERMINAL_INPUT`, so the
Ctrl-C typed is an event that ends the child and its wrapper. Wine gave the
same output in three runs, and again in two with the fifteenth row. On Windows the case is marked `STALE`, since it
matches the spec where Wine does not, as `os-process-terminal-windows` is
(§WN20). It ran three times in three with the first fourteen rows, and five
in five with all fifteen.

**The kit had drifted.** Two faults were found and fixed. Neither is from
this work, and the kit had not been run since they came in.
`harness/run.py` listed `std/` at import, and the kit carries no `std/`; it
is now empty there. `kit_run.py`'s `KitWorkspace.compile` lacked the
`build_env` argument `run_accept` now passes.

**Mutations**, each built as a kit and run on beelink1. Each of these failed
the case:
- no `atexit` (eight rows);
- no `geng_dying` (the stack);
- no exception filter (the access violation);
- no control handler (Ctrl-Break nobody listens for);
- the handler not asking `Os.Signal` (the row listening before raw; until
  that row was added it passed, see above);
- no raw read, or no size record raised (the resize times out);
- the resize message the signal's number (`0 by 28`);
- no `DISABLE_NEWLINE_AUTO_RETURN` (`auto-return` while raw);
- no VT input (Up read as nothing, `031a`);
- `restore` keeping the modes;
- the restore bytes not written (every `<R>`);
- an ending not putting the modes back (eleven rows).

Not tested: the once-only guard, which leaves no trace a row can read past
"`<R>` was written". Also untested are `wRepeatCount`, which a pseudo
console does not send, and the window against the buffer, which on a pseudo
console are the same size (§TU16.5). The same goes for the console closing,
which needs the console's window.

**The other Windows cases** on beelink1, with this work: 16 of the 19
`os-` cases pass and `os-terminal-windows` is `STALE`. `os-process-terminal-windows`
and `os-signal-windows` time out, as m3-os.md §OS45 recorded, since both
want a console of the program's own and a run over ssh does not give one.
They time out from the code before this work too, measured again now.

**The gates**, with this work. `run`: 9530 pass, 67 diverges and one
failure. The diverges are the 66 known ones plus `os-terminal-windows` on
`geng-c-windows`. The pass count is one fewer than §TU17's 9531 because of
that failure. It was `node-terminal` on `geng-hs-wire`, in its "SIGTSTP
nobody listens for" row, which read `icanon echo` where the terminal should
have been raw again. It passed six runs of six alone. The fault was in the
case, not in `Terminal`. The row had a shell send `SIGTSTP` and then read the
modes straight away, but node runs a `SIGTSTP` listener later, on its event
loop. Under load, the `stty` that read the modes could run after that
listener had put the terminal back and before it stopped the program. And
`continueLater`'s fixed half second could send `SIGCONT` before the program
had stopped at all. Two changes fix it:
- `continueLater` now sends `SIGCONT` only once `/proc` shows the program
  stopped;
- the row reads the modes only after the program's own `SIGCONT` listener
  fires, raced against ten seconds, since node does not keep its loop alive
  for a signal listener (m1b-source.md §SO15.2, D263).

node makes the terminal raw again in the same turn as its self-`SIGSTOP`, so
the order is now fixed. The case then passed eight runs of eight on every
target, and six of six on `geng-hs-wire` beside a full `geng-c` run at 16
jobs. With node's raw-again removed, both continue rows fail. Its Core moves
with its source, so `core-golden`'s files for `node-terminal` are recorded
again, and so is `mono/deps.sha256`, where the case's `core.Array` and
`core.Source` now specialize differently. `fmt` compares against those
files, which is where the move was first seen. `os-terminal`'s
"tstp" row has the same shape, where the window is a C signal handler's
delivery. `beam-terminal`'s waits a fixed 1.5 s. Neither has failed, and
neither is changed here.

`fmt` failed on `std/beam/src/Beam/Terminal.geng`, which §TU17's commit
added with one blank line too many. It was untracked when that commit's
gates ran, and the gate checks only tracked files. It is formatted now, and
`fmt` then passes.
`optimize` had its 4 known diverges. `core-golden`, `docs`, `beam` with
`dialyzer` (269 of 322 programs linked), `embed` (199 pass), `native`,
`suites` (54 of 54), `scaling` (0 failures, run alone) and the other gates
pass. `simulation`'s "each way a run ends" failed under the full run's
load, as before, and passed alone, 74 of 74.

## TU19 · Layer 1, the sequences: survey, 2026-12-23

Layer 3 is built on every runtime (§TU14 to §TU18). Next in Dgmk115's order
is layer 1's decoder, tested against `vt`'s encoder, then the rest of layer 1.
This section measures what there is to test against, what the legacy key
encodings lose, and how far apart one sequence's bytes arrive over ssh. That
last one is §TU11's Q4. It ends with what is proposed and three questions.

**The repository.** `geng-language/terminal` was made on GitHub on
2026-12-23, private and empty, at Gilbert's word. Its checkout is
`vendor/geng-language/terminal`, with one commit on `main`, a README and a
LICENSE (BSD-3-Clause, as explore's). `scripts/vendor-pins.tsv` pins that
commit, and `scripts/push.sh` backs it up. That is commit 61f85631e on
`main`, since the pins file there is the one `push.sh` reads.

### TU19.1 · What there is to test against

Read from puritty at 47300b2:

- **`Vt.Keys.encode : Options -> Event -> String`** is Ghostty's key encoder
  in Geng, path for path (`vt/src/Vt/Keys.geng:1`). puritty's
  `harness/keys.py` holds it to libghostty-vt on random cases. It covers
  legacy xterm, `modifyOtherKeys` 2 and the kitty protocol, with the cursor
  and keypad modes. `Vt.Mouse.encode` and `Vt.Paste.encode` do the same for
  the mouse and pastes.
- **`Vt.keyOptions : Term -> Keys.Options`** reads those modes back from a
  terminal that has been fed a program's output. So one test covers both
  halves of layer 1: the library writes "push kitty flags 15", `Vt.feed`
  takes it, `keyOptions` says what keys now look like, `encode` makes their
  bytes, and the decoder has to read them back.
- **`Vt.takeReplies`** gives what the terminal answers to a query, which is
  what the probe reads. `Vt.dump` and `Vt.rowTexts` show what the writer did
  to the screen.
- **tmux**: puritty's `packages/tmux/tests/src/Keys27Recorded.geng` has what
  tmux 2.7 wrote to a raw pane for each key, and tmux 3.4 is installed.
- **puritty's `vt` has no published version.** A test reaches it by a path,
  and every machine has puritty beside geng-lang (`scripts/pull.sh`). A build
  with this branch's compiler, through `[sources]`, works.
- **What geng-lang writes today.** The compiler writes its colours as
  literals (`compiler/src/Terminal/Guide.geng:291`, `Doc.geng:856`), and
  `Terminal/Color.geng` decides whether to colour at all. The compiler cannot
  depend on a hosted package. That is the user layer 1 would gain if it is
  ever promoted.

### TU19.2 · What legacy keys cannot say, measured

A Geng program, `bench/terminal-layer1/keys`, ran `Vt.Keys.encode` over 2488 key presses: each of vt's
175 keys, with each set of shift, ctrl, alt and super. Shift was used only on
letters and on keys with no character, because what shift does to
punctuation depends on the layout. A letter's text is its character,
uppercase with shift, and there is no text with ctrl or super. Press only.
For each mode the program grouped the presses by the bytes they send.

| mode | presses that send bytes | distinct byte strings | strings sent by more than one press | presses sending those |
|---|---|---|---|---|
| legacy | 1184 | 754 | 282 | 712 |
| `modifyOtherKeys` 2 | 1184 | 842 | 221 | 563 |
| kitty, flag 1 (disambiguate) | 1592 | 1578 | 14 | 28 |
| kitty, flags 15 (every key as an escape) | 1752 | 1752 | 0 | 0 |

The rest send nothing: modifier keys, media keys, and most super chords
outside kitty's protocol. Some of the legacy collisions:

| bytes | keys |
|---|---|
| `00` | ctrl+Space, ctrl+2 |
| `08` | ctrl+H, ctrl+Backspace (and with shift or super) |
| `0D` | Enter, and keypad Enter with any modifier |
| `1B` | Escape, ctrl+3 |
| `1B 1B` | alt+Escape, ctrl+alt+3 |
| `CSI 1 ; 13 A` | ctrl+super+Up, and the same on the keypad's Up |

Under flag 1, only the keypad's digits and operators collide with the main
row. That is the protocol's own choice: it sends keypad text as text unless
flag 8 is set.

What that means for the decoder:

- **`decode (encode e) == e` cannot hold** for legacy input. What can hold is
  the other way round: **`encode (decode b) == b`** for every `b` the
  encoder makes. The key decoded is always one of the keys that send those
  bytes. This is the round trip the gate checks, in each mode.
- To satisfy it, the decoder must know the modes, for the same reason
  `encode` takes `Options`. `7F` is Backspace and `08` is ctrl+H, unless the
  program set DECBKM, and then the two are the other way round. The program
  set the modes, so it can give them to the decoder.
- Where two keys send the same bytes, the decoder picks the one
  charmbracelet's ultraviolet picks by default (`decoder.go:97`): Tab, not
  ctrl+I; Enter, not ctrl+M; Escape, not ctrl+[.
- **Only kitty's protocol is lossless**, and also the only one that reports
  releases and repeats. A program turns it on by writing `CSI > flags u` to
  the user's terminal, which switches if it has the protocol and ignores the
  request if it does not, so it is asked for only where the probe says yes,
  and the decoder is told which encoding is in effect. Layer 1 gives the
  request, the probe and a decoder for both; a program that uses layer 1
  alone decides. The framework asks by default where the probe says yes, as
  bubbletea v2 does (§TU5.2), and an app can choose otherwise through the
  keyboard mode its view declares (§TU8.2).

### TU19.3 · How far apart a sequence's bytes arrive, measured (Q4)

A Python script on gmktec7, `bench/terminal-layer1/split`, opened a pseudo-terminal and ran `ssh -tt` to a
remote reader. The reader made its terminal raw and logged every read with
its time. Two links:
- nene, on the local network: TCP connect 2.4 to 7.2 ms;
- hangil03, across the internet: TCP connect 12.9 to 14.7 ms.

On each link the script sent three things:
- 200 arrow keys, one write each, 20 ms apart;
- 20,000 SGR mouse-motion reports, in 4 KiB writes;
- a 1 MiB bracketed paste.

| | nene | hangil03 |
|---|---|---|
| arrows that arrived whole | 200 of 200 | 200 of 200 |
| reads that ended inside a sequence | 56 | 57 |
| … after a lone ESC: count, longest wait for the next read | 1, 0.02 ms | 3, 0.05 ms |
| … after `ESC [` or `ESC [ <` | 12, 0.04 ms | 14, 0.25 ms |
| … after a mouse report's parameters had begun | 43, 3.98 ms | 40, 13.94 ms |

- **A sequence written in one write arrived in one read**, every time. Splits
  happen only inside a burst, and they come from ssh's packets, not from the
  keyboard.
- **After a lone ESC, the rest came within 0.05 ms.** 50 ms is ample for
  telling Escape from a sequence's start, on both links.
- **Once a sequence's parameters had begun, the wait was up to about one
  round trip**: 4 ms on a 4 ms link, 14 ms on a 14 ms one. A link with a
  round trip over 50 ms would split a mouse report under a timeout of 50 ms,
  and the user would get garbage keys. ultraviolet applies its one 50 ms
  timeout to any unfinished sequence (`terminal_reader.go:143`), not only to
  a lone ESC.

Not measured: a lossy link, or one with a round trip above 15 ms; a terminal
emulator that writes one sequence in two writes; tmux or mosh between.

### TU19.4 · What is proposed

**Layout.** The repository is a workspace (`workspaces.md`). Each layer is a
package in a subdirectory, and the tests are a member of their own. A
package in a subdirectory is published by a tag such as `screen/v0.1.0`
(`releasing.md` §RL22.30, measured on gitlab.com). Layer 1 can then be
promoted to the standard library alone, as Dgmk115 allows, without taking
layers 2 and 4 with it. Layer 1 depends on `std/unicode` for widths
(Dgmk115's Q5) and carries no table of its own.

**The decoder, first**, in §TU5.1's shape:

    feed : Bytes -> Decoder -> { decoder : Decoder, events : Array Event }
    flush : Decoder -> { decoder : Decoder, events : Array Event }
    pending : Decoder -> Maybe Wait

An event is one of these:
- a key, with its modifiers, its action (press, repeat or release) and its
  text;
- text;
- a paste, whole;
- a mouse report;
- focus in or out;
- a reply to a query, typed;
- bytes it does not know. These are kept, so that a program can say what it
  got, and so are bytes that are not UTF-8: a terminal in EUC-KR sends those
  (`m3-os.md` §OS22, D546).

The decoder is given the modes the program set, as §TU19.2 needs.

**Two waits, not one** (§TU19.3). `pending` says which wait the loop is in:
- **short**: the decoder holds a lone ESC, or ESC and one byte. After 50 ms
  with nothing new, `flush` makes it Escape or alt plus the key.
- **long**: the decoder holds a sequence whose parameters have begun. It
  waits until a byte that cannot continue the sequence ends it, or a long
  timeout passes. Then the bytes come out as unknown.

Without the long timeout, a sequence cut short could swallow the next key
typed. `x` is a valid final byte for a CSI, for example. The decoder has no
clock, so both times are the loop's.

**Then the writer, then the probe.** The writer makes the typed sequences
of §TU4, and the move from one style to the next. Its output is checked by
feeding it to `Vt` and reading the screen back. The probe sends its queries,
then DA1. It reads the replies through the decoder into a record of
*yes*, *no* and *unknown* (§TU5.3). It is checked against `Vt.takeReplies`,
and against tmux 3.4 for the answers it does not give.

**Tests, as each piece lands:**
- the round trip of §TU19.2, for every press in each mode;
- a property: splitting any input anywhere, into any number of `feed` calls,
  gives the events that feeding it whole gives, unless a `flush` comes in
  between; this is where a carried prefix goes wrong;
- random bytes never crash the decoder, and every byte comes out in some
  event;
- mutations that break one encoding each, to show the tests can fail.

The repository's tests become a `suites.py` row on this branch, as explore's
are (`harness/suites.py:355`), on node, the BEAM and native.

### TU19.5 · Questions

This document proposes no names (its header), so Q13 asks for them.

- **Q13. The names.** The names wanted are:
  - each layer's package, under `github.com/geng-language/terminal/`;
  - the module prefix layer 1's modules share.

  Three names are taken:
  - `Terminal`, node's layer 3; `Terminal.Input` would read as part of it;
  - `Vt.*`, puritty's, which the tests import beside layer 1;
  - `Os.Terminal` and `Beam.Terminal`.
- **Q14. One package per layer** in subdirectories, as proposed, or one
  package for all three until something needs them apart? Leaning: one per
  layer, so that layer 1 can be promoted alone.
- **Q15. The two waits.** Is 50 ms the short wait? And what is the long one?
  Leaning: 50 ms, measured as ample (§TU19.3). For the long wait, 1 s, which
  is many round trips on any link people type over. Both can be changed by
  the program.

### TU19.6 · Decided

**Dgmk119 · Layer 1's modules are `Ansi.*`, layer 2's `TermUi.Screen`, and
layer 4's `TermUi`, one package per layer** (Gilbert, 2026-12-23; Q13 and
Q14). Gilbert first suggested `TermUi.Seq`, `TermUi.Screen` and `TermUi.Tui`.
Three problems were found with that:
- layer 1 is not UI, and may be promoted alone;
- `Seq` reads as a lazy sequence of items;
- `TermUi.Tui` says "UI" twice.

He took these instead:
- **Layer 1** is `Ansi.*`: `Ansi.Style`, `Ansi.Decode`, `Ansi.Probe` and so
  on, in the package `github.com/geng-language/terminal/ansi`. The name is
  what charmbracelet's Go package for the same layer is called
  (`github.com/charmbracelet/x/ansi`, which has the parser, styles, modes,
  kitty and widths). It is not strictly accurate, since DEC's private modes,
  OSC and kitty's protocol are not in the ANSI standard.
- **Layer 2** is `TermUi.Screen`, for `Buffer`, layout and the diff, in
  `github.com/geng-language/terminal/screen`.
- **Layer 4** is `TermUi` itself, so a program calls `TermUi.element`, as
  it calls `Browser.element`. Its widgets are `TermUi.*`, in
  `github.com/geng-language/terminal/ui`.

Layers 2 and 4 are two packages that share the prefix `TermUi`. That was
checked with this branch's compiler before it was taken: a workspace with
`TermUi.Screen` in one package and `TermUi` in another, which imports it,
and an application that imports both, built and ran.

Q15, the two waits, is open. Neither wait is needed until the loop that
uses them is built, because `pending` says which wait applies and the loop
chooses the time. So the decoder is built first.

## TU20 · Layer 1's decoder, built, 2026-12-23

**Dgmk120 · The decoder's waits are 50 ms and 1 s** (Gilbert, 2026-12-23;
§TU19.5 Q15, as proposed). The short wait is for a lone ESC, or ESC and the
byte that begins a sequence; the long one for a sequence whose parameters
have begun, a paste, or part of a character. `Ansi.Decode.waitMilliseconds`
gives both, and a program may wait other times.

### TU20.1 · What was built

In `geng-language/terminal`, the package `github.com/geng-language/terminal/ansi`
0.1.0, unpublished, with two modules:

- **`Ansi.Event`**: an event is a key, a mouse report, a paste (as `Bytes`,
  since a terminal does not promise UTF-8 there), focus in or out, or
  `NotDecoded` with its bytes and why (`NotUtf8`, `NotKnown`, `Malformed`,
  `Unfinished`, `TooLong`). A key is named as kitty's protocol names it: a
  `Character`, the named keys, `F 1` to `F 35`, the keypad's, media and
  modifier keys. It carries its modifiers (kitty's eight), whether it was
  pressed, repeated or released, its text, and kitty's two alternate keys.
- **`Ansi.Decode`**: `new`, `feed`, `flush`, `pending` (`Short` or `Long`)
  and the options. The options are the modes the program set that change
  what bytes mean: DECBKM, `modifyOtherKeys` 2, the kitty flags, and the
  mouse format.

It decodes:
- strict UTF-8 text, refusing overlong forms, surrogates and anything past
  U+10FFFF;
- C0 control keys and alt by ESC;
- SS3 keys, with a modifier's number;
- CSI keys in their letter and `~` forms;
- `modifyOtherKeys`' `CSI 27 ; m ; c ~`;
- fixterms' and kitty's `CSI … u`, with events, alternates and text;
- the five mouse formats (X10, 1005, SGR, urxvt, SGR pixels);
- bracketed paste, carried across reads;
- focus.

Replies to queries and OSC, DCS and APC strings come out whole as
`NotDecoded` with `NotKnown`, so that none of their bytes is taken for a
key. Decoding them is the probe's piece.

Three things the building found, each from a failing round trip:
- **`modifyOtherKeys` has to be an option.** With it set, alt with Escape
  or Backspace sends `CSI 27 ; 3 ; … ~`, so `ESC ESC` and `ESC 7F` can only
  be ctrl+alt+3 and ctrl+alt+8.
- **DECBKM swaps only Backspace's two plain forms.** After ESC, `7F` is
  alt+Backspace and `08` alt+ctrl+H, whether or not it is set.
- **One place the round trip cannot hold.** With 1036 reset, Ghostty sends
  ctrl+alt+0, 1 and 9 as ESC and the digit. ctrl leaves those three digits
  as they are, and alt then prefixes ESC, while alt and a digit alone send
  the digit. No key sends what the decoder reads there, alt and the digit.
  The test names the three byte strings.

One choice: `ESC P`, `ESC ]`, `ESC _`, `ESC X` and `ESC ^` begin strings,
and are also alt+P, alt+], and so on. When the read ends right after one,
the decoder waits short and then calls it a key. Followed by more in the
same read, it is a string. §TU19.3 measured a reply as arriving in one read.

### TU20.2 · How it is tested

The repository's `tests/` reach puritty's `vt` by a path, and are the
`suites.py` suite `terminal-ansi`, with `-beam` and `-native` beside it:
38 tests.

- **Every key `vt` sends, read back** (§TU19.2's property). Each press is
  tried in nine modes: legacy with Ghostty's defaults (1035 and 1036 set);
  1036 reset; application cursor and keypad with 1035 reset; DECBKM;
  `modifyOtherKeys` 2; and kitty's flags 1, 3, 15 and 31, with repeats and
  releases where flag 2 is set. `Vt.Keys.encode` makes the bytes, and the
  decoder must give exactly one key. Re-encoding that key in the same mode
  must give the same bytes, with its text or without it, since the bytes do
  not always say what text the key made. The presses that send bytes number
  1372 in the legacy modes (1184 with 1036 reset), 1592 under flag 1, 4736
  under flags 3, and 5256 under 15 and 31. The test holds those counts, so
  that what it covers cannot shrink unnoticed.
- **Every mouse report, read back**: presses, releases and moves of vt's ten
  buttons, with each set of shift, ctrl and alt, at four places, in the five
  formats. 960 reports in each format but X10, and 720 there, which cannot
  say a place past 222.
- **A paste of every byte twice over**, through `Vt.Paste.encode`, comes back
  as vt made it.
- **Twenty-three named cases**, among them:
  - the waits;
  - UTF-8 split between reads, and bytes that are not UTF-8 joined into one
    event;
  - a paste whose end marker is split;
  - replies kept whole;
  - a sequence broken by ESC;
  - one longer than 256 bytes;
  - DECBKM, which the round trip cannot check, because ctrl+H and Backspace
    under DECBKM send the same `08`.
- **One stream of every kind**, split at each of its places into two reads,
  and into pieces of 1 to 4 bytes for 200 seeds, gives the events it gives
  whole.

**Mutations.** Sixteen, each breaking one rule. All sixteen fail the tests:
Tab as ctrl+I; alt and ctrl swapped; F3 as F13; a split character taken as
not UTF-8; a paste's split end not kept; a paste's earlier pieces dropped;
SGR's coordinates not from 1; the wheel's up and down swapped; kitty's events
ignored; never the short wait; ESC and a key without alt; `modifyOtherKeys`
ignored; bytes that are not UTF-8 not joined; X10 off by one; a CSI split
between reads given up; and DECBKM ignored. DECBKM ignored passed every test
until the named case was added, which then failed it.

### TU20.3 · What the BEAM run found

`terminal-ansi-beam` passed its 38 and failed: `erlc` warned "expression
updates a literal" on code emitted from puritty's `Vt/Keys.geng:855`,
`{ (plainEntry "\u{0008}") | mods = ctrl, decbkm = "\u{007F}" }`. Core's
passes inline `plainEntry`, and the BEAM backend then writes
`(#{decbkm => <<>>, mods => 0, sequence => <<"b">>})#{mods := 2}`. That is
right, and `erlc` warns about it.

`suites.py` fails a BEAM build that `erlc` warns about, and `run.py` did not.
So no corpus case could show it, and puritty's `vt` had never been built for
the BEAM. Three changes:
- the emitter's preamble adds `nowarn_update_literal` to the warnings it
  turns off (`Geng.Beam.Emit.preamble`);
- `run.py`'s `geng-beam` fails a build that `erlc` warns about, as
  `suites.py` does, through a new `Target.miscompiled`;
- `accept/record-update-of-an-inlined-literal` is such a record. With the
  compiler before the change, `geng-beam` failed it on the warning.

Failing a warned build found two more cases that warn, with and without
`--optimize`: `accept/let-signature-beside-inferred` and
`accept/case-of-known-constructor-field` (§WR13's). Both warn "this clause
cannot match", and the second also "… because of different types/sizes".
String equality is emitted as a fast path,
`when is_binary(A), is_binary(B) -> A =:= B`, and then a general clause.
Once `erlc` has inlined a call on a literal string, it calls the general
clause dead. Both are right code that `erlc` sees through. OTP has no
switch for them (`nowarn_nomatch` does not turn off the first).

They are recorded, not fixed. A case's `case.json` lists the warnings it is
known to give (`erlc-warnings`, `harness/README.md`), each without its
line, and `geng-beam` fails one not listed and one listed that no longer
comes. The lines `erlc` names in the second case, 42, 55 and 60 of a
50-line file, are not Geng's. So which of its expressions warn, and whether
§WR13's fix still holds there, is not yet known.

The same fix is on `0.1_fixes` for 0.1.1 (`releasing.md` RL23 there),
where OTP 27 gives the same warnings and has the same flag.

Folding the update into the literal in Core would serve every backend, and
would leave `erlc` nothing to warn about. It is not done: nothing has
measured a cost.

## TU21 · Layer 1's writer, built, 2026-12-23

### TU21.1 · What was read first

§TU4 lists what a program writes, and §TU19.4 says how it is checked: the
output is fed to puritty's `vt` and read back. Before writing any of it,
three things were read from the sources puritty vendors (§TU4.1's
checkouts):

- **What `vt` gives back.** `Vt.dump` writes each row's runs of style
  (`  0-3 fg=1 bold ul=3`), the cursor, and which screen is up. `Term` is a
  record, so a test reads `modes`, `title` and `cursorShape` directly. DECRQM
  (`CSI ? n $ p`) answers every private mode the writer sets.
  `Vt.keyOptions`, `linkAt`, `takeClipboard` and `takeNotices` give the
  rest.
- **SGR's forms.** Three terminals differ:
  - **`21` is double underline in Ghostty and `vt`, and "bold off" in
    alacritty** (`vte` 0.15.0, `ansi.rs:1849`). So double underline is
    written `4:2`.
  - **`22` turns off bold and faint together**, in all three
    (`Vt/Sgr.geng:236`, `ansi.rs:1850`).
  - **All three take `38;5;n`, `38;2;r;g;b` and `58;…` with semicolons.**
- **How many parameters a CSI may have.** This was found by the tests
  (§TU21.3), then read. Ghostty drops a whole CSI of more than 24 parameters,
  counting each part a colon joins (`Parser.zig:209`). Its limit was 16 until
  Kakoune needed 17. `vte` and PuTTY take 32, and wezterm 256.

### TU21.2 · What was built

Five modules in `github.com/geng-language/terminal/ansi`, beside the
decoder. Each answers a `String`, since what it writes is ASCII and a
program adds text to it.

- **`Ansi.Style`**:
  - `Style` is a record of everything SGR sets.
  - `Color` is opaque. It is the default, `palette n`, or `rgb r g b`,
    whose arguments are refined to 0–255, so a literal out of range is an
    error at build time.
  - `sgr` writes a style from a reset.
  - `change from to` writes the changes, or a reset and the whole style,
    whichever is shorter.
  - `styled` writes text in a style, and plain again after it.
  - No sequence has more than 16 parameters: a longer style is written as
    several SGRs.
- **`Ansi.Cursor`**: CUP, CHA, CUU, CUD, CUF and CUB, DECSC and DECRC,
  DECTCEM, DECSCUSR. Places are counted from 0, as the decoder's mouse
  reports are, and a move of 0 writes nothing, since a terminal reads
  `CSI 0 A` as one.
- **`Ansi.Edit`**: ED, EL, ECH, ICH, DCH, IL, DL, SU, SD and DECSTBM.
- **`Ansi.Mode`**: eighteen DEC private modes, set or reset several at a
  time in one sequence; `synchronized`; DECKPAM and DECKPNM; kitty's push and
  pop, with its flags as a record; and `modifyOtherKeys`. `kittyBits` is the
  number `Ansi.Decode.Options` takes.
- **`Ansi.Osc`**:
  - the title (OSC 2);
  - links (OSC 8), with the address percent-encoded past printable ASCII;
  - the clipboard set (OSC 52), with its own base64 encoder, since `core`
    has none;
  - a notification (OSC 777);
  - tmux's passthrough.

  A control character in a title or a notification is left out, since it
  would end the command.

Left for later: the palette and the default colours (OSC 4, 10, 11, 12),
which come with the probe that reads them back; images; OSC 7, 22 and 133;
and the queries, which are the probe's.

### TU21.3 · How it is tested

`tests/src/Test/Write.geng`: 35 tests, which make the suite's 73. Each
feeds what the writer writes to `vt` and reads back what the terminal did
with it. None compares the writer's strings with strings written by hand,
except where the form is the point: `4:2` for double underline, base64's
RFC 4648 vectors, and tmux's doubled ESC.

- **Styles.** A style is drawn as the test's own `Spec`, which says it as
  `vt`'s dump does, so the test knows what the dump must show without
  asking `Ansi.Style`:
  - each attribute and colour alone, at the edges of the palette and of
    24-bit colour;
  - 400 random styles written whole;
  - 600 random styles in a row, half of them one attribute away from the
    one before, as neighbouring cells are. For each pair, the change from
    one to the next must give the same dump as writing the next whole, and
    must be no longer.
- **The cursor and the screen.**
  - The cursor's places after each move, with moves of 0 that write
    nothing.
  - Save and restore, hide and show.
  - Each DECSCUSR shape, as `vt` keeps it: its kind, and whether it blinks
    as mode 12.
  - Each erase, insert, delete and scroll, on three rows of ten that are
    each different, read back as text, with a scroll region.
- **Modes.**
  - Each of the eighteen modes set and reset, as DECRQM answers, and
    several in one sequence.
  - The keypad, cursor keys, DECBKM and meta, as `vt`'s key options then
    stand.
  - `modifyOtherKeys`.
  - Kitty's 32 combinations pushed and popped.
  - What each flag does to `vt`'s encoder: `a`, Escape, a release and
    shift+a under each.
  - Under each combination, Escape as `vt` then sends it, read by a decoder
    given `kittyBits`.
- **OSC.**
  - The title, with ESC, BEL and C1's ST taken out, and the screen after
    it unchanged.
  - A link on each cell of its text, with its address percent-encoded.
  - The clipboard's text back from `vt` for lengths 0 to 6 and for UTF-8.
  - A notification, with a `;` in its title.

**What the tests found.**
- **The parameter limit.** The change from a style to the next passed, but
  writing the next whole did not: a style with three 24-bit colours and most
  attributes is 25 parameters, and `vt` drops the whole sequence, as
  Ghostty does (§TU21.1). `Ansi.Style` now writes at most 16 a sequence.
- **Where a test was wrong, not the writer.** `vt` keeps a shape's kind and
  its blink apart. `Vt.rowTexts` counts from the scrollback's top, so after
  a scroll the screen starts at `Vt.rowsPushed`. `ESC [ 0 ; 2 m` is shorter
  than `ESC [ 22 ; 2 m`, so `change` rightly chose it. And the fullest
  style is 26 parameters, not 25.

**Mutations.** Eighteen, each breaking one rule, and all eighteen fail the
tests:
- `22` not taken as turning faint off;
- never the reset;
- the bright colours off by one;
- double underline as `21`;
- overline off as `54`;
- no split;
- the underline colour in a short form;
- `moveTo`'s row from 1;
- a move of 0 written;
- a bar's blink inverted;
- erase to the start as erase all;
- the scroll region from 0;
- `MouseSgr` as 1005;
- the title's controls kept;
- base64's padding dropped;
- the link's address not encoded;
- two swaps of kitty's bits.

The first swap of kitty's bits passed the tests at first. Every kitty test
went through `kittyBits` on both sides, so a consistent wrong numbering
passed. The test of what each flag does in `vt`'s encoder was added for
it, and then both swaps failed.

### TU21.4 · What is next

The probe (§TU19.4): queries, then DA1, with the replies read through the
decoder into *yes*, *no* and *unknown*, checked against `Vt.takeReplies` and
tmux 3.4. With it come the palette and default-colour queries and sets
(OSC 4, 10, 11, 12), which the writer left for it.


## TU22 · Layer 1's probe, built, 2026-12-23

### TU22.1 · What `vt` answers, measured first

Each query was fed to a new `vt` of 80 × 24 cells, 9 × 18 pixels a cell,
and its replies printed:

| query | `vt`'s reply |
|---|---|
| DA1 `CSI c` | `CSI ? 62 ; 22 c` |
| DA2 `CSI > c` | `CSI > 1 ; 0 ; 0 c` |
| XTVERSION `CSI > 0 q` | `DCS > \| puritty ST` |
| kitty `CSI ? u` | `CSI ? 0 u`; `CSI ? 15 u` after a push of 15 |
| DECRQM 2026, 2004, 9999 | `CSI ? 2026 ; 2 $ y`, `… 2004 ; 2 …`, `… 9999 ; 0 …` |
| CPR `CSI 6 n` | `CSI 1 ; 1 R`; `CSI 2 ; 5 R` after `CSI 2 ; 5 H` |
| 14t, 16t, 18t | `CSI 4 ; 432 ; 720 t`, `CSI 6 ; 18 ; 9 t`, `CSI 8 ; 24 ; 80 t` |
| `CSI ? 996 n` | none, until a background is set |
| OSC 10, 11, 12 `?` | none, until the colour is set; then `rgb:1212/3434/7878` for `rgb:12/3456/789` |
| OSC 4 `1;?`, `200;?` | `rgb:cccc/6666/6666`, `rgb:ffff/0000/d7d7` |

`vt` keeps a colour in 8 bits and answers it in 16. So a reply is read as 1
to 4 hex digits a channel, scaled to 0–255 and rounded.

### TU22.2 · What was built

- **`Ansi.Event.Reply`**, an event of its own, with a constructor for each
  answer:
  - DA1, DA2 and XTVERSION;
  - DECRQM's, for private and ANSI modes;
  - kitty's flags;
  - the three XTWINOPS sizes;
  - the colour scheme;
  - a colour of a `Slot` (foreground, background, cursor, or a palette
    entry);
  - the cursor's position, counted from 0.
- **`Ansi.Decode` reads them.** An OSC or DCS string that is not a reply
  still comes out whole, as before.

  `CSI r ; c R` is a position, except `CSI 1 ; m R`, which xterm sends for
  F3 with a modifier. That one is read as a position only while the
  options' new `expectPosition` is set, and as F3 otherwise. Before, the
  decoder read neither. CPR is kept out of the probe's queries for this
  reason: `positionQuery` is apart, and says to set `expectPosition` with
  it.
- **`Ansi.Osc.setColor` and `resetColor`**: OSC 10, 11, 12 and 4, and
  110, 111, 112 and 104.
- **`Ansi.Probe`**:
  - `start` writes the queries and then DA1.
  - `read` is handed every event the decoder gives. It keeps the replies,
    and hands back the rest, in order, for the program to act on.
  - DA1's reply finishes the probe. `giveUp` finishes it for a terminal
    that never answers.
  - Answers are `Yes` with what was said, `No`, or `Unknown`.

**The rule for silence.** It is chosen here, from §TU5.3's measurement.
- A query that DA1's reply overtook is `Unknown`. tmux 3.4 implements
  bracketed paste and answers no DECRQM, so silence cannot mean *no*.
- Only kitty's keyboard protocol takes silence as `No`, since its
  specification says that is how to detect it.
- A query not asked, or not answered before `giveUp`, is `Unknown`.

**DECRQM's states.** 1 and 3 are `Yes`, set. 2 is `Yes`, reset. 0 (not
known) and 4 (always reset) are `No`. alacritty and WezTerm answer 2 for
2026 whatever its state (§TU4.1). So `Yes` means the terminal knows the
mode, and `set` is only a hint.

### TU22.3 · Tests, and what they caught

The suite is now 88 tests: 42 for the decoder, 35 for the writer and 11
for the probe.

- **The decoder's reply cases.** The old case for replies kept whole is
  gone. It held DA1, OSC 11 and XTVERSION as `NotDecoded`. In its place:
  - tmux 3.4's replies as §TU5.3 recorded them;
  - DECRQM's, private and not;
  - kitty's flags and both schemes;
  - each kind of colour reply: 4 hex digits, 2, 1, and an OSC ended by BEL;
  - CPR against F3, with `expectPosition` and without;
  - a colour of 3 and 4 digits a channel, where rounding and cutting
    differ;
  - strings that are not replies, kept whole: APC graphics, OSC 52, a
    colour written `#123456`, XTGETTCAP.
- **The probe against `vt`.**
  - A new `vt`'s answers to every query.
  - What the writer sets read back: kitty's flags pushed, three modes
    changed, and three colours set with `Osc.setColor`.
  - `vt`'s scheme against the background it is given.
  - A colour reset no longer answered, and a palette entry reset to its
    default.
  - The position, asked with `positionQuery`.
- **The probe alone.**
  - tmux 3.4's replies: `Unknown` for modes, colours and the scheme, `No`
    for kitty.
  - Before DA1, and after `giveUp`, nothing is settled.
  - A key typed while the probe waits is handed back in order.
  - DECRQM's five states.
  - A reply that comes twice is read as the later one.
  - A query not asked is `Unknown`.
  - The queries are sent in order, DA1 last.

Nineteen mutations were made to `Ansi.Probe`, to the decoder's reply
reading and to `Osc.setColor`/`resetColor`, one at a time. Seventeen were
caught at first. The two that lived were "the first of two replies wins"
and "a channel's scale cut and not rounded": no test had a reply twice,
and every colour in the tests scaled exactly. With the two tests for them,
all nineteen are caught.

The suite passes under `suites.py` on node, the BEAM and native
(`terminal-ansi`, `-beam`, `-native`).

### TU22.4 · What is left of layer 1

- **XTGETTCAP**, `DCS + q … ST`, to read terminfo capabilities from the
  terminal: not built, since no query here needs it yet. Its answer is
  kept whole.
- **The probe's wait.** How long to wait for DA1 before `giveUp` is not
  decided. Dgmk120's waits are the decoder's, for a sequence begun. The
  probe has no clock, so the program's loop keeps that time. Layer 4 will
  keep it for a TUI, and its value is a question for then.
- **The terminals the probe was measured against** are `vt`, and tmux 3.4
  by its recorded replies. Ghostty, kitty, WezTerm, alacritty, foot and
  xterm are read from their sources in §TU4 and §TU5, not run.

Layer 2, `TermUi.Screen`, is next.

## TU23 · Layer 2, the screen: survey, 2026-12-23

Layer 2 is `TermUi.Screen`, in `github.com/geng-language/terminal/screen`
(Dgmk119). §TU8.1 gives it a `Buffer` of `Cell`s, `Rect`s, constraint
layout, and the diff that writes one frame over the last. This section
reads three renderers, measures `vt` at the edges a renderer meets, and
proposes the package. Q16 to Q19 are in §TU23.6.

### TU23.1 · What three renderers do, read from source

Shallow clones on 2026-12-23:
- ratatui `ad88481`;
- charmbracelet/ultraviolet `4a8c41a`, bubbletea v2's renderer;
- notcurses `a8d112e`.

Paths are under each clone's root.

**The cell.** Each of the three stores a wide character in its first cell,
and its second column as a placeholder.
- ratatui's `Cell` has an optional symbol, the colours, the modifiers, and
  a diff option (`ratatui-core/src/buffer/cell.rs:38-73`). A covered column
  is reset to an empty cell with no style
  (`ratatui-core/src/buffer/buffer.rs:533-541`).
- ultraviolet's `Cell` is one grapheme cluster, a style, a link and a
  width. A placeholder is a cell of width 0 (`cell.go:15-30`,
  `buffer.go:73-77`).

**Half of a wide character overwritten.** The two differ, and the
difference shows in their histories.
- ultraviolet blanks the whole wide character, keeping its style
  (`buffer.go:98-128`).
- ratatui's buffer does nothing. Its diff repairs what is left
  (`ratatui-core/src/buffer/diff.rs:100-126`, `:203-207`, `:273-280`). The
  diff's regression tests name these issues for that repair:
  - #2652, a wide character's style changed;
  - #2585, a wide character shrinking;
  - #2695, a panic for a wide character in the last cell;
  - #2357, VS16 drift;
  - #2685, a long symbol hiding the cells after it.

  Four more stale-style bugs are described at `diff.rs:595-607`,
  `:635-642`, `:749-761` and `:791-799`.

**A wide character that does not fit.** ratatui drops it and stops writing
(`buffer.rs:528-531`). ultraviolet writes blanks in its style
(`buffer.go:66-71`). notcurses writes a space (`src/lib/render.c:372-387`).

**Widths.**
- ratatui measures each grapheme cluster with `unicode-width`, pinned for
  #1271 (`ratatui-core/Cargo.toml:84`). It drops controls and zero-width
  clusters (`buffer.rs:525-527`). A VS16 emoji is one cluster of two cells.
- ultraviolet repaints a whole row that holds a wide or ambiguous cell. It
  turns autowrap off for that, then sets the cursor's position again
  (`terminal_renderer.go:902-965`, `:1243-1265`). This is its defence
  against a terminal that measures the row differently.

**The diff.**
- **ratatui** emits the changed cells. Its crossterm backend moves the
  cursor only when the next cell is not where the cursor already is. It
  writes only the attributes and colours that changed, and resets at the
  end (`ratatui-crossterm/src/cell_writer.rs:71-166`). It uses no erase,
  no REP, no scrolling and no synchronized output. It does not clear the
  first frame, and clears the screen on every resize
  (`ratatui-core/src/terminal/resize.rs:65`).
- **ultraviolet** diffs row by row and picks by byte cost
  (`terminal_renderer.go`):
  - **Ends of a row.** EL1 for blanks that grew at the left (`:1040-1095`),
    and EL0 for a blank tail (`:1137-1154`).
  - **Inserts and deletes.** ICH or DCH where a row's cells moved, each at
    a cost of 3 + n bytes (`:1178-1221`).
  - **Runs of one cell.** ECH for a run of blanks longer than ECH and CUP
    together (`:726-736`). REP for a run of one printable ASCII byte
    (`:737-760`). The comment there says that non-ASCII REP is not trusted,
    "ahem xterm", and xterm's capabilities leave REP out (`:2039-2045`).
  - **Moving the cursor.** It writes the shortest of a relative move, CR
    and then a relative move, and home and then a relative move. The
    relative move tries VPA, CUD, CUU, LF, RI, HPA, CHA, CUF, CUB, tabs,
    backspaces, and rewriting the cells in between when they match the pen
    (`:1778-2002`). CHT is never used, since "linux console and some
    terminals such as Alacritty don't support CHT" (`:1841-1845`).
  - **Moved lines.** Detected with an ncurses-style hash of each line's
    text, and moved with a scroll region and SU, SD, IL or DL
    (`terminal_renderer_hardscroll.go`). This is on only in its tests,
    because of a Windows Terminal DECSTBM bug (microsoft/terminal#19016,
    `terminal_renderer.go:1644-1647`).
  - **Capabilities** come from a prefix of `$TERM`, not from terminfo
    (`:2011-2060`).
- **notcurses** compares every cell with the last frame and skips the
  unchanged ones (`render.c:447-488`, `:1118-1133`). It moves along a row
  only with HPA, "in the rare event that our understanding of our
  horizontal location is faulty" (`internal.h:1199-1237`). It keeps the
  SGR state and writes only changes. It never sends sgr0
  (`internal.h:1121-1172`).

**The bottom-right cell.** ultraviolet turns autowrap off, writes the cell,
and turns it on again (`terminal_renderer.go:636-648`). Neither ratatui nor
notcurses treats it specially.

**Styles across a line feed.** ultraviolet resets the pen before a move
that changes row, "because LF can apply styles" (`:433-441`): with
background-colour erase, a scrolled-in line takes the pen's background.

**Synchronized output (2026).**
- ratatui does not use it.
- ultraviolet wraps a frame in 2026 when the program turns it on, and
  never detects it (`terminal_screen.go:275-297`, `:529-537`).
- notcurses asks DECRQM and wraps large frames
  (`termdesc.c:427`, `render.c:1310-1357`).

**Inline rendering**, in the main screen below the prompt rather than in
the alternate screen:
- ratatui reads the cursor's position and writes line feeds to make room
  (`ratatui-core/src/terminal/inline.rs:116-153`).
- ultraviolet makes inline its default. It moves only relatively, with
  line feeds going down, so the terminal scrolls as it must
  (`terminal_renderer.go:396-402`, `:1796-1801`).

**Layout.** ratatui splits a `Rect` by `Length`, `Min`, `Max`,
`Percentage`, `Ratio` and `Fill`. It has seven `Flex` modes, and spacing
or overlap between parts (`ratatui-core/src/layout/constraint.rs:95-219`,
`flex.rs:81-218`). A new Cassowary solver (kasuari) is made for each
split. Each kind of constraint has its own strength, from `REQUIRED/10`
for spacers to `WEAK` for "every part the same size"
(`layout.rs:1350-1438`). Results are scaled by 100 and rounded to whole
cells (`:1242-1244`), and an LRU of 500 splits caches them (`:36-53`,
`:226`). An unresolved TODO doubts the result for
`[Min(1), Length(0), Min(1)]` (`layout.rs:2292-2294`).

### TU23.2 · What `vt` does at the edges, measured

`bench/terminal-layer2/edges` fed a 10 × 4 `vt` each case below.

| case | `vt` |
|---|---|
| 10 letters in a row | all 10 shown; the cursor waits at column 9, wrap pending |
| an 11th letter | wraps to the next row, and the row is marked wrapped |
| the bottom-right cell written | no scroll; wrap pending |
| …then CUP | no scroll; the pending wrap is gone |
| autowrap off, 12 letters on the last row | the last cell is overwritten: `abcdefghiL` |
| a wide character in the last column | wraps; column 9 is left blank, and the row is marked wrapped |
| …with autowrap off | **the wide character is dropped**; nothing is written |
| the left half of a wide character overwritten | the right half becomes a blank: `x 界` |
| the right half overwritten | the left half becomes a blank: ` x界` |
| ECH 3, or EL, under a background colour | the erased cells take the background (BCE) |
| `a` then REP 5 | `aaaaaa` |
| `世` then REP 2 | `世世世`: REP repeats a wide character as well |
| SU, SD and IL in a scroll region of rows 2–3 | only the region moves |
| DECSTBM | moves the cursor home |
| a style, then CUP | the style stays on |
| mode 2027 on, a family emoji, VS16, a flag | **the same widths as without 2027** |

`vt` follows Ghostty, except that it implements only Ghostty's path
without 2027:
- a zero-width mark joins the previous cell;
- VS16 attaches to an emoji without widening it (`Vt/Print.geng:444`);
- there is no replay of a cluster (puritty `docs/ghostty.md` §4.7).

Setting 2027 records the mode and changes nothing else. So `vt` cannot test
a layout made for a terminal in mode 2027.

`bench/terminal-layer2/widths` made 5,000 random strings of one to eight
pieces. The pieces were marks, ZWJ, VS15 and VS16, regional indicators,
skin tones, CJK, halfwidth and fullwidth forms, Hangul jamo, Thai and
Devanagari signs, soft hyphens, zero-width spaces and tag characters. For
each string it compared how far `vt` moves the cursor with
`Unicode.Width`:
- `Unicode.Width.codepoints` agreed with `vt` on all **5,000**;
- `Unicode.Width.string`, the 2027 measure, disagreed on **847**.

So the width rule without 2027 has an oracle, and is exact against it. The
rule with 2027 has none yet.

### TU23.3 · What it means

- **Overwriting half a wide character blanks both halves**, as `vt`,
  Ghostty and ultraviolet do. ratatui's bug list is what the other way costs.
  The buffer keeps the rule, so that the diff never has to repair it.
- **A wide character that does not fit is a blank in its style**, as in
  ultraviolet. Writing it would wrap with autowrap on, and drop it with
  autowrap off (measured above).
- **The buffer measures as the terminal does.** It has two width rules,
  one for each way a terminal can measure.
  - **Without 2027**, measured with `Unicode.Width.codepoints`. A cell
    holds one codepoint and the zero-width ones after it, so the family
    emoji is three cells of two, as `vt` draws it. This rule has `vt` for
    an oracle.
  - **With 2027**, measured with `Unicode.Width.string`. A cell holds the
    whole cluster.

  Whether a program ever turns 2027 on is Q19.
- **The bottom-right cell.** `vt`, like xterm and Ghostty, does not scroll
  when the bottom-right cell is written. A terminal without a pending wrap
  would. ultraviolet's autowrap-off write costs 10 bytes, and only when
  that cell changes. Correctness over everything says pay it.
- **Background-colour erase is measured in `vt`.** EL and ECH can clear to
  a colour, and the pen must be the cell's style when they are sent.
- **REP** repeats a wide character in `vt`. ultraviolet does not trust it
  beyond ASCII, and xterm's capabilities leave REP out. Since REP's bytes
  are saved only on long runs, it is left out until a measurement asks for
  it.
- **Moved lines** (hard scroll) are ultraviolet's largest optimisation, and
  it does not turn them on (Windows Terminal). They are left out until
  measured. A list that scrolls by one row is the case to measure,
  §TU23.5.

### TU23.4 · What is proposed

`TermUi.Screen`, pure. It imports `Ansi.Style`, `Ansi.Osc` and
`Unicode.Width`.

- **`Rect`** `{ x, y, width, height }`, in `Int` cells. Everything that
  makes one clamps it, so a width or height is never negative:
  `inner`, `intersect`, `split`.
- **`Cell`**: the cluster, its style, a link (`Maybe` a URL and an id), and
  its width, 1 or 2. The second column of a wide cell is a placeholder.
- **`Buffer`**: a size, a width rule (`Clusters` or `Codepoints`), and the
  cells by row. It has:
  - `text : Rect -> Style -> String -> Buffer -> Buffer`, which measures by
    the buffer's rule, drops controls, joins zero-width codepoints to the
    cell before, and cuts at the `Rect`;
  - `set`, for one cell;
  - `fill`, for a `Rect` in one style;
  - `cells`, to read the buffer back.

  The two rules of §TU23.3 are the buffer's: half a wide character
  overwritten blanks both halves, and a wide character that does not fit
  is a blank.
- **`Frame`**: a `Buffer`, and where the cursor is, if shown, and its
  shape.
- **`render : Terminal -> Frame -> Frame -> String`**: the bytes that turn
  the first frame into the second on the screen. `Terminal` says:
  - whether to wrap the frame in 2026 (Q16);
  - whether the screen is the whole alternate screen or rows of the main
    one (Q18);
  - which erases to use. EL is VT100's. ultraviolet gives ECH to every
    `$TERM` it knows, the linux console included
    (`terminal_renderer.go:2011-2060`).

  The bytes:
  - **Cursor moves** are the cheapest of CUP, CHA, CUF and CR, chosen by
    length, with no tabs and no CHT.
  - **Styles** change by `Ansi.Style.change`, which is already the shorter
    of the change and a reset. The pen is reset before any line feed.
  - **Links** change by OSC 8, only when the link changes.
  - **EL** clears a row's blank tail, and **ECH** a run of blanks longer
    than its bytes, both under the blanks' own style.
  - **The bottom-right cell** is written with autowrap off.
  - The frame ends with the pen reset and the cursor where the frame puts
    it.
  - `render` from `blank` writes a whole frame, so a resize or a redraw is
    `render blank`.
- **Layout**: `split : Direction -> Array Constraint -> Rect -> Array Rect`,
  with `Length`, `Min`, `Max`, `Percentage`, `Ratio` and `Fill`, and
  spacing. It is solved directly, not with a Cassowary solver (Q17):
  1. `Length`, `Percentage` and `Ratio` take their sizes.
  2. `Min` and `Max` bound them.
  3. `Fill` shares what is left by weight. Remainders go to the largest
     fractions, then left to right.
  4. When the area is too small, parts shrink in the reverse of that order
     to their minimums, and then the last parts first.

  The result is deterministic, in whole cells, and its sizes always sum to
  the area less the spacing. Flex modes are `Start`, `End`, `Center` and
  `SpaceBetween`, ratatui's most used. More wait for layer 4's needs.

### TU23.5 · How it would be tested

- **Against `vt`, by property.** Random frames A and B, with wide
  characters, clusters, styles, links and blanks under colours. Feed
  `render blank A` and then `render A B` to a `vt`. Its `Vt.dump` must be
  B's: text, style runs and links. Then the same at sizes 1 × 1, 1 × n and
  n × 1, and with the cursor at every edge.
- **Against `vt`, by named cases**: each row of §TU23.2's table where the
  renderer could go wrong.
- **The buffer's rules**: half a wide character, a wide character at the
  edge, zero-width joins, both width rules. Each is checked against
  `Unicode.Width` and, for `Codepoints`, against `vt`.
- **Bytes, measured and recorded.** These are not gated, as the register's
  rule for speed is:
  - a whole frame;
  - one cell changed;
  - a status line rewritten;
  - a list scrolled by one row, which tells whether hard scroll pays;
  - a colour change over a large area, which tells what ECH and EL save.
- **Layout by property**: sizes sum to the area, every satisfiable
  constraint is met, and `split` is deterministic. Plus named cases for
  ratatui's TODO and for each flex mode.
- **Mutations**, as for layer 1.
- **On the BEAM and native**, through `suites.py`, as `terminal-ansi` is.

### TU23.6 · Questions

- **Q16. Synchronized output.** Wrap every frame in 2026 unless the probe
  says `No`, or only when it says `Yes`? A terminal ignores a private mode
  it does not know, so the bytes are harmless where they do nothing.
  Leaning: unless `No`.
- **Q17. Layout semantics.** The direct solver proposed, with its own
  documented rules, or ratatui's semantics, by porting its Cassowary
  setup? The first is smaller and its rules can be stated. The second
  would let ratatui layouts be copied. Leaning: direct.
- **Q18. Inline rendering in the first version.** §TU8.4's `TermUi.view`
  draws once into the main screen, as a command-line tool printing a table
  does, so it needs inline frames. The renderer then has to know where it
  starts, which is CPR, `Ansi.Probe.positionQuery`. Leaning: yes, both
  modes in the first version.
- **Q19. Mode 2027.** With 2027, a cell's cluster has no oracle in `vt`
  (§TU23.2), and Ghostty, kitty, WezTerm and foot would each be the
  oracle. Ask 2027 of every terminal and use it where it is `Yes`, tested
  only against `Unicode.Width.string`? Or leave 2027 off, measuring by
  codepoints everywhere, until `vt` implements Ghostty's 2027 path?
  Leaning: the second. One rule, with an oracle, is the guarantee. A
  family emoji then shows as three faces, as it does in every terminal
  without 2027.

### TU23.7 · Decided

**Dgmk121 · Layer 2 as proposed** (Gilbert, 2026-12-23; Q16 to Q19, each
as leaned):
- **Q16.** Every frame is wrapped in synchronized output (2026) unless the
  probe says `No`.
- **Q17.** Layout is the direct procedure of §TU23.4, with its own rules,
  written down. Gilbert: the aim is to learn from ratatui and the others,
  not to copy them. So ratatui's layouts carrying over cell for cell is
  not a goal.
- **Q18.** The first version renders both into the whole alternate screen
  and inline, into rows of the main screen.
- **Q19.** Widths are measured by codepoints everywhere, and mode 2027 is
  not turned on, until `vt` implements Ghostty's 2027 path and so gives
  the rule with 2027 an oracle. The buffer is built with both width rules
  in mind, so that adding 2027 later changes the measure and not the
  cells.

## TU24 · Layer 2, the screen, built, 2026-12-23

### TU24.1 · What was built

In `geng-language/terminal`, the package
`github.com/geng-language/terminal/screen` 0.1.0, unpublished, with four
modules. It is pure and imports `ansi` and `std/unicode`.

- **`TermUi.Screen.Rect`**: `Rect` with `right`, `bottom`, `isEmpty`,
  `contains`, `intersect` and `inner`. A negative width or height is read
  as 0, and none is made.
- **`TermUi.Screen.Buffer`**:
  - `Cell`: a character, the zero-width ones after it, a style, a link and
    a width of 1, 2, or 0 for a wide cell's second column.
  - `Buffer`: the cells, written in place: a `Builder` under ownership.
  - `write` into a rectangle, `writeAt`, `fill` and `clear`.
  - `cell`, `cells` (the whole buffer as an `Array`, row after row) and
    `measure`.

  The rules of §TU23.3 are the buffer's:
  - half of a wide character overwritten leaves the other half a blank in
    its style;
  - a wide character that does not fit is a blank, and writing stops;
  - controls are left out;
  - a zero-width character joins the cell before it, up to 32 codepoints;
  - text from left of the buffer is cut there.

  Widths are by codepoint (Dgmk121).
- **`TermUi.Screen.Render`**:
  - **`render terminal before after`** writes what changed, cell by cell
    and left to right.
  - **Cursor moves** are the shortest of CUP, CHA, CUF, CUB, CR, CR LF,
    and writing again the narrow cells in between in the pen's style.
    After the last column, the cursor's column is taken as unknown, and
    only CHA, CR or CUP move it.
  - **Erases.** EL clears a blank tail of four cells or more. ECH clears a
    run of blanks longer than its own bytes and the move past it. Both are
    used only over cells in the terminal's own colours, with the pen plain
    first. A coloured blank is written as a space, so a terminal without
    background-colour erase draws the same.
  - **Styles and links.** The style changes by `Ansi.Style.change`, and a
    link by `Ansi.Osc.linkStart` and `linkEnd`, which this section added
    to `Ansi.Osc`. A link can span cells written apart.
  - **The bottom-right cell** is written with autowrap off around it.
  - **No frame before**, or one of another size, erases from the frame's
    top first.
  - **The cursor** goes where the frame puts it, with its shape, shown or
    hidden. Without synchronized output, a shown cursor is hidden while a
    frame draws.
  - **Wrapping and placement.** The frame is wrapped in 2026 when
    `Terminal.synchronized` is set; `synchronizes` reads that from a
    probe, `True` unless `No` (Dgmk121). `Terminal.top` places the frame:
    0 on the alternate screen, or a row of the main one. `makeRoom` finds
    that row from the cursor's, and scrolls with line feeds when the frame
    does not fit below it.
- **`TermUi.Screen.Layout.split`**: §TU23.4's procedure, with `Length`,
  `Min`, `Max`, `Percentage`, `Ratio` and `Fill`, spacing, and the flex
  modes `Start`, `End`, `Center` and `SpaceBetween`. Gaps that do not fit
  narrow evenly, the first keeping the most. The module's doc says the
  steps.

`Ansi.Style.Color` now derives `Inspect` as well as `Eq`, so that a test
can show a style.

### TU24.2 · How it is tested

There are 35 tests in three suites, beside layer 1's 88.

- **The renderer is held to a reference writer.** The reference writes
  each cell after its own CUP, with its whole SGR from nothing, its link,
  and the bottom-right cell with autowrap off: slow, and plainly right.
  Random buffers are made from writes and fills of narrow, wide, joined,
  emoji, control and blank pieces, in six styles and three links. They
  come in sizes 12 × 4, 1 × 1, 1 × 5, 9 × 1 and 30 × 3. Two properties,
  over 150 seeded cases each:
  - `render Nothing B`, fed to a `vt`, gives the screen `reference B`
    gives;
  - `render Nothing A` and then `render (Just A) B` give it too.

  "The screen" is `Vt.dump` without its cursor line, and the link of
  every cell from `Vt.linkAt`. Spaces at a row's end are not counted: an
  erased cell and a plain space look the same, and the dump writes the
  first as nothing.

  A failure reports the first failing case: its size, the operations, both
  dumps and the bytes.
- **Named render cases**:
  - a frame over itself writes nothing;
  - one changed cell is a CUP and the cell, 7 bytes;
  - EL and ECH, and a coloured blank never erased;
  - the bottom-right cell, with nothing scrolled;
  - a frame drawn from nothing over old text erases it;
  - moves starting from the last frame's cursor, with the cells in between
    written again;
  - the cursor's place, shape and visibility, back from the last column;
  - hidden while drawing without 2026, and the 2026 wrap;
  - inline frames after a prompt, where `makeRoom` scrolls and the frame
    lands on the right rows.
- **The buffer's rules**, each by name, and `measure`.
- **Layout**:
  - the example given to Gilbert for Q17, 80 wide, `[Length 20, Fill 1,
    Percentage 25, Fill 2]` with a gap of 1, gives 20, 13, 19 and 25;
  - the leftover cell from percentages that do not divide;
  - the shrinking order;
  - ratatui's doubted `[Min 1, Length 0, Min 1]`, which gives 5, 0 and 5;
  - `Fill 0`, each flex mode, and vertical splits;
  - over 400 random layouts, no size below 0, as many parts as
    constraints, never more than the room, and all of it given out when
    something grows.

**The first runs** failed only on the tests' own expectations: a count of
trailing blanks, a prompt with no line feed after it, and the spaces at a
row's end above.

**26 mutations** were made to the buffer, the renderer and the layout. 21
were caught at first. Of the five that lived:
- **"no blank for a wide character across the left edge"** lived because
  its test wrote into blank cells. The test now writes over text.
- **"a placeholder's change ignored"** removed a clause that can never
  decide anything, since a wide cell's placeholder carries its style and
  link. The clause is gone, and with it that mutation.
- **"relative moves from a pending wrap"** matters only for the cursor's
  last move, back a short way from the last column. A test does that now.
- **"no erase when drawing from nothing"** lived because each `vt` started
  blank. A test draws over old text now.
- **"`top` ignored"** lived because the inline test never needed an
  absolute move. Its frame now has a cell that only CUP reaches.

With the four tests added, all 25 left are caught.

### TU24.3 · Bytes, measured

`bench/terminal-layer2/bytes` measures an 80 × 24 screen: a title, a list
of 22 lines, each unlike its neighbours, and a coloured status line. Every
count includes the 16 bytes of the 2026 wrap.

| change | bytes |
|---|---|
| the whole frame, from nothing | 1289 |
| one cell | 24 |
| the status line's text | 58 |
| the list scrolled by one row | 1147 |
| …with a scroll region instead, estimated | 84 |
| a 40 × 10 area given a background | 507 |
| the list cleared, the status line kept | 234 |

Scrolling a list by a row costs nearly a whole frame. That is because
every row's cells change, and the renderer has no hard scroll (§TU23.3).
A scroll region would write the region, SU, its reset and the one new row:
about 84 bytes, a fourteenth of it. The estimate adds those sequences' bytes
to what drawing only the new row costs.

### TU24.4 · What is left

- **Hard scroll.** §TU24.3 measures what it would save on a scrolled list.
  ultraviolet keeps it off because of a Windows Terminal DECSTBM bug
  (microsoft/terminal#19016), so it wants a test against that terminal
  too. It is the first thing to add when a TUI scrolls.
- **Mode 2027**, when `vt` has Ghostty's 2027 path (Dgmk121).
- **More flex modes** and wrapping parts, when layer 4 needs them.

Layer 4, `TermUi`, is next.

## TU25 · Layer 4, the framework: survey, 2026-12-23

Layer 4 is `TermUi` (Dgmk119), §TU8's design: `TermUi.element` in
`Browser.element`'s shape, a view that is a tree the runtime lays out,
hit-tests and keeps focus in, and the drawing state that outlives a frame
kept by the runtime under explicit ids (§TU8.3). §TU7 read ratatui and
bubbletea. This section reads three frameworks whose view is a tree,
measures what a frame costs on each backend, checks how a loop can batch
messages, and reads what Geng's layer 3 gives each platform.

### TU25.1 · What three frameworks do, read from source

Shallow clones on 2026-12-23: brick `318e7fd` (Haskell), Textual `f69e7d7`
(Python), Ink `011b1d1` (React). Paths are within each repository.

**brick** is the nearest in spirit: pure, a `Widget n` built afresh each
frame, the app's state a plain value.

- **Layout is done while drawing.** A widget is two size policies, `Fixed`
  or `Greedy`, and a render action (`src/Brick/Types/Internal.hs:133,144`).
  A box renders its fixed children first, then splits what is left evenly
  among the greedy ones, the leftover cells to the first
  (`src/Brick/Widgets/Core.hs:615-700`). It has no weights, minimums or
  maximums.
- **Names are the app's own type**, `n`, usually an enum. A viewport,
  something clickable, a cached widget, a cursor and an editor each need one.
  Two widgets with one name are "undefined *which* of those you'll be
  getting" (`docs/guide.rst:567-590`). Only viewports check, with a runtime
  `error` (`Core.hs:1596-1609`).
- **Mouse.** `clickable n` reports the extent it was drawn in. A click is
  looked for from the top layer down, and stops at the first layer hit
  (`src/Brick/Main.hs:513-528`). It reaches the app as `MouseDown n button
  mods local`, in the widget's own coordinates, with a viewport's scroll
  added. Clicks that fell through covered layers, extents lost under the
  render cache, and clicks missed after a frame was skipped are all past
  bugs in its changelog (`CHANGELOG.md:127-136, 811, 873`).
- **Focus is the app's.** `FocusRing n` is a value the app keeps and turns
  from its own Tab handler (`src/Brick/Focus.hs:27-45`). The runtime knows
  nothing of it.
- **Viewports' scroll offsets are the runtime's**, in a map by name. The app
  asks with `vScrollBy` and the like, which queue requests applied when the
  viewport is next drawn (`Main.hs:601-640`, `Core.hs:1644-1660`). Nothing
  ever removes an entry: the map is only inserted into
  (`Core.hs:1617,1660,1674,1695`). A viewport not drawn keeps its offset and
  picks it up again when it comes back.
- **An editor's text and cursor are the app's** (`Editor` in
  `src/Brick/Widgets/Edit.hs:84`). Only its scroll is the runtime's.
- **The loop** draws, reads one event, runs the handler, and draws again
  after every event unless the handler says not to (`Main.hs:663`). Other
  threads' events come through a bounded queue (`src/Brick/BChan.hs`).
  `suspendAndResume` gives the terminal back, runs an action and takes it
  again (`Main.hs:683-702`).

**Textual** keeps a tree of widget objects, retained, with CSS.

- **Sizes** resolve in cells, `fr`, `%` and `auto`, with exact fractions and
  floored running sums, so rounding never piles up
  (`src/textual/_resolve.py:18-118`). `fr` with minimums and maximums is
  solved by fixing whatever breaks a bound and dividing again
  (`_resolve.py:121-215`). This is the same idea as §TU23.4's direct
  procedure.
- **Hit-testing** scans the last layout's regions on the pointer's row, in
  layer order, and takes the first that holds it
  (`_compositor.py:768-848`). A mouse event bubbles to the parents
  (`message_pump.py:834-839`), and a click focuses what it lands on if it
  can be focused (`screen.py:1931-1937`).
- **Focus is the runtime's.** The chain is recomputed on each use from the
  displayed tree (`screen.py:772-826`). Siblings are ordered by position on
  the screen, not by the order they were declared in
  (`widget.py:2378-2382`). When the focused widget is removed, focus goes to
  the **previous** one in the chain that is not being removed
  (`screen.py:1020-1077`).
- **Keys**: `priority` bindings, from the app down, first. Then the focused
  widget, bubbling up to the screen and the app
  (`app.py:3966-3986, 4136-4138`). An `Input` consumes the printable keys,
  so the app's single-letter bindings do not fire while typing
  (`screen.py:426-437`).
- **Repainting** is on a timer at 60 frames a second, and only when
  something is dirty (`screen.py:78, 1172-1260`). It redraws the regions
  that changed, and does no diff against the last frame. Each frame is
  wrapped in 2026 when a probe says the terminal has it
  (`app.py:4581-4594`).
- **Rebuilding children (`recompose`) keeps nothing.** The children are
  removed and new ones mounted (`widget.py:1704-1715`). An input's value
  and cursor, the children's scroll offsets and focus are all lost. Ids are
  only for CSS and queries. That is §TU8.3's problem, in the one framework
  here that rebuilds part of its view.

**Ink** is React: a component tree laid out by Yoga's flexbox.

- **Layout** is flexbox with gaps, padding, borders, `overflow: hidden`,
  and text that wraps or truncates through a measure function
  (`src/styles.ts`, `src/dom.ts:318-341`).
- **Output** is drawn into a grid of styled cells, then written as whole
  lines. By default a changed frame erases the last one and writes it again.
  An opt-in mode skips unchanged lines (`src/log-update.ts`). Frames are
  wrapped in 2026 and throttled to 30 a second (`src/ink.tsx:591`).
- **`<Static>`** writes finished items once above the live frame, where
  they scroll away into the scrollback (`src/components/Static.tsx`,
  `src/renderer.ts:32-64`). This is what an inline program wants for its
  log lines.
- **Every key goes to every `useInput` hook**, whatever has focus, and each
  component checks `isFocused` itself (`src/hooks/use-input.ts`).
- **Focus** is the runtime's, in the order components registered. An id is
  given or made by React. When the focused component goes away, nothing
  is focused (`src/components/App.tsx:686-694`).
- **No mouse.** Mouse reports are recognised only to be dropped
  (`src/input-parser.ts:53,141`).
- **No scrolling container.** There is clipping and an offset, and the
  offset lives in the app's state. The README points to third-party
  scroll views and virtual lists.

What the five frameworks (with §TU7's two) agree on, and where they differ:

| | ratatui | bubbletea | brick | Textual | Ink |
|---|---|---|---|---|---|
| view rebuilt each frame | yes | yes (a string) | yes | no | yes |
| layout | solver | strings | fixed, then even | fractions | flexbox |
| mouse to a handler | no | no | by name | by widget | no |
| focus kept by | app | app | app | runtime | runtime |
| scroll offsets kept by | app | app | runtime, never dropped | runtime | app |
| text field's value kept by | app | app | app | widget | app |
| redraws | when drawn | every message | every event | 60 a second, dirty only | 30 a second |

Two things only §TU8 has: state that is **dropped** when its id is not
drawn, and **duplicate ids reported**. brick leaks an undrawn viewport's
offset forever and leaves duplicate names undefined. Textual and Ink key
nothing across a rebuild.

### TU25.2 · What Geng gives a loop

- **`Browser.element`** (`std/browser/src/Browser.geng`) is the template:
  draw, run the command, `Source.next`, update, again, and end when the
  source answers `Nothing`. It reads one message per drawing.
- **`Command` is in `std/browser`.** `Command` and `Command.Internal` import
  only `Process`, `Source` and `Task`, all `core`'s. A terminal program
  cannot use them without depending on the browser package.
- **Input differs by platform**:
  - node's is `Node`'s `stdin`, a `WebStream.Readable Bytes`;
  - `os`'s is `Os.File.read` on `standardInput`, which lets the rest of the
    program run while it waits (`Os.File`'s documentation);
  - the BEAM's is `Beam.Terminal.onInput`, which emits into a `Source`
    (§TU17).

  Resize is `onResize` into a `Source` on all three, and raw mode, restore
  bytes and `suspend` exist on all three (§TU14 to §TU17). The names
  differ: node's `setStdInRawMode p True`, `Os.Terminal.makeRaw`,
  `Beam.Terminal.makeRaw`.
- **`Source` has no read that does not wait.** A loop that wants every
  message already waiting races `Source.next` against `Process.sleep 0`.
  `Task.race` loses nothing a losing read had not taken (`Task.race`'s
  documentation).

**Measured** by `bench/terminal-layer4/drain`. One process emits 1 to 2000
in bursts of 100, sleeping 5 ms between bursts. The reader takes one
message, then drains. Three runs on each backend:

| backend | received, in order | batches | largest |
|---|---|---|---|
| node | 2000 of 2000, every run | 20, 20, 20 | 100 |
| native | 2000 of 2000, every run | 20, 20, 20 | 100 |
| BEAM | 2000 of 2000, every run | 48, 55, 56 | 100 |

On the BEAM the emitter is an Erlang process running beside the reader, so
a burst is often still arriving while the reader drains, and it comes in
two or three batches. Nothing was lost or reordered.

### TU25.3 · What a frame costs, measured

`bench/terminal-layer4/frame-cost` builds one frame the way a TUI does:
- `Layout.split` into a title, two panes and a status line;
- 22 list rows, the selected one inverse;
- a filled details pane;
- the status line.

Each frame is drawn, and rendered over the frame before it, with the
selection one row further down. The list scrolls once the selection
reaches the bottom, so after that every row changes. Each figure is the mean
over 1000 frames (300 at 200 × 60), after a warm-up. Native is clang with the
compiler's default flags. A frame draws two views, the old and the new,
because the bench keeps no frame between steps; a loop would draw one.

| backend | 80 × 24, draw and render | 80 × 24, one view drawn | 200 × 60, draw and render | 200 × 60, one view drawn |
|---|---|---|---|---|
| node | 545 µs | 69 µs | 2010 µs | 260 µs |
| native | 173 µs | 28 µs | 1007 µs | 333 µs |
| BEAM | 3028 µs | 519 µs | 11100 µs | 3470 µs |

**The render is most of it**: on 80 × 24, about 400 µs of node's 545, and
about 2 ms of the BEAM's 3. `render` reads both buffers whole through
`Buffer.cells` and compares records cell by cell. That is the first place
to look when it matters, and it does not matter yet.

**What it means for the loop.** A key at a time is far below any of these.
A paste of 1000 characters drawn after each one would take half a second on
node and three on the BEAM. Drawing once per batch (§TU25.2) makes it one
frame. With that, a frame cap like Ink's 30 or Textual's 60 has nothing left
to do, except for a program that changes faster than it can be drawn, and
such a program is told what it costs by these numbers.

### TU25.4 · What it means

- **Packages.** The loop is the same on every platform, but its reads and
  writes are not. argparse solved the same shape with a pure package and a
  runner per platform, `argparse-node`, `argparse-os` and `argparse-beam`
  (§RL22.21, §RL22.24). A runner here would be small: it makes a record of
  the platform's tasks (write, raw, restore, restore bytes, size, input and
  resize into the program's `Source`, suspend) and hands it to the shared
  loop.
- **`Command` belongs in `core`.** Nothing in it is the browser's. Moving
  it changes no browser program's imports, since every program depends on
  `core`.
- **A TUI often ends with an answer**: a picker's choice, a form's values.
  `Browser.element` never ends. A terminal program must end, put the
  terminal back, and then go on: print the choice, or exit with a status.
- **Focus, mouse and scroll state as §TU8 proposed** are what Textual does
  with a retained tree. brick shows the pure version of the scroll half.
  The reading adds three rules:
  - **drop** state that was not drawn, which brick never does;
  - **report** a duplicate id, which brick leaves undefined;
  - when the focused node goes, focus the **one before it**, as Textual
    does. Ink focuses nothing, which leaves the keyboard dead until Tab.
- **Keys bubble.** They go first to the focused node, then to its ancestors,
  then to the screen, as in Textual. A text input consumes the printable
  keys. Ink sends every key to every component, so each one checks focus
  itself, and that is the bug it invites.
- **Inline programs want Ink's `<Static>`**: lines written once above the
  live frame, scrolling away. Layer 2's `makeRoom` already makes the room
  below.

### TU25.5 · What is proposed

**The packages**, in `geng-language/terminal` (Q20):
- **`ui`**, `github.com/geng-language/terminal/ui`, pure: `TermUi`,
  `TermUi.Attributes` and `TermUi.Events`, the widgets, and
  `TermUi.Runtime`, the pure step.
- **One runner per platform**, `ui-node`, `ui-os` and `ui-beam`, with
  `TermUi.Node`, `TermUi.Os` and `TermUi.Beam`, each with an `element`.

**`Command` moves from `std/browser` to `std/core`** (Q21). It is a change
to the standard library on `main`, which the `terminal` branch takes, and
`std/browser` keeps nothing of it. The listener half (`Command.listen`)
moves with it unchanged.

**The program** (Q22):

    TermUi.Node.element :
        { init : { model : model, command : Command msg }
        , update : msg -> model -> { model : model, command : Command msg }
        , view : model -> TermUi.Screen msg
        , done : model -> Maybe answer
        }
        -> Task Never answer

After every update, `done` is asked. `Just` ends the loop and restores the
terminal, and the task answers it. `view` gives a `Screen`:

    { body : Ui msg
    , placement : Alternate | Inline
    , mouse : Bool
    , title : Maybe String
    , printed : Array String
    }

`printed` is lines to write once above an inline frame, Ink's `<Static>`.
The runtime sets the terminal's modes from each screen, as bubbletea v2
does, and keeps the restore bytes in step (Dgmk116).

**The tree.** `Ui msg` is:
- `text` with style spans, wrapping or truncating;
- `row` and `column` with `TermUi.Screen.Layout`'s constraints and
  spacing;
- `block`, a border, a title and padding around one child;
- `layers`, children drawn over each other, the last on top, for a popup;
- the stateful widgets, which cannot be built without an `Id`: `scroll`,
  `list` and `input`.

Handlers are attributes: `onKey`, `onClick`, `onScroll` and `focusable`.

**The runtime is a pure function**, §TU8.3's:

    step : Input -> Ui msg -> Runtime -> { runtime : Runtime, messages : Array msg, buffer : Buffer }

- It lays the tree out, draws it into a `Buffer`, and records every node's
  `Rect`.
- **A mouse report** is looked for among those rects, the top layer first,
  and given to the deepest handler in the node's own coordinates.
- **A key** goes to the focused node, then its ancestors, then the screen.
  Tab and Shift-Tab move focus when no handler took them. The order is the
  tree's, declared, since a view rebuilt each frame has no other order that
  stays put.
- **State by id**: scroll offsets, an input's cursor and selection, a
  list's highlight when the view does not give it, and focus. It is dropped
  for an id the frame did not draw, unless the node says `keep`. A frame
  that draws one id twice is reported with both paths, through a message
  the program sees (`TermUi.Runtime.Problem`), and the first is used.
- **Controlled or not**, per property, as §TU8.3 says. The value of an
  input is always the app's (`onInput`).
- The app reaches the runtime's state through tasks: `TermUi.focus id`,
  `TermUi.scrollTo id n` and `TermUi.viewport id`.

**The loop** in each runner:
1. Take one message, then drain the rest (§TU25.2).
2. Update for each in turn.
3. Draw once, after the batch, with `render` over the last frame.
4. Run the commands.

A resize draws from nothing (`render Nothing`), since layer 2 redraws a
frame of another size whole. The decoder's lone-ESC wait (Dgmk120) is a
`Process.sleep` raced with the input.

**Keys the runtime takes when no handler does** (Q23):
- **Tab and Shift-Tab** move focus.
- **Ctrl-Z** suspends, through layer 3's `suspend`, and draws from nothing
  on return.
- **Ctrl-C** ends the program as `SIGINT` would have: restore, and exit with
  status 130. A raw terminal turns it into a byte, so without this a
  program that forgot it could not be stopped from the keyboard.

**The first widgets**: text, block, list (selection and scroll), scroll
(any child, a scrollbar optional), and a one-line input with a cursor,
selection and the usual editing keys. A multi-line editor, tables and tabs
come after the real program asks for them.

**The real program** (Dgmk115; Q24). Proposed: a small example in this
repository, `examples/inbox`, with a list, a details pane, a search input
and a confirm popup. It is run on all three runners, in both placements.
The other candidates were puritty's settings, run in a terminal, and `geng
help`'s pager. puritty is a second, larger program for later.

### TU25.6 · How it would be tested

- **`step` without a terminal.** Each test feeds keys, clicks and resizes,
  and checks the messages, the runtime's state and the buffer's cells. Ids
  dropped and kept, a duplicate reported, focus after its node goes, keys
  bubbling, a click on a covered layer: each is a named case, and each is
  mutated to see it fail.
- **`step` and `render` into `vt`**, as layer 2's properties are. A random
  tree of the widgets drawn by the runtime gives the cells `vt` shows.
- **Each runner on a pseudo-terminal**, as `corpus/accept/node-terminal`
  and `beam-terminal` are run:
  - a scripted session that types and clicks and reads the screen back;
  - the restore after `done`, Ctrl-C, Ctrl-Z and `fg`, and a resize;
  - a paste drawn as one frame.
- **The example** run by the simulator (`m4-simulation.md`) with recorded
  input, replayed.

### TU25.7 · Questions

- **Q20. The packages.** `ui` for `TermUi`, pure, and runners `ui-node`,
  `ui-os` and `ui-beam`, all in `geng-language/terminal`, as argparse has
  its runners. Leaning: yes. The alternative, one package that takes a
  record of platform tasks from the program, puts that record in every
  program's `main`.
- **Q21. `Command` into `core`.** Leaning: move it, on `main`, with
  `Browser` importing it from `core`. The alternative is a copy in
  `TermUi`, and two `Command` types that a shared library cannot both
  return.
- **Q22. How a program ends.** `done : model -> Maybe answer`, asked after
  each update, and the element's task answers it once the terminal is put
  back. Leaning: yes. A `TermUi.exit` command was the other shape, but a
  command is run after drawing, and the answer would have to travel through
  a message.
- **Q23. The keys the runtime takes when no handler does**: Tab and
  Shift-Tab, Ctrl-Z, and Ctrl-C as `SIGINT`. Leaning: all three. A program
  takes any of them by handling it.
- **Q24. The real program.** Leaning: a small `examples/inbox` here first,
  then puritty's settings.

### TU25.8 · Decided

**Dgmk122 · Layer 4 is a pure `ui` package with a runner per platform;
`Command` moves into `core`; a program ends by `done`; the runtime takes
Tab, Ctrl-Z and Ctrl-C when no handler does; the first real program is
`examples/inbox`** (Gilbert, 2026-12-23; Q20 to Q24, as leaned).

- **Q20.** `github.com/geng-language/terminal/ui` holds `TermUi`, pure.
  `ui-node`, `ui-os` and `ui-beam` hold `TermUi.Node`, `TermUi.Os` and
  `TermUi.Beam`, each with an `element`. All are in
  `geng-language/terminal`.
- **Q21.** `Command` and `Command.Internal` move from `std/browser` to
  `std/core`, on `main`, and `Browser` imports them from there
  (`browser.md` §BR25).
- **Q22.** `done : model -> Maybe answer` is asked after each update, and
  `element`'s task answers it once the terminal is put back.
- **Q23.** With no handler for them: Tab and Shift-Tab move focus, Ctrl-Z
  suspends, and Ctrl-C ends the program with status 130.
- **Q24.** `examples/inbox` comes first, on all three runners and in both
  placements. puritty's settings come later.


## TU26 · Layer 4, the framework, built, 2026-12-23

Built in `geng-language/terminal` (b783173) as Dgmk122 decided (§TU25.8): the pure
package `ui`, the runners `ui-node`, `ui-os` and `ui-beam`, and
`examples/inbox`. `Command` came into `core` first, on `main`
(`browser.md` §BR25), and `terminal` took it by a merge.

### TU26.1 · What is built

- **`TermUi`**: the `Program` (`init`, `update`, `view`, `done`) and the
  `Screen` a view gives, its `body`, `placement` (`Alternate` or
  `Inline rows`), `mouse`, `title`, `printed`, `focus`, `onFocus`, `onKey`
  and `onProblem`. The tree: `text`, `styled`, `paragraph` of `span`s,
  `column` and `row` of `length`, `fill` and `percentage` parts, `block`,
  `layers`, `centered`, `background`; `focusable`, `onKey`, `onClick`,
  `map`; and the widgets that keep state by id, `list`, `scroll` and
  `input`, with `keep`.
- **`TermUi.Runtime`**, pure. `draw` lays a view out into a `Buffer` and
  records each focusable node, click target and wheel target with its
  rectangle; `handle` takes one decoded event and answers the messages, the
  next runtime and the key nothing took. A key goes to the focused widget's
  own keys first, then the `onKey`s around it from the inside out, then
  the screen's, then Tab and Shift-Tab; a click to the topmost target under
  it; the wheel to the list or scroll under it; a paste to a focused input.
  State by id: focus, a list's highlight and top, a scroll's offset and an
  input's caret, dropped for an id the frame did not draw unless it says
  `keep`, and an id drawn twice is a problem the view's `onProblem` is
  told, naming both places, with the second drawn with no state of its own.
  When the focused node is gone, focus goes to the one drawn before it in
  the last frame's order that is still drawn, else the first.
- **`TermUi.Loop`**, the loop over a `Device`, the record of what a
  platform gives: raw and back, the restore bytes, the size, input and
  resizes as messages, writing, suspending and exiting. It takes the first
  input, drains the rest, and for each event in turn handles it, updates,
  and lays the view out again before the next; then it renders once, over
  the last frame. Modes follow the screen: the alternate screen entered and
  left, mouse reporting on and off, the title, and the restore bytes kept
  in step. Inline, it asks the cursor's row (`CSI 6n`, waiting at most 1 s,
  keeping what else came), makes room, and writes `printed`'s new lines
  above the frame. Ctrl-C nothing took restores and exits with 130; Ctrl-Z
  suspends and draws from nothing after. `done` answering `Just` draws the
  last frame, puts the terminal back, and answers.
- **The runners**, 60 to 90 lines each, are the `Device` for node, native
  and the BEAM.
- **`examples/inbox`**: a search input that filters forty messages, the
  list, the selected message beside it in a scroll, `d` for a popup that
  asks before deleting, Enter to end with the message's subject, and inline
  a line printed above the frame for each delete. 316 lines, and a `main` of
  about 50 for each platform.

### TU26.2 · Where it differs from §TU25.5

- **`element` takes the permissions.** D258 lets only the application call
  a `@capability` (`Terminal.initialize`, `Node.getEnvironment`,
  `Os.Terminal.initialize`, `Os.File.initialize`,
  `Beam.Terminal.initialize`), so a runner cannot make its own:
  `TermUi.Node.element { terminal, stdin }`, `TermUi.Os.element
  { terminal, input }` and `TermUi.Beam.element permission`, each with the
  program after. The inbox's `main`s are where they are made.
- **The view decides, with no tasks.** §TU25.5 had the app reach the
  runtime's state through `TermUi.focus id`, `scrollTo` and `viewport`. A
  pure update has no way to send one to the runtime but a command, and a
  command runs after the frame. What is built instead is §TU8.3's other
  half: focus and a list's highlight are controlled when the view gives
  them (`Screen.focus`, the list's `selected`), and the runtime then only
  tells (`onFocus`, `onSelect`) and keeps what the view last drew. A
  program that wants to scroll a pane gives it a new id, or a `list` with
  `selected`. A scroll's offset and an input's caret are the runtime's.
- **The last frame is kept as what drew it**, its screen, runtime and
  size, not as cells. A `Buffer` cannot live in state that closures hold,
  and the loop's state is held by its tasks. Drawing it again is pure and
  gives the same cells, at the cost of a second `draw` per frame. That is
  the shape §TU25.3 measured, which drew both views too: one view is 13 to
  17% of the frame at 80 × 24, and 13 to 33% at 200 × 60.
- **Laid out per event, rendered per batch.** A key in a batch is handled
  against the view the one before it left, so Down then Enter, read
  together, opens the row Down moved to. §TU25.3's measurement is why this
  is affordable: `draw` costs 69 µs of the 545 µs frame on node.
- **One module, `TermUi`,** where §TU25.5 named `TermUi.Attributes` and
  `TermUi.Events` too: the handlers are four functions and fit beside the
  tree.

### TU26.3 · Found while building

- **A pasted new line is CR.** tmux pastes a new line as `\r`, as a
  terminal sends Enter, and the input dropped it as a control character.
  Each of `\r\n`, `\n` and `\r` is now a space.
- **The wrapper dropped indentation.** It dropped spaces at the start of
  every row, so `"a\n  b"` lost its two spaces. A wrapped row never starts
  with a space anyway, since the run of spaces a row breaks at is dropped,
  so the check could only ever drop indentation. It is gone, and the
  documentation says which spaces are dropped.
- **Native `suspend` came back cooked after `fg`.** `Os.Terminal`'s
  `suspend`, and its `SIGTSTP` handler, stopped the process with
  `kill(getpid(), SIGSTOP)` and made the terminal raw again on the next
  line. Under strace the next line ran before the stop: a signal sent to
  the process may be taken by another of its threads while the sending one
  runs on. bash, seeing its job stop, puts its own cooked modes back, and
  then nothing made the terminal raw after `fg`: the inbox echoed `^[`
  for Escape. stty read the pane cooked after `fg` and still cooked 2 s
  later on native, and raw on node and the BEAM. Both places now stop with
  `raise(SIGSTOP)`, which is this thread's own and cannot be blocked, so
  the thread stops before `raise` returns. `corpus/accept/os-terminal`'s
  continuing shell now puts cooked modes back while the program is stopped,
  as job control does. On the old C, both its suspend rows read
  `icanon echo` where `-icanon -echo` is expected; on the new one the case
  passes three runs in three on `geng-c`, and on `geng-c-gc` and
  `geng-c-gcc`. `sh -c` with no job control is why the row passed before.

### TU26.4 · Tested

- **42 tests in `tests/src/Test/Ui.geng`**, in the `terminal-ansi` suite
  with the 123 before them, 165 in all, which pass on node, the BEAM and
  native (`suites.py`'s `terminal-ansi`, `-beam` and `-native`):
  - drawing (7), focus and keys (8), widgets (13) and the mouse (4), on
    `TermUi.Runtime` with no terminal, reading the buffer's cells and
    styles;
  - the loop (10), on a fake `Device` that records what it is asked and
    plays a script of reads and resizes 20 ms apart, its writes fed to
    `vt` and its screen and cursor read back: inline below the row the
    terminal answers, the drain into one frame, a key per event against
    the last one's view, the alternate screen entered and left, Ctrl-C
    taken and not, Ctrl-Z, a resize, and mouse mode with the restore bytes.
- **36 mutations of `ui`**, of focus, the key chain, controlled values,
  the list, the input, the scroll, the click order, the wrapper, the
  border's title, Ctrl-C and Ctrl-Z, the drain, the restore bytes, the
  inline row and line, the mouse mode, the alternate screen, the relayout,
  `printed`, and the suspend's redraw. The first run left ten standing:
  - eight wanted a test that tells them apart (focus going to the first
    rather than the one before, the key chain outside in, a controlled
    focus or highlight moved by the runtime, typing at the end, the caret
    and a scroll left past a shortened value, the inline row ignored);
  - one, the wrapper's dropped spaces, was the bug in §TU26.3;
  - one, a resize drawn over the last frame, could not fail:
    `Render.render` already draws a frame of another size from nothing,
    so the loop's own check was taken out.

  Ten tests were added for them and for the CR paste, which is why the suite
  went from 155 to 165. The wrapper's mutation was turned round, putting the
  dropped spaces back, and one for the CR was added. All 36 are caught, 34
  by a failing test and two by a test that never ends (focus never given,
  Ctrl-C never taken).
- **`examples/inbox/pty.py`**: the inbox on a pseudo-terminal, in a tmux on
  a socket of its own, on each runner. The alternate screen and inline,
  each typing a search, Tab, Down, a delete through the popup and Enter,
  with the answer printed and the prompt back; Ctrl-C, with status 130 and
  the alternate screen left; Ctrl-Z, `fg`, and Escape read after it; a
  resize to 70 by 24; a paste with a new line in it, typed into the search
  as text; and a click on the third message, shown beside the list. 21 of
  21 pass, after the native suspend's fix.

### TU26.5 · What is left

- ~~**The input's selection**, and a scrollbar for `scroll`, which §TU25.5
  listed with the first widgets.~~ Built in §TU27.
- ~~**`onScroll`** for any node: the wheel reaches only lists and scrolls.~~
  Built in §TU27.
- **A random tree against `vt`**, §TU25.6's property test, and **the
  inbox replayed by the simulator** (`m4-simulation.md`).
- ~~**`pty.py` in a gate.** It needs tmux and the three builds; for now it is
  run by hand.~~ In `suites` since §TU31.
- **puritty's settings**, the second program (Q24).


## TU27 · The selection, the scrollbar and `onScroll`, built, 2026-12-24

The first three items in §TU26.5, in geng-language/terminal e0c083d. No
decision was needed: §TU25.5 had already named all three, and each takes
the shape its neighbours have.

### TU27.1 · What is built

- **An input's selection.**
  - Shift with Left, Right, Home or End moves the cursor and leaves the
    other end where the cursor was. What is between is drawn inverse.
  - Typing or a paste replaces the selection, and Backspace and Delete
    remove it. Left or Right without shift puts the cursor at the
    selection's start or end.
  - The runtime keeps the selection with the cursor, by id, together with
    the value it was made on. When the program gives another value, the
    selection is dropped, since it would select text the person never
    chose.
  - A selection is for replacing text. Pasting comes from the terminal,
    as a bracketed paste, and a program cannot read the clipboard itself:
    OSC 52's read is off, or asks, by default (§TU4.1). Copying the
    selection out, by OSC 52's set, which layer 1's writer has (§TU21) and
    most terminals take, is left for when a program asks for it.
- **`TermUi.scrollbar`**, a modifier like `keep`, for a `list` or a
  `scroll`.
  - While the content is taller than the room, the last column is a track
    of `│` with a `█` thumb as tall as the part shown, and as far down.
  - The content is laid out one column narrower then. For a scroll, its
    height is measured again at that width, since a paragraph can wrap to
    more rows.
  - The thumb touches an end only when the content is scrolled to it. A
    rounded position would put it at the top one row in, and the person
    could not tell there was more above.
- **`TermUi.onScroll`**: any node can be told the wheel, 1 for a notch
  down and -1 for one up. It is gathered with `onKey`, `onClick` and
  `focusable` when they wrap one another.

### TU27.2 · Found while building

Two bugs in §TU26's wheel, from the same cause: the wheel's targets were
recorded after a widget's children were drawn, and a layer recorded no
cover for them.
- **A list inside a scroll:** the wheel over the list scrolled the scroll
  around it, since the last target under the pointer wins and the scroll's
  was recorded after the list's. Now a widget's target is recorded before
  its children, as a click's is.
- **A popup over a scroll:** the wheel over the popup scrolled the scroll
  under it. A click was already stopped there by a cover the layer
  records; the wheel now gets a cover of its own.

### TU27.3 · Tested

- **12 tests more in `tests/src/Test/Ui.geng`**, 54 for `TermUi` and 177 in
  the `terminal-ansi` suite, which pass on node, the BEAM and native:
  - the selection: drawn, typed over, removed, pasted over, ended by Left
    and by Right, and dropped when the value changes; and Left after the
    program shortens the value;
  - the scrollbar: a list's thumb at the top, one row in, in the middle
    and at the bottom; a list that fits drawing none; a list's items laid
    out a column narrower; a scroll's wrapped paragraph laid out narrower;
  - the wheel: `onScroll` both ways with a list inside it taking the wheel
    first, a list inside a scroll, and a layer over a scroll.
- **54 mutations of `ui`**: §TU26.4's 36, two of them rewritten for the new
  cursor code, and 18 of the selection, the scrollbar, `onScroll` and the
  wheel's order and cover.
  - The first run left two standing. The cursor not clamped to a shortened
    value was hidden by the clamped other end, except when Left moves from
    it. The list's items at full width were hidden by the bar drawn over
    their last column, except for an item with something in that column.
  - A test was added for each, which is why there are 12 tests and not 10.
  - All 54 are caught, 52 by a failing test and two by a test that never
    ends, the same two as before.
- **`examples/inbox`** has scrollbars on its list and its message. `pty.py`
  gains a case on each runner: the thumb shown, `zzz` typed into the
  search, three Shift-Left and `lunch` typed over them. 24 of 24 pass. An
  inbox built with shift ignored fails that case and passes the other seven.

### TU27.4 · What is left

§TU26.5's other items: the random tree against `vt` (built in §TU28), the
inbox replayed by the simulator, `pty.py` in a gate, and puritty's settings.
And three that this work raised:
- ~~placing the cursor, or selecting, with the mouse in an input;~~
  surveyed in §TU29, built in §TU30;
- ~~a click or a drag on a scrollbar;~~ surveyed in §TU29, built in §TU30;
- copying a selection out by OSC 52.


## TU28 · Random views against `vt`, built, 2026-12-24

§TU25.6's property test, the first of §TU27.4's items, in
`tests/src/Test/UiTree.geng` (geng-language/terminal 017027e).

### TU28.1 · What it does

- **A case is seeded** (20261224). It is made of:
  - a size, from 1 by 1 to 40 by 10;
  - two views, three levels deep, of every node: text and paragraphs with
    wide and combining characters and new lines, rows and columns of each
    kind of part, blocks with and without a border and a title, a layer
    centered over another, backgrounds, `focusable`, `onClick` and
    `onScroll`, lists with and without a scrollbar and `keep`, scrolls
    with and without one, and inputs;
  - a script of up to 14 steps: Tab and Shift-Tab, the moving keys, Shift
    with them, Backspace, Delete and Enter, characters, pastes, clicks and
    wheel notches anywhere on the screen, and a swap to the other view.
- **The ids come from five**, so that a view may draw one twice, and the
  other view may draw an id again or not at all.
- **The script is run as the loop runs it.** Each event is handled
  against the frame drawn before it, an input's value is kept as the
  program's, the view is drawn again, and `Render.render` writes the new
  frame over the last into one `vt`.
- **After every step:**
  - the screen `vt` shows is the one layer 2's reference writer gives for
    the runtime's buffer, fed to a new `vt`, cell by cell and style by
    style;
  - the cursor is where the runtime put it, and hidden when it put none;
  - a second draw of the same view, with the runtime the first left,
    gives the same cells and cursor.
- **200 cases** take 2 s on node.

### TU28.2 · What the cases reach

Measured on 150 cases of the generator before its last widening:
- 1001 steps in all;
- a node focused after 557 of them, and the cursor shown after 196;
- 53 messages, and inputs edited in 26 cases;
- an id drawn twice in 10 cases.

The first view was blank in 49 of the 150. They are edge cases kept on
purpose: a 1 by 1 screen, a wide character with no room, a list with no
items. A size of 40 by 10 was added after this count, to make them fewer.

### TU28.3 · Tested

Five mutations aimed at it, all caught by it:
- the renderer not moving the cursor;
- the renderer not hiding the cursor;
- the renderer starting its moves from the top left rather than where the
  last frame left the cursor;
- a list's top creeping down a row on each draw;
- a scroll's top doing the same.

The first three are also caught by layer 2's own tests, and the last two
by §TU26's widget tests. The property is the first test that runs every
widget and every event together through the loop's own path. The suite
holds 178 on node, the BEAM and native.

### TU28.4 · What it found natively

Case 87 failed only natively, at its eighth step. The screen had the right
text and none of its blue background. A step built its record as
`next = { term = Vt.feed bytes run.term, ..., wrong = Nothing }`. That `let`
generalizes, and `Core.Pass.Mono` made two copies of it, each feeding the
frame into the term in place: a `{}` one for `next.term` and a
`Maybe String` one for `check c next`. The renderer and `vt` were right. It
was a compiler bug, and 0.1.0 has it too. `main` fixed it as Dgmk123
(`m3-sweep.md` §SW47) with `accept/generalized-let-written-in-place`, and
`0.1_fixes` carries the same fix for 0.1.1. This branch has it by the merge
of `main`, and the property passes natively with it.

## TU29 · The mouse in an input and on a scrollbar: survey, 2026-12-25

§TU27.4 left two things the mouse cannot do yet. A click on an input
focuses it, and the caret stays where it was; a drag selects nothing. A
click on a scrollbar focuses its list or scroll and does nothing else, and
the thumb cannot be dragged. This section reads how two frameworks do these
and proposes how `TermUi` would.

### TU29.1 · What TermUi has

- **One mouse mode.** `TermUi.Loop` sets 1000 and 1006
  (`Mode.MouseClicks`, `Mode.MouseSgr`), so the terminal reports presses
  and releases and no moves. A drag needs 1002 (`Mode.MouseDrags`), which
  also reports moves while a button is down. `Ansi.Event` already decodes
  them as `MouseMoved`.
- **A click is looked up in the frame drawn last.** `handleMouse` takes a
  left press, finds the last `Click` drawn under it, focuses its node and
  sends its message; a list's row selects or activates. Releases and moves
  are dropped. Nothing outlives one event.
- **An input** keeps `Caret { caret, anchor, value }` by id, and draws from
  `firstShown width chars caret`, the first character shown, so the
  column a click lands on depends on that frame's `start`.
- **A scrollbar** is drawn by `scrollbarOps`: a thumb `clamp 1 view (view²
  // content)` rows tall, placed so that it touches an end only at that
  end. A list's `top` is not kept on its own: each frame it is moved just
  far enough to show the highlight, so a list scrolls by moving its
  highlight, as its wheel does, one item a notch.

### TU29.2 · What two frameworks do, read from source

Shallow clones on 2026-12-25: Textual `f69e7d7`, brick `318e7fd`, as in
§TU25.1.

**Textual.**
- *Input* (`src/textual/widgets/_input.py:786-814`): a press puts the
  cursor at the character under it, counting cells and the input's
  horizontal scroll, and captures the mouse; each move while captured sets
  the selection from the press to the character under the pointer, even
  outside the input; a release, or the capture's loss, ends it. A
  Shift-press does not extend a selection.
- *Scrollbar* (`src/textual/scrollbar.py:127-142, 338-399`): the track
  above the thumb pages up and below it pages down, on the press; a press
  on the thumb captures the mouse, and each move scrolls to where the press
  was plus the distance moved times `content / view`. Its own clicks do not
  reach what is under it.

**brick.**
- *Editor* (`src/Brick/Widgets/Edit.hs:128`): a press moves the cursor to
  the place clicked. No drag, no selection.
- *Scrollbar* (`src/Brick/Types/Internal.hs:458-466`): a click reports
  which part was hit (the handles, the bar, the trough before or after) to
  the app, which decides. Nothing is dragged.

### TU29.3 · What is proposed

1. **Mode 1002 always.** The loop sets `MouseDrags` with `MouseClicks`.
   It adds moves only while a button is held, so a still or idle mouse
   costs nothing more.
2. **A grab.** The runtime keeps, beside focus, what a press started:
   `Grab = Selecting { id, anchor } | Thumb { id, row, top }`. While there is
   one, a move goes to it wherever the pointer is, as Textual's capture
   does, and a release ends it. A grab whose node is not in the frame is
   dropped. A press while one is held ends it first, since a terminal
   loses a release made outside its window.
3. **An input.** A left press puts the caret at the character under the
   pointer, by cells from that frame's `start`, past the end at the end, and
   the anchor with it; it grabs `Selecting`. A move sets the caret to the
   character under the pointer and keeps the anchor, so the selection runs
   from the press. Past the input's left or right edge the caret goes to
   the first or last character shown; it does not scroll the input.
4. **A scrollbar.** The scrollbar's column becomes a click of its own, over
   its node's. A press on the track above the thumb is Page Up, below it
   Page Down, as the keys do on that node; a press on the thumb grabs
   `Thumb` with the row and the `top` it was pressed at. A move sets
   `top` to that `top` plus the rows moved times `content / view`, rounded,
   clamped. For a scroll that is its offset. For a list, whose `top` follows
   its highlight, the highlight moves by as many rows as `top` does, so the
   list scrolls as far and the highlight stays on its row.
5. **Messages.** None are new. An input's `onInput` is not sent, since a
   selection does not change the value; a list's `onSelect`, if it has one,
   is sent as its keys send it.

### TU29.4 · How it would be tested

- Unit tests in `tests/`: a press at each column of an input with a
  scrolled `start`, a wide character, past the end; a drag right, left and
  out of the input; a release; a press while grabbed; track presses above
  and below; a thumb drag on a scroll and a list, to each end and past it;
  a grab whose node is gone.
- `Test.UiTree`'s random scripts gain presses, moves and releases.
- The inbox's pty test gains a drag across an input and a thumb drag.
- Mutations of the new code, as §TU27 did.

### TU29.5 · Questions

- **Q25.** A Shift-press extending a selection. Textual does not, and most
  terminals keep Shift with the mouse for their own selection. Proposed:
  no.
- **Q26.** A track press: a page (Textual), or a jump to the place
  pressed? Proposed: a page, as the keys do.
- **Q27.** A list's thumb drag moves its highlight with it (§TU29.3.4).
  The other way is for a list to keep its `top` apart from its highlight,
  as a scroll does, which changes how its keys and wheel behave too.
  Proposed: move the highlight.
- **Q28.** A double-click selecting a word, and a triple-click the whole
  value. Proposed: later; they need a click count and a time.

### TU29.6 · Decided

Gilbert, 2026-12-25: §TU29.3 as proposed, and Q25 to Q28 as proposed: no
Shift-press extending a selection, a track press is a page, a list's thumb
drag moves its highlight, and double- and triple-clicks wait (Dgmk125).

## TU30 · The mouse in an input and on a scrollbar, built, 2026-12-25

`geng-language/terminal`'s `ui`, as §TU29.3 and Dgmk125 decide.

### TU30.1 · What is built

- **`TermUi.Loop`** sets mode 1002 with 1000 and 1006, and the restore
  bytes reset all three.
- **`TermUi.Runtime`** keeps a `Grab` beside focus, `Selecting` or
  `Dragging`. A left press drops any grab first, then does what the click
  under it does; a move goes to the grab, read against the frame drawn
  last; a release drops it; a frame that does not draw the grab's id drops
  it.
- **A click has a `Part`** where it had an `item`: `Whole`, a list's
  `Row`, an input's `Chars` (its first column, its width and the first
  character shown) or a scrollbar's `Bar` (its first row and the content,
  view and top it was drawn with). A scrollbar's column is a click of its
  own, over its node's, so a press on it pages or grabs and still focuses
  the node.
- **An input**: `charAt` counts cells from the first character shown; a
  column left of the input is its first column, and one right of it its
  last.
- **A scrollbar**: `thumbOf` is the thumb's place, which `scrollbarOps`
  draws and a press reads; `pageTrack` is Page Up or Page Down on the node;
  a drag sets the top to the grabbed top plus the rows moved times
  `content / view`, rounded half away from zero; `listTo` moves a list's
  highlight as far as its top.
- **`TermUi.input`'s and `TermUi.scrollbar`'s documentation** say what the
  mouse does, and `Screen`'s `mouse` that it reports drags.

### TU30.2 · Found while building

- **An input's view followed its caret alone.** The first character shown
  was the smallest that left the caret in the width, worked out afresh each
  frame, so moving left from the end of a long value slid the text under a
  still caret, and a press near the left would have scrolled the text the
  pointer was on. The `Caret` widget now keeps the first character shown:
  it stays, unless the caret goes left of it or past the right edge, when
  it moves just far enough, and it never leaves room after the text's end,
  so Backspace at the end of a scrolled value brings the text before it in.
  Two tests hold the keys' side of it.
- **`pty.py` cannot see the mouse mode.** tmux's `send-keys -l` writes the
  bytes to the program whatever mode it set: an inbox built without mode
  1002 passes the drag cases. The mode is held by `Test.Ui`'s loop test on
  a fake device, which checks the bytes.

### TU30.3 · Tested

- **18 tests more in `tests/src/Test/Ui.geng`**, 196 in the
  `terminal-ansi` suite, which pass on node, the BEAM and native:
  - an input: a press at each end, in the middle and past the end; on each
    half of a wide character and after it; in a scrolled input, with its
    text staying put; Left and Right not moving the text until an edge;
    Backspace at the end of a scrolled value; a drag right, left and back;
    past both edges, of a short value, of a scrolled one and of one longer
    than the width; a release ending a drag; a press while one is held; a
    drag whose input a frame did not draw, though it comes back by `keep`;
    no message from a drag;
  - a scrollbar: a scroll's track below and above its thumb; a thumb drag
    one and two rows, past both ends and back; a drag that goes on off the
    bar and stops at a release; focus from a press on the bar; a list's
    thumb drag, its rows and its highlight, and dragged back; a list's
    track pages its highlight.
- **`Test.UiTree`**'s random scripts gain moves, some off the screen's
  edges, and releases. Its 200 cases pass on each target.
- **16 mutations of the new code.** The first run left one standing: the
  column not clamped at an input's right edge, hidden because every drag
  past it was over a value shown to its end. A test of a longer value was
  added, and all 16 are caught.
- **`examples/inbox/pty.py`** gains two cases on each runner: a press on
  the search's first character, a drag of two and Backspace, removing what
  was selected; and the list's thumb dragged five rows, which scrolls 26
  rows of 40 messages by 8 and moves the highlight to message 9, opened by
  Enter. 30 of 30 pass. An inbox whose runtime drops moves fails those two
  and passes the other eight.

### TU30.4 · What is left

§TU27.4's others: the inbox replayed by the simulator, ~~`pty.py` in a
gate~~ (§TU31), puritty's settings, and copying a selection out by OSC 52.
And Q28's double- and triple-clicks.

## TU31 · The inbox's pseudo-terminal test in a gate, 2026-12-25

§TU26.5 left `examples/inbox/pty.py` run by hand. It is now a suite.

- **`suites.py` gains a `pty` kind.** `terminal-inbox-pty` prebuilds the
  inbox into its work directory for node, natively and for the BEAM, as
  any suite's prebuilds are built (the native one under UBSan with
  `-Werror`, the node one held to an empty specializer report), then runs
  `pty.py` on that directory, capped at 4 GB, with `$TMUX` taken out of its
  environment. It counts the lines `NAME | ok` and `NAME | FAIL`, held to
  30 and 0. tmux is the system's, as `terminal-ansi`'s probe tests' is, and
  the suite fails, saying so, when there is none.
- **`pty.py` waits for what it checks.** Three cases read the screen after
  a fixed sleep. In the gate, beside two other suites, the BEAM's resize case
  failed: tmux reflows the old frame into 70 columns at once, so "every line
  at most 70 wide" held before the program had drawn, and "Search" was
  checked on the reflowed screen, where it had scrolled away. The sleep had
  hidden this when it was run alone, and the check would have passed on a
  program that never redrew. The case now waits for the new frame, a top
  border whole on one row with its corner inside 70; the paste case waits
  for the pasted text and the thumb's for message 9 at the top of the list;
  and the drag across the search waits for the selection, drawn inverse,
  before Backspace.
- **Tested.** Alone, the suite passes 30 of 30 in 118 s; the suites gate,
  58 suites, passes twice, the inbox's in 123 s in the first. With a
  runtime that drops moves, the suite fails, 24 passed and 6 failed: the
  two drags on each runner.

## TU32 · A BEAM program whose terminal hangs up, 2026-12-25

Found by §TU31's suite: a run whose drag cases failed left the BEAM inbox
running when `pty.py` stopped its tmux, and the inbox's directory then held an
`erl_crash.dump`, 2.5 MB, its slogan `Kernel pid terminated
(application_controller) ("{application_terminated,kernel,shutdown}")`.

**What it was.** A closed window or a dropped connection hangs the terminal
up: the program is sent `SIGHUP` and its terminal is gone. `Beam.Terminal`'s
handler, while raw, wrote the restore bytes and put the modes back, both
through OTP's `prim_tty`, before raising `SIGHUP` again at its default. On a
terminal that has hung up the write fails `prim_tty`'s writer, which stops
`kernel`, and the VM halts with a crash dump in the working directory and
status 1. Measured with an escript of a few lines, raw by
`shell:start_interactive({noshell, raw})`: `SIGHUP` at its default ends it by
the signal, and handled it gets `eof`, both with no dump; handled, with one
`io:put_chars` before the signal is raised again, it writes the dump. The
corpus row for `SIGHUP` sends the signal with the terminal still there, so it
never met this. Node's and the native runtime's inboxes, hung up the same
way, end by `SIGHUP` at once, three times in three; this was the BEAM's alone.

**The fix.** `restore_now` asks first whether the terminal is still there,
by `stty -F /proc/<pid>/fd/0 -g`, which fails on one that has hung up, and
writes nothing and leaves the modes when it is not. It is asked at every
ending, one `stty` more; where `/proc/<pid>/fd/0` is missing, as on macOS, the
terminal is taken to be there, as before.

**Tested.** `accept/beam-terminal` gains a row: the driver closes its side of
the terminal once the child is ready, and prints the status and whether a
crash dump was left. It reads `status 129, crash dump: no`; with the module
from before, `status 1, crash dump: yes`. The case passes three times in
three. The BEAM inbox, its tmux stopped ten times, left ten crash dumps before
and none after, and no program running either time. `Beam.Terminal`'s
documentation and the release notes say what a hangup does.


**Gates.** Every gate run on it passes, with the counts of the merge before
it, since the hangup is a row of one case that was already there: suites 58
of 58, run 11523 case-runs (9734 pass, 1727 skip, 62 diverges), optimize 978
(773 pass, 201 skip, 4 diverges), cache 279, core-golden 277, docs 64, embed
201 with 8 skipped, and beam, fmt and wire.

## TU33 · Copying an input's selection out: survey, 2026-12-25

§TU27 and §TU30 give an input a selection, by Shift and the arrows or by a
drag, and use it only to replace text. A person cannot copy it out. The
terminal's own selection, with Shift held while mouse reporting is on,
copies only what is shown, and an input shows only part of a long value.
This section reads what the pieces are and proposes a copy.

### TU33.1 · What there is

- **Layer 1 writes the set.** `Ansi.Osc.setClipboard` writes OSC 52 with
  `c` or `p` and the text in base64, and `Ansi.Osc.tmuxPassthrough` wraps a
  sequence in `DCS tmux ;` (§TU21). Nothing above layer 1 uses either.
- **The terminals.** §TU4.1: alacritty, ghostty and wezterm take the set,
  and so does puritty's `vt`; PuTTY was not found to. None sends anything
  back, so a program cannot tell whether a copy landed. Read again on
  2026-12-25 for size: alacritty's parser (`vte` 0.15.0 with `std`) and
  wezterm's (`vtparse`, with `std` or `alloc`) keep an OSC in a growing
  buffer; ghostty limits a write to 64 MiB by default
  (`clipboard-write-limit-bytes`, `src/config/Config.zig:2485`). An
  input's value is far below any of them.
- **tmux.** Measured on tmux 3.4, with a private socket and a pane that
  printed OSC 52 of `hello`. With `set-clipboard` at its default,
  `external`, tmux ignored it: no buffer, and it does not pass it on. With
  `on`, it made `buffer0: 5 bytes: "hello"`, and it sets the outer
  terminal's clipboard when that terminal's terminfo has `Ms`. The wrapped
  form reaches the outer terminal only with `allow-passthrough` on, which
  is off by default. So under a tmux with neither changed, no form of the
  set gets anywhere.
- **The keys.** An input takes no key with Ctrl, Alt or Super held
  (`Runtime.geng`'s `builtinKey`); such a key goes to the view's handlers
  and then to the loop, where Ctrl-C ends the program with status 130 and
  Ctrl-Z suspends it. Ctrl-Shift-C does not reach a program in most
  terminals, which keep it for their own copy.
- **No platform in `update`.** A program's commands are core's `Command`;
  only `TermUi.Loop` holds the `Device` that writes to the terminal. So a
  copy that the runtime makes needs no new command, and one that the
  program makes would.

### TU33.2 · How others do it

Shallow clones as in §TU29.2: Textual `f69e7d7`, brick `318e7fd`.

- **Textual.** `Input` binds Ctrl-X to cut, Ctrl-C (and Super-C) to copy
  and Ctrl-V to paste (`src/textual/widgets/_input.py:138-140`). Copy with
  nothing selected raises `SkipAction` (`:1121-1127`), so the key goes on
  to the app, where Ctrl-C no longer quits: it shows a notice naming the
  key that does, Ctrl-Q (`src/textual/app.py:456-463, 3990-4002`), since
  "users will reflexively hit ctrl+C to exit". `App.copy_to_clipboard`
  writes OSC 52 `c` ended by BEL and keeps the text for its own Ctrl-V
  (`app.py:1770-1786`), whose doc says it does not work in macOS's
  Terminal. Nothing is done for tmux.
- **brick** has no clipboard: nothing in `src/` writes OSC 52.

### TU33.3 · Proposed

1. **Ctrl-C copies a selection.** In a focused input with a selection,
   Ctrl-C copies the selected text, and the selection is dropped, so a
   second Ctrl-C ends the program as it does now. With nothing selected,
   Ctrl-C is unhandled as now. The loop keeps Ctrl-C; there is no Ctrl-Q.
2. **Ctrl-X cuts.** With a selection, it copies the text and removes it,
   sending `onInput` with the new value, as Backspace does. With nothing
   selected, it is unhandled.
3. **The system clipboard only.** The set names `c`. Primary, `p`, and
   copying when a drag ends, as X programs do, are left.
4. **tmux.** Under tmux the loop writes the set twice: plain, which tmux
   keeps as a buffer and passes on when `set-clipboard` is `on`, and
   wrapped, which reaches the outer terminal when `allow-passthrough` is
   on. Outside tmux it writes the plain set only, since a terminal reads
   the wrapped form's doubled ESC as the end of the `DCS` and what follows
   as escapes: alacritty's parser does (`vte` 0.15.0, `src/lib.rs:325-329`),
   and would set the clipboard a second time. Whether it is under tmux is the runner's to say: a
   `Device` field, `underTmux`, true when `TMUX` is set, which each runner
   reads from its platform's environment. The library documents that
   tmux's defaults take neither.
5. **How it is carried.** `Runtime.handle`'s answer gains `copied : Maybe
   String`, which the loop writes, so the program sees nothing new and
   `update` needs no platform. A program that wants to copy something else,
   a list's row, would need a command of `TermUi`'s; that is left until a
   program asks for it.

### TU33.4 · How it would be tested

- Unit tests in `tests/`: Ctrl-C and Ctrl-X with a selection made by keys
  and by a drag, with none, and with an empty value; the selection gone
  after; a wide character and a multi-byte one in what is copied; the
  bytes the loop writes, plain and under tmux, by the fake device.
- `Test.UiTree`'s random scripts gain Ctrl-C and Ctrl-X.
- The inbox's pty test: under its own tmux with `set-clipboard on`, a
  selection by Shift-Home and Ctrl-C leaves the text as a tmux buffer and
  the inbox running; a second Ctrl-C ends it; Ctrl-X removes the text.
- Mutations of the new code, as §TU30 did.

### TU33.5 · Questions

- **Q29.** Ctrl-C copying when there is a selection, and ending the program
  when there is not (§TU33.3.1), or a key that cannot end anything, such as
  Ctrl-Insert, which laptops often lack? Proposed: Ctrl-C, with the
  selection dropped after it.
- **Q30.** Ctrl-X cutting (§TU33.3.2). Proposed: yes.
- **Q31.** Under tmux, writing both forms (§TU33.3.4), or only the plain
  one and leaving tmux's settings to the person? Proposed: both.
- **Q32.** Copying the primary selection when a drag ends. Proposed: later,
  with double- and triple-clicks (Q28).

### TU33.6 · Decided

Gilbert, 2026-12-25: §TU33.3 as proposed, and Q29 to Q32 as proposed:
Ctrl-C copies a selection and drops it, and is unhandled without one;
Ctrl-X cuts; under tmux the loop writes the set plain and wrapped; copying
the primary selection when a drag ends waits, with Q28 (Dgmk126).

## TU34 · Copying an input's selection out, built, 2026-12-25

§TU33.3 as decided (Dgmk126).

### TU34.1 · What is built

- **`TermUi.Runtime`.** `Handled` gains `copied : Maybe String`. In a
  focused input with a selection, Ctrl-C answers the selected text as
  `copied` and puts the anchor on the cursor, so the selection is gone and
  the value is unchanged; Ctrl-X answers it too and takes it out, sending
  `onInput` as Backspace does. Ctrl with Alt or Super held is not a copy.
  With nothing selected both keys go on as before: to the view's handlers,
  then to the loop.
- **`TermUi.Loop`.** After a turn's messages, `copyOut` writes
  `Ansi.Osc.setClipboard SystemClipboard` of what was copied, and under
  tmux the same again in `Ansi.Osc.tmuxPassthrough`. The loop's own
  meaning for a key nothing took, Ctrl-C and Ctrl-Z, is `afterKey` now,
  unchanged.
- **`Device` gains `underTmux : Task Never Bool`**, asked at each copy.
  `TermUi.Node`, `TermUi.Os` and `TermUi.Beam` answer whether `TMUX` is set
  and not empty, from `getEnvironmentVariables`.
- **`TermUi.input`'s documentation** says what Ctrl-C and Ctrl-X do, that
  OSC 52 is not answered, and what tmux's defaults do with it.

### TU34.2 · Tested

- `Test.Ui` gains a suite of seven: Ctrl-C copies and drops the selection,
  and a second Ctrl-C is the loop's; typing after a copy replaces nothing;
  Ctrl-X cuts and sends `onInput`; with nothing selected, or an empty
  value, neither copies and both are unhandled; a selection made by a drag
  is copied, and a wide and a two-byte character whole; a selection longer
  than the input shows is copied whole; Ctrl-C with Alt or with Super held
  copies nothing. And two loop tests on the fake device: the bytes written
  are `ESC ] 52 ; c ; Yg== ESC \` outside tmux, and that followed by it
  wrapped, ESCs doubled, under tmux. 205 tests, from 196.
- `Test.UiTree`'s random scripts gain Ctrl-C and Ctrl-X.
- `pty.py` gains a copy and a cut on each runner, under tmux with
  `set-clipboard on`: Shift-Home and Ctrl-C leave `lunch` as tmux's buffer
  and the inbox running, and a second Ctrl-C ends it with status 130; Home,
  two Shift-Rights and Ctrl-X take `zz` out of the search and leave it as
  the buffer. 36 cases, from 30, all pass; with a loop that drops the copy,
  the six new ones fail and the rest pass.
- Eleven mutations, all caught: the selection kept after a copy; a copy,
  or a cut, with nothing selected; a cut that copies nothing; a cut that
  keeps the text; the selection's last character left out; Alt not
  checked (caught once the Alt and Super test was added); the loop dropping
  the copy; no tmux form; the tmux form outside tmux; the primary
  selection for the system clipboard.

### TU34.3 · What is left

Copying the primary selection when a drag ends, with double- and
triple-clicks (Q28, Q32); a copy that a program asks for, of something
other than an input's selection, when one is wanted.

## TU35 · The inbox replayed by the simulator: survey, 2026-12-25

§TU25.6's last test: the example run by the simulator (`m4-simulation.md`)
with recorded input, replayed. This section measures what that takes and
what it finds.

### TU35.1 · What there is

- **`geng make --simulate` builds the inbox's node program already**: every
  extern it reaches has a simulation. But `std/node`'s `Ext/Sim/Terminal.js`
  answers that there is no terminal, and `Ext/Sim/Node.js`'s stdin is empty
  and closed (§SM19), so the program prints "standard input and output must
  be a terminal" and ends. Nothing in the simulated world can type.
- **A `Simulation` can be given files and an environment**
  (`withFiles`, `withEnvironment`), not a terminal.
- **`TermUi.Loop.run` takes a `Device`**, a record of tasks. `Test.Ui`'s
  fake device is one, run on node's real scheduler. Under the simulator
  the same record is built from `Process.sleep` and `Source`, which `core`'s
  simulations cover, so the loop, the runtime and the inbox run on virtual
  time with every timer's lateness a choice.
- **The loop's timing is in its timers.** The decoder's waits, 50 ms after a
  lone ESC and 1000 ms inside a sequence (Dgmk120); `drain`'s `sleep 0`,
  which decides which reads are one frame; `awaitPosition`'s 50 ms for the
  cursor's row, 20 times, for an inline program. On node and pty.py these
  orders are whatever the machine gives; under the simulator they are the
  search's.

### TU35.2 · A prototype, measured

A node application in a scratch directory, with the inbox's module and a
`Device` whose `listen` spawns a process that sleeps and emits each
recorded read, whose `write` keeps what was written, and whose size is
80 by 24. Each simulation runs `Loop.run` on `Inbox.program` and checks the
answer: the subject opened starts with "lunch". `geng simulate`, `--late=2`:

| simulation | result |
|---|---|
| "lunch" typed, Tab, Down, d, y, Enter, 90 to 800 ms apart | passed: 836 runs within 2 departures, then 943 seeds, 30 s |
| the same inline, with the cursor's row answered at 5 ms | passed: 989 runs within 2 departures, then 1055 seeds, 30 s |
| every key 1 ms apart | passed: 601 runs within 1 departure, then 710 seeds, 20 s |
| Down's `ESC` and `[B` read 10 ms apart | passed: 817 runs within 2 departures, then 1036 seeds, 20 s |
| Down's `ESC` and `[B` read 49 ms apart | **failed** on run 13, one departure: answered Nothing |

The failure is the decoder's design, not a fault. The loop's 50 ms wait
for the lone ESC began when the ESC was read; the `[B` was due 49 ms later
and the search made its sleep 2 ms late, so the wait ended first, the ESC
was Escape, and Escape closes the inbox. A terminal over a slow link does
the same, which is why Dgmk120 waits 1000 ms once a sequence has begun.
What the replay shows is that every other order tried, at these gaps,
gives the same answer, and that no run stalled.

**Recording.** util-linux's `script -m advanced -I in.log -T timing.log`
(2.39.3 here) keeps what is typed and when: the timing log has a line
`I <seconds since the last> <bytes>` for each read, and `COLUMNS` and
`LINES`; the input log has the bytes between a header line and a footer
line. Measured under a private tmux: `l u`, Down and two Ctrl-Ds came as
three reads, `lu` at 0.805 s, `ESC [ B` 0.307 s later and `^D ^D` 0.207 s
after it. A replay's script is that, converted.

### TU35.3 · Proposed

1. **Where the replay lives.** A simulation application in the terminal
   package, `examples/inbox/simulate`, beside `node`, `os` and `beam`: a
   scripted `Device` (`listen` from a script of reads with their delays,
   `write` kept, a size), the inbox's `Inbox.program`, and simulations that
   check the answer and the screen at the end, through puritty's `vt` as
   `Test.Ui` does. `TermUi.Node`'s own wiring, about 20 lines of tasks, is
   not run by it; `pty.py` runs it.
2. **Its scripts.** The prototype's five, the 49 ms split expected to answer
   Nothing (so a change to the waits shows) and one at 60 ms, and two
   recorded with `script` and converted: the flow `pty.py` types, and a
   paste.
3. **The converter.** `examples/inbox/simulate/record.py`: a timing log and
   an input log in, a Geng module out, `Recorded.<name> : { size, reads }`.
   The two recordings are kept as their logs and as the module, which the
   suite rebuilds and compares, so a hand edit is caught.
4. **In a gate.** `suites.py` gains a `simulate` kind: `geng simulate Main`
   with a budget of 10 s a simulation, counted as passed and failed from the
   report's lines.

Not proposed: a simulated terminal in `std/node`'s `Ext/Sim/Terminal.js`
and a `Simulation.withTerminal`, which would run the inbox's real `main`.
It touches `std/node` and the `simulation` package for 20 lines of wiring
that pty.py already runs.

### TU35.4 · How it would be tested

- The suite run against each of these, to see which it catches: the
  decoder's Short wait at 0; `drain` never batching; the inbox's Escape not
  closing; a recording's module edited by hand.
- `record.py` on the two logs gives the modules kept.

### TU35.5 · Questions

- **Q33.** The replay as a scripted `Device` in the terminal package
  (§TU35.3.1), or a simulated terminal in `std/node` with
  `Simulation.withTerminal`, which runs the real `main`? Proposed: the
  scripted `Device`.
- **Q34.** Recorded sessions by `script`, converted by `record.py` and kept
  beside the hand-written scripts (§TU35.3.3)? Proposed: yes.
- **Q35.** A `simulate` kind in `suites.py` (§TU35.3.4), or a check in
  `harness/simulation/check.sh`, which is the simulator's own? Proposed: the
  suite, since it holds the terminal package, as `terminal-inbox-pty` does.

### TU35.6 · Decided

Gilbert, 2026-12-25: §TU35.3 as proposed, and Q33 to Q35 as proposed: the
replay is a scripted `Device` in `examples/inbox/simulate`; recorded
sessions come from `script`, converted by `record.py` and kept with their
logs; and a `simulate` kind in `suites.py` holds it (Dgmk127).

## TU36 · The inbox replayed by the simulator, built, 2026-12-25

§TU35.3 as decided (Dgmk127), in `examples/inbox/simulate`.

### TU36.1 · What is built

- **`src/Main.geng`**, a node application whose `main` is
  `Simulation.run`. Its `Device` sends a script's reads, each after its
  milliseconds by `Process.sleep`, or at once when they are 0, as a
  terminal's burst is; keeps what is written; and has the script's size.
  `replay` runs `Loop.run` on `Inbox.program` and answers the inbox's
  answer, the screen as puritty's `vt` shows it when the program ended (for
  the alternate screen, before it was left), and the frames drawn, counted
  by their synchronized-output starts.
- **Nine simulations**: the `pty.py` flow typed, inline, and with every read
  1 ms after the last; Down's ESC and `[B` 40, 49 and 60 ms apart; three
  reads waiting together drawn as one frame; and the two recordings, the
  flow and a paste.
- **`record.py`** writes `src/Recorded.geng` from `recordings/`: the
  timing log's `I` lines and size, and the input log's bytes between its
  header and footer, checked to be as many as the timing log counts; a read
  that is not whole UTF-8 is refused. `--check` compares instead of writing.
- **The recordings** were made with `script -m advanced` around the node
  inbox in a private tmux, with `TZ=UTC` and the command and logs named
  relatively, so the logs hold no path or local time of the machine.
- **`suites.py`'s `simulate` kind** runs `record.py --check` and then
  `geng simulate Main --budget=90`, and counts the report's lines.
  `terminal-inbox-simulate` is held to 9 passing. `harness/README.md` says
  so, and its `pty` paragraph's count, 30 since §TU31, is now 36.

### TU36.2 · Changed from the proposal

- **The 49 ms split cannot be expected to answer Nothing.** The search finds
  both answers there (§TU35.2), so that simulation holds that the answer is
  one of the two, and one 40 ms apart, which is always Down, pins the wait
  from the other side with the 60 ms one.
- **A simulation of frames.** Breaking `drain`, so that reads waiting
  together are each a frame, changed no answer and no screen, and all eight
  of §TU35.3's simulations passed. The ninth counts the frames for three
  reads sent together.

### TU36.3 · Tested

- At 10 s each, alone: every simulation passed, from 227 runs within one
  departure and 259 seeds (the typed flow) to 588 runs within two and 685
  seeds (the recorded paste); the frames one, at 20 s, 866 runs within two
  and 1047 seeds. The suite passes in 150 s.
- Mutations, each run against the module: the decoder's short wait at 0
  fails the 40 ms split; at 100, the 60 ms one; Escape not closing the inbox
  fails the 60 ms split and the paste; a paste's CR kept fails the paste;
  `drain` never batching fails the frames simulation (and failed nothing
  before it was added). `Recorded.geng` edited by hand fails
  `record.py --check`.
- The suites gate passes 59 of 59 in 506 s, `terminal-inbox-simulate` in
  160 s of it.

### TU36.4 · What is left

The terminal list's last item is puritty's settings (Q24), which waits for
Gilbert. And from §TU33.3: the primary selection when a drag ends, with
double- and triple-clicks.

## TU37 · A documentation browser: survey, 2026-12-25

Gilbert, 2026-12-25: the second sample program for `TermUi` is a browser for
the documentation `geng doc` shows; puritty's settings (Q24's "later") and a
viewer for `geng simulate`'s traces are not to be built.

### TU37.1 · What there is

- **`geng doc --json`** answers everything a browser shows (`geng-doc.md`
  §DC15, §DC16): with no name, the index of every package and module the
  project reaches; a module, with its comment, unions, aliases, values,
  operators, instances and targets; one name; and `--search=WORD`. Measured
  here, warm, outside a project: the index in 0.60 s (26,479 bytes), `Array`
  in 0.56 s (34,468), `Array.map` in 0.56 s (542), `--search=map` in 0.57 s
  (11,154). Each lookup is a run of the front end and the backend, so a page
  costs about half a second, the first time.
- **The comments are markdown.** Read from the standard library's 20
  `docs.json` (`.harness-work/docs/standard`, 1.18 MB in all), 128 modules
  and 2,464 comments, 759,941 characters, the longest 11,499:

  | in the comments | count |
  |---|---|
  | indented code blocks | 1,461 |
  | fenced code lines | 26 |
  | headings | 418 |
  | bullets, numbered items | 372, 8 |
  | inline code | 5,791 |
  | links | 1,196: about 866 to a name in the same module (`#slice`), about 300 to another module (`FileSystem.Path#Path`), 35 to the web |
  | bold, italic | 209, 39 |
  | `@docs` lines | 725 |
  | tables | 1 |
  | characters past ASCII, of them wide | 498, 28 |

- **What `TermUi` has for it:** `paragraph` of styled spans, wrapped;
  `scroll`, with a scrollbar; `input` for the search; `list`; `block`. Layer
  2's buffer already keeps an OSC 8 link per cell (`TermUi.Screen.Buffer`'s
  `Link`).
- **What it lacks:**
  - a span cannot carry a link, so OSC 8 cannot be reached from a view, and
    a span cannot be clicked: `onClick` is a node's;
  - no hanging indent, for a bullet's wrapped lines;
  - nothing that keeps a code block's lines unwrapped and clips them;
  - no way to move focus between the links inside a paragraph.
- **Running `geng` from the program:** node's `ChildProcess` and
  `Os.Process.run` can; nothing was found in `Beam` that runs a program.

### TU37.2 · How it could look

The index, and a search typed into it:

    ┌ Geng documentation ─────────────────────────────── 20 packages ┐
    │ Search: par▏                                                   │
    ├────────────────────────────────────────────────────────────────┤
    │▌String.Parser          core     Parse strings into values      │
    │ String.Parser.Advanced core     Parsers that say where and why │
    │ Argparse.Parser        argparse Command-line arguments, parsed │
    │ Url.Parser             url      Turn URLs into data            │
    └────────────────────────────────────────────────────────────────┘
     Enter open   Tab list   Esc quit

A module, scrolled to a value, with its links shown underlined and the one
under focus inverse:

    ┌ Array · core 0.1.0 · js beam native ──────────── ◀ Index ──────┐
    │ slice : Int -> Int -> Array a -> Array a                      █│
    │                                                               │ │
    │ Get a sub-section of an array: (slice start end array). The   │ │
    │ start is a zero-based index where we will start our slice.    │ │
    │ The end is a zero-based index that indicates the end of the   │ │
    │ slice. The slice extracts up to but not including end.        │ │
    │                                                               │ │
    │     slice 0 3 [ 0, 1, 2, 3, 4 ] == [ 0, 1, 2 ]                │ │
    │                                                               │ │
    │   - a negative index counts from the end, as `dropLast` does  │ │
    │     with its count                                            │ │
    │                                                               │ │
    │ See also [takeFirst] and [dropFirst].                         │ │
    └────────────────────────────────────────────────────────────────┘
     Tab next link   Enter follow   Backspace back   / search   q quit

(The index's summaries and the comment shown for `slice` are invented for
the picture; the layout is the point.)

### TU37.3 · Proposed

1. **Where it lives.** `examples/docs` in the terminal package, beside the
   inbox: a sample program, as the inbox is. A `geng doc --browse` in the
   compiler is a later question, once 0.2.0 carries `TermUi`.
2. **Its data.** It runs `geng doc --json` for each page, in the directory
   it was started in, so it shows what that project reaches, and keeps each
   page it has read. While a lookup runs, the page says so.
3. **Its pages:** the index, filtered as the search is typed; a module,
   its comment and then each entry in `@docs` order; Enter on a link goes
   there, to the entry in the same module or another module's page, and a
   web link is written as OSC 8, for the terminal to open; Backspace goes
   back.
4. **Markdown**, the subset §TU37.1 counts: paragraphs, headings, bullets
   and numbered items with hanging indents, indented and fenced code
   unwrapped and clipped, inline code, bold, italic and links. The one table
   is shown as its text.
5. **What `TermUi` gains**, each with tests as the earlier widgets have:
   - a span with a link: a message for Enter and a click, and an OSC 8
     address, written by layer 2;
   - Tab and Shift-Tab moving among a paragraph's links, as among
     focusable nodes;
   - `paragraph`'s hanging indent;
   - a block of lines that is clipped, not wrapped.
6. **Runners:** node and os, which can run `geng`. The BEAM when it can run
   a program.

### TU37.4 · How it would be tested

- The markdown reader against the standard library's comments: every one
  read, and its words, in order, are the comment's, so nothing is lost.
- `Test.Ui` cases for each widget change, and mutations.
- A `pty.py` for the browser: the index, a search, a module, a link
  followed, back, and a web link's OSC 8 bytes in `capture-pane -e`.
- A simulation as the inbox's (§TU36), with `geng doc` as a stand-in
  (`Simulation.program`) answering recorded JSON.

### TU37.5 · Questions

- **Q36.** `examples/docs` in the terminal package (§TU37.3.1), or straight
  into the compiler as `geng doc --browse`? Proposed: the example first.
- **Q37.** Run `geng doc --json` per page (§TU37.3.2), about half a second
  each the first time, and always what the project reaches; or read
  `docs.json` files, which only the standard library has ready? Proposed:
  `geng doc --json`.
- **Q38.** Links as spans `TermUi` knows (§TU37.3.5), or links drawn by the
  program as their own focusable nodes, one row each, with no change to
  `TermUi`? Proposed: spans, since text with links in it is what a
  terminal program usually wants, and the second cannot put a link inside a
  sentence.
- **Q39.** node and os only (§TU37.3.6)? Proposed: yes.

### TU37.6 · Decided

**Dgmk128** (Gilbert, 2026-12-25). The browser goes straight into the
compiler, as `geng doc --browse [NAME]`, not as an example; `geng doc`
without the flag is unchanged, since tools and agents read what it prints.
Q37 to Q39 as proposed, and Q37's premise is spent by the move: in the front
end, `geng doc`'s one lookup (`withLookup`) already reads every reachable
package's documentation, so the browser reads it once when it starts and
moves between pages with no further run. The terminal packages are folded
into the tree as standard packages, as argparse was (`releasing.md`
§RL22.22, Dgmk97), which ends Dgmk115's "hosted until it settles" for them,
so that the compiler and a release build from the tree alone. The work is on
the terminal branch, which has what `TermUi` needs, and reaches `main` with
it.

## TU38 · The terminal packages folded into the standard library, 2026-12-25

Dgmk128's fold, done as argparse's was (`releasing.md` §RL22.22), on the
terminal branch.

- **`git subtree add`** of the terminal repository's `main` at 6dba354,
  unsquashed, as `std/termui-fold` (258fb3d41), then moved: `ansi/` to
  `std/ansi`, `screen/` to `std/termui-screen`, `ui/` to `std/termui`,
  `ui-node/`, `ui-os/` and `ui-beam/` to `std/termui-node`, `std/termui-os`
  and `std/termui-beam`, and `tests/`, `examples/`, `README.md` and
  `LICENSE` under `std/termui`. Each package has the license beside its
  manifest, as argparse's runners do.
- **The manifests** take the standard names, which Gilbert chose
  (2026-12-25): `ansi`, `termui-screen`, `termui`, `termui-node`,
  `termui-os` and `termui-beam`, and list no standard package. The tests' and
  the inbox's manifests list only puritty's `vt`, by a path one level
  shorter than before; their locks are written again and name only that.
  The four bench programs in `bench/terminal-layer2` and `terminal-layer4`
  drop their paths into `vendor/`.
- **`ansi` is documented as a standard package must be.** Six of its eight
  modules (`Cursor`, `Edit`, `Mode`, `Osc`, `Probe`, `Style`) had no
  `@docs` lines, which `geng generate docs` refuses; each now has one,
  listing what it exposes in the order it exposes it. The other five
  packages needed nothing.
- **`std/termui/src/TermUi/Runtime.geng`** is formatted: §TU34 put
  `unhandled` and `copied` on one line in ten records, which `fmt`, now
  that it reaches these sources, would not leave so.
- **The harness:** `suites.py`'s three terminal suites build from
  `std/termui`; `docs.py` has the six in `STANDARD`, the four any node
  program can use in `NODE_STANDARD`, and the three runners in `RUNTIME`;
  `fmt.py` checks the six packages' sources. `vendor-pins.tsv` loses the
  terminal row; the checkout stays in `vendor/` until terminal reaches
  `main`, since both worktrees share `vendor/`, and its four commits since
  its last push are in the fold.
- **Recorded output that moves:** `corpus/reject/bare-name-not-standard`'s
  list of standard packages gains the six; `corpus/doc`'s `index` lists the
  four whose runtime a node project has (`ansi`, `termui`, `termui-node`,
  `termui-screen`), 226 lines. `Help.Standard`, which the build makes from
  the manifests, lists the six.
- **Documents:** `CLAUDE.md`'s paragraph on old paths names the new ones;
  the release notes list the packages; `std/termui/README.md` speaks for
  the six from its new place.

## TU39 · Docs.Markdown read once, written as HTML or drawn, 2026-12-25

The first of §TU37's pieces for the reader: `compiler/src/Docs/Markdown.geng`
read markdown straight into HTML, so the terminal could not draw what it read
without a second reader. It now has two halves.

- **`parse : String -> Array Block`** and **`parseInline`**, the same reading
  as before, into `Block` (`Paragraph`, `Heading`, `Code`, `Quote`, `List`,
  `Table`) and `Inline` (`Text`, `LineBreak`, `CodeSpan`, `Link`, `Url`,
  `Emphasis`, `Strong`). References are resolved as it reads; a heading
  keeps its text as written, for its anchor; a tight list's item keeps its
  first paragraph apart as `lead`, since HTML writes it without `<p>`;
  adjacent text is one `Text`.
- **`toHtml` and `inlineToHtml`** write the tree. What was the reader's
  business and is the page's stays on this side: a heading one level down,
  its anchor, `Options.link` on an address, `Options.codeLink` on a code
  span, and no code link inside a link's text.
- **Measured:** the site the docs gate builds, 216 pages over the standard
  packages, is byte for byte the same before and after (`diff -r`). A
  mutation, code spans linked inside a link's text, changes 91 of them, so
  the comparison sees what it should.

## TU40 · `geng doc --browse`, and what `TermUi` gained for it, 2026-12-26

The rest of §TU37.3, built together and gated once: the four `TermUi`
changes of §TU37.3.5, a fifth the pages needed, and the browser, in the
compiler as Dgmk128 put it.

### TU40.1 · `TermUi`

- **Links in a paragraph.** `TermUi.link id { url, onActivate } style text`
  is a span (`Span msg` now carries `link : Maybe (Link msg)`). Each link
  of a paragraph is a focusable of its own, in reading order among the
  view's others, so Tab and Shift-Tab move through them; the one with focus
  is drawn inverse; Enter and a click send `onActivate`; its cells carry
  the address and the id to layer 2, which writes OSC 8 with `id=`, so a
  link wrapped over two rows is one link to the terminal. A link id is
  claimed once per paragraph: the pieces of a wrapped link share it, and
  a click lands only on the cells a scroll shows.
- **`hanging n`** indents a paragraph's rows after its first by `n`, for a
  bullet's text under its words, never more than the row less one.
- **`lines`** is spans never wrapped: each `\n` a row, cut at the room's
  edge, for code.
- **`fit`** (new, not in §TU37.3.5) is a column part as tall as its node at
  the column's width. `TermUi.Screen.Layout`'s constraints are all sized
  from the room, so a page of paragraphs of different heights in a
  `scroll` had no way to say so; `heightFor`, which measures a scroll's
  content, already summed such parts. In a `row`, where nothing measures a
  node's width, `fit` is `fill 1`, and the documentation says so. The part
  type is now an alias, `TermUi.Part msg`.
- **Focus moves the scroll.** A node that takes focus, by Tab, by the view's
  controlled `focus`, or by a link followed, is shown: a node above the view
  goes to its top, one just below it moves the scroll as little as it must,
  and any other goes to the top. The runtime keeps which node it last
  showed, so a scroll moved by the wheel or the keys afterwards is left
  where it is. Drawing is now two passes when it has to be: one with the
  focus as it was, and one more when the focus or a scroll moved. Keys a
  link does not take go on to the scroll around it, so arrows and Page Down
  still scroll a page whose focus is a link.

### TU40.2 · The browser

- **`geng doc --browse [NAME]`** (`compiler/src/Terminal/DocBrowse.geng`)
  runs `withLookup`'s one lookup, then the program on `termui-node`. With no
  terminal on standard input and output, it says so and exits 1.
  `Terminal.Doc.readPackages` is the decoder `geng doc` already had, now
  exposed; `moduleSections` is a module's comment cut at its `@docs` lines
  into prose and entries, which `geng doc`'s own text is now written from,
  so the two cannot order a module differently.
- **The index** is every module the project reaches, with its package, and a
  search narrowed as it is typed: a module named exactly first, then by
  prefix, then containing it, then by package. Enter opens the selected
  one; Escape clears the search, then ends the program.
- **A module's page** is its targets, its comment, and each entry in `@docs`
  order with its signature (focusable, each line wrapped with its later rows
  four columns in from its own indent) and its comment under it; entries
  not in `@docs` come last, as `geng doc` lists them. Markdown is drawn from
  `Docs.Markdown.parse` (§TU39): paragraphs wrapped, bullets and numbered
  items hanging, code as `lines` indented four, quotes behind a bar, a
  table's rows as text, bold and italic as styles.
- **Links:** a Markdown link to a module, `#name`, or `Module#name`; a code
  span naming a module, an entry of this module, or `Module.entry`. Enter
  goes there, focused on the entry. A web link is OSC 8, and Enter on it
  says that the terminal opens it. A link to something not reached is plain
  text. Backspace goes back to the page and focus it left; `/` goes to the
  index; `q` quits. In the index, a click selects a module and a click on
  the selected one opens it, as `TermUi.list` does.
- **The lookup copies no input.** The front end copies its standard input
  to the backend it runs, for a command that asks; `talkWith` says that a
  copy which outlives the run leaves the input locked. The lookup's did, and
  took the first key the browser was sent, so the program stopped at it with
  "main cannot complete": five of `pty.py`'s six cases on a terminal failed so,
  and node's stdin was paused with the browser's reader never given it. The
  lookup asks nothing, so it now runs by
  `inputlessBackendIn`, which copies none; `geng doc` without `--browse` is
  unchanged.
- **No simulation**, though §TU37.4 planned one: that was for a lookup per
  page, and Dgmk128 read it once before the program starts, so the program
  is a pure model over the lookup and has no I/O to simulate.

### TU40.3 · Tests, measured

- `std/termui/tests`: 229, from 205, `Test.Ui`'s "links, hanging rows and
  lines" and `fit` cases and `UiTree`'s generated paragraphs with links and
  hanging rows and `Lines`. Mutations of the new code: of 22, five were
  missed at first. One was a branch of the reveal that gave what the
  default gives (a node just above the view went to the top either way), and
  it is gone; for the other four (a click on link cells a scroll hides,
  focus just below the view scrolled to the top, the shown node not kept, a
  piece of a link merged into the next link's) a case was added or made
  sharp, and with three of `fit` all 24 are caught.
- `compiler/browse-tests`, a new suite `browse`: 25 cases
  over a lookup the tests write, run against `TermUi`'s runtime as `Test.Ui`
  runs views. Of 19 mutations of the browser, 12 were caught at first; the
  seven missed asked for the cases on the search's ranks, a quote, the
  entries not in `@docs`, a type's cases at their indent, code's cut, and
  the focus the model asks for after Back (the runtime came back to the
  same link by itself, so that one is held on the model). All 19 are caught
  now; two of them, a table's rows and an entry's notes dropped, only by
  `browse/words` (4 and 109 modules).
- `compiler/browse-tests/pty.py`, a new suite `browse-pty`: the front end in
  a tmux on its own socket, outside a project, so on the standard library:
  the index and Escape; a search, Enter, a web link's notice and its OSC 8
  bytes in the pane's output; a code span followed and back twice;
  `Array.map` opened at its entry; a click on a module; Ctrl-C's 130; and
  no terminal's exit 1. 7 passing.
- `docs.py`'s new `browse/words` draws each standard module's page with
  room for all of it and holds every word of its comments, signatures and
  notes to be on the screen in order. Measured here: 146 modules and
  153,525 words in about 3 s. Its first run named 43 modules. Most were the
  check's own (a reference link's label, and a code span or a link with
  letters after it, counted apart); ten were signatures cut at the room's
  edge, a long record's last fields among them, which is why signatures now
  wrap; and one was `std/core`'s `Random`, whose comment had lost three
  opening backticks (`` a\nLeaf` containing ``), so that a code span ran
  from `Leaf`'s to `Node`'s and the site showed it so too: fixed in the
  source.
- A quote's bar is on its first row only: `TermUi` has no node that fills
  the height of its room, nor a border on one side. Quotes are rare in the
  standard library (§TU37.1); a later `TermUi` piece if they are not.

## TU41 · The browser's keys and a platform filter, 2026-12-26

**Dgmk129** (Gilbert, 2026-12-26), after trying §TU40's browser: `j` and
`k` move as in vi; the search is entered by `/`; a page has a quick way
back to the index; and the index can be narrowed to the modules of a
platform.

### TU41.1 · `TermUi`: a screen's `keyAlias`

A list's highlight and a scroll's offset are the runtime's to move, by its
own keys (§TU26), so a program could not make `j` scroll a page: its `onKey`
is asked only after the scroll has declined the key. `Screen` gains
`keyAlias : KeyEvent -> KeyEvent`, the key a key stands for, asked before
anything takes it, so that the focused node, the scroll around it, the
handlers and the screen's `onKey` all see what it gives. Two exceptions:
an `input` with focus gets each key as it came, so that it types `j`; and a
key nothing takes is answered unhandled as it came, so the loop's Ctrl-C
and Ctrl-Z are never an alias's. The default answers each key itself. It
is general on purpose: vi's keys are this program's choice, not `TermUi`'s,
and another program may want emacs's.

### TU41.2 · The browser

- **vi's keys.** `j` and `k` are Down and Up, `g` is Home and `G` End,
  through `keyAlias`: in the index they move the highlight, on a page they
  scroll it, also when a link has focus. A shifted `j` or `k` is left
  alone. `Ansi.Decode` reads a capital letter as its key with shift, so `G`
  is matched as `g` with shift and no other way.
- **The index opens on its list**, not its search. `/` goes to the search,
  where every key types, `/` and `j` among them, Up and Down still move the
  highlight, and Enter opens it. Escape there goes back to the list and
  keeps what was typed; Escape in the list clears the search, then ends the
  program; `q` in the list ends it too.
- **Back to the index.** On a page, `i` goes to the index's list and `/` to
  its search, each kept in the history, so Backspace comes back to the page.
  Backspace in the index's list goes back too.
- **A platform.** `p` steps the index through beam, js, native, wasm and
  all of them again, as does a click on the `p platform: …` label beside the
  search; the title then says how many modules of all build for it, as
  `beam: N of M modules`. A module is listed under a platform when its
  targets, the ones its page's first line names, include it; one whose
  targets are not known is listed only under all of them. A platform and a search narrow together, and
  a step puts the highlight on the first module again.
- The footer's help names the keys for where focus is.

### TU41.3 · Tests, measured

- `std/termui/tests`: 233, from 229: `j` standing for Down moves a list and
  scrolls a scroll as Down does; the screen's `onKey` sees the aliased key;
  an input with focus types `j`; and a key nothing takes is unhandled as it
  came.
- `compiler/browse-tests`: 32, from 25. The fixture's modules now have
  targets (Alpha js, Beta beam and js, Gamma.Long native, Phase none known).
  Six cases that typed straight into the search press `/` first; the new
  ones hold the keys above, the steps of `p` with what each lists, the
  title and label, a platform with a search, the click on the label, and
  Down in the search.
- `pty.py`: 8, from 7. The search case presses `/` first, and a new case
  on the real terminal opens `Array`, scrolls it by `j` and back by `k`,
  goes to the index by `i`, steps to beam by `p` and reads the title's
  count, searches by `/`, and leaves by three Escapes: out of the search,
  the search cleared, the end.
- Of 29 mutations of the new code, 26 were caught at first. One was the
  `Character 'G'` branch of the alias, which the decoder never gives: it is
  gone. For the others, a shifted `j` taken as Down and a step that left the
  highlight where it was, a case was made sharp; all 28 are caught.

## TU42 · Tab on a page, an outline of its entries, Escape in a search, 2026-12-26

**Dgmk130** (Gilbert, 2026-12-26), after trying §TU41 on `Civil.Date`'s
page: "Tab next link" did not always seem to scroll to the next link;
Ctrl-F and Ctrl-B page down and up as in vim; a page has a popup of every
entry it documents, to scan them in one place and go to one; and a single
Escape in the index's search cancels it, whatever has been typed.

### TU42.1 · What Tab did, measured

On `Civil.Date` in a 100 by 30 tmux, the focused id put in the footer for
the run: of the first 24 Tabs, 16 went to an entry, not a link, and one to
the page's scroll. Each entry's signature was focusable, so that a link to
an entry could be followed to it, and nothing drew it as focused, so a Tab
to an entry on the screen changed nothing a reader could see. An entry just
below the view moved the scroll as little as it must (§TU40.1): its
signature came onto the last row, its comment still below, so each such Tab
crept the page a few rows down. Links were drawn inverse and shown every
time; the scroll itself, last of all, was a stop that showed nothing. So
nothing was missed, but most Tabs looked like none.

### TU42.2 · `TermUi`

- **`TermUi.anchor id`**: a node focus can be sent to, by the view's `focus`
  or a click, that Tab and Shift-Tab pass over to the nodes before and
  after it. Focus that comes to one moves the scroll around it to put it at
  the top, as far as the scroll goes, as a page is read from a heading;
  a `focusable` still moves the scroll only when it is not all shown, and as
  little as it must. A handler now says whether its focusable is an anchor,
  and the runtime's focusable kind has `Anchor` beside `Plain`.
- **A scroll that holds a stop is not one.** Tab passes over a scroll with a
  node in it that Tab stops on, since its keys reach it through that node
  (§TU40.1); a scroll that holds none, or only anchors, is still a stop.

### TU42.3 · The browser

- **Entries are anchors**, and the one with focus has its signature drawn
  inverse. Tab on a page goes from link to link, as its footer says; a link
  followed to an entry, or a page opened at one, puts the entry at the top.
- **Ctrl-F and Ctrl-B** are Page Down and Page Up, by the screen's
  `keyAlias` (§TU41.1), on a page and in a list; an input keeps them.
- **The outline.** `o` on a page shows a popup over it, centered, of the
  page's entries in `@docs` order, then those not in `@docs`, each as its
  signature's first line, cut at the popup's edge. `j`, `k`, the arrows and
  the rest move its highlight; Enter or a second click goes to the entry,
  put at the top, and closes the popup, kept in the history so Backspace
  comes back; `/` goes to its search, which narrows the entries by name, and
  where Enter goes to the highlighted one. Escape cancels the search, then
  closes the popup; `o` closes it too, and `q` ends the program. While it is
  shown, focus stays in it, and a layer between it and the page takes every
  click on the page around it and closes it.
- **One Escape cancels a search**, in the index as in the outline: the
  search is cleared and the list has focus. In the index's list, Escape ends
  the program, or first clears a search left by Tab.

### TU42.4 · Tests, measured

- `std/termui/tests`: 239, from 233: Tab and Shift-Tab pass over an anchor;
  focus the view puts on one goes on by Tab to the node after it and by
  Shift-Tab to the one before; a click gives it focus; one just below the
  view goes to the top where a `focusable` comes onto the last row; one
  shown below the top goes to the top where a `focusable` stays; and Tab
  passes over a scroll holding a stop, but not one holding none or only an
  anchor.
- `compiler/browse-tests`: 41, from 32: Tab passes over entries; the entry
  with focus is drawn inverse; Ctrl-F and Ctrl-B on a page and in the index;
  the outline's entries and order, Enter to an entry at the top and
  Backspace back, its search with Enter, Down and Escape, Escape, `o` and
  `q`, Tab staying in it and a click around it. Three cases were changed: two
  Tabbed through entries, and one held that Escape kept the search.
- `pty.py`: 10, from 8: twelve Tabs on `Civil.Date`, each leaving a link
  drawn inverse on the screen, which the browser before failed at its fifth;
  and the outline searched to `addDays` and gone to, Backspace, Escape, and
  Ctrl-F and Ctrl-B.
- Of 25 mutations of the new code, all are caught. One branch found dead
  before the run, the popup's answer to a link followed while it is shown,
  which the click layer makes unreachable, is gone.

### TU42.5 · What is not done

- **Backspace gives back a page's focus, not where its scroll was.** The
  history keeps a page and its focus; a scroll's offset is the runtime's,
  which a program can neither read nor set. A page left with nothing
  focused comes back near, not at, where it was read. Keeping it asks for a
  scroll whose offset the program may give and is told of, as `list`'s
  `selected` and `onSelect` are, a `TermUi` piece of its own. Built in
  §TU43.

## TU43 · A scroll's position, kept as a place, 2026-12-26

**Dgmk131** (Gilbert, 2026-12-26): the position §TU42.5 asked for, built so
that it is still the same place after the screen's size changes between
reading it and giving it back.

### TU43.1 · Why not a row

A scroll kept its view's top as a row of its content, clamped to the
content each frame. A change of height leaves every row where it was, so
a row is still right. A change of width wraps every paragraph and
signature again, and the same row is then other text: a row read at 100
columns and given back at 60 lands in an earlier entry. That was also so
for a scroll the program never touches: a window made narrower moved a
page off the entry it showed.

### TU43.2 · `TermUi`

- **A place, not a row.** A scroll's widget keeps its top, the width its
  content was wrapped at, and its place: the last `anchor` (§TU42.2) at or
  above the top, or the content's start, the rows past it, the height of
  that anchor's part, up to the next anchor or the end, and the row. Each
  frame finds the place from where its own anchors were drawn. A key, the
  wheel or a drag moves the top and leaves the place to the next frame.
- **At another width** a scroll goes to its place as the content wraps
  now: its anchor's row, and the rows past it scaled to the part's new
  height, inside the part. With no anchors, the whole content is one part,
  so the row is scaled to the content's height. Resolving it lays the
  scroll's content out twice, only in that frame.
- **`TermUi.Position`**, opaque, and **`scrollAt id { at, onMove } child`**.
  `onMove` is told each place the scroll comes to. `at` moves the scroll
  there when it changes from the one given before and is `Just`, and the
  frame that does so moves nothing to show what has focus; a place whose
  anchor is gone goes to the row it was.
- **When `onMove` is told.** A frame's places are known only once it is
  drawn, and `draw` answers no messages. The loop could send them as events
  of their own, as it sends a frame's problems; tried so, a key already
  waiting was handled first, and the loop test of a Down and a `q` counted
  one move of two. So the runtime keeps them, and `handle` gives them ahead
  of the next event's own messages: a program knows where its scroll is
  before it acts on the key after, whatever is queued. The loop is
  unchanged.

### TU43.3 · The browser

The page is a `scrollAt`. The model keeps the last place it was told, and
each history entry the page's place with its focus. Back gives it back as
`at`; every other move to a page or an entry sets `at` to `Nothing`, so a
place given again later is a change. Backspace after a link followed or an
outline jump comes back to the rows the page showed, and a narrower or
wider terminal keeps the entry the page showed at its top.

### TU43.4 · Tests, measured

- `std/termui/tests`: 248, from 239, a suite "a scroll's position" and a
  loop test. A scroll keeps its place when its width changes, its rows past
  an anchor scaled (a top on `cccc dddd`, two rows into `b`'s part of three
  at 10 columns, is three into its five at 5, on `cccc`); a key and a narrower width read
  together before a frame keep the place the key came to; with no anchors
  the place is scaled to the content's height; `onMove` is told the place a
  scroll starts at and each it comes to, once; a place given goes to the
  same text at 10 and at 5 columns, keys move on from it while it stays the
  same, the frame that goes to it leaves focus's reveal out, and one whose
  anchor is gone goes to its row; and on a fake device the loop gives a
  told scroll's two moves before the `q` after them.
- `compiler/browse-tests`: 44, from 41: Backspace after an outline jump and
  after a link followed, its link out of view, comes back to the rows the
  page showed; and a page opened after one was given back its place starts
  at its own top.
- `pty.py`: 11, from 10: the outline case comes back to the very screen it
  left, and `Civil.Date.addDays` opened at 100 columns and the window made
  60 wide keeps `addDays` at the top.
- Of 19 mutations of the new code that applied, 15 were caught at first.
  Of the four missed, a clamp inside a part could not bind, since the rows
  past an anchor are fewer than its part's, and is gone; `at` cleared both
  going to the index and opening a page hid each, and the index's is gone;
  and a key's move that left the place to the next frame asked for the key
  and the width read together, and for the widget to keep its anchors'
  rows, so that a key finds its place at once. The five run again after,
  with the page's `at` and `onMove` taken away, are caught.

## TU44 · The branch's gates before it goes into `main`, 2026-12-26

Every gate but `fmt-fuzz` (no syntax changed on the branch) was run on
`terminal` at 9254464a9 before merging it into `main`, which has nothing
the branch lacks. 18 of 20 passed. The two that failed had one cause.

- **`compiler/core-proved` was stale.** §TU40 restored three backticks in
  `std/core`'s `Random` comment, which changed `core`'s fingerprint, and the
  fingerprint was not recorded again. So every build checked `core`'s goals
  itself (§SW49). `refine`, which passed, recorded it again.
- **`scaling`**: one native build at 64,000 declarations timed out, in a run
  of 3258 s, against about 1200 s alone. With the fingerprint recorded again
  and the gate run alone, it passes in 1188 s with no failures.
- **`simulation`**: 63 of 74. Ten were its five backend recordings and the
  five front-end builds that replay them. The fingerprint staged every
  module, and each recording's `command` holds `core`'s sources, `Random`'s
  three backticks among them, and the manifest and `d.dat` follow from them.
  The eleventh was the bounded search of "each way a run ends", which ran out
  of its time before its 729 paths under the full sweep's load (665 runs,
  then seeds), and passes alone. The five recordings are made again with
  `backend/record.sh`. A BEAM recording's `.beam` files, escript and `.app`
  are now OTP 28's, the branch's pin since Dgmk117 (§TU16.7), and `main`'s
  once this merges (Gilbert, 2026-12-26). `check.sh` compares those by name.
