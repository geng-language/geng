# `geng fmt --check` natively

`docs/m3-os.md` §OS21, the last of `docs/m3-native.md` §NA14's macro half,
and a program of D525's memory survey. `src/Fmt.geng` is what the fork's
`Terminal.Format` does to each file: parse, render, parse again, compare the
two trees, render again and hold the renderings to a fixed point, then ask
whether the first rendering and a newline are the file's bytes. The formatting
is `gren-format-lib` over `compiler-common`'s parser, as in the front end.

| directory | what |
|---|---|
| `src/` | `Fmt`, shared by both drivers |
| `native/` | the driver as a native application over `os`: `Os.Directory.list` for the walk, `Os.File.readFile` for the files |
| `node/` | the same driver on node, through `FileSystem` |

`./run.py [--runs N] [DIRECTORY ...]` builds the native driver under clang and
gcc and the node driver, and runs each, with the front end's own `geng fmt
--check` beside them, over the directories (by default `core`'s and the
compiler's sources, the 1.3 MB `pre-m3-js.md` §JS7 timed). Each walks them as
`geng fmt` walks a directory and sorts what it found. What the three drivers
print has to be the same, and the front end has to list the same unformatted
files, before any time is printed. `format` is the time each driver takes
between reading the files and answering, by its own clock; `whole` is the wall
time; `user` and `RSS` are that run's CPU time and peak resident set.
