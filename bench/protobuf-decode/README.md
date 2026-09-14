# What a successful protobuf decode costs, across D187

`docs/m1b-protobuf.md` §Q16. D187 gave `core`'s `Bytes.Decode` a failure that
carries a reason (`failWith`, `decodeWithReason`) and gave `geng/protobuf` a
`Rule` at every place it refuses input. The claim was that a decode that
succeeds pays nothing for either, and this is where it was measured.

`src/Main.gren` builds one `Demo.Shape` (the `protobuf-messages` corpus case's
hand-written generated code) with 2,000 children, encodes it once — 185,012
bytes — and then reads it with `decode` or with `canonical`. `DECODE` and
`CANONICAL` in the source are placeholders that `run.sh` fills in, so the module
does not compile as it stands.

## Running it

With the fork built (`devbox run build` in `vendor/gren-lang/compiler`):

```bash
ROUNDS=20 ./run.sh now
```

Three builds, each `--optimize`: nothing read (startup, building the value and
encoding it, about 0.15 s), `decode` only, and `canonical` only.

## What it measured, 2026-09-14

Four builds at 60 rounds, run interleaved seven times each; medians in seconds,
less the 0.145 s the program takes to do everything but read:

| build | `core` | runtime | `decode` | `canonical` |
|---|---|---|---|---|
| A | before | before | 2.755 | 6.085 |
| B | D187 | before | 2.745 | 6.025 |
| C | D187 | before, `unknown` made lazy | 2.605 | 6.055 |
| D | D187 | D187 | 2.625 | 6.105 |

The spread within a build was about ±0.05 s for `decode` and ±0.1 s for
`canonical`.

- **`core`'s addition costs nothing measurable** (A to B).
- **The runtime's rules cost under 1%** (C to D), which is inside the noise.
- **The first D187 runtime cost 5%**, and the reason is in `fields`: the
  field-loop's `unknown` was a `let` value, so it was built for every field
  whether or not the field was unknown. Before D187, `Strict` mode's was the
  constant `Bytes.Decode.fail`; with D187 it formatted the rule into a string
  per field. Making `unknown` a function removed that, and removed the
  `Conforming` mode's per-field `decodeUnknown` that had been there since §Q13,
  which is why C is 5% faster than A.

One `decode` of the 185 KB message is about 44 ms, and one `canonical` about
102 ms. Speed is not otherwise what this bench is for: `m1b-protobuf.md` §Q13
left it unmeasured until `v5.proto`'s codec exists.
