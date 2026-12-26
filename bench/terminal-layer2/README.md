# Layer 2 probes (`docs/m4-terminal.md` §TU23)

Two Geng programs against puritty's `vt`, which they reach by a path,
`~/prj/puritty/vt`. Build each from its directory with this tree's front end
and node:

    node ../../../compiler/app make Main --output=out && node out

(with `GENG_BIN` and `GENG_STD` set as `harness/run.py`'s `geng-hs` sets
them).

- `edges/` feeds a 10 × 4 `vt` each edge a screen renderer meets and prints
  `Vt.dump`:
  - the last column and its pending wrap;
  - the bottom-right cell, with autowrap on and off;
  - a wide character at the last column, and half of one overwritten;
  - ECH and EL under a background colour;
  - REP after a narrow character and after a wide one;
  - scroll regions with SU, SD and IL;
  - clusters with mode 2027 and without it;
  - a style left on across a CUP, and a tab.
- `widths/` makes 5,000 random strings of one to eight pieces, from the
  codepoints widths go wrong on. It compares how far `vt` moves the cursor
  with `Unicode.Width.codepoints` and with `Unicode.Width.string`.
- `bytes/` counts what `TermUi.Screen.Render.render` writes for the changes
  a TUI makes on an 80 × 24 screen: a whole frame, one cell, a status line,
  a list scrolled by a row (and what a scroll region would cost instead),
  an area given a background, and a list cleared. It reaches the screen
  package by `vendor/`.
