# Testing toml

How this package's own tests run. This file is for working on the package; its user documentation is README.md.


```sh
./harness/suites.py -s toml               # from the geng-lang checkout: 241 checks, ~1.1s, no network
./harness/suites.py -s toml-conformance   # the official toml-test runner; its first run needs Go
```

### First, the one thing that has to be beside the repo

**The test corpus is a git submodule.** `vendor/toml-test` holds the 714 files
the suite reads, and it is pinned to one commit — which is load-bearing rather
than tidiness, because the suites assert exact counts (220 valid files, 485
invalid ones, 32 date-times). A floating checkout would turn an upstream
addition into a local failure.

```sh
git clone --recurse-submodules <this repo>
```

**If you already cloned without `--recurse-submodules`**, `vendor/toml-test` is
an empty directory and three of the nine suites cannot start:

```
=== SUITE ERRORS ===
RoundTrip: setUpSuite: ENOENT: no such file or directory,
           open '../vendor/toml-test/tests/files-toml-1.1.0'
Semantics: setUpSuite: ...
Values:    setUpSuite: ...

FAILED — 178 passed, 0 failed, 11 errored
```

`0 failed, 11 errored` is the signature: nothing is wrong with the library,
three suites just have nothing to read. Fix it in place, no re-clone needed:

```sh
git submodule update --init
```

### What the two commands check

The `toml` suite runs `tests/`, which reads the corpus off the disk rather than
from a baked-in fixture, so it follows the submodule rather than a snapshot of
it. Nine suites, in ~0.9s and with no network:

| suite | asks |
|---|---|
| `RoundTrip` | does every file come back from the writer byte for byte? |
| `Semantics` | are exactly the right files accepted and rejected? |
| `Values` | does each one read as the values `toml-test`'s own JSON says? |
| `Numbers`, `Literals` | every number and string literal in the suite, in isolation |
| `Decoding`, `Editing`, `Encoding` | the three APIs, hand-written |
| `Examples` | the examples in the doc comments, against the file from toml.io |

The first three are the ones that need the submodule.

The `toml-conformance` suite runs the **official Go
runner** against both the decoder and encoder interfaces. Its first run needs the
runner installed into `toml-test/.bin`, with Go and a network (`devbox run test`
there):

```
  valid tests: 214 passed,  0 failed
encoder tests: 214 passed,  0 failed
invalid tests: 467 passed,  0 failed
```

The two runs are not redundant. `toml-test` embeds its own corpus and compares
with the official Go implementation; `tests/` uses the newer pinned checkout, a
comparator written independently in Gren, and the byte-for-byte round trip,
which `toml-test` has no notion of. A bug has to fool two comparators about two
snapshots to get through.

### Regenerating the fixtures

`tests/src/Numbers.gren` and `tests/src/Literals.gren` are generated from the
corpus. The Gren around the generated tables lives in `tools/templates/`, as
`.gren` files with jinja2 placeholders where the rows go, so the scripts hold
extraction and nothing else. Both reproduce their file byte for byte, so a diff
after regenerating means the template and the file have drifted:

```sh
devbox run gen           # both scripts, from the repo root
```
