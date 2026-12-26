# termui

Standard packages for programs that run in a terminal. They are being
built, and none is released yet.

They are three of the four layers geng-lang's `docs/m4-terminal.md` §TU8
describes. They began as the repository `geng-language/terminal`
(Dgmk115) and were folded into the standard library with its history
(§TU38, Dgmk128); this README and the tests and examples beside it are
`termui`'s, and speak for all six packages:

- **Layer 1, the sequences.** What a program writes to a terminal, typed: styles,
   colours, modes, the cursor. What it reads back: keys, the mouse, pastes and
   the terminal's replies, decoded from bytes. And a probe that asks which of
   these the terminal has.
- **Layer 2, the screen.** A buffer of cells, layout, and the difference between two
   frames written as the fewest bytes.
- **Layer 4, the framework.** A program written as a model, an update and a view, as
   a browser program is, where the view is a tree the runtime lays out, draws,
   hit-tests and keeps focus in.

## What is here

- `std/ansi`, the package `ansi`, layer 1.
  It has the decoder: `Ansi.Decode` reads keys, text, the mouse, pastes and
  focus from what a terminal sends, into `Ansi.Event`s, in xterm's key
  encodings, `modifyOtherKeys` and kitty's protocol. And the writer:
  `Ansi.Style` (SGR, and the shortest change from one style to the next),
  `Ansi.Cursor`, `Ansi.Edit`, `Ansi.Mode` (DEC's private modes and the
  keyboard protocols) and `Ansi.Osc` (the title, links, the clipboard,
  notifications and the colours). And the probe: `Ansi.Probe` writes its
  queries and DA1 after them, reads the replies the decoder gives as
  `Reply` events, and answers each query `Yes`, `No` or `Unknown`.
- `std/termui-screen`, the package `termui-screen`, layer
  2: `TermUi.Screen.Buffer`, the cells a frame is drawn into, with the rules
  for wide characters; `TermUi.Screen.Render`, which writes one frame over
  the last in few bytes, on the alternate screen or inline; `Rect`; and
  `TermUi.Screen.Layout`, which splits a rectangle by constraints.
- `std/termui`, the package `termui`, layer 4,
  pure: `TermUi`, the program (`init`, `update`, `view`, and `done`, which
  ends it with an answer) and the view's tree, text, rows and columns,
  blocks, layers, and the widgets that keep state by id, a list and a
  scroll, either with a scrollbar, and a one-line input with a selection;
  `TermUi.Runtime`, which draws a view, hit-tests clicks and the wheel,
  keeps focus and sends each key to the focused node and outwards;
  and `TermUi.Loop`, the loop over a terminal of any platform.
- `std/termui-node`, `std/termui-os` and `std/termui-beam`, its runners, `TermUi.Node`,
  `TermUi.Os` and `TermUi.Beam`, each an `element` that runs a program in
  the terminal of that platform. The permissions are `main`'s to make, and
  are given to `element`.
- `examples/inbox`, a small mail reader: a search input, a list, the
  message beside it and a popup that asks before a delete. `pty.py` runs
  it on each platform in a tmux of its own, which it starts on a socket
  beside the builds and stops. It is one
  program with a `main` for each platform, in `node/`, `os/` and `beam/`,
  drawn on the alternate screen, or inline with `--inline`; `simulate/`
  replays it under `geng simulate` on a scripted terminal.
- `tests/`, its tests, which read back everything puritty's terminal core
  (`vt`) sends for a key, a mouse report and a paste, and feed it what the
  writer writes and read the screen, the modes and the rest back, and
  probe it, and tmux 3.4's recorded replies; and that check what the screen
  renders in `vt` against a slow reference writer. They reach `vt` by a
  path, `../../../../puritty/vt`, so puritty has to be checked out beside
  geng-lang, as `scripts/pull.sh` there does. Layer 4's tests run the
  runtime without a terminal, and the loop on a fake device whose output is
  fed to `vt`.

Layer 3, the terminal device itself (raw mode, its size, and putting it back however
the program ends) is in the platform packages: `Os.Terminal`, node's
`Terminal` and `Beam.Terminal`.

## License

BSD-3-Clause; see `LICENSE`.
