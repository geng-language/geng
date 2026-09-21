# fdlibm in Geng: what the runtimes answer and what a port costs

The measurements behind **`docs/m2-fdlibm.md`**, the survey for `arithmetic.md`
A9's port: whether the runtimes Geng targets agree with fdlibm (§FD2), and what
one fdlibm routine costs written in Geng, on JavaScript and on the BEAM, against
the host's own and against the same routine written by hand (§FD3).

Nothing here is `core`'s code. `src/Fdlibm.geng` is `e_log.c` transcribed to be
compiled and timed, the way `bench/ryu` measures the compiled `core` itself and
not a transcription of it.

| file | what it is | section |
|---|---|---|
| `fetch.sh` | fdlibm 5.3's C from netlib into `fdlibm/`, not committed | §FD2 |
| `inputs.py` | 20,027 doubles and 20,729 pairs, seeded, as hex bit patterns, into `work/` | §FD2 |
| `fdlibm-driver.c`, `StrictMathDriver.java`, `host.js`, `host.escript` | each runtime over those inputs | §FD2 |
| `compare.py`, `runtimes.sh` | the table: C against `StrictMath`, V8 and Erlang against fdlibm | §FD2 |
| `src/Fdlibm.geng`, `src/Bench.geng` | the prototype, and a program linking it and `Math.logBase` | §FD3 |
| `export.sh`, `words.py` | lift the compiled `log` out of `Bench.js`; patch its words to a `DataView` | §FD3 |
| `handjs.js`, `handtyped.js` | `e_log.c` by hand in JavaScript, words by `DataView` and by typed arrays | §FD3 |
| `agree.js`, `cost.js`, `build.sh` | hold each `log` to `StrictMath`, then time them | §FD3 |
| `reduction.py` | 269,694 inputs aimed at `sin`'s argument reduction, which the sweep does not reach | §FD12 |
| `beam/` | the same for the BEAM: `Main`, `words.py`, `hand_log.erl`, `bench.escript`, `build.sh` | §FD3 |
| `branches.sh`, `branches-trace.c`, `choose.py` | per-input edge coverage of the C, a small input set per function taking every edge any input takes, and `gcov -b` over it, for `accept/float-fdlibm`'s inputs (D395) | §FD14 |
| `gen-case.py` | writes `corpus/accept/float-fdlibm` from the chosen inputs, with `StrictMath`'s answers | §FD14 |
| `powedges.py` | 596,330 pairs aimed at `pow`'s overflow, underflow, near-one and odd-integer edges | §FD13 |

Since D391 (§FD10), both `build.sh` scripts also hold `core`'s own `log` and
`log10`, which a compiled program links as `Math.Fdlibm`'s, to `StrictMath`
and time `core`'s `log` beside the rest.

## Running it

From the repository root, with the fork built (`devbox run build` in
`vendor/gren-lang/compiler`), `gcc`, and a JDK 21 on `PATH`. Every number in
the survey is node 22 and OTP 27 from the devbox profile, which the scripts put
first on `PATH`.

```bash
bench/fdlibm/runtimes.sh     # §FD2's table; writes work/, which the other two read
bench/fdlibm/build.sh        # §FD3, JavaScript
bench/fdlibm/beam/build.sh   # §FD3, the BEAM
bench/fdlibm/branches.sh     # §FD14, choosing float-fdlibm's inputs (after build.sh)
python3 bench/fdlibm/gen-case.py  # §FD14, writing the case
```

`runtimes.sh` needs the network once, for `fetch.sh`. The C build defines
`__LITTLE_ENDIAN` itself, because `fdlibm.h` does not recognise x86-64, and a
build without it reads the words in the wrong order and answers `atan 1.0 ==
1.0`.
