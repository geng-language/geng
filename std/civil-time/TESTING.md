# Testing civil-time

How this package's own tests run. This file is for working on the package; its user documentation is README.md.


```sh
git clone <this repo>     # --recurse-submodules is optional; see below
devbox run test
```

The suite is 101 checks and runs in a few milliseconds.

```
Dates              ok    17/17  (3 ms)
Clocks             ok    33/33  (3 ms)
Conformance        ok     3/3   (1 ms)
Examples.Date      ok    18/18  (0 ms)
Examples.Time      ok    14/14  (0 ms)
Examples.Offset    ok     9/9   (0 ms)
Examples.DateTime  ok     7/7   (1 ms)

Ran 101 tests in 8 ms

OK — 101 passed
```

What each suite checks:

| suite | what it checks |
|---|---|
| `Dates` | Forty dates against Python's `datetime.date`, whose `toordinal` uses the same day numbering as `toRataDie`. Ten are dates where calendar code tends to break and thirty are random across the whole range. Also the constructor and the accessors called directly. |
| `Clocks` | What the TOML suite does not reach: the three zero offsets, the fraction, leap seconds, the `Posix` round trip on both sides of 1970, `toPosix` against Python-computed values for real offsets, and which characters count as digits. |
| `Conformance` | Every date and time in the official [toml-test](https://github.com/toml-lang/toml-test) suite: 32 that must parse and 70 that must not. |
| `Examples.*` | Every `-->` example in the doc comments, 48 of them, checked against the value it claims. |

### The slow checks

```sh
devbox run probe
```

`tests/src/Probe.geng` walks every one of the 3,652,425 days from year 0 to
year 9999, using only the length of each month, and checks at each day that
the day number, the day of the year, the weekday, the text form and the
`Posix` all agree with the walk. It then sends every second of a day through
`Posix` and back, and every offset through text and back. It takes about ten
seconds, so it has its own runner and is not part of `devbox run test`.

### The submodule is only for regenerating tests

`tests/src/Dates.gren`, `tests/src/Conformance.gren` and the four modules
under `tests/src/Examples/` are **generated**, and the generated files are
committed.

The conformance generator reads the TOML test corpus from `vendor/toml-test`,
a git submodule pinned to one commit. It is pinned because the generator
writes the number of cases it found into a guard test. Regenerating against a
newer corpus would change that number and fail the guard. The examples
generator reads the doc comments in `src/`.

The generators do not contain any Gren. The Gren lives in `tools/templates/`,
one Jinja2 template per generated module. Each script gathers its data and
renders its template.

```sh
devbox run gen                       # all three, then gren-format on the examples

python3 tools/gen-dates.py           # needs Python and Jinja2
python3 tools/gen-conformance.py     # also needs the submodule
python3 tools/gen-examples.py        # then gren-format tests/src/Examples/
```

**If you cloned without `--recurse-submodules`**, the tests still pass. Only
the conformance generator fails:

```
FileNotFoundError: [Errno 2] No such file or directory:
    'vendor/toml-test/tests/files-toml-1.1.0'
```

Fetch the submodule in place. No re-clone is needed:

```sh
git submodule update --init
```

`devbox run gen` reproduces every generated file byte for byte, so a diff
after regenerating means a script and its output have drifted apart. Two
safeguards keep a broken generator from producing an empty suite that passes:
`gen-conformance.py` writes the number of cases it found into a guard test,
and `gen-examples.py` refuses to write a module in which it found no examples.
