# The JVM

Status: **a planned target, before WASM since Dnene243 (2026-12-28).** Nothing is
built. What *is* decided is D173: the JVM is a target
Geng intends to reach, so no decision from here on may shut it out, and §V5
is the check every later backend-shaped decision is held against. *2026-12-28: the
survey that starts M6 is `m6-jvm.md`, on the branch `jvm`. It covers class
files, Jenkins, Ghidra and Android. Its decisions amend §V1's order, §V4.4
(class files, not Java source, Dnene244) and answer §V3.2 (Dnene246); it leans
against §V2's records.*

Governing decisions: **D2/D30/D74** (the integer types), **D8** (per-backend
`String` encoding), **D14** (trampoline tail calls), **D19/D21** (crash paths),
**D24** (the runtime axis), **D29** (fdlibm and Ryu in Geng), **D31** (every
backend monomorphizes), **D42/D77** (the extern language table), **D46**
(WasmGC), **D73** (`core` has zero `@externPure`; *since D338, none without a Geng body*).

---

## V1 · The position — **DECIDED (D173)**

SEED.md lists JavaScript, native, the BEAM and eventually WASM. The JVM is
added **after WASM**, as the fifth backend off Core. The reasons it is worth
having are not the reasons the other four are:

- **The JVM ecosystem** — database drivers, messaging clients, the libraries a
  JVM shop already runs — reached through the FFI, as OTP is on the BEAM.
- **A mature concurrent collector and real threads.** `concurrency-native.md`
  §N4 names Boehm's stop-the-world pause as the ceiling on a multi-threaded
  native runtime; ZGC and G1 are that problem already solved.
- **Deployment where the JVM is the platform**, and a Geng library callable
  from Java or Kotlin (the §V3.4 embedding).

`wasm.md` W2 rejected a second wasm target as "the most expensive option, for a
second target with no identified customer," and the same test applies here:
Geng's author does not use the JVM. D173 is taken knowing that, which is why it
schedules nothing and decides only that the door stays open.

## V2 · Why it fits — measured

The four backends already span two families: GC'd hosts that share their
representation (JS, the BEAM) and typed, monomorphizing backends (C, WasmGC).
The JVM is **a typed target with a host collector** — both at once — and most of
the questions it asks were answered for one family or the other.

Measured 2026-09-13 against OpenJDK 21.0.12 (`java -version`) with
`bench/jvm/Probe.java`; the rows cite what it printed.

| decision | on the JVM | measured |
|---|---|---|
| D2 `Int` is 32-bit wrapping | Java's `int`, with no mask and no `\|0` | `Integer.MAX_VALUE + 1` is `-2147483648`; `MIN_VALUE / -1` is `MIN_VALUE` |
| D74 `Int64`/`UInt64` | `long`, where JS pays `BigInt` and the BEAM a mask | `Long.MAX_VALUE + 1` wraps |
| `UInt32`/`UInt64` | `int`/`long` with the unsigned library methods | `divideUnsigned(-1, 2)` is `2147483647`; `toUnsignedString(-1L)` is `18446744073709551615` |
| D25 IEEE `Float`, A8 `Float32` | `double` and `float`, strict IEEE since JDK 17 | `1.0/0.0` is `Infinity`, `0.0/0.0` is `NaN`; `0.1f * 3.0f` is `0x3e99999a`, the binary32 result |
| D29 fdlibm and Ryu in Geng | portable as written; Java's `StrictMath` is the precedent A9 already cites | — |
| D8 per-backend encoding | a JVM `String` is UTF-16, so the JS strategy carries over whole | see §V4.1 |
| D39 flat `Array`, `Char` an `Int32` | an array is `int`-indexed, so "`Array.length` stays `Int`" is the JVM's own limit | — |
| D31 monomorphization | records become generated classes, custom types sealed interfaces over records — idiomatic Java 17+, and it sidesteps erased generics | — |
| D14 trampoline, D80/D82 join points | **no tail calls**, the same position as C | a self tail call 10⁷ deep and a mutual one both throw `StackOverflowError` |
| D19/D21 crash paths | easier than C: stack exhaustion is a catchable `Error`, not a signal | `StackOverflowError` caught at depth 23,620 on the default stack, and at 67,102,348 on a thread created with a 1 GiB stack |
| D73 `core` has zero `@externPure` (D338: none without a Geng body) | **`core` is JVM-portable by construction**: 163 live primitives (162 until D345) and Geng source, plus host code for only `core`'s host effects (P1 as D339 amends it), which every backend supplies anyway; its three `@externPure`s have Geng bodies a JVM compiles | — |
| P1's four effects, D71 `Source` | `currentTimeMillis`, `nanoTime`, `SecureRandom`, `System.out`/`err`, and a queue | — |
| D55, §N7 | the Task-as-heap-object scheduler of §N3 carries over; virtual threads (final in JDK 21) are an option, not a need | `Thread.ofVirtual()` runs |

The last row is the one to read twice. D73 made `core` a set of backend
primitives plus Geng source for the sake of the BEAM and C — its only externs are
P1's four mandatory effects — and it is the whole reason a fifth backend does not
mean a fifth `core`.

## V3 · What reaching it adds — all additive

### V3.1 · An extern language

`@extern(java, …)`, and a row `java → jvm` in `ffi.md` F1's table. D77 already
says adding a language is additive and that nothing is reserved, so nothing is
reserved here either. The implementation file is `src/Ext/<Name>.java`, and the
check is **better than JS's**: the compiler generates a Java interface the file
must implement, so `javac` checks arity and types statically, as the C header
does in F1's table.

What the name `java` means — Java source, or any JVM language that produces a
class satisfying the interface — is decided with the backend.

*Amended 2026-12-29.* The row names a class with its package, and its file is at
that path, `src/Ext/org/example/Clock.java` (Dnene257, `m6-jvm.md` §JV18). `javac`
compiles it, and the compiler holds each row to the class file's methods, not an
interface, which static methods cannot implement (Dnene260, §JV21).

### V3.2 · A runtime value

`jvm` on D24's axis. **Where it sits is the one real design question**, and it
is left for the backend:

- a sibling of `node` and `beam` under `any`, with its own capability packages;
  or
- **under `os`**, beside `linux`, `darwin` and `windows`, because `java.nio`
  can implement `portable-core.md` P5's portable file, directory, environment
  and process API. A JVM build could then use `os` packages that ship a `java`
  extern, and the two axes already give the right error for one that does not
  (runtime compatible, target not).

### V3.3 · F2 and F3 rows

Scalars, `String` and `byte[]` cross as themselves. Two edges the table must
state:

- **`null`**, which can arrive wherever a reference type crosses inbound, and is
  a boundary crash.
- **A Java record's generated `equals` is not Geng's `Eq`.** Measured:
  `new R(-0.0).equals(new R(0.0))` is `false` and `new R(NaN).equals(new R(NaN))`
  is `true`, because a record compares a `double` component with
  `Double.compare`. D26 says `-0.0 == 0.0`. So a generated class carries an
  `equals` and `hashCode` derived from Geng's instance, or a Java collection
  keyed by a Geng value disagrees with a `Dict`.

### V3.4 · Embedding

D7's counterpart for a JVM host is simpler than C's: one collector, so no handle
table, and D21's no-abort rule is a `catch`. D15's pure entry points carry over.
Not needed for the first JVM release.

## V4 · What the backend will have to solve — known now

None of these is a design change. They are recorded so the survey that starts
the backend does not rediscover them.

### V4.1 · String order and lone surrogates

`String.compareTo` is UTF-16 code-unit order. Measured:
U+1F600 compared with `"\uFFFF"` is `-10178`, where codepoint order puts the
emoji after. This is JS's problem exactly (`DESIGN.md` §3.2) and takes JS's fix.
A Java `String` also holds a lone surrogate (`"\uD800x"` has length 2), so F3's
UTF-16 validation applies inbound, as on JS.

### V4.2 · The 64 KB method limit, and `core`'s tables

A static array literal compiles to bytecode in the class initializer, one
store per element, and a method is limited to 64 KB of code. Measured with
`javac` 21 (`bench/jvm/table_limit.py`): **a `static final int[]` or `long[]`
literal fails with `code too large` at about 8,200 elements when its values
need a constant-pool entry**, and at about 9,450 when they are below 100 and
take a shorter instruction. The exact count moves by a few dozen with the
values. The limit is per initializer, so every table in one class shares it.

`core` already has tables of that size. `Unicode.Tables` is 8,374 element lines
across its arrays, and `String.Ryu.Tables` is 1,236 `UInt64`s, so emitted as
literals into one class `Unicode.Tables` sits at the limit, and the next Unicode
version could put it over. The backend emits large
constant arrays as encoded class resources or string constants decoded at load
— what every JVM compiler with generated tables does — and Core needs nothing
new, since a literal `Array` never promised to be initialized by code. The same
limit bounds a very large generated `when`, and the constant pool is limited to
65,535 entries per class.

### V4.3 · Float layout

`Double.toString` is shortest round-trip since JDK 19 (JDK-4511638), but its
layout is not R5's: measured, it writes `1.0E-7`, `1.0E-6`, `0.001`, `1.0E7` and `1.0E21`,
switching to an uppercase exponent below 10⁻³ and at 10⁷. R5 switches below
10⁻⁶ and above 10²⁰. D29's Ryu port is what the JVM uses, as on every other
backend; `Double.toString` is not an intrinsic for it.

### V4.4 · Emitting

Java source through `javac`, or bytecode directly. The first is D3's argument
replayed — portable, debuggable, a toolchain already everywhere — and is where
to start. Java has no `goto`, and D80's join points are still expressible,
because a jump is only in tail position inside the join that binds it:
a labelled block with `break` for a join, `while (true)` with `continue` for
D82's loop. Whether `Low` is shared with it is the same question `wasm.md` W4
asks for WasmGC, and both should be answered together.

Module names collide as class files on a case-insensitive filesystem (`HTML` and
`Html`), so the emitter mangles; D171's ASCII module names make that a small
job.

### V4.5 · Java library dependencies

A JVM package that wraps a library needs that library, and `packaging.md` has
no story for a host ecosystem's dependencies — not Maven's, and not npm's or
hex's either. On JS and the BEAM that gap has been survivable. On the JVM it is
most of the benefit, so it cannot stay open once the backend is built, and the
design should be one per extern language rather than a Maven special case.

## V5 · The check — what no decision may foreclose

This is what D173 is for. **When a decision is taken for M2 onward, it is held
against a typed, host-GC'd target with no tail calls and 64 KB methods**, and a
decision that fails it says so in its own record. Concretely:

1. **`core` has no `@externPure` without a Geng body** (D73 as D338 amends
   it). A new `core` function is a primitive with a backend implementation or
   it is Geng source — never a host file that only some backends have. The
   three it has, `Json.Value.parseWith`, `Bytes.Decode.guard` and
   `String.shortestDigits`, are host fast paths and a host guard over Geng
   bodies.
2. **No semantics rests on guaranteed tail calls or `goto`.** Tail calls stay a
   backend mechanism (D14 on C, native on WasmGC, a trampoline on the JVM), and
   Core's control flow stays expressible as structured jumps (D80's tail-position
   rule is what makes that true; loosening it breaks this).
3. **`Low` does not become C-shaped.** D4's condition already forbids leaning on
   C features with no IR analogue; the JVM and WasmGC are the two consumers that
   would notice, and neither has pointers, unboxed stack structs or `setjmp`.
4. **Nothing observable depends on pointer identity or address tricks.** Every
   `==` is `Eq` (D141), and that must remain so.
5. **The extern language table and D24's runtime axis stay open-ended.** No
   closed enumeration of languages or runtimes goes into the wire format, the
   package artifact (K4) or `geng.toml` in a way a new value would break. As of
   2026-09-13 there is none: `schema/geng/core/v5.proto` has no target or
   language enum, and D50 derives `target` rather than storing it.
6. **The transient's thread confinement (§N7.1) is not native-only.** A JVM FFI
   calls in from whatever thread it likes, so the owning-thread check holds on
   every multi-threaded runtime, not just the M3 `os` one.
7. **A portable API never assumes a UTF-8 representation** (D8, restated,
   because the JVM is the second UTF-16 host).
8. **The host-dependency design, when it comes, is per extern language** (§V4.5).

`docs/open-items.md` carries these as a standing constraint beside §N7's.

## V6 · Sequencing

`DESIGN.md` §5's list gains **M6 · JVM**, after M5's WASM. It starts, like every
milestone piece, as a survey that measures (`java -version` for the floor —
JDK 21 is the first LTS with virtual threads, and a reasonable one to assume)
and answers §V3.2 and §V4.4 before code.

## V7 · Corpus obligations

Deferred to M6 with the backend, named now:

- The full conformance corpus, as for every backend.
- `corpus/accept/deep-recursion` on the JVM, through the trampoline, with stack
  exhaustion reported as a Geng-shaped crash from a caught `StackOverflowError`.
- `corpus/accept/jvm-large-table` — a literal `Array` of more than 9,500
  elements compiles and reads back (§V4.2).
- `corpus/accept/jvm-java-extern` — a package with only `@extern(java, …)`
  declarations builds against the generated interface and runs.
- `corpus/accept/string-compare-codepoint-order` already holds JS to codepoint
  order; it runs on the JVM unchanged (§V4.1).
