# What printing a float costs on JavaScript

The measurements behind **D328** (`docs/m1b-ryu.md` §Y16): where
`String.fromFloat`'s microseconds go, whether the host has the digits Ryu
computes, what each candidate fix is worth, and what Ryu costs at the link.

Nothing here is `core`'s code. The three `src/` programs exist to be *built* —
§Y16 measures the compiled `core` itself, not a transcription of it, which is
the property §Y12.4 argued for and the reason these are Geng programs rather
than a JavaScript port of the algorithm.

| file | what it measures | section |
|---|---|---|
| `cost.js` | `String.fromFloat` split into `Ryu.decimal`, `fromUInt64` and R5's layout | §Y16.1 |
| `umul128.js` | the 64×64→128 multiply as `BigInt`, as §Y5's 24-bit limbs and as R2.1's lo/hi pair, each checked against `BigInt` first | §Y16.3 |
| `agree.js` | the host's digits against the compiled `core`; and how often ECMA-262 leaves the last digit open, which is `ties.js` | §Y16.2 |
| `gecko.html` | the same ties through SpiderMonkey | §Y16.2 |
| `primitive.js` | what a shortest-digits primitive is worth, cut at digits-and-exponent (D328) and at the finished string (rejected) | §Y16.3 |
| `float32.js` | whether the host has a *single's* shortest digits | §Y16.4 |
| `size.sh` | the three programs' bytes, and which tables each carries | §Y16.5, §Y16.8 |
| `signature.js` | the three signatures D328 left open — a record, two primitives, one normalized string Geng splits — each wired to the compiled `place` and `Signature.viaNormalized` | §Y16.8 |
| `built.js` | D328 as built: `String.fromFloat` over the host's digits against the same program compiled with its Geng body | §Y16.8 |

## Running it

From the repository root, with the fork built (`devbox run build` in
`vendor/gren-lang/compiler`). Every number in §Y16 is **node 22**; `cost.js`
prints the version it ran on, because the ratio is the engine's as much as ours
— the same `String.fromFloat` is 86× the host on node 18 and 35× on node 22.

```bash
export PATH=$PWD/.devbox/nix/profile/default/bin:$PATH
export GENG_BIN=$PWD/vendor/gren-lang/compiler/geng
APP=$PWD/vendor/gren-lang/compiler/app

cd bench/ryu
for m in Hello PrintFloat PrintFloat32 Signature; do node $APP make $m --optimize --output=$m.js; done
GENG_EXTERN_BODIES=1 node $APP make PrintFloat --optimize --output=PrintFloatRyu.js
./export.sh          # §Y12.4's trick: make the compiled core callable

node cost.js
node umul128.js
node agree.js        # writes ties.js
node primitive.js
node signature.js    # §Y16.8
node built.js        # §Y16.8
node float32.js      # a 1,069,281-pattern sweep; about a minute
./size.sh
```

The Gecko half needs a profile with `dump()` enabled, and reads `ties.js` with
a script tag rather than fetching it, because a page on `file://` is its own
origin:

```bash
profile=$(mktemp -d)
printf 'user_pref("browser.dom.window.dump.enabled", true);\n' > "$profile/user.js"
firefox --headless --no-remote --profile "$profile" "file://$PWD/gecko.html" 2>&1 | grep GECKO-
```

## What they said, 2026-09-17

`core` at `1158ef1`, the fork at `95304cb3`, node 22.19.0, Firefox 155.0.

- `String.fromFloat` is **2,600–2,750 ns** a float against the host's 71–80:
  `Ryu.decimal` 1,800, `fromUInt64` 395, R5's layout ~450. A `umul128` is
  78 ns and Ryu does six, so **the multiply is a quarter of the algorithm** and
  the rest is the `BigInt` traffic around it.
- The host's digits and the compiled `core`'s agree over **503,040 values**,
  and over the **2,000** whose last digit the specification leaves open, where
  V8 and SpiderMonkey also agree with each other. 22% of random doubles have
  two shortest spellings, so that freedom is a fifth of all values and not a
  corner.
- The primitive is **7.0×** cut at digits-and-exponent, 14.3× cut at the
  finished string. §Y5's limbs are 9.7× the multiply and still lose to either.
- `Float32` has no host route: the `toExponential(k)` search disagrees on
  **0.196%** of singles — every one a tie — and is only 1.2× faster.
- `Hello` links **no** Ryu symbol and no table; printing a `Float` costs
  **65,959 bytes**, 26,965 of them tables.

## What they said once D328 was built, 2026-09-18

`core` with `String.shortestDigits` (§Y16.8), node 22.23.2. `PrintFloat` prints
through the host and links no Ryu, so `cost.js`, `primitive.js`, `agree.js` and
`signature.js` read `PrintFloatRyu`, the same program compiled with its Geng
bodies, which is the path every backend without a `js` row runs.

- Of the three signatures, the record is 281–286 ns, one normalized string
  split in Geng 308–337, two primitives 356–362; the string was taken.
- `String.fromFloat` is **319 ns** against the portable path's 2,302: **7.2×**,
  and 4.5× the host's 70.
- `hello` is 48,719 bytes, a program printing a `Float` **67,374** with no Ryu
  table, one printing a `Float32` 100,011 with two.

