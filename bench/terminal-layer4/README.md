# Layer 4's measurements

What `docs/m4-terminal.md` §TU25 measured before `TermUi` was written. Not
gated: the numbers are recorded in §TU25.

- `frame-cost/` draws a list view into a `TermUi.Screen.Buffer` and renders
  it over the last frame, on 80 × 24 and 200 × 60, and prints the mean
  time a frame. `node/`, `os/` and `beam/` are its manifests, one for each
  backend, over the one `src/`.
- `drain/` checks that racing `Source.next` against `Process.sleep 0` takes
  every message already waiting, in order and once, on each backend.

Build one from its manifest's directory with `geng make Main
--output=<file>`. Native needs `GENG_CC`.
