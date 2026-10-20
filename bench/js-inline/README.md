# A narrow inliner on JavaScript

`docs/m3-js-inline.md`'s measurements (D791, the survey D660 asked for).
`prototype.patch` is the prototype, against the fork at `759dd4fd`, and was
never committed to it. It adds three things, all off unless asked for:

- `inlinematch` in `GENG_CORE_PASSES`: `Core.Pass.Inline` in a `Matched`
  mode, which opens a call only where a `case` matches it and decides it, plus
  `core`'s one-primitive wrappers, and folds a `case` whose branches are all
  the same;
- `GENG_INLINE_MATCH_LIMIT`: its size limit, 24 by default as `inline`'s;
- `GENG_JS_HOIST=1`: the JavaScript backend writes a `let`'s block as
  statements of the function around it, where it made a function and called it
  (`pre-m3-js.md` §JS2's second way).

To build it, apply the patch to a clean fork, `devbox run -- cabal build`, copy
the binary somewhere (here `.harness-work/js-inline/geng-match`) and revert the
fork. Every script takes it as `GENG_BIN`. `run.py` and `self.py` name a
column `name=passes:VAR=value`; `languages.sh` names it `name:VAR=value,…`,
with `;` for a comma inside a value.

| script | what |
|---|---|
| `run.py` | `src/Access.geng`, `bench/bytes-access`'s program less `Bytes.indexOf`: byte loops through `Bytes.get` against `Bytes.Decode` |
| `fmt.sh` | `geng fmt --check` over `core`'s and the compiler's sources, 76 files, with each front-end bundle named |
| `self.py` | `bench/native-self`'s node driver: the C backend reading its own passed stage, lowering it and printing C |
| `languages.sh` | `bench/js-languages`' four workloads, against stock Gren and plain JavaScript |

The front-end bundles `fmt.sh` times are built in the fork with
`GENG_BIN=<prototype> GENG_CORE_PASSES=… node app make Main --output=…`.
