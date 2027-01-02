# Upstream bug reports

Defects in the toolchain found while building Geng, written up as they would
be filed. Almost every one is in stock Gren; two are in Erlang/OTP, which the
BEAM target builds with. Each file is one report, posted to the repository
named in its header once it is ready; the `Filed` column below says which ones
have gone out.

They are kept in this repository rather than only in an issue tracker because
several of them are also entries in `corpus/`: the corpus records what the
current compiler does in a `divergence.txt`, and the report explains why that
behaviour is wrong rather than merely different. When one is fixed upstream, the
corpus entry changes colour on its own.

| File | Repository | Corpus entry | Filed |
|---|---|---|---|
| `core-compare-float-is-not-an-order.md` | `gren-lang/core` | `accept/float-eq-total`, `accept/float-nan-dict-key` | [core#139](https://github.com/gren-lang/core/issues/139) |
| `compiler-crashing-program-exits-zero.md` | `gren-lang/compiler` | `accept/int-mod-by-zero` | [compiler#385](https://github.com/gren-lang/compiler/issues/385) |
| `core-remainder-by-zero-is-nan.md` | `gren-lang/core` | `accept/int-remainder-by-zero` | [core#141](https://github.com/gren-lang/core/issues/141) |
| `core-pow-negative-exponent.md` | `gren-lang/core` | `accept/pow-negative-exponent` | [core#140](https://github.com/gren-lang/core/issues/140) |
| `core-stream-write-swallows-exceptions.md` | `gren-lang/core` | — | [core#142](https://github.com/gren-lang/core/issues/142), closed 2026-10-03, fixed in 7.5.0 by `7c95136`, which brings a regression of its own (`core-stream-rejection-runs-both-callbacks.md`) |
| `compiler-u-ffff-becomes-a-surrogate-pair.md` | `gren-lang/compiler` | `accept/string-literal-codepoints` | already open as [compiler#384](https://github.com/gren-lang/compiler/issues/384) |
| `compiler-artifact-cache-is-write-only.md` | `gren-lang/compiler` | — | [compiler#386](https://github.com/gren-lang/compiler/issues/386), closed — known, returns next release |
| `core-string-compare-is-utf16-order.md` | `gren-lang/core` | `accept/string-compare-codepoint-order` | [core#143](https://github.com/gren-lang/core/issues/143) |
| `compiler-a-port-is-emitted-before-its-kernel.md` | `gren-lang/compiler` | — | [compiler#387](https://github.com/gren-lang/compiler/issues/387) |
| `core-keyword-treats-non-ascii-as-a-word-boundary.md` | `gren-lang/core` | `accept/identifier-keyword-prefix` | [core#144](https://github.com/gren-lang/core/issues/144), closed 2026-10-03, fixed in 7.5.0 by `4250172`, which the fork takes by hand with the digits kept (D641, §SW25) |
| `core-concurrent-stream-writes-are-lost.md` | `gren-lang/core` | — | already open as [core#114](https://github.com/gren-lang/core/issues/114) |
| `core-fromfloat-nan-does-not-round-trip.md` | `gren-lang/core` | — | **not filing** — reviewed and held back |
| `core-random-multiply-loses-low-bits.md` | `gren-lang/core` | `accept/random-is-the-documented-pcg` | [core#146](https://github.com/gren-lang/core/issues/146) |
| `core-random-int-truncates-above-2-32.md` | `gren-lang/core` | — | [core#147](https://github.com/gren-lang/core/issues/147) |
| `node-writefromoffset-ignores-its-offset.md` | `gren-lang/node` | — | [node#63](https://github.com/gren-lang/node/issues/63), fixed on `main` 2026-09-27, released in node 6.2.0 (2026-09-30) |
| `core-string-index-functions-return-utf16-offsets.md` | `gren-lang/core` | `accept/string-index-units` | [core#148](https://github.com/gren-lang/core/issues/148), closed 2026-10-05, fixed in 7.5.0 by `6636098` and `98c3594` |
| `core-char-fromcode-throws-out-of-range.md` | `gren-lang/core` | — | [core#149](https://github.com/gren-lang/core/issues/149), closed 2026-10-01, fixed in 7.5.0 by `7be0d24` |
| `core-string-matches-half-a-surrogate-pair.md` | `gren-lang/core` | `accept/string-index-surrogate-half` | [core#150](https://github.com/gren-lang/core/issues/150), closed 2026-10-05, fixed in 7.5.0 |
| `core-words-of-nothing-is-one-empty-word.md` | `gren-lang/core` | `accept/string-trim-whitespace` | [core#151](https://github.com/gren-lang/core/issues/151) |
| `core-chompuntilendor-column-one-short.md` | `gren-lang/core` | `accept/parser-codepoint-offsets` | [core#157](https://github.com/gren-lang/core/issues/157), closed 2026-10-03, fixed in 7.5.0 by `3004fc2` |
| `core-parser-column-counts-code-units-in-token.md` | `gren-lang/core` | `accept/parser-codepoint-offsets` | [core#158](https://github.com/gren-lang/core/issues/158), closed 2026-10-05, fixed in 7.5.0 by `d90f90d` |
| `compiler-common-identifier-letters-narrower-than-gren-make.md` | `gren-lang/compiler-common` | `accept/identifier-letters` | [compiler-common#38](https://github.com/gren-lang/compiler-common/issues/38), closed 2026-10-06 as "fixed on main", though no commit on `compiler-common`'s `main` or `next-major` since 09-20 shows it |
| `compiler-common-type-head-column-one.md` | `gren-lang/compiler-common` | — | **not filing** — intended upstream |
| `compiler-common-lambda-as-argument.md` | `gren-lang/compiler-common` | — | [compiler-common#39](https://github.com/gren-lang/compiler-common/issues/39), closed 2026-10-05 as intended; `gren make` parses with `compiler-common` from the next compiler release |
| `core-bytes-decode-fail-crashes.md` | `gren-lang/core` | `accept/bytes-decode-fail` | [core#152](https://github.com/gren-lang/core/issues/152), closed 2026-10-02, fixed in 7.5.0 by `14c08ab` |
| `core-bytes-decode-bytes-reads-past-its-input.md` | `gren-lang/core` | `accept/bytes-decode-slice-bounds` | [core#154](https://github.com/gren-lang/core/issues/154), closed 2026-10-02, fixed in 7.5.0 by `14c08ab` |
| `core-bytes-tostring-drops-leading-feff.md` | `gren-lang/core` | `accept/bytes-tostring-bom` | [core#155](https://github.com/gren-lang/core/issues/155), closed 2026-10-02, fixed in 7.5.0 by `ab7cda9` |
| `core-port-bytes-carry-the-whole-buffer.md` | `gren-lang/core` | — | [core#153](https://github.com/gren-lang/core/issues/153), closed 2026-10-03, fixed in 7.5.0 by `eeec655` |
| `core-json-field-matches-array-and-inherited-properties.md` | `gren-lang/core` | `accept/json-kernel-edges` | [core#159](https://github.com/gren-lang/core/issues/159) |
| `core-json-decode-int-accepts-infinity.md` | `gren-lang/core` | `accept/json-kernel-edges` | [core#160](https://github.com/gren-lang/core/issues/160) |
| `core-json-errortostring-path-reversed.md` | `gren-lang/core` | `accept/json-kernel-edges` | [core#161](https://github.com/gren-lang/core/issues/161), closed 2026-10-02, fixed in 7.5.0 by `ff800df` |
| `core-json-encode-object-drops-proto.md` | `gren-lang/core` | `accept/json-kernel-edges` | [core#162](https://github.com/gren-lang/core/issues/162) |
| `node-childprocess-exitcode-not-an-int.md` | `gren-lang/node` | `accept/node-childprocess` | [node#67](https://github.com/gren-lang/node/issues/67), fixed on `main` 2026-09-30 (`ecd384b`), released in node 6.2.0 (2026-09-30) |
| `node-childprocess-spawn-noshell-joins-arguments.md` | `gren-lang/node` | — | [node#69](https://github.com/gren-lang/node/issues/69), fixed on `main` 2026-09-29 (`ed5be11`), released in node 6.2.0 (2026-09-30) |
| `node-childprocess-spawn-error-crashes.md` | `gren-lang/node` | — | [node#68](https://github.com/gren-lang/node/issues/68), fixed on `main` 2026-09-29 (`ed5be11`), released in node 6.2.0 (2026-09-30) |
| `node-filehandle-metadata-annotation.md` | `gren-lang/node` | `accept/node-filehandle-metadata` | [node#70](https://github.com/gren-lang/node/issues/70), open — held back as a breaking change |
| `node-maketempdirectory-failure-throws.md` | `gren-lang/node` | `accept/node-filesystem` | [node#72](https://github.com/gren-lang/node/issues/72), fixed on `main` 2026-09-27, released in node 6.2.0 (2026-09-30) |
| `node-httpclient-header-values-are-strings.md` | `gren-lang/node` | `accept/node-httpclient` | [node#71](https://github.com/gren-lang/node/issues/71), closed 2026-09-27 by a partial fix; follow-up [comment](https://github.com/gren-lang/node/issues/71#issuecomment-5869025409) posted 2026-09-28; fixed on `main` 2026-09-29 (`58e0688`), released in node 6.2.0 (2026-09-30) |
| `core-split-empty-separator-cuts-characters.md` | `gren-lang/core` | `accept/string-kernel-edges` | [core#163](https://github.com/gren-lang/core/issues/163), closed 2026-10-03, fixed in 7.5.0 by `969cde6` |
| `core-get-host-endianness-always-le.md` | `gren-lang/core` | — | [core#164](https://github.com/gren-lang/core/issues/164), closed 2026-10-02, fixed in 7.5.0 by `b7ee79d` |
| `core-array-initialize-negative-count-crashes.md` | `gren-lang/core` | `accept/array-empty-build` (`m1b-arr-prim.md` §AR9 step 2) | [core#167](https://github.com/gren-lang/core/issues/167), closed 2026-10-01, fixed in 7.5.0 by `e9a7a0e` |
| `compiler-node-lock-released-during-metadata-is-an-error.md` | `gren-lang/compiler-node` | — | [compiler-node#14](https://github.com/gren-lang/compiler-node/issues/14), fixed on `main` 2026-10-23 (`86b0e78`), for compiler-node 6.0.0; the fork has had the fix since §SO18 |
| `compiler-node-report-title-runs-into-dashes.md` | `gren-lang/compiler-node` | — | [compiler-node#15](https://github.com/gren-lang/compiler-node/issues/15), fixed on `main` 2026-10-23 (`7795594`), for compiler-node 6.0.0; the fork carries it by hand |
| `core-cancelled-task-runs-on.md` | `gren-lang/core` | — | [core#165](https://github.com/gren-lang/core/issues/165), closed 2026-10-03, fixed in 7.5.0 |
| `core-task-sequence-is-quadratic.md` | `gren-lang/core` | — | [core#166](https://github.com/gren-lang/core/issues/166), closed 2026-10-01, fixed in 7.5.0 by `b0e2a0b` |
| `test-suite-does-not-build.md` | `gren-lang/test` | — | [test#3](https://github.com/gren-lang/test/issues/3) |
| `test-int52-low-half-signed.md` | `gren-lang/test` | — | [test#2](https://github.com/gren-lang/test/issues/2) |
| `test-simplify-check-is-substring.md` | `gren-lang/test` | — | [test#4](https://github.com/gren-lang/test/issues/4) |
| `otp-dialyzer-raw-crashes-on-any-warning.md` | `erlang/otp` | — | [otp#11695](https://github.com/erlang/otp/issues/11695) |
| `otp-validator-refuses-a-narrow-range-past-2-58.md` | `erlang/otp` | `accept/int64-narrow-range` (built around, `docs/m2-beam-toptier.md` §TT45.1) | [otp#12578](https://github.com/erlang/otp/issues/12578) |
| `compiler-dependency-failure-says-nothing.md` | `gren-lang/compiler` | `reject/dependency-missing-import` (the fork's report) | not to be filed — known to the maintainer, though no issue is open (Gilbert, 2026-09-26) |
| `compiler-mutual-let-fixes-type-variable.md` | `gren-lang/compiler` | — | [compiler#389](https://github.com/gren-lang/compiler/issues/389); open in Elm as [elm/compiler#1766](https://github.com/elm/compiler/issues/1766) |
| `core-binding-task-runs-once.md` | `gren-lang/core` | — | [core#174](https://github.com/gren-lang/core/issues/174), closed 2026-10-11, fixed in 7.6.0 by `e7ac919` |
| `compiler-common-parser-loops-are-quadratic.md` | `gren-lang/compiler-common` | — | not to be filed — Robin opened it from the reproduction as [compiler-common#40](https://github.com/gren-lang/compiler-common/issues/40), fixed on `main` by `fbb5972` (2026-10-16, unreleased); `recordInnerLoop` is left, posted as a [comment](https://github.com/gren-lang/compiler-common/issues/40#issuecomment-6250479200) on #40 (2026-10-18); `358b45d` fixes it except for fields with a pattern, `{ a = x }`, still quadratic: a second note for #40, waiting for review (2026-10-19) |
| `core-dict-keys-is-quadratic.md` | `gren-lang/core` | — | not yet filed — waiting for review (2026-10-06) |
| `compiler-common-multiline-string-ending.md` | `gren-lang/compiler-common` | — | not yet filed — waiting for review (2026-10-06) |
| `compiler-common-raw-line-break-in-string.md` | `gren-lang/compiler-common` | — | not yet filed — waiting for review (2026-10-06) |
| `core-keyword-matches-before-a-digit.md` | `gren-lang/core` | — | not yet filed — reviewed, Gilbert files it (2026-10-07) |
| `core-stream-rejection-runs-both-callbacks.md` | `gren-lang/core` | — | not to be filed — fixed in 7.6.0 by `047b54a` (core#169) before it was; both programs answer as on 7.4.2 (2026-10-12) |
| `core-string-indices-ascii-answers-changed.md` | `gren-lang/core` | — | not yet filed — waiting for review (2026-10-08); 7.6.0's `1f44add` fixes the overlapping matches, and the empty needle is left, `lastIndexOf "" "abc"` now `Just 2` (2026-10-12) |
| `compiler-long-chains-overflow-node.md` | `gren-lang/compiler` | — | not yet filed — waiting for review (2026-10-10) |
| `compiler-compile-time-quadratic.md` | `gren-lang/compiler` | — | not yet filed — waiting for review (2026-10-10; located and a fix added 2026-10-12) |
| `node-httpclient-crash-after-response-is-lost.md` | `gren-lang/node` | `accept/httpclient-crash-in-continuation` | [node#76](https://github.com/gren-lang/node/issues/76), still open, fixed in 6.2.1 by `b463a8d`: the reproduction crashes on 6.2.1 and exits 0 on 6.2.0 (2026-10-19) |
| `compiler-common-import-and-definition-off-column.md` | `gren-lang/compiler-common` | — | not yet filed — waiting for review (2026-10-12) |
| `compiler-addlocals-rebuilds-the-environment.md` | `gren-lang/compiler` | — | not yet filed — waiting for review (2026-10-12) |
| `compiler-closed-alias-built-at-every-mention.md` | `gren-lang/compiler` | — | [compiler#397](https://github.com/gren-lang/compiler/issues/397) |
| `core-parser-loop-example-quadratic.md` | `gren-lang/core` | — | not yet filed — waiting for review (2026-10-14); the fork's `many` and `Result.sequenceMap` are D720 (`m3-pushlast.md` §PL22) |
| `compiler-common-indentation-fix-incomplete.md` | `gren-lang/compiler-common` | — | not yet filed — waiting for review (2026-10-16); follows up `compiler-common#14`; the fork's parser is D738 (`m3-sweep.md` §SW42) |
| `compiler-common-type-arguments-are-whole-types.md` | `gren-lang/compiler-common` | — | not yet filed — waiting for review (2026-10-16); follows up `compiler-common#32`; the fork's parser is D738 (`m3-sweep.md` §SW42) |
| `core-chompuntil-counts-its-offset-twice.md` | `gren-lang/core` | — | [core#175](https://github.com/gren-lang/core/issues/175), closed 2026-10-18, fixed in 7.6.1 by `3fe20b3`; a regression from `d90f90d`, the fix for core#158, which the fork did not take (`m3-comments.md` §CM8.5) |
| `compiler-common-semver-fromstring-drops-parts.md` | `gren-lang/compiler-common` | — | not filed; fixed upstream 2026-10-22 by `d510bb9`, the same fix as the fork's D817, so it need not be filed; found by the refinement census (`m4-refine.md` §RF7) |
| `compiler-build-reporter-wait-can-pass-early.md` | `gren-lang/compiler` | `reject/extern-erlang-not-found` (under load) | [compiler#392](https://github.com/gren-lang/compiler/issues/392); follows up `compiler#304`, which `compiler#326` closed; the fork's fix is D887 (`m4-refine.md` §RF39) |
| `browser-mapattribute-drops-the-decoder.md` | `gren-lang/browser` | — | [browser#107](https://github.com/gren-lang/browser/issues/107), filed by Gilbert 2026-11-08 |
| `test-queue-updatefront-loses-items.md` | `gren-lang/test` | — | [test#5](https://github.com/gren-lang/test/issues/5), filed by Gilbert 2026-11-08; latent, `Queue` is internal and nothing calls `updateFront`; found by the refinement checker (`m4-refine-t1.md` TO7); the reproduction's sources checked in 2026-11-08 |
| `elm-queue-updatefront-loses-items.md` | `turboMaCk/queue` | — | [queue#8](https://github.com/turboMaCk/queue/issues/8), filed by Gilbert 2026-11-08; the Elm original of the row above, the same defect in its latest release 1.2.0, where `updateFront` is exposed |
| `compiler-common-minus-without-space-before.md` | `gren-lang/compiler-common` | — | [compiler-common#54](https://github.com/gren-lang/compiler-common/issues/54), filed 2026-12-03; found by the code review (`review-2026-11-21.md` T4), where `geng fmt` rewrote `a-1` as `a -1`; the fork's `compiler-common` carries the fix |
| `compiler-redundant-pattern-by-escape.md` | `gren-lang/compiler` | — | [compiler#401](https://github.com/gren-lang/compiler/issues/401), filed 2026-12-03; found by the code review (`review-2026-11-21.md` T9); the fork compares the decoded text (`m1b-classes.md` §G57), `corpus/reject/redundant-escape-spelling` |
| `core-takelast-past-length.md` | `gren-lang/core` | — | [core#179](https://github.com/gren-lang/core/issues/179), filed 2026-12-03; found writing the ownership errors' `let` hint (`m4-own.md` §OW46), with `takeFirst` and `dropFirst` of a negative count (§AR19); Geng's `core` answers all or none since Dnene77 (`m1b-arr-prim.md` §AR18) and takes a negative count as none since Dnene78 |
| `core-zone-era-starts-a-minute-late.md` | `gren-lang/core` | — (`harness/tz-oracle.py`, `docs/time-zones.md` TZ5) | already open as [core#77](https://github.com/gren-lang/core/issues/77) (since 2022); filed as [core#181](https://github.com/gren-lang/core/issues/181) on 2026-12-03 and closed by Gilbert as its duplicate; `elm/time#7` has it since 2018; found checking `Time.here`'s zone rules against `zoneinfo`; Geng's `core` starts an era at its `start` since Dnene88 |
| `node-httpserver-bad-host-ends-the-server.md` | `gren-lang/node` | — | [node#77](https://github.com/gren-lang/node/issues/77), filed 2026-12-03; found by the security review (`security-review-2026-11-30.md` L1); the fork answers such a request 400 |
| `node-httpserver-bad-header-value-ends-the-server.md` | `gren-lang/node` | — | [node#78](https://github.com/gren-lang/node/issues/78), filed 2026-12-03; found by the security review (`security-review-2026-11-30.md` L4); the fork sends such a response as a bare 500 |
| `core-crypto-verify-rejection-ends-the-program.md` | `gren-lang/core` | `accept/core-crypto` | [core#180](https://github.com/gren-lang/core/issues/180), filed 2026-12-03; found by the security review (`security-review-2026-11-30.md` L9); the fork fails the task, as a signature that does not verify |
| `browser-virtualdom-guards-can-be-stepped-around.md` | `gren-lang/browser` | — | [browser#108](https://github.com/gren-lang/browser/issues/108), filed 2026-12-03; found by the security review (`security-review-2026-11-30.md` L3); verified in Chromium, Firefox and WebKit; also holds a debug-build hole in `property` found writing it, which may want its own report |
| `node-childprocess-arguments-reach-the-shell.md` | `gren-lang/node` | `accept/node-childprocess` | [node#79](https://github.com/gren-lang/node/issues/79), filed 2026-12-03; found by the security review (`security-review-2026-11-30.md` L2); the fork defaults to NoShell and quotes arguments under a shell |
| `compiler-node-prefixed-command-help-drops-the-prefix.md` | `gren-lang/compiler-node` | — | [compiler-node#19](https://github.com/gren-lang/compiler-node/issues/19) |
| `node-httpclient-bad-url-is-unknown-error.md` | `gren-lang/node` | `accept/node-httpclient` | [node#87](https://github.com/gren-lang/node/issues/87); found checking Gren's Windows issues (`releasing.md` RL20, row 16); the fork checks the cause too |
| `compiler-package-diff-two-versions-reversed.md` | `gren-lang/compiler` | — | [compiler#405](https://github.com/gren-lang/compiler/issues/405); found by the survey of open issues (`gren-open-issues.md`); fixed in the fork (`gren-open-issues.md` §GI16) |
| `compiler-json-escapes-in-sources.md` | `gren-lang/compiler` | `accept/string-raw-controls` | [compiler#407](https://github.com/gren-lang/compiler/issues/407), filed 2026-12-17; found replaying a build command for the front-end bootstrap; fixed in Geng's backend (`releasing.md` §RL22.26, Dgmk100) |
| `compiler-sourcemap-sources-double-encoded.md` | `gren-lang/compiler` | — | [compiler#408](https://github.com/gren-lang/compiler/issues/408); found porting the source map to Geng (`m4-self-host.md` §SH16); fixed in the fork |
| `compiler-exposed-dependency-module-accepted.md` | `gren-lang/compiler` | none; `bench/build/refusals.py`, `exposed-of-a-dependency` | not yet filed |
| `compiler-no-main-executable-says-html.md` | `gren-lang/compiler` | none; `bench/build/refusals.py`, `exe-no-main` | not yet filed |
| `compiler-package-diff-type-parameter-not-seen.md` | `gren-lang/compiler` | none; `docs/m4-self-host.md` §SH68 | not yet filed |
| `compiler-package-bump-version-already-tagged.md` | `gren-lang/compiler` | — | not yet filed |
| — (filed directly, no report file) | `gren-lang/compiler` | — | [compiler#383](https://github.com/gren-lang/compiler/issues/383): `//` inlined as `(a / b) \| 0` truncates its result to 32 bits, where `_Basics_idiv` does not; closed 2026-11-30, fixed by `c3e9d3ad` (PR #400), which drops the inlining. The fork is unaffected: its `Int` is 32 bits (D2), and `//` left `Generate/CoreJS`'s inline table with D145 |

Seventy-two of the seventy-five were found against **stock `gren` 0.6.6**, with
the package releases each report's header names; the `erlang/otp` ones against
the Erlang/OTP this repository's devbox pinned then, 27 and 28, and the `turboMaCk/queue` one,
the Elm original of `gren-lang/test`'s `Queue`, against Elm 0.19.1. Fifty-seven
rows link an issue upstream, the latest otp#12578 (2027-01-02); the
counts below were written as of core#175 (2026-10-18) and thirteen rows now wait
for review. Two were already recorded upstream,
and one was taken up from its reproduction before it was filed
(compiler-common#40, below). Four are not being filed: one judged not worth
it, one behaviour upstream intends, one known to the maintainer, and one that
core 7.6.0 fixed before it was filed. Eleven wait for review. One is reviewed
and Gilbert files it: core 7.5.0's fix for #144 (2026-10-07, `m3-sweep.md`
§SW14), where `keyword` tests the next character against `\p{L}` or `_` and has
lost the digits, so `keyword "let"` matches the front of `let1`. The
parser's quadratic loops (2026-10-05, `m3-array.md` §AR13) were taken up
before they were filed: Robin opened compiler-common#40 from the reproduction
and fixed them on `main` (`fbb5972`, 2026-10-16), all but record patterns,
whose loop is left quadratic and slower, which Gilbert posted as a
[comment](https://github.com/gren-lang/compiler-common/issues/40#issuecomment-6250479200) on #40 (2026-10-18, `m3-comments.md` §CM8.4). One more came from finding why the
stock `gren-format` CLI fails on core 7.6.0 (2026-10-18, §CM8.5): `d90f90d`,
core 7.5.0's fix for core#158, adds the parser's offset twice in
`findSubString`, so `chompUntil`, `chompUntilEndOr` and `lineComment` overshoot
by where they start, and a parser built on `compiler-common` fails after its
first line comment. Filed 2026-10-18 as core#175. Three of those waiting for
review came from 2026-10-06: `Dict.keys` and `Dict.values` folding with
`pushLast`, from the scaling sweep's library run (2026-10-06, `m3-sweep.md`
§SW12), whose reproduction, moved to 7.5.0, stopped after one row and so found
core#174; the end of a multi-line string (2026-10-06, `m1a-fmt.md` §F22):
`compiler-common` drops its trailing whitespace, an escaped `\u{0020}` with
it, where `gren make` drops only the closing line, and refuses `\u{000A}`,
which `gren make` compiles; and the other side of it (§F22, D602):
`compiler-common` reads a line break written as itself inside `"..."` or a
character, which `gren make` refuses. Two more came from reading core 7.5.0
against the fork (2026-10-08, `m3-sweep.md` §SW22), both regressions from
fixes to reports filed here: `7c95136`, the fix for core#142, puts `.catch`
before `.then`, so a rejected stream operation calls back twice, which skips a
step of the program after a failed `write` and ends it with a `TypeError` after
a failed `read`; and the code-point index functions of core#148 count
overlapping matches and never find an empty needle at the end, so on ASCII
they disagree with 7.4.2 and with 7.5.0's own `unit…` functions. The first
is not to be filed, since 7.6.0 fixed it first (core#169); the second waits
for review. Two more came from the scaling sweep's compile run (2026-10-10,
`m3-sweep.md` §SW30): a long `else if`, `|>` or `+` chain compiles to
JavaScript nested one level per step, which node will not load past about
2,000; and `gren make`'s time grows quadratically with a `when`'s branches (two
to three minutes at 16,000), all of it before code generation. Both wait for
review. That second report also had a module's declarations and a `let`'s
definitions in it until the fork's profiled build found their cause
(2026-10-12, `m3-sweep.md` §SW40, D689): `addLocals` rebuilds every name in
scope for each definition, and a one-word change makes 0.6.6 check 64,000 of
them in about a second where it took over a minute. That is a report of its
own, with the change, and waits for review too. Of the ones filed on 2026-09-24:

- The `chompUntilEndOr` column and the unit-counted column were both found
  while `String.Parser.Advanced` was being rewritten onto an `Array Char`
  (`docs/m1b-str.md` §T22). They are two reports and not one because fixing
  either leaves the other standing. Neither is `core#138`, which is about what
  a predicate is handed rather than where the column lands.
- The identifier-letters report is the first against
  `gren-lang/compiler-common`. It came from replacing that package's use of
  `String.Regex` (§T23), and it is D86's duplication paying a third time:
  stock's compiler and any tool built on `compiler-common` disagree about which
  names are names. Filed 2026-09-14 as [compiler-common#38](https://github.com/gren-lang/compiler-common/issues/38).
- The two `Bytes.Decode` reports came from the `geng protobuf` survey
  (`docs/m1b-protobuf.md` §Q4), whose schema-free walker was the first program
  here to decode a slice with a decoder that can fail. `fail` crashing and
  `bytes` reading past its input are separate defects in the same kernel file,
  and a protobuf decoder needs both fixed. The survey also found
  `Bytes.flatten` ignoring a slice's offset, which was already open as
  [core#137](https://github.com/gren-lang/core/issues/137). Both were filed
  2026-09-14: `fail` crashing as [core#152](https://github.com/gren-lang/core/issues/152),
  and `bytes` reading past its input as
  [core#154](https://github.com/gren-lang/core/issues/154).
- The leading-U+FEFF report came from the protobuf runtime's edge cases
  (`docs/m1b-protobuf.md` §Q14): a `string` field whose value starts with the
  character decoded one character short, and `canonical` refused the message.
  It is `TextDecoder`'s `ignoreBOM` option left at its default. The tracker had
  nothing for the symptom under "BOM", "FEFF", "byte order mark" or
  "decode string". Filed 2026-09-14 as [core#155](https://github.com/gren-lang/core/issues/155), after a section was added
  answering the objection that a library, not the program, should handle a
  byte-order mark.
- The port report came from checking the register's "`Bytes` offsets dropped
  outside `Bytes`" item (`docs/open-items.md`) against stock, 2026-09-14. All
  five of `Platform.js`'s `buffer.slice()` copies — flags, outgoing, incoming,
  task-port input and result — carry the whole backing buffer, and a Node
  `Buffer` sent in arrives as 8192 bytes. The fix was checked by patching the
  five lines in the compiled bundle. The tracker had nothing under "port
  Bytes", "DataView", "byteOffset", "buffer slice" or "task port bytes";
  `compiler#376` (a `Bytes` field in a flags record) is a different defect.
  It has no corpus entry, for `compiler-a-port-is-emitted-before-its-kernel.md`'s
  reason: a port needs a program with a host under it. `bench/ports` holds it
  instead: stock's line there now differs in two places (`m1b-protobuf.md`
  §Q15). The fork carries the fix, and `node#57`'s as well. Filed 2026-09-14
  as [core#153](https://github.com/gren-lang/core/issues/153).

`node-writefromoffset-ignores-its-offset.md` is the first report against
`gren-lang/node` rather than `core` or the compiler.

**Four `node` issues were closed on 2026-09-27**, fixed on upstream's `main`
and not yet in a release, so `stock-gren`, which pins `node` 6.1.3, still
shows them and the corpus divergences stand until one ships. The fixes were
read against the reports and the fork's own:

- `node#63` (`427b915`): `writeFromOffset` takes the offset it is given, as
  the fork's `src/Ext/FileSystem.js` does.
- `node#72` (`323181f`): `mkdtemp` names its error by the template, the
  report's fix and the fork's.
- `node#57` (`d6d435b`): `_HttpClient_prepBytes` keeps `byteOffset` and
  `byteLength`. It was filed before this directory existed and has no file
  here; the fork hands `fetch` the view itself.
- `node#71` (`cab69f7`) is **fixed only in part.** Upstream splits the string
  `Headers.entries()` gives on `,` rather than collecting the entries, which
  separates a header `fetch` joined, but measured under node 22 against a
  local server it also cuts every value with a comma in it: `date` becomes
  `["Mon", "28 Sep 2026 11:18:27 GMT"]`, and a cookie's `Expires=Wed, 21 Oct
  2026 …` is cut in two. A repeated `set-cookie`, which the report names,
  still keeps only the last cookie, since `entries()` gives it once per cookie
  and each goes through `__Dict_set`. The fork collects the entries by name
  (`src/Ext/HttpClient.js`), which keeps both cookies and leaves the `date`
  whole. The reproduction, built by stock `gren` 0.6.6 against `node` at
  `ecf18b1` as a `local:` dependency and run against `https://github.com`, is
  `~/prj/gren-bug-reports/2026-09-28-httpclient-header-commas`: GitHub's
  `date` comes back as two values, and of its three cookies `send` keeps one,
  cut in two at its `expires`.

  The fix wanted is to stop splitting, not to split better. `fetch` joins a
  repeated header with `", "` before the kernel sees it, and that cannot be
  undone in general: RFC 9110 §5.3 allows combining only list-valued fields,
  and even those can hold a quoted comma. `set-cookie` is the one `fetch`
  keeps apart (`entries()` once per cookie, or `getSetCookie()`), and the
  legacy streaming path already reads Node's `headersDistinct`, which gives
  real per-line values. So upstream's new `withDuplicatedHeader` test asks for
  something `fetch` cannot give. The comment below points at those facts
  without handing over the loop, since the choice between taking
  `entries()` as given and moving `send` to a source that keeps the lines is
  the maintainer's. The draft, which Gilbert
  [posted](https://github.com/gren-lang/node/issues/71#issuecomment-5869025409)
  reworded, on 2026-09-28:

  > Thanks for the fix! One problem with splitting on `,`: some header values
  > contain commas that aren't separators. `date` is the everyday one ("Mon,
  > 28 Sep 2026 …"), along with `expires` and `last-modified`, and cookies
  > carry an `expires=Tue, …` attribute. Against `https://github.com`, `send`
  > now returns `date` as two values, and of GitHub's three cookies it keeps
  > one, cut in half at its `expires`. (Repro:
  > https://github.com/gilramir/gren-bug-reports/tree/main/2026-09-28-httpclient-header-commas)
  >
  > I think the underlying constraint is that `fetch` joins repeated headers
  > with `", "` before Gren sees them, and that isn't reversible in general.
  > RFC 9110 §5.3 only allows it for list-valued fields, and even those can
  > contain quoted commas. `set-cookie` is the one `fetch` keeps apart,
  > through `entries()` or `getSetCookie()`. The streaming API's
  > `headersDistinct` gets real per-line values, but the `fetch` path doesn't
  > have an equivalent. So the duplicated-header test might be asking for
  > something `fetch` can't give.

  **Fixed on `main` on 2026-09-29 by `58e0688`**, released in node 6.2.0 (2026-09-30). `send`
  now collects `Headers`' entries by name, which is the report's fix and the
  fork's, and the duplicated-header test was rewritten to ask for what `fetch`
  gives: two `set-cookie` values apart and a repeated `dups` as the one value
  `"dup1, dup2"`. The comma reproduction, built by stock `gren` 0.6.6 against
  `node` at `58e0688` and run against `https://github.com` on 2026-09-29, gives
  `date` as one value and GitHub's three cookies whole.

  The same commit adds `HttpServer.Response.appendHeader`, so a server can send
  a header more than once, which it needs for a second cookie; a response's
  headers become a `Dict String (Array String)`. **It keys the Dict on the name
  as the caller spelled it**, while node's `setHeader`, which each entry goes
  to, matches names without case. Measured with a stock-built server and `curl`:
  `appendHeader "set-cookie"` twice sends both lines, and `appendHeader
  "Set-Cookie" "a=1"` then `appendHeader "set-cookie" "b=2"` sends only
  `set-cookie: b=2`. `setHeader` had the same keying before, where the Dict's
  order decided which spelling won. The fork carries `appendHeader` with the
  names lowercased (`docs/m1b-extern.md` §H16.7, D524). Gilbert is holding the
  report until upstream releases the function, since it is unreleased code.

`node#70` stays open: the maintainer holds the fix back because changing
`FileHandle.metadata`'s annotation is a breaking change. The fork has the
corrected annotation.

The two `ChildProcess.spawn` reports came from replacing `spawn`'s command
manager with a task (`docs/m1b-source.md` §SO16), whose case spawns `echo` with
arguments and without a shell. Neither is on the tracker, whose one `spawn`
issue (`node#33`) is the deprecation warning whose fix introduced the first.
They are two reports because fixing the join leaves the crash: a program that
does not exist, spawned without a shell, still ends the Gren program. Neither
has a corpus entry, because stock's `spawn` is a `Cmd` and the fork's is a
`Task`, so no case source compiles on both. The fork's `spawn` passes the
arguments apart and fails its task with a `SpawnError` instead.
Both were closed on 2026-09-29 by upstream's `ed5be11`, which does the same in
the kernel file the fork has replaced, and so is not taken
(`scripts/upstream-seen.tsv`).

The `FileSystem.Lock` report is the first against `gren-lang/compiler-node`. It
came from rewriting `Lock` from a TEA component into `withLock`, a task
(`docs/m1b-source.md` §SO18), which meant reading each of its messages for
what the task should do instead. The handler for a lock that vanishes while its
metadata is read tests for the wrong error, and a reproduction with another
process churning the lock hits it in about half of 2000 attempts. It has no
corpus entry, because it is a race between two processes. `withLock` retries on
`ENOENT`.

The cancelled-task report came from the survey of the `task_` group
(`docs/m1b-source.md` §SO22), which read the scheduler's binding step for what a
primitive would have to keep. A kill clears the process's task, and the
callback of an operation with no cancel function sets it again. `Process.kill`
and `Task.concurrent` both show it on stock with `FileSystem.readFile`. The
tracker's scheduler issues are `core#136`, a binding re-entered through an
effect manager's mailbox, and `core#35`, `kill` called twice, and neither is
this. Stock has no corpus entry for it, because a case that shows it needs an
extern stock cannot build. The fork carries the fix (D286), and
`accept/task-cancel-stops` holds it there, together with a crash stock cannot
reach: a killed process inside a `Task.bracket` resumed into the release frame
its kill had emptied.

The `gren-lang/test` report is the first against that repository. It came from
`docs/m1b-test.md` §TS1.2, which needed a baseline for the fuzzer's port and
found that upstream's own suite could not give one on any compiler. The
repository has no open issues to check against.

The `Task.sequence` report came from the same survey, which timed the
combinators to have a number for the scheduler's replacement to meet. 80,000
tasks take over ten seconds in `sequence` and 25 ms in `concurrent`. The tracker
has no issue about `sequence`. It has no corpus entry, because a corpus case
compares what a program computes, not how long it takes. The fork carries the
fix (D287), and `bench/tasks` holds the timing.

`core-stream-write-swallows-exceptions.md` has no corpus entry: what it reports
is a property of the runtime under concurrency, not of a pure expression, and a
corpus case is `module Case exposing (results)` with no effects in it. It came
out of writing the reproduction for `core-remainder-by-zero-is-nan.md`.

`compiler-artifact-cache-is-write-only.md` has no corpus entry either, and for a
sharper reason: a corpus case compares what a program *computes*, and this
report is about what the compiler leaves on disk between two runs of the same
program. It came out of the fork's own artifact-cache work
(`docs/m1a-node-types.md` §N10), which had predicted the opposite problem.

**`compiler#386` is closed and nothing more goes upstream for it.** The
maintainer closed it on 2026-09-06 saying the situation is known and temporary,
and that an incremental cache returns in the next release in a different form.

The report grew after it was filed and that addition was never posted, which is
now the right outcome rather than a loose end: building the fork's own cache
(`docs/m1a-cache.md`, D96–D100) turned up a second removal — `0e9ad397` took the
staleness fields out of `Gren.Details.Local` a month after `6a8ba651` took the
`d.dat` reader out, leaving a `NOTE` above the declaration that still describes
them, so restoring the reader alone would reuse every module it found listed
whatever had happened to the sources. It is kept in the report because it is
still true of the tree the fork branched from and the fork's D99 is the answer
to it, not because anyone is waiting to post it.

`compiler-a-port-is-emitted-before-its-kernel.md` has no corpus entry, for the
same reason `compiler-crashing-program-exits-zero.md` nearly did not: a corpus
case is `module Case exposing (results)` with no effects in it, and a port needs
a program with a runtime under it. `bench/ports/src/Ordering.gren` is the
reproduction, kept there because it has to be a whole program, and
`bench/ports/browser-check/` is the same thing in a browser; the fork carries
the one-line fix, because both pipelines `bench/ports` compares go through the
same emitter and a program that trips this never reaches either of them. The
copy that went upstream is
`~/prj/gren-bug-reports/2026-09-06-port-emitted-early`, which names nothing of
this project.

**The two `Random` reports are one reading of one module and two unrelated
defects**, which is why they are two files rather than one with a second section.
Either can be fixed without touching the other: the first is one multiply in
`peel`, the second is a comparison and a mask in `Random.int`. A report that
bundles them asks a maintainer to agree to both before either can move.

`core-random-int-truncates-above-2-32.md` was filed 2026-09-11 as [core#147](https://github.com/gren-lang/core/issues/147),
under a title that spells the failure out rather than naming the bound:
*"`Random.int` uses its range modulo 2^32: wide ranges silently narrow, and
2^32 + 1 returns the low end of its range forever"*. The runnable reproduction
is `~/prj/gren-bug-reports/2026-09-10-random-int-wide-range`, which names
nothing of this project.

It **has no corpus entry and cannot have
one.** Its subject is `Random.int` at bounds above 2^31 — `0x100000000` and
wider — and under D2 none of those bounds is an `Int`:
`corpus/reject/literal-out-of-range` is what the fork says to them at
`m1b-int.md` §I8's step 6. So the defect is real in stock Gren and
unrepresentable in Geng, which is the first report in this directory with that
shape: the reproduction in `~/prj/gren-bug-reports` is the only place it runs.

`node-writefromoffset-ignores-its-offset.md` was filed 2026-09-11 as
[node#63](https://github.com/gren-lang/node/issues/63). The runnable
reproduction is `~/prj/gren-bug-reports/2026-09-11-writefromoffset`, which names
nothing of this project: `./run.sh` writes ten `A`s, puts two `Z`s at offset 5,
and prints the file it reads back beside the file it expected.

It has no corpus entry and cannot have one, for the reason
`core-stream-write-swallows-exceptions.md` has none: a corpus case is `module
Case exposing (results)` with no effects in it, and this defect is only visible
to a program that opens a file. Nothing ran to find it: it came out of *reading*
`FileSystem` to widen the file-shaped signatures for D2 (`docs/m1b-int.md`
§I19.4), because `docs/int64-migration.md` M1 makes the offset an `Int64` and
the kernel's use of it had to be checked before the type could move. The fork's
copy is fixed in the same commit that widens the signature above it.

`core-char-fromcode-throws-out-of-range.md` was filed 2026-09-12 as
[core#149](https://github.com/gren-lang/core/issues/149), and is the
second report with no corpus entry that could exist: what it reports is an
uncaught `RangeError`, and a corpus case compares what a program *computes*.
`corpus/accept/char-fromcode-invalid` is next to it and is not it — that case is
what the fork answers, skipped on stock because C8's signature is a feature stock
does not have. The runnable reproduction is
`~/prj/gren-bug-reports/2026-09-12-char-fromcode-range`, which names nothing of
this project: `./run.sh` shows the exception in the REPL and then shows a
compiled program not showing it at all — which is `core#142` and `compiler#385`,
two of this directory's own reports, and is why the defect has been easy to have
and not notice.

**It was found by reading, and the thing that made anyone read was a fix.** The
fork's §T12 gave `Char.fromCode` its `Maybe`, which meant editing
`compiler-common`'s `\u{...}` escape parser, whose old code tested for U+FFFD
coming back from `Char.fromCode` — Elm's contract, which Gren's kernel dropped
when it moved to `String.fromCodePoint`. Asking why that test never fired is the
whole of the discovery, and it is the third report here that came from a *second*
implementation disagreeing with the first rather than from running anything
(`core-keyword-treats-non-ascii-as-a-word-boundary.md` and
`node-writefromoffset-ignores-its-offset.md` are the other two).

`core-string-index-functions-return-utf16-offsets.md` was filed 2026-09-12 as
[core#148](https://github.com/gren-lang/core/issues/148). The runnable
reproduction is `~/prj/gren-bug-reports/2026-09-12-string-index-units`, which
names nothing of this project: `./run.sh` prints the three indices beside the
codepoint indices they should be, and then the composition — `firstIndexOf` a
needle, `slice` at the index it gave — returning the character after the match
for one needle and the empty string for the other.

It is the first report of the three that D8's survey (`docs/m1b-str.md` §T2)
will *close in the fork* rather than only record: `core#143`'s compare order and
this one are both step-3 work in §T10, and `accept/string-index-units` turns
green when `index_of` becomes C13's codepoint index. The report's own
reproduction was rewritten before filing so that every row reads as expected
against actual, because the defect is invisible in the indices alone — a caller
only sees it when the index is used.

`core-string-matches-half-a-surrogate-pair.md` was filed 2026-09-12 as
[core#150](https://github.com/gren-lang/core/issues/150), with
`~/prj/gren-bug-reports/2026-09-12-string-half-surrogate` as its runnable
reproduction. It is the second half of the one above and it is a separate report
on purpose: `core#148` says the three index functions answer a
real position in the wrong unit, and converting the unit is its whole fix. This
one says there are matches at *no* position — half of a surrogate pair, found
inside the character it is half of — so `firstIndexOf` returns an index that
`slice` cannot use and no index would have worked. A fix for `core#148` has to
decide that case whether or not anyone files this, which is the argument the
report makes for reading them together, and `contains`/`startsWith`/`endsWith`
are the part `core#148`'s fix would not touch at all.

**It took five rewrites to say that, and none of them were about the facts.**
The first draft opened with `contains` answering `True` for an odd string, which
is the weakest claim in it and reads as a curiosity; the reviewer's question —
what is the actual problem — was the right one, and the answer was that the
report never led with it. What fixed it was putting the composition everyone
writes at the top, `firstIndexOf` then `slice`, and showing it return the wrong
thing. The rest was vocabulary: *needle* and then *match* were each doing
undefined work in the one sentence that turns on the distinction they blur.
Three things worth carrying to the next report: **lead with the broken
composition, not with the surprising value**; **put the values in the comments**,
since a reader who can see that `secondUnit` is `0xDD1E` can check the argument
instead of trusting it; and **name the thing you are making a rule about**, which
here was the occurrence rather than what was searched for.

It came from writing the fork's own fix and not from looking for anything.
Converting a UTF-16 offset to a codepoint offset has exactly one input with no
output — the offset between the two halves of a pair — and asking what to answer
there is what turned up a needle that `String.prototype.indexOf` finds inside a
character. The corpus case written to pin the fork's answer (D160) then caught
the fork checking only the *start* of a match, which is the natural mistake and
the one the report warns about.

`core-random-multiply-loses-low-bits.md` was filed 2026-09-11 as
[core#146](https://github.com/gren-lang/core/issues/146), under a title that
leads with the conclusion rather than the mechanism: *"`Random` 's PCG algorithm
is incorrect: `peel`'s multiply overflows float64"*. The runnable reproduction is
`~/prj/gren-bug-reports/2026-09-10-random-pcg-multiply`, which names nothing of
this project; `./check.sh` there is the before-and-after test the report offers
the maintainer, failing eight of eight against 7.4.2 and passing eight of eight
against a core with the multiply made to wrap.

It came out of the opposite of a search.
The fork's D2 work needed a corpus case saying that making `Int` 32-bit did not
move `Random`'s stream; the case failed, and the reason it failed was that a
wrapping `*` is `Math.imul` and a float64 `*` loses the low bits of PCG's
multiply, so stock's generator has never been the one its comment cites. Two
lessons, and the first is the corpus's: **a case written to say "nothing
changed" is worth writing even when nothing is expected to change**, because the
answer to "why did it change" is sometimes a defect on the other side. The
second is that `accept/int-wrapping` had held the same fact since step 2 —
`2147483647 * 2` diverging — and nothing had asked what in `core` depended on
the wrong answer.

`compiler-u-ffff-becomes-a-surrogate-pair.md` was **not** filed: it had already
been reported, as `compiler#384`, with the same cause and the same two-line
fix. It is kept because the corpus entry needs an explanation and this is it,
and because finding it independently is worth something as evidence that the
corpus looks in the right places. Nothing new goes upstream for it.

`core-keyword-treats-non-ascii-as-a-word-boundary.md` was filed 2026-09-07 as
[core#144](https://github.com/gren-lang/core/issues/144), under a title that
carries the consequence as well as the mechanism: *"…; compiler-common's parser
thus disagrees with the Haskell-based parser"*. The runnable reproduction is
`~/prj/gren-bug-reports/2026-09-07-non-ascii-tokens`, which names nothing of
this project. Three programs, none printing any commentary: `Identifiers.gren`
is a module whose every name is non-ASCII and exists in order to compile,
`Boundary.gren` asks `keyword` directly, `Language.gren` runs a two-form
language over it, and that directory's `README.md` says what every line means.

`core-concurrent-stream-writes-are-lost.md` was **not** filed, for the reason
`compiler-u-ffff-becomes-a-surrogate-pair.md` was not: the behaviour is already
recorded upstream, as [core#114](https://github.com/gren-lang/core/issues/114).
What that issue says in full is *"Would be nice to have an API where the `Lock`
error is guaranteed to not occur"*, so the file is kept for what the request
does not carry — that `Task.concurrent` and `Stream.write` do not compose at
all, that the lock is held across a microtask so an idle stream refuses the
second writer in the same tick, that the doc comment's remedy ("you might have
to retry") has no primitive behind it, and that `enqueue`, the documented escape
hatch, opens with the same check. It has no corpus entry for the same reason
`core-stream-write-swallows-exceptions.md` has none: it is a property of the
runtime under concurrency. It came out of writing the cancellation clause of
`Task.bracket` (`docs/m1b-bracket.md` §E9), where two processes wrote a log line
in the same tick and the transcript was missing the one that was not the
release handler's.

`core-keyword-treats-non-ascii-as-a-word-boundary.md` is the first report that
did not come from asking what stock Gren does with a program: it came from the
fork's *second* frontend disagreeing with the first (`docs/m1a-fmt.md` §F10), which is the thing D86 said the duplication
would buy and this is the second time it has paid — `gren-lang/core#138` was
the first. Its corpus entry is an ordinary `accept` case with no
`divergence.txt`, because stock Gren gets this right: the bug is in a `core`
library that stock's own frontend does not use.

`core-fromfloat-nan-does-not-round-trip.md` was reviewed 2026-09-09 and **is
not being filed.** The judgement is that upstream is unlikely to want it: it
asks for `String.toFloat` to accept a spelling — `"NaN"` — that no Gren program
writes on purpose, in order to close a round trip on the one `Float` value most
programs never hold, and the three-line change touches a guard whose visible job
is rejecting `"cats"`. That is a reasonable thing for a maintainer to decline,
and filing it to find out is not worth the tracker's attention. It is the first
report held back for that reason rather than because the behaviour was already
recorded upstream.

It stays here for what it documents rather than for what it asks. The defect is
real and reproduces identically on stock 0.6.6 and the fork; it came out of
preparing the Ryu work, where R5 pins `nan` for `inspect` and says `inspect` and
`String.fromFloat` share one implementation, which made "what does
`String.fromFloat` write for a NaN, and can anything read it back?" the first
question to ask. `m1b-ryu.md` §Y4's answer — that the two functions keep
separate contracts — rests on `String.fromFloat` writing what `String.toFloat`
reads, and this file is the evidence that today it does not.

**So the round trip is Geng's own question now**, not something to wait on
upstream for, and `docs/open-items.md` registers it as such. There is no corpus
entry: `corpus/accept/inspect-floats` pins what `String.fromFloat` *writes* for
a NaN and nothing pins what `String.toFloat` reads back, which is what a case
for this would have to do.

`core-words-of-nothing-is-one-empty-word.md` was filed 2026-09-12 as
[core#151](https://github.com/gren-lang/core/issues/151), under a title that
says what the caller gets rather than what the function means: *"`String.words`
of a string with no words in it returns a 1-member Array instead of an empty
Array"*. It is a one-line defect and is here because of where it was found
rather than because it was looked for. U2 moves `String.words` off ECMAScript's
whitespace and onto the `White_Space` table (`docs/m1b-str.md` §T16), which
means writing the function in Geng, which means deciding what it answers for a
string with no words in it — and the answer stock gives is `[ "" ]`, one word,
empty. Every other input `words` has ever been given drops its empty pieces, so
a caller may assume a word is non-empty, and that is the assumption the empty
string breaks.

The corpus entry is `accept/string-trim-whitespace`, which is the
`White_Space` case rather than a case of its own: `trim` and `words` read the
same table, and the two rows that catch this sit beside the two rows that catch
the whitespace divergence. The runnable reproduction is
`~/prj/gren-bug-reports/2026-09-12-words-of-nothing`, which names nothing of
this project.

`compiler-common-type-head-column-one.md` was found by sweeping a comment
through every gap of the formatter's probes for Geng's syntax
(`m1a-fmt.md` §F14). Stock `gren-format` writes the column-1 head itself, for
`type Foo -- c` over an indented `a`, and its reparse passes it because of this
bug. The fork's parser has D362's check and the fork's formatter no longer
writes the head there. The runnable reproduction is
`~/prj/gren-bug-reports/2026-09-19-type-head-column-one`.

It was reviewed 2026-09-24 and **is not being filed**, for a different reason
than `core-fromfloat-nan-does-not-round-trip.md`: `compiler-common` accepting
a head that continues in column 1 is an intended improvement over the
Haskell-based compiler, so it is where Gren's grammar is going and not a bug in
the second parser. The half that is a bug is the Haskell parser's, and it is
left to upstream. That turns D362 around, since D362 holds the fork's second
parser to the first; `docs/open-items.md` registers it beside D366's lambda.

`compiler-mutual-let-fixes-type-variable.md` was found writing
`accept/mutual-tail-deep` for D479 (`pre-m3-tail.md` §MT5): its `pick` has a
local pair over the enclosing function's type variable, so that the pass's
generated data type has a parameter, and the case could not be compiled until
one member was annotated. The fork's type checker is stock's, so it had the
defect too. Its cause was found the same day (`pre-m3-tail.md` §MT6) and the
report has a Cause section with the fix, which is D482 in the fork. The runnable reproduction is
`~/prj/gren-bug-reports/2026-09-26-mutual-let-generalization`.

**Status on GitHub, read 2026-10-09.** Upstream's commit messages name no
issue numbers, so the `Filed` column was brought up to date from the issues
themselves. Of the forty-seven filed, twenty-six are closed: seventeen `core`
issues fixed in 7.5.0 (2026-10-05), each fix already decided in
`scripts/upstream-seen.tsv` (`m3-sweep.md` §SW14, §SW22); six `node` issues
fixed in node 6.2.0 (2026-09-30), each decided in `upstream-seen.tsv`, where
the fork had fixed four itself and carried two by hand; `compiler-common#38`, closed as fixed on `main` with no commit there
to show it, which the fork fixed itself (§T23, D165); and `compiler-common#39`
and `compiler#386`, closed as intended or known. Twenty-one are open, all
without a fix: of those answered, `core#141` waits on parametric modules,
`core#143`'s answer is to document the order, `node#70` is held as a breaking
change, and `core#174` is thought related to core#173 and core#136.
