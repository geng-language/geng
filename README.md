# terminal

Geng packages for programs that run in a terminal. It is being built, and
nothing here is released yet.

It is to hold three of the four layers geng-lang's `docs/m4-terminal.md`
§TU8 describes, which share this repository while they change together
(Dgmk115):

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

- `ansi/`, the package `github.com/geng-language/terminal/ansi`, layer 1.
  It has the decoder: `Ansi.Decode` reads keys, text, the mouse, pastes and
  focus from what a terminal sends, into `Ansi.Event`s, in xterm's key
  encodings, `modifyOtherKeys` and kitty's protocol. And the writer:
  `Ansi.Style` (SGR, and the shortest change from one style to the next),
  `Ansi.Cursor`, `Ansi.Edit`, `Ansi.Mode` (DEC's private modes and the
  keyboard protocols) and `Ansi.Osc` (the title, links, the clipboard,
  notifications and the colours). And the probe: `Ansi.Probe` writes its
  queries and DA1 after them, reads the replies the decoder gives as
  `Reply` events, and answers each query `Yes`, `No` or `Unknown`.
- `screen/`, the package `github.com/geng-language/terminal/screen`, layer
  2: `TermUi.Screen.Buffer`, the cells a frame is drawn into, with the rules
  for wide characters; `TermUi.Screen.Render`, which writes one frame over
  the last in few bytes, on the alternate screen or inline; `Rect`; and
  `TermUi.Screen.Layout`, which splits a rectangle by constraints.
- `tests/`, its tests, which read back everything puritty's terminal core
  (`vt`) sends for a key, a mouse report and a paste, and feed it what the
  writer writes and read the screen, the modes and the rest back, and
  probe it, and tmux 3.4's recorded replies; and that check what the screen
  renders in `vt` against a slow reference writer. They reach `vt` by a
  path, `../../../../../puritty/vt`, so puritty has to be checked out beside
  geng-lang, as `scripts/pull.sh` there does.

Layer 4 is to be `ui/` (`TermUi`).

Layer 3, the terminal device itself (raw mode, its size, and putting it back however
the program ends) is in the platform packages: `Os.Terminal`, node's
`Terminal` and `Beam.Terminal`.

## License

BSD-3-Clause; see `LICENSE`.
