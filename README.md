# terminal

Geng packages for programs that run in a terminal. It is being built, and
nothing here is released yet.

It will hold three layers, which share this repository while they change
together (geng-lang's `docs/m4-terminal.md` §TU8 and Dgmk115):

1. **The sequences.** What a program writes to a terminal, typed: styles,
   colours, modes, the cursor. What it reads back: keys, the mouse, pastes and
   the terminal's replies, decoded from bytes. And a probe that asks which of
   these the terminal has.
2. **The screen.** A buffer of cells, layout, and the difference between two
   frames written as the fewest bytes.
3. **The framework.** A program written as a model, an update and a view, as
   a browser program is, where the view is a tree the runtime lays out, draws,
   hit-tests and keeps focus in.

The terminal device itself (raw mode, its size, and putting it back however
the program ends) is in the platform packages: `Os.Terminal`, node's
`Terminal` and `Beam.Terminal`.

## License

BSD-3-Clause; see `LICENSE`.
