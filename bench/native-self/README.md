# The C backend compiling itself

`docs/m3-native.md` §NA14's macro half, read in §NA32.2. `src/Compile.geng` is
what `geng make` hands `packages/c-backend` for a native build: a stage
directory, linked, lowered and printed as C.

| directory | what |
|---|---|
| `src/` | `Compile`, shared by both drivers |
| `native/` | the driver as a native application, over `os` |
| `node/` | the same driver on node, through `FileSystem` |

`./run.py [--runs N]` builds the native driver's passed stage (77 files, the C
backend and everything it imports) and then the drivers, natively under clang
and gcc and for node, and runs each over that stage. The C they write has to be
the same bytes before any time is printed. `compile` is the time each driver
takes between reading the files and writing the C, by its own clock; `whole
run` is the wall time.

`SELF_IN` and `SELF_OUT` name the stage and the C file for a driver run by hand.
