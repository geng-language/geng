# M6 · The JVM: applications, plugins and Android, a survey

Status: **survey, written 2026-12-28 on nene, on the branch `jvm`, before any
backend code; six of its seven questions decided the same day** as Dnene243 to
Dnene248 (§JV9), and Ghidra added (§JV4.1). Step 1 has run
(§JV11), and step 2, the primitives, is done (§JV12 to
§JV14), and of step 5 the scheduler and `main` (§JV15). **Step 4 is done**
(§JV17 to §JV22). `jvm.md` has the
position (D173) and what was known in September; this is the survey its §V6 says
M6 starts with, and it adds what `jvm.md` does not cover: class files, plugins
for a Java host, and Android.

Gilbert asked for three outputs: a JAR that is an application, a JAR that is a
plugin for another program, Jenkins the example, and an Android app by way of
Java bytecode. D173 puts the JVM after WASM; starting now would amend that
order, and Dnene243 does. He then named a second plugin host, Ghidra.

**How to reproduce.** `bench/jvm/survey/run.sh` fetches its tools into
`.harness-work/` and runs six probes. OpenJDK 21.0.13 and 25.0.5, D8 9.6.3,
aapt2 and apksig 9.5.3, Jenkins 2.580.3 LTS, Ghidra 12.2. **No probe contains
compiled Geng**: each is Java or a class file written in the shape a Geng
backend would emit, so what they establish is what the platforms accept.

---

## JV1 · The answer: all of them are possible

| output | shown | not shown |
|---|---|---|
| an application JAR | the shapes run on 21 and 25 | — |
| a Jenkins plugin | Jenkins loaded the `.hpi`, found its extension, saved and reloaded a job using it, and ran the build step: `SUCCESS` | a Pipeline step; a configuration form |
| a Ghidra extension | Ghidra found its analyzer and its tool plugin, and ran the analyzer over a native program | the tool plugin in the GUI |
| an Android app | a 12.7 KB APK built with no Gradle and no Android Studio; its v2 and v3 signatures verify; `aapt2` reads its launcher activity | **that it runs**: there was no device or emulator |

They are one backend. A JVM build ends in class files; an application, a
plugin and an APK are three ways to package them, and Android's adds D8, which
turns class files into the DEX its runtime loads.

## JV2 · Emit class files, not Java source

`jvm.md` §V4.4 leaned to Java source through `javac`. **This survey leans the
other way**, for a reason that did not exist in September: `Geng.C.Low` is
built, and it already decides most of what a class file needs.

| a class file needs | `Low` has |
|---|---|
| the type of every local at every branch target (the `StackMapTable`) | a shape on every binder, parameter, join parameter and result |
| `int`, `long`, `float`, `double` or a reference | `I1` `I2` `I4`, `I8`, `F4`, `F8`, `P`: `P` is `Object` and a `checkcast` |
| jumps | `XJoin` and `XJump`, which are `goto`; Java source needs labelled blocks |
| closures as classes with fields | lambdas already lifted, with their captures |
| mutual tail calls in constant stack | D14's groups, `XBounce` |
| methods under 64 KB | a bound on returns per function (D784), though not on bytes |
| line numbers | `XAt`, a Geng file and row, so a stack trace names Geng source |

What source would cost instead, measured: `javac` overflows its stack on a call
nested 1,000 deep unless started with a larger one (`-Xss512m` compiles
10,000). Its speed is no objection: 144,400 lines of Geng-shaped Java took 1.0
to 1.3 s.

What class files buy besides: a build with no Java extern needs no JDK, only a
JRE to run the result, and a stack trace is in Geng's lines with no mapping.
The JVM's verifier checks the types of every class it loads, which is a test of
the backend nobody has to write.

**A shortcut for the first step.** A class file of version 49 or 50 needs no
`StackMapTable`: one with a loop and none ran on 21 and on 25, and D8 took it
without a warning. From 51 the JVM refuses it with a `VerifyError`. So the
writer can start at 49 and gain frames as a later step. It should not stay
there: 49 has the old, slower verifier and no `invokedynamic`.

**What sharing `Low` needs first.** It lives in `c-backend` and is not purely
representational: `XSlot`, `XCallExtern` and the row records are the C FFI's,
the `Dict` colour mask is a C layout trick, and eval/apply assumes C's calling
convention. `jvm.md` §V4.4 and `wasm.md` §W4 both ask whether to share it. Step 1
of §JV8 answers that by trying, not by reading.

## JV3 · Values, held to Android as well

- **Plain classes, not records and sealed interfaces**, which amends `jvm.md`
  §V2's D31 row. The same tree program is 6,112 bytes of DEX written with
  records, sealed types and lambdas, and 3,012 with final classes and an `int`
  tag. D8 does accept the modern form, from Java 21 and 25 both, down to
  `minSdkVersion` 24. It is size and not support that decides it.
- **`Integer` and `Long` boxes only where a shape is `P`.** `Mono`'s shape
  key (`m3-native.md` §NA3) was chosen with this target in mind.
- **A thread of the runtime's own for Geng code**, with a large stack: the
  JVM's default overflows near 24,000 frames (`jvm.md` §V2). Android's
  behavior here is **not measured**.
- **§E18's scheduler on one thread**, as native has it, not a virtual thread
  per fiber. Android 16's `Thread` source, and AOSP's main branch, has
  `isVirtual` and neither `ofVirtual` nor `startVirtualThread`, so a runtime
  built on virtual threads would not be one runtime.

## JV4 · A Java host calls Geng: plugins

A plugin is a library, D619's `runtime = "host"` for a Java caller. What is new
is that a Java host does not call functions. It finds **classes**: with a
superclass, annotations, a constructor it can reflect on, and fields it
persists. Geng has none of those and should not grow them.

**The probe's shape is the proposal.** A short Java file extends the host's
class and calls Geng for the work, as an Erlang supervisor does on the BEAM:

```java
public class GreetBuilder extends Builder {
  private final String who;
  @DataBoundConstructor public GreetBuilder(String who) { this.who = who; }
  @Override public boolean perform(AbstractBuild<?, ?> b, Launcher l, BuildListener out) {
    out.getLogger().println(Greet.greet(who));   // Geng
    return true;
  }
  @Extension public static final class D extends BuildStepDescriptor<Builder> { … }
}
```

`javac` compiles it against the host's jars and the Geng library's, and with
that Jenkins's own annotation processors run. That matters: an extension is
found through `META-INF/annotations/hudson.Extension`, a **serialized Java
object** the SezPoz processor writes. A Geng compiler generating plugin classes
itself would have to write that format.

Found on the way, for the packaging:

- **The plugin's manifest goes in the inner jar too.** With it only on the
  `.hpi`, Jenkins loaded the plugin and its descriptor and then refused to load
  or save any job using it (`ForbiddenClassException`). A plugin that seems
  installed and cannot be used is the failure to test for.
- JDK 23 and later run annotation processors only when asked (`-proc:full`).
- Jenkins has required Java 21 or 25 since 2.555.1, so class files for it are
  version 65 or lower.

Gradle, IntelliJ and Minecraft plugins have the same shape. Jenkins comes first
because it runs headless in a gate.

### JV4.1 · Ghidra

The same design works, and Ghidra asks for less of it. An extension is a
directory (a zip, to install one) holding `extension.properties`, an empty
`Module.manifest` and `lib/*.jar`. The probe's has an analyzer and a tool
plugin, each a Java shell over a Geng-shaped class, and Ghidra's own
`analyzeHeadless` ran the analyzer on `/bin/true`.

| | Jenkins 2.580.3 | Ghidra 12.2 |
|---|---|---|
| finds a class by | an index an annotation processor writes | its name's ending, `Analyzer` or `Plugin`, and its superclass |
| annotations | read by processors at build time | `@PluginInfo`, read at run time |
| Java | 21 or 25 | **25** at least |
| its classes load in | a loader for each plugin | **Ghidra's own loader** |
| a gate | headless | headless for analyzers and scripts; a plugin's window needs a display |

- **The floor of 21 stands.** Ghidra needs 25 to run, and it ran class files of
  version 65. One JAR serves both hosts.
- **Two Geng extensions share one namespace.** Ghidra loads every extension in
  its own class loader, so two carrying a class of one name get whichever comes
  first, and each would carry the runtime, `core` and specialized copies of
  both, from builds that need not agree. It is `m3-embed.md` §EM8's two
  libraries in one process. *Leaning: a library build puts every class it
  writes, the runtime's included, under a package named for the library.* An
  application does not need to. *Dnene276, §JV27.* Jenkins would never show it.
- **An analyzer may look absent and be switched off.** Ghidra disables every
  analyzer but its own on a Java class file, which was the probe's first input.
- **A project's path may hold no directory starting with a dot**, so a gate
  cannot keep one in `.harness-work/`.
- A plugin's window is Swing, whose calls belong on one thread. Whether Geng
  gets a view package for it, as Android needs, is not asked here: a shell can
  draw the window and Geng can hold its model.

## JV5 · Android

**The build is five programs and took under 2 s**: `javac` for the shell,
D8, `aapt2 link`, zip, and apksig. D8 and apksig are JVM programs, aapt2 is
native, and all three are on Google's Maven repository. `geng` can run them as
it runs `erlc` and `clang`, with no Gradle.

The probe did not use the SDK. It compiled against Robolectric's build of the
framework, because `android.jar` comes with a license Gilbert has to accept.
That jar lacks `java.lang.Object`, for which D8 printed one warning.

**The user interface is the real work, not the bytecode.** `browser` is the
model: a view as a value, a diff, and an update function. Under it:

- *Android's own views* (`LinearLayout`, `Button`), driven by a diff in the
  package. The probe's counter is this by hand. Views are ordinary objects.
- *Jetpack Compose* is out: `@Composable` functions are rewritten by a Kotlin
  compiler plugin, and calling them from other bytecode means copying an
  unpublished convention.
- *A `WebView` over the `browser` package* works with little new code, and
  needs no JVM backend at all.

An `Activity` is a class the system creates, destroys and creates again, on
rotation for one, so §JV4's Java shell is needed here too. One generic shell
belongs in the package, so an app writes no Java. State that outlives the
activity is a design question for that package's own survey.

**The alternative is native.** The C backend could build for Android's NDK, and
for puritty-like programs that draw everything themselves it may be better.
But every platform call would cross JNI, and the collector would have to be
ported. For an app of ordinary widgets the JVM is the shorter road.

**Getting an app to people**, outside Geng's control: Google Play has required
new apps to target API 36 since 2026-08-31, and Google's developer verification
began in four countries on 2026-09-30 and goes worldwide in 2027. Installing
over `adb` stays open.

## JV6 · The runtime axis

`jvm.md` §V3.2 left this open between a sibling of `node` and a child of `os`.
Android settles part of it: it has no `java.net.http` and no virtual threads,
and a desktop JVM has no `android.*`. So, as `os` stands over `linux` and
`windows`:

```
any ── jvm ─┬─ jdk        applications, and plugins for a Java host
            └─ android
```

A package at `jvm` promises both. `os` stays separate at first; a `java` row
for `os` packages is worth a survey once something needs it.

## JV7 · What it touches, and the branch it is on

The `compiler` branch is about to remove the Haskell front end (`m4-self-host.md`
P5 step 5). A JVM target adds `java` to the extern languages, a target and
runtimes to Core's schema, the front, the manifest and the reports, and **each
of those has a Haskell copy today**. So:

- This branch leaves the front, `core-wire` and the schema alone until step 5
  lands and is merged here.
- The first steps need none of them: a backend package reads a stage
  directory, and one written for `native` holds the same Core.
- Dnene243 to Dnene250 are this branch's, and Dnene251 and Dnene252 are
  `main`'s (`m1b-bracket.md` §E19, §E20). Dnene253 to Dnene260 are this
  branch's again (§JV17, §JV18). **The next decision on any branch is
  Dnene258**, since all of them number on nene.

*2026-12-29: the Haskell is gone (`m4-self-host.md` §SH94) and `compiler` is
merged here, so step 4 is open. `harness/jvm.py` after the merge: 255 of the corpus's
340 cases pass, 85 are skipped, none fails, and D8 takes all 267 JARs. Of the
native gate's 14 programs 12 run; the two that came with the merge hold
literals of more than 64 KB, which §JV14 refused and §JV16 writes.*

## JV8 · The steps

Each ends in something that runs.

1. **A spike** (*done 2026-12-28, §JV11*): `internal/jvm-backend`, class files of version 49 from `Low`,
   over a pure corpus case (integers, a custom type, a closure, a loop, a join).
   Answers whether `Low` is shared, moved or forked, and measures the result
   against node and native (`bench/languages`).
2. **The primitives** (*done 2026-12-28, §JV14*), a runtime in Java compiled once and carried by the
   compiler, then the pure corpus. The runtime is held to API 26 from the start.
3. **Frames and version 65** (*done in step 1*), large tables as resources (`jvm.md` §V4.2), a
   byte bound on methods.
4. **The front**: `java` rows, the target, the runtimes. *After `compiler`'s
   step 5.*
5. **An application**: §E18's scheduler and `main` (*done 2026-12-28, §JV15, before step 4*), a runnable JAR, the whole
   corpus, a gate.
6. **A library, then Jenkins, then Ghidra**: Java-callable exports,
   `src/Ext/*.java`, host jars on the class path, an `.hpi`; the two probes
   become gates, with Geng in them. Ghidra is little more once Jenkins works,
   but for the shared namespace (§JV4.1).
7. **Android**: the probe's APK with Geng in it, on an emulator; then the user
   interface package, from its own survey.

Maven dependencies (`jvm.md` §V4.5) are needed by step 6 in a small form: a
list of jars, as `erlang-libraries` is a list of directories. Resolving
coordinates and their transitive dependencies can wait.

**The two risks.** Step 1 could find that `Low` is too much C's to share, and
then the backend carries a lowering of its own. And Android's user interface is
a project of `browser`'s size, which no part of the backend makes smaller.

## JV9 · The decisions, 2026-12-28

Gilbert agreed with the survey's leanings.

- **Dnene243 · The JVM goes before WASM**, amending D173. D173 deferred it
  because nobody had a use for it, and now there are three: Jenkins, Ghidra and
  Android.
- **Dnene244 · The backend writes class files, from `Low`**, not Java source,
  amending `jvm.md` §V4.4. Step 1 tests it: if `Low` proves too much C's to
  share, this one is asked again.
- **Dnene245 · A plugin's classes are Java shells** calling Geng, and Geng gets
  no way to declare a Java class.
- **Dnene246 · The runtime axis is `jvm` over `jdk` and `android`** (§JV6),
  answering `jvm.md` §V3.2.
- **Dnene247 · The floors are Java 21 and Android API 26.** Jenkins sets the
  first; 26 is where Android gained `java.nio.file`.
- **Dnene248 · Jenkins before Android**, after plain applications.
  *Amended by Dnene259, 2026-12-29: Ghidra, then Android, then Jenkins.* The
  first application is a Ghidra analyzer of Geng's own native binaries, in a
  repository of its own, `ghidra-geng`, and the second is puritty on Android. A binary built
  with its symbols is the answer key for the same one stripped, and Ghidra runs
  headless, so what the analyzer recovers can be scored.

**Still open:** the Android SDK, for `android.jar` and an emulator, needs its
license accepted by Gilbert, before step 7; and the class names of a library
build (§JV4.1), before step 6: *answered by Dnene276, §JV27*.

## JV10 · Not measured

- The APK running on anything; startup, and size once `core` is in it.
- Geng's speed on the JVM beyond §JV11's five programs.
- Deep recursion and thread stack sizes on Android.
- R8, the shrinker, which reflection-using shells need rules for.
- A Pipeline step in Jenkins, whose state must be `Serializable`.
- Two extensions of one class name in Ghidra: that they share a loader is
  measured, which one wins is not.

## JV11 · The spike: `Low` is shared

Step 1, 2026-12-28. `internal/jvm-backend` writes class files from
`Geng.C.Low`, and `harness/jvm.py` runs `harness/native/`'s twelve programs
through it: integers, floats, records, custom types, patterns, closures, partial
application, mutual recursion, a recursion ten million deep, and `core`'s own
strings and arrays. **Eleven of the twelve print their authored answer**, on Java
21 with every class verified, and D8 takes each JAR at API 26 with no warning.
The twelfth is below. The programs are pure: there is no `main`, scheduler or
extern yet.

**`Low` is shared, as it stands.** Nothing in it had to change. The JVM backend
imports it, its lowering and two of its modules, which `c-backend` now exposes,
and never reads a `Core.Type`, as `Geng.C.Print` does not. The emitter is 2,100
lines and the class file's writer 650. Dnene244 holds. What was C's, and what it
cost:

| in `Low` | on the JVM |
|---|---|
| the `Dict` node's owner in its color's spare bits | kept: the same three helpers, with no write barrier, as methods of the node's class |
| `XAdapter`, what the runtime calls a callback through | `null`: the runtime calls a closure boxed |
| `XSlot`, `XUnslot`, `XCallExtern`, row records | refused; the externs are step 4's, and the row records are not looked at |
| eval/apply | `geng/Call` has a method per signature the program calls, overridden by the closures that have it |

And what the JVM wants that `Low` does not say. A function has no home module,
so its class is taken from its body's first location. An array's length has no
element shape, so it is read by reflection. Neither stopped anything; both are
fields to add when step 2 finds they matter.

**Frames were not worth putting off.** §JV2's shortcut, version 49 with none,
was not taken. `Low` is scoped, so the locals where branches meet are the ones
in scope and the stack is what it was when the node was entered. The one rule
this asks for is that an object is made by a static method given its fields,
since a frame cannot fall between `new` and its constructor without naming the
unfinished object.

**Stack traces name Geng.** A failure under the JVM reads
`geng.m.app.FullReservation.g_app__FullReservation__deep(FullReservation.geng:26)`.

### Speed

`bench/jvm/run.py`, each program whole from start to end, `--optimize`, the best
of three on a Ryzen 9 9950X:

| program | native | node | JVM | JVM processor | MiB: native, node, JVM |
|---|---|---|---|---|---|
| `fib`, calls | 1.04 s | 3.96 s | 1.19 s | 1.19 s | 20, 50, 60 |
| `dict`, five trees of a million keys | 0.64 s | 1.28 s | 0.68 s | 0.78 s | 77, 307, 158 |
| `fold`, closures over arrays | 2.57 s | 4.08 s | **1.34 s** | 1.43 s | 39, 239, 941 |
| `loop`, floats | 0.53 s | 0.53 s | 0.53 s | 0.54 s | 20, 53, 62 |
| `words`, splitting and counting | 0.50 s | 0.93 s | 0.53 s | 1.21 s | 166, 274, 771 |

The JVM is never slower than node here and is within 15% of native in four of
five. In `fold` it is almost twice as fast as native; why was not looked at, and
it may be something native can have. The memory is the collector's choice of how
rarely to run, under a 2 GiB limit: with `-XX:+UseSerialGC`, run once each,
`fold` takes 1.10 s and 337 MiB, and `words` 0.55 s and 470 MiB. Starting costs
little: `records` takes 0.02 s whole. This is a fast desktop machine, and it says
nothing about Android.

§JV12 has `fold` since: 1.06 s, and where its memory went.

### What step 2 has to answer

- **Which `String`** (decided in §JV12). `full-reservation` keeps a million prefixes of one string
  alive. Native's share a buffer (D703); a `java.lang.String` shares nothing, so
  they are 500 GB of copies, and the program runs out of memory. Appending in a
  loop is quadratic for the same reason. A Geng string class with a shared
  buffer fixes it, and then every string handed to Java is converted.
- **Which `Array`** (measured in §JV13). A plain Java array is what the spike has. It has no slice
  and no room to push into, so an `Array.slice` copies.
- **How long a method may be.** HotSpot does not compile one past 8,000 bytes of
  bytecode (`DontCompileHugeMethods`, on by default in 21), which is well before
  the 64 KB the format allows. Nothing here is that long; the harness prints any
  that is. *Bounded since §JV30, in this backend and not in the lowering.*
- **The rest of the primitives.** The spike has the ones its programs call.

## JV12 · Memory in a fold, and which `String`

Step 2's first two questions, 2026-12-28. The first is answered and built; the
second is measured, and decided as Dnene249.

### Where `fold`'s 941 MiB came from

**It was garbage nobody had collected, and half of it was the runtime's fault.**
After each collection between 1 and 13 MB was live. From `-Xlog:gc*`:

- **The runtime boxed.** `Array.range` calls a closure for each element through
  `tr_generate`, which went by `Object[]` and `Integer`. That was half of the
  8.8 GB the program allocated. `geng/Fn` now has the two signatures the runtime
  calls closures at, and a closure of one overrides it, as `geng/Call`'s are.
  Allocation is 4.25 GB, all of it the arrays, and the time went from 1.34 s to
  1.06 s.
- **The heap starts large, and G1 fills it.** Java's first heap is a 64th of the
  machine's memory, here 964 MB. The arrays are 4 MB each, which G1 calls
  humongous, over half of a 1 MB region, and puts in the old generation; it let
  about 850 MB of heap fill before collecting.

So the size is the setting's, not the program's:

| `fold`, after the fix | wall | resident |
|---|---|---|
| Java's defaults | 1.09 s | 730 MiB |
| `-Xmx2g` | 1.06 s | 500 MiB |
| `-Xmx2g -Xms16m` | 1.25 s | 2,108 MiB |
| `-Xmx64m` | 0.95 s | 85 MiB |
| `-Xmx32m` | 0.95 s | 81 MiB |
| `-Xmx2g -Xms16m -XX:+UseSerialGC` | 1.12 s | 88 MiB |

A small limit is no slower here. A small first heap under G1 is the worst of
all, so it is not the setting to reach for. An application's launcher can choose
(step 5). A plugin lives in its host's heap, which the host has sized, and there
what matters is how much is allocated, which the first fix halved.

### Which `String`: a rope, not a `StringBuilder`

The question was whether the compiler could turn append loops into a
`StringBuilder` and leave every string Java's own.

**It could, for few of the places that grow a string.**
`bench/jvm/strings/survey.py` reads two programs' `Low` after native's passes,
the compiler and puritty, and counts places. It finds the ones in the programs
below that it should.

| what grows | compiler | puritty |
|---|---:|---:|
| a loop's own variable, not read in the round | 11 | 5 |
| a loop's own variable, read or passed on in the round | 5 | 6 |
| a field of a record a loop carries | 5 | 4 |
| what a function's call of itself answers | 42 | 4 |
| a lambda's parameter, a fold's step among them | 89 | 22 |

Only the first row is the rewrite as proposed. The third needs the field to have
another type, the second needs the functions it is passed to changed too, and
`Json.Value.encodeLoop`, which hands its string to `escapeString`, is one of
those. The last two rows are no loop, and most of them are small. The survey
counts places, not how often they run.

**A string can instead be two things at run time.** The emitted code holds every
string as an `Object`, so the runtime may answer something other than a
`java.lang.String`, and only `geng/Str` knows. Two were tried beside Java's own,
with the same class files: a **rope**, which is two strings not yet put
together, as V8 has, put together once at the first read; and a **buffer** that
several strings are prefixes of, as native has (D703). An append whose result is
under 256 units copies in both.

`bench/jvm/run.py --strings`, wall time, the best of three:

| program | native | node | Java's | rope | buffer |
|---|---|---|---|---|---|
| `back`, grown at its end, 200,000 times | 0.00 | 0.02 | 1.00 | 0.05 | 0.03 |
| `front`, at its start | 0.00 | 0.02 | 1.01 | 0.05 | 2.25 |
| `record`, in a fold's record, 50,000 | 0.01 | 0.03 | 0.43 | 0.06 | 0.05 |
| `reads`, its end read each round, 50,000 | 0.00 | 0.05 | 0.17 | 0.31 | 0.16 |
| `prefixes`, a million alive | 0.05 | crashes | out of memory | 1.60 | 1.60 |
| `small`, five million short strings | 0.79 | 0.66 | 0.49 | 0.50 | 0.51 |

- **The rope mends every shape but `reads`**, with no proof and nothing for the
  compiler to find. It is the only one of the three that does both ends.
- **It costs ordinary strings nothing measurable.** Processor time over nine
  runs, median: `small` 0.469 s with Java's and 0.473 s with a rope; `words`
  0.680 s and 0.663 s. The threshold matters: at V8's 13 units `small` took
  0.673 s.
- **`reads` stays quadratic**, as it is on node: a read puts the string
  together and the next append starts again. The rope is about twice Java's own
  there, since it copies the characters twice.
- **Handing one to Java is a `toString`**, free for a string that is already
  Java's, and one copy, once, for a rope. So Jenkins, Ghidra and Android still
  get a plain `String`, and one from them is used as it is.

**Dnene249 · Geng's string on the JVM is Java's `String`, or a rope until it is
read.** Gilbert, 2026-12-28. An append whose result is 256 units or more answers
a `geng/Str.Rope`; its first read puts it together and lets its halves go.
Everything handed to Java is a `java.lang.String`. With it `full-reservation`
passes, and all twelve of `harness/native/`'s programs do. Since then
`run.py --strings` calls the rope `jvm`, and Java's own strings `jvm java`.

## JV13 · Which `Array`

The same comparison for arrays, 2026-12-28. **`Array`'s documentation decides
half of it**: on JavaScript and natively a push is O(1) amortized and a slice
O(1), and `popFirst` in a loop is linear (D703). A Java array alone gives none
of these. So there are two candidates, and Java's own is timed beside them as
what a read can cost at best. All three are the same class files with another
`geng/Arr`:

- **hybrid**: a Java array, or a `View` of part of one. An append and a slice
  answer a view, by native's rules: written into the room past the end or before
  the start where there is any, and copied where a slice is of four or fewer or
  would keep over four times itself alive.
- **object**: always a `View`, so one path for every read.

`bench/jvm/run.py --arrays`, wall time, best of three (of two for the last four):

| program | native | node | Java's | hybrid | object |
|---|---|---|---|---|---|
| `push`, 100,000 | 0.01 | 0.02 | 1.00 | 0.04 | 0.04 |
| `front`, 100,000 | 0.00 | 0.03 | 1.00 | 0.03 | 0.03 |
| `walk` by `popFirst`, 100,000 | 0.00 | 0.03 | 1.00 | 0.05 | 0.04 |
| `halves`, slices down to one | 0.45 | 0.68 | 0.44 | 0.44 | 0.40 |
| `small`, a million arrays of four | 0.28 | 2.18 | 0.27 | **0.27** | 0.39 |
| `matrix`, arrays in arrays | 0.30 | 0.50 | 0.26 | **0.26** | 0.31 |
| `whole`, three billion reads | 1.07 | 3.72 | 0.61 | **0.61** | 1.13 |
| `views`, the same of slices | 1.07 | 8.83 | 0.61 | 1.25 | **1.13** |
| `sum`, half of each | 1.07 | 3.21 | 0.61 | 1.34 | **1.12** |

- **A read of an array that is not a view costs what Java's does.** That is the
  hybrid's case for itself: `whole` is at Java's speed and nearly twice native's.
- **A view's read costs twice that**, 0.4 ns where it was 0.2, and a loop that
  meets both kinds pays it for both. The object pays about as much always.
- **Small arrays are what the object loses on**: `small` takes 1.4 times as long
  and 164 MiB to 101.
- **In whole programs there is little between them.** Processor time, median of
  seven under the serial collector, Java's, hybrid and object: `fold` 0.920,
  0.921, 1.022 s; `words` 0.673, 0.679, 0.685; `dict` 0.691, 0.690, 0.691.
- **At the edge with Java** the hybrid hands over an array that is not a view as
  it is, and copies a view. The object can do the same, but must wrap what comes
  the other way.

**Dnene250 · Geng's array on the JVM is a Java array, or a view of part of
one.** Gilbert, 2026-12-28. It is one file, `runtime/geng/Arr.java`.

**Both share storage between values**, so a mistake is a wrong answer and not a
crash. `harness/jvm-runtime/Model.java`, which `harness/jvm.py` runs, holds
`Str` and `Arr` to plain copies: random appends, slices and transients from
values made before, every value still what it was at the end, then the same from
eight threads starting from one set. A room check loosened, a lock taken out and
a rope's halves swapped each fail it.

**Not answered here.** None of this has run on Android's runtime, where the cost
of an `instanceof` in a loop may differ. (An `Array UInt8` was an `int[]` when
this was measured; it is a `byte[]` since §JV14.)

## JV14 · The rest of the primitives, and the pure corpus

2026-12-28. Every primitive but the scheduler's (`task_*` and `source_*`, §JV8's
step 5) is written, and `harness/jvm.py` runs the pure cases of `corpus/accept`
that native runs without `os`: **195 of 205 give their authored answer**, on Java
21 with every class verified, and D8 takes each at API 26 with no warning. All 12
of `harness/native/`'s still do.

**The ten that do not run need a `c` row**, which is an extern and step 4's:
eight read JSON, through `core`'s `geng_core_json_repeats_key`, and two hand
values across the boundary. (Since §JV15 the eight run, and the
harness skips a case by the rows it names and not by a list.)

How each kind is held:

- **`Array UInt8` and `Array Int8` are `byte[]`, the 16-bit ones `short[]`.** A
  value of either is an `int` with its sign extended, as native holds it.
- **`Bytes` is an `Array UInt8`**: a `byte[]`, or §JV13's view of one. So a slice
  of `Bytes` is O(1) by the same rules, and `Bytes.fromArray` copies nothing.
- **`Bytes.Owned` is `Bytes`.** What it promises natively is a buffer given
  back early, and there is none to give.
- **`BigInt` is `java.math.BigInteger`**, whose quotient, shifts and bits are
  Core's already.
- **A builder learns its element at the first write**, since an empty one's is
  not always known.

**A method holds 64 KB of code, and three things in the corpus passed what a
branch can cross**, two of Unicode's tables and a literal of 58,460 bytes
(`jvm.md` §V4.2 foresaw it):

- A literal of 64 integers or more is a string constant the runtime reads, one
  or two bytes for most elements where storing each is seven or more of code.
- A top-level value is two methods: one computes it, and a short one reads it,
  so no branch crosses the first and HotSpot can put the second where it is
  used.
- The limit is now held where it is: 32 KB for a branch, 65,535 bytes for a
  method. A literal of more than that which is not of integers was refused, with
  its name and size, until §JV16.

**The corpus reaches 3 in 5 of the runtime's 240 methods**, since most are one
primitive at one of eight shapes. Two checks hold the rest, both in
`harness/jvm.py`:

- `harness/jvm-runtime/Prims.java` runs them against Java's own ways to the same
  answer, random and seeded: builders and arrays of every shape against
  `ArrayList`, UTF-8 against Java's decoder, integers against `BigInteger`. Of
  ten bugs planted in the runtime it catches all ten.
- Each method's types are held to native's prototype in `geng_prim.h`, since a
  difference would be a `NoSuchMethodError` in the first program to reach it.

`bench/jvm/run.py`'s times, and its `--arrays`, are as §JV12 and §JV13 have them.
**Not measured**: programs that spend their time in `Bytes` or `BigInt`.

## JV15 · The scheduler, and `main`

2026-12-28. A `Task` runs on the JVM, and so does a program with a `main`: **244
of the accept corpus's 329 cases pass, none fails, and 85 are skipped**, on
`run.py`'s new target `geng-jvm`. D8 takes all 256 JARs `harness/jvm.py` makes.

**`runtime/geng/Task.java` is §E18 on one thread**, after native's `geng_rt.c`:
the same nodes, frames, batches, waits, scopes and sources, D377's give-back and
Dnene122's commit and carry among them. It is a third of the size, since three
things native builds are Java's already:

- A value of any shape is an `Object`, so a slot is a boxed value, and a function
  is called boxed. No adapter is needed, and the one `Low` hands over is null.
- Memory is Java's.
- The loop has only timers to wait for. **Nothing else can wake it yet**: a row
  that answers from a thread of its own (`geng_post_*` natively) needs a queue
  the loop waits on, which comes with the first such row.

**`core`'s rows are the runtime's, `geng/Core`**, one method for each `c` row by
that row's own name: `Console`, `Process`, `Time`, `Random`, `Bytes` and the two
of `Json`'s. It is a stand-in. When `core` has `java` rows (step 4) they are
these methods under their own names, and the list in `Geng.Jvm.Prim` goes. With
them §JV14's eight JSON cases run.

**The 85 skipped**, each measured by what the backend refuses and not by a list:

| cases | why |
|---|---|
| 41 | need a feature `geng-c` lacks too, JavaScript's rows most of them |
| 25 | reach a row of `os`: files, processes, sockets, the arguments, the exit status |
| 19 | reach a `c` row of the case's own, or of `log` or another package |

So a program can compute, print, sleep and use every task combinator, and
**cannot yet read its arguments, set its status or open a file**. Those are
`os`'s rows.

**How the scheduler is held.** Beside the corpus, `harness/jvm-runtime/Tasks.java`
has the rules whose corpus cases bring a `c` row of their own: a late or second
answer ignored, a cancel's own task waited for, a release run once, an event
given back to the front. Sixteen bugs were planted in `Task.java`, and the two
together catch all sixteen.

Measured, with startup, best of three (s):

| program | native | node | JVM |
|---|---|---|---|
| five million `andThen`s | 0.05 | 0.11 | 0.13 |
| 300,000 `concurrent`s of three | 0.10 | 0.09 | 0.14 |

**Two costs of Java's own:**

- Running out of the 1 GiB stack ends as D489 says, with its message and status
  1, but HotSpot takes 3.9 GB of its own to unwind the frames.
- Java lets its heap grow to a quarter of the machine before it collects. The
  corpus's bounds on peak memory hold under `-Xmx64m`, which is how they are run.

**Not held to Android here.** `Process.work` uses `java.lang.management`, which
Android does not have, and D8 does not say so: it is given the JDK as its
library and not Android's. Step 7 has to check the runtime against `android.jar`.

**Found on the way, on every backend, and fixed 2026-12-28.** Two gaps at
`bracket`'s edges, both from §E18 itself, and so on native, node, the BEAM and
here alike:

- **A kill after `acquire` has answered and before the process next stepped**
  never released. `spawn (bracket (say "acquired") …) |> andThen kill` printed
  `acquired` and not `released`. An acquisition that has been answered has now
  acquired (Dnene251, `m1b-bracket.md` §E19).
- **A kill while a release handler waited** abandoned the rest of the handler. A
  handler once begun now runs to its end, and the kill waits for it (Dnene252,
  §E20).

The other three were fixed on `main` (`0b9e1387c`), whose §E19 and §E20 state the
rules, and this one here. **What `main`'s next merge owed on this branch** came
with the merge of `compiler` on 2026-12-29:

- The front end and the JavaScript backend here are in Geng too, so `main`'s
  change to `Generate/CoreJS/Prim.hs` was also made in
  `internal/js-backend/src/Geng/Js/Text.geng`, and the recorded JavaScript under
  `harness/js/` recorded again.
- The two corpus cases, `bracket-killed-after-acquire` and
  `bracket-killed-while-releasing`, came with it. They pass on `geng-jvm`.

`harness/jvm-runtime/Tasks.java` holds both rules on the JVM too, in nine rows. The runtime from before the change stops at the first of them.

## JV16 · A long literal is filled by methods of its own

2026-12-29. `main` brought two programs whose literals pass 64 KB of code:
records each holding an array, `Maybe` arrays, an array three deep, and records
of characters (67,608 and 72,876 bytes). The C backend had the same shape as a
function clang took over a minute on, and fills such a literal in functions of
at most 512 of its nodes (Dgmk140, `m4-test-gaps.md` §TG6.16). **The JVM backend
does the same by the same rules**, which moved to `Geng.C.Low.Reading` for both:

- An array literal of constants, records, constructors and arrays only, larger
  than 512 nodes, is made empty and handed to `NAME$0`, `NAME$1` and on, private
  static methods beside the one it is in, each storing its part.
- One naming a local or calling something is still written where it is, and is
  still refused past 64 KB. So is a class of over 65,535 constants.
- A long array of integers is a string, as before.

All of the native gate's programs run, 15 with `literals-in-functions`, which has
such literals in a function, a closure and a trampolined pair. Generated ones
passed too: 12,000 records in one literal, one whose items are each over a part,
and floats, strings, `Bool`s and constructors. D8 takes them all. The C written
for three of the programs is the same bytes as before the rules moved.

## JV17 · Step 4 surveyed: `java` rows, the target and the runtimes

2026-12-29. What `harness/jvm.py` does by hand, `geng make` is to do: a project
says `target = "jvm"`, its packages have `java` rows, and a JAR comes out. The
names are decided: the language `java` and its files `src/Ext/<Name>.java`
(`jvm.md` §V3.1), the target `jvm`, and the runtimes `jvm` over `jdk` and
`android` (Dnene246). An application says `jdk`, as a native one says `os`.

### What it touches

| where | what |
|---|---|
| `schema/` | `ExternLanguage` in Core's schema and the build record's, `Target` in Core's. Each gains a value within its version, as `RUNTIME_HOST` did |
| `core-wire`, `passes` | the two types, their codes, `Link`'s tag and the passes' choice of rows |
| `front` | the language in the canonical module, its lowering and its dump; the checks of a row's names; the target's name and language; four reports |
| `std/compiler`, `compiler-node` | the runtime axis, what each runtime implies, the manifest's targets |
| `c-backend`'s `Low` | picks `c` rows by name in four places, which has to be a parameter |
| the command line | `make`, `run`, `init`, `test`, the help and the documentation's list of targets |
| `core`, `log`, `test` | 21 `java` rows, one for each `c` row: 17, 3 and 1 |

`os` has 80 `c` rows and is step 5's. The other standard packages with rows are
for one host, or have Geng bodies.

### What was found

- **`core`'s rows cannot come first.** A compiler that does not know `java`
  refuses to parse them, and the `app` that is there builds the next one from
  this tree's `std`. So the front learns the language in one commit and the rows
  come in a later one. A build from stage 0 is not affected: stage 1 uses the
  released compiler's own standard library.
- **A JAR needs nothing new to write.** It is a zip, and `compression`'s gzip
  already gives an entry's deflated bytes, its CRC and its length, inside a
  header and a trailer of fixed size.
- **`Low` does not say what crosses.** A string, an array and a record are all
  shape `P` in an `ExternRow`, and a row's Java has to be handed each as
  something. Its types are at hand where the row is read, in `Low.Names`.
- **`javac` takes 0.33 s** for one file against the runtime's classes, and 0.46 s
  for the whole runtime. A JDK is 574 MB, and the runtime's classes 91 KB. A
  small program's JAR is 92 KB and runs in 0.05 s.

### The decisions, 2026-12-29

Gilbert agreed with the four leanings.

- **Dnene253 · `any` includes `jvm`.** A package at runtime `any` that lists no
  `target` promises every target, the JVM among them, so one with `js`, `erlang`
  and `c` rows and no `java` one lists its targets from then on. A target `any`
  left out would be a second meaning of the word, and a Geng body (D222) is a way
  to serve all of them. It takes effect when `core` has its rows, since `core`
  itself would not serve `any` before.
- **Dnene254 · A row's Java sees Java's types where it has them**: `String`,
  `byte[]`, `int`, `long`, `double` and `boolean`; a function as `geng.Fn`, a
  `Task` as `geng.Task`, and the rest an `Object` that is not looked into. The
  runtime's own values are a rope for a `String` and a view for a slice of
  `Bytes`, and neither is shown. This is D192's rule for JavaScript. The cost is
  putting a rope together at the call, which its first reader pays anyway.
- **Dnene255 · A JDK is needed only when a package in the build has Java of its
  own.** The compiler carries the runtime's classes compiled, `core`'s rows among
  them, so a program over `core` alone is built with no Java installed. `log` and
  `test` are packages with Java, so `geng test` needs `javac`, as it needs `erlc`
  on the BEAM. Rejected: carrying the runtime as source, as the C's and the
  Erlang's are, which needs `javac` for every build.
- **Dnene256 · `javac` checks a package's Java against its rows**, with a class
  the compiler writes that calls every row at its declared types, compiled beside
  the package's file and left out of the JAR. A missing method or a wrong type is
  an error before anything runs. *Amended by Dnene260 (§JV21): the compiler reads
  the class file instead.* This amends `jvm.md` §V3.1, whose interface for
  the file to implement is something static methods cannot do.

### The order

1. The language and the target, from the schema to the front and its reports,
   with `corpus/reject` cases. Nothing uses them yet. *Done, §JV18.*
2. The runtimes, the manifest and `geng init`. *Done, §JV19.*
3. `Low` with the language a parameter, what crosses, and the 21 rows. The
   runtime's stand-ins in `Geng.Jvm.Prim` go. *Done, §JV20.*
4. `geng make` and `geng run`, and the checks of a package's Java. *Done, §JV21.*
5. `harness/jvm.py` over `geng make`, a JDK in devbox, and the gate. *Done,
   §JV22.*

**Not looked at:** `geng test` on the JVM, which needs a runner package as the
other targets have; Android's build, which is step 7's; Maven dependencies.

## JV18 · The language `java` and the target `jvm`

2026-12-29, step 4's first part. `@extern(java, "org.example.Clock", "now")`
parses, is checked, and is carried to the backends in Core; the target `jvm` has
a name and a code. No backend reads either yet, and no manifest can ask for the
target.

**Dnene257 · What a `java` row names.** A class and a public static method of it.

- **The class is written as Java writes it**, its package's parts and then its
  own name, `org.example.Clock`, or its own name alone. Its file is at that path
  under `src/Ext`, `src/Ext/org/example/Clock.java`, since `javac` wants a public
  class in a file of its name. This amends the `src/Ext/<Name>.java` of `jvm.md`
  §V3.1 and §JV17: a JAR has one flat set of class names, and two packages with
  a `Clock` are kept apart by Java's own means.
- **A package's part begins with a lowercase letter and the class with a
  capital**, then letters, digits and `_`, and none is a keyword of Java's. So a
  nested class (`$`) and a name outside ASCII are refused.
- **The classes under `geng` are the runtime's**, and only `core` names them. A
  package's file there would be in the JAR twice.
- **A row may not have Java hand Geng a value at a type variable**, D421's rule
  for Erlang. The wrong value would be a `ClassCastException` wherever it was
  first used. A declaration with an `erlang` row as well gets Erlang's report.

The schema's two enums gain a value each inside version 7, `EXTERN_LANGUAGE_JAVA`
at 3 and `TARGET_JVM` at 4, as `RUNTIME_HOST` was added: an older reader refuses
the value by its number. The build record's schema gains the first.

`Geng.Pass.defaults` gives the JVM native's passes, since its backend reads the
same `Low` (Dnene244).

**Until `core` has its rows, `any` is still the four targets**, so a module whose
only row is `java` with no body serves none of them.

Held by `reject/extern-java-class-name`, `extern-java-class-reserved`,
`extern-java-method-name` and `extern-java-variable`; by `accept/extern-java-row`,
whose rows every target passes over for their bodies; and by four values in
`harness/reports/errors/canonicalize`. `reject/extern-unknown-language` had
`java` as its unknown language and now has `rust`. The recorded reports that moved
are those that list the languages.

`harness/jvm.py` afterwards: 256 of 341 cases pass, 85 are skipped and none
fails. The new one is `accept/extern-java-row`, by its bodies.

## JV19 · The runtimes `jvm`, `jdk` and `android`

2026-12-29, step 4's second part (Dnene246). `Compiler.Runtime` has the three,
and a manifest can say `target = "jvm"`:

| runtime | a package may declare it | an application |
|---|---|---|
| `jvm` | yes: it runs on both Javas | no, there is no program for both |
| `jdk` | yes | yes, with `target = "jvm"` |
| `android` | yes | refused as not built, until step 7 |

Each implies the target `jvm` and no other. `geng init --platform=jdk` writes
such an application with a `Main` that says hello, or a package.

**What happens then, for now.** `geng make` refuses the program: `core`'s
externs have no `java` row, and the report names them. The refusal for a target
with no backend is behind it, for when they have.

- **The list of all targets was written out six times**, four of them in the
  documentation commands. Those four now ask `Runtime.impliedTargets Any`, so
  that Dnene253 is one change in `std/compiler` and one in the front, whose list
  is `Target.everything`. `harness/docs.py` keeps its own.
- **The report that says which targets a language serves had no `java`.** §JV18
  missed it. It says so now, and four reject cases' texts moved.
- **Stage 0 could not have built this.** The command line reads `Runtime.Jdk`,
  and Geng 0.1.0 compiles it against its own `compiler` package. `stage1.sh`
  copied two modules of that package under another name (`m4-self-host.md` §SH93); it
  copies all of `std/compiler`'s and `std/compiler-node`'s `Compiler` modules now,
  so a later change to either needs nothing more. Stage 1 builds in 49 s.

Held by `reject/runtime-node-for-jvm` and `reject/runtime-android-not-built`, and
by three tests in `std/compiler`.

## JV20 · `core`'s rows, and what crosses to a package's Java

2026-12-29, step 4's third part. `core` has 17 `java` rows, `log` three and
`test` one, and a program's `java` rows are what the JVM backend calls. The table
of `c` symbols it stood on is gone. `Low.Lower` takes the language whose rows it
lowers, and the C backend gives it `c`.

**Dnene258 · What crosses a `java` row.** The types D192 lets cross to
JavaScript, refused with the same words (`EXTERN TYPE DOES NOT CROSS`), as these
Java types:

| Geng | Java |
|---|---|
| `Int`, `UInt32`, `Int8`, `UInt8`, `Int16`, `UInt16`, `Char` | `int`: a `UInt8` is 0 to 255, a `UInt32` its bits, a `Char` its code point |
| `Int64`, `UInt64` | `long`, a `UInt64` its bits |
| `Float`, `Float32` | `double`, `float` |
| `Bool` | `boolean` |
| `String`, `Bytes` | `String`, `byte[]` |
| `Array` of those, or of a `Handle` | an array: `int[]`, `String[]`, `String[][]`, `byte[]` for 8 bits, `short[]` for 16, `Object[]` for a `Handle` |
| a function | `geng.Fn`, whose `call(Object...)` takes and answers Java's boxes |
| a `Task` | `geng.Task` |
| a `Source` | `geng.Task.Source`, with `emit` and `close` |
| a `Handle`, a type variable, an `Array` of a variable | `Object`, not looked into |
| `{}` as a result | `void`, or anything at all from a `Task` |

- **What Java hands back is held to its type** (`ffi.md` F3): a narrow integer is
  wrapped, and a surrogate `Char`, a `String` that is null or has a lone
  surrogate, a null array, and the wrong box from a `Task`, a callback's argument
  or a `Source`'s event each end the program with `extern Case.wrongNull: the
  implementation gave null where the type says String`.
- **An array may be the one Geng reads**, not a copy, in both directions, as
  `Bytes` is on JavaScript (D202), so neither side writes to it afterwards. An
  `Array Bool` and an array of strings, bytes or arrays are copied.
- **`core`'s own rows take the runtime's values as they are.** Their class is
  `geng.Core`, which no other package may name (Dnene257), and it knows a rope.
- **A `Source` is emitted into on the program's own thread.** The scheduler has
  no way yet to be entered from another, which is step 5's.

`geng/Cross` does the converting, from a code the backend writes for each type.
A row of scalars calls no more than a method or two of it.

**Dnene253 is in effect**: `any` is five targets, in the front, in `std/compiler`
and in the documentation commands. No standard package had to change its
manifest. A package at runtime `any` with externs and no `java` row is refused
until it lists its targets.

**`log`** writes JavaScript's line to standard error. **`test`** catches a crash
and an exhausted stack in the thunk, and nothing else, so a fault of the
backend's still ends the run with its trace.

**What it found.** `Low` made a name from a row's symbol, `class.method` at
first, so two rows sharing a method at two types could not be told apart. A `java`
row is known by its extern's global name now.

Held by `accept/ffi-java`, 46 lines over every type in both directions, by
`reject/extern-java-does-not-cross`, and by a check in `harness/jvm.py` that
`core`'s rows and `geng/Core`'s methods are the same set, since `javac` will not
see those. Four cases that had `js`, `erlang` and `c` files have Java too, and
`log-lines` runs through `log`'s.

**What was recorded again.** A row is a line, so `core`'s later lines moved:
`core`'s proof was run again over the same goals, all proved, and
`compiler/core-proved` names the new `core`; one source map moved with it. The
documentation fixtures, the refusals and the two semver cases that list targets
have `jvm` in them.

`harness/jvm.py`: 261 of 342 cases pass, 81 are skipped and none fails; all 15 of
the native gate's programs run. **`test`'s row has not been run**: nothing builds
a test program for the JVM until `geng make` does.

## JV21 · `geng make` and `geng run`

2026-12-29, step 4's fourth part. A project at `runtime = "jdk"` and `target =
"jvm"` builds to one file, `app.jar` unless `--output` names another, that `java
-jar` runs, and `geng run` builds and runs it. `Terminal.Jvm` is the build, after
`Terminal.Beam`'s shape.

- **A program with no Java of its own needs no JDK to build** (Dnene255). The
  runtime's classes are carried compiled, in `Geng.Jvm.Runtime`, which
  `harness/jvm.py --embed` writes, and the backend writes class files and the JAR
  itself. The program that says hello is a JAR of 53 KB, built
  in 2.5 s with nothing cached and 1.7 s again, with the gates running beside it.
- **`javac` runs before the backend**, over every `src/Ext/**/*.java` of the
  build's packages, for Java 21 and against the runtime's classes. It is
  `GENG_JAVAC`, or `JAVA_HOME`'s, or `PATH`'s; `geng run`'s `java` is found the same
  way, with `GENG_JAVA`.
- **The JAR is the same bytes for the same program**, held by two builds with a
  cache each: its files are sorted and dated 1980. It is deflated by `compression`'s `gzip`, whose wrapping holds the
  CRC-32 a ZIP file wants. The command line brings it: stage 0 has no
  `compression` for a package to import, which the `stage0` gate found.
- **A module with no `main` is refused** (`NO MAIN`). A library for Java to call is
  step 6's.

**Dnene260 · A `java` row is held to the class file, not by `javac`.** Dnene256 had
the compiler write a class that calls every row, for `javac` to refuse. `javac`
would widen for it: a method that takes a `long` compiles where a row gives an
`int`, and the JVM, which finds a method by its exact descriptor, does not find it
when the program runs. So the backend reads the compiled class's own list of
public static methods, and a row with none that matches is `JAVA EXTERNS DO NOT
RESOLVE`, which names the extern, writes the method it wants in Java, and lists
what the class has by that name. Only the rows a program reaches are held.

**`geng test` is refused** for a `jdk` project, `NO TEST RUNNER`, where it would have
written a runner for node.

`run.py`'s `geng-jvm` is a build by `geng make` now, and passes what it did before:
261 of 342 cases, 81 skipped, none failing, and D8 takes all 276 JARs. `jvm.py`
also runs eleven projects by hand, one for each refusal and two that work, and
holds the carried classes to the runtime's source. It hands `harness/jvm-backend`,
the driver, only the native gate's programs, whose roots are not a `main`.

**Not done:** a name in two packages' Java is `javac`'s duplicate class, not a
report of ours. A Java library from Maven has no way in. And a build compiles
every package's Java each time.

## JV22 · A JDK in devbox, and the gate

2026-12-29, step 4's fifth part, and the step is done. `devbox.json` pins
`jdk21_headless`, 21.0.12.1, at the nixpkgs commit the C and Erlang tools are
pinned at: 412 MB to fetch, 565 unpacked. It has no AWT, so the survey's Jenkins
and Ghidra probes still name JDKs of their own.

`harness/jvm.py` is the gate `jvm`, the twenty-seventh. `gates.py`'s `run` leaves
`geng-jvm`'s cases to it, since it hands their JARs to D8. Two things it passed
over quietly before are held now: D8's JAR is fetched, by its SHA-256, where a
machine without it skipped D8; and the classes the compiler carries are compared
with what the pinned `javac` makes, where only their source was.

**Every gate ran**, and 26 of the 27 passed. `scaling` failed on `source/nesting`
`KIND=parens`, the front end's instructions, 7.27 and 8.07 at the two steps where
the bound is 6 and a series fails when both are over. It is not the JVM's:

| 1 in n parentheses, above n = 2 | `main` | `jvm` | `jvm`, 256 MB nursery |
|---|---|---|---|
| 256 | 29.1 M | 24.1 M | 4.5 M |
| 1,024 | 165.8 M | 175.2 M | 24.1 M |
| 4,096 | 1,393.5 M | 1,413.1 M | 465.8 M |
| steps | 5.70, 8.40 | 7.27, 8.07 | |

`main` was over at the second step, and the bytes allocated are the same on both
to 12 KB. A collection falling at another moment moved the first. Most of it is
each minor collection scanning a deep stack (`m3-scaling.md` §SG10.3). The rest is
the front end's own: its bytes grow 5.8 and 8.9 times, which was not looked into
and is in the register. The series is in `harness/scaling/expected.tsv`.

## JV23 · `os` on Java, surveyed, and its files

2026-12-30, the first part of `os`'s `java` rows (Dnene261). Files, directories,
arguments, variables, the exit status, random bytes and paths work on Java, and
the scheduler can be woken by another thread. Children, connections and signals
are marked `@targets(native)` until their rows are written.

### What was measured, on JDK 21 on Linux

| asked | Java 21 |
|---|---|
| a path that is not text in the locale | `Path.of` refuses it, and under `LC_ALL=C` refuses `é`. A `file:` URI's `%FF` is the byte, in any locale, both ways |
| a listed name that is not UTF-8 | the `Path` holds the bytes, `toString` shows U+FFFD |
| an argument or a variable that is not | U+FFFD, and under `LC_ALL=C` for each byte of `é` too. `/proc/self/cmdline` and `environ` have the bytes |
| an argument to a child under `LC_ALL=C` | `é` is sent as `?`, with nothing said |
| what failed | five exceptions of their own; the rest is `strerror`'s text, **in the user's language**. No `errno` |
| a pipe | no way to ask whether it is ready |
| a FIFO | the open waits for the other end |
| a time before 1970 with a fraction of a second | **sets 1970**, with nothing said |
| a file made longer | no call for it |
| a lock | the process's (`fcntl`), where native's is the handle's (`flock`): neither sees the other's, and closing any handle on the file lets it go |
| an open file's owner, or its metadata | by its path alone |
| a working directory that was removed | Java does not start |

### The decisions

- **Dnene266 · A failure's code on Java is the program's own.** Java has no `errno`,
  so a code is a kind and which of the texts met so far. The kind is the
  exception's class, or its text's. A text that is not one of the English ones
  known is asked about once, by failing on purpose in the four ways that say which
  words this machine uses for `NotADirectory`, `IsADirectory`, `InvalidPath` and
  `StorageFull`. Under a Slovak locale those are told apart. What cannot be
  provoked, `EPERM` and a disk quota, is then `Other`.
- **Dnene267 · A path crosses as its bytes, by a `file:` URI** where it is not
  ASCII. The arguments and the variables are read from `/proc`. On a system without
  it they are Java's text in UTF-8.
- **Dnene268 · What may wait is a thread's.** A regular file is read and written in
  place, as natively (D527). A FIFO, a device, standard input and later a child's pipe
  have at most one read and one write under way, each on a daemon thread. A read
  that is given up goes on, and what it reads is kept for the next one (D1045); on
  standard input for the next one by any handle. A pipe takes a whole `writeSome` or
  none, as Windows' does (D1049).
- **Dnene269 · Left out of `os` on Java**, by marks, beyond what Dnene261 named:
  `Os.File.tryLock`, `owner` and `handleMetadata`, and `Os.Env.executable`. Java's
  lock would be lost when another handle on the file is closed. `owner` is asked
  of a handle so that what is checked is what is read, and a path's answer is not
  that. A JAR is not a program another can start. Each can come back by a row and
  one line less.

A time Java would set to 1970 is refused with `Other`.

### The loop

`geng.Task.Post` is native's `geng_post` (D897): any thread sends it what the
program's thread is to do, in order. One that is not done or closed is a wait, so
the program has not stalled; a quiet one is not (D774). `Task.start` runs a row's
work on a thread and hands back what it answers. A fault there ends the program,
as one in a row does. A turn of the loop is the first timer due and what had been
sent by then, so neither can hold the other.

### Held by

- `os-env`, `os-exit`, `os-exit-status`, `os-filesystem`, `os-non-utf8-name`,
  `os-no-file-leak`, `os-path`, `os-stack-crash` and both `os-directory-watch`
  cases, natively and on Java, with the same expected output. The rows of two of
  them that only native has moved to `os-handle-native` and `os-env-terminal`.
- `os-file-edges`, new: 34 answers where Java's own calls smooth something over, a
  separator after a file's name, the empty path, a lengthened file. Native gave
  them first; Java differed on one, the time before 1970.
- `os-standard-input`, new: a read that lost a race, and another handle after it.
  Windows' native `os` fails it and is in the register; the case is POSIX's.
- `harness/jvm-runtime/Tasks.java`: posts from eight threads in order, a flood of
  them beside a timer, a late answer, a stall.
- By hand, since a case needs a child to make them: a FIFO read and written with the
  other end late, a write given up, a reader gone, a stall beside an abandoned read,
  `LC_ALL=C` and Slovak. `os-fifo` holds the first of those once children work.

These are the first marks in the standard library, 42 of them, and the first
package with two runtimes.

**Differs from native**: a watched directory that is moved away is `Gone` within a
second, since Java does not say so and its path is asked. `setTimes` needs the
right to read the file, since Java opens it. **Not run**: Windows, for which the
rows have their branches (paths as WTF-8, no `/proc`), and macOS.

## JV24 · `os` on Java: children

`Os.Process`'s rows, over `ProcessBuilder`. What was measured, JDK 21 on Linux:

| Java | so |
|---|---|
| takes the program, arguments and variables as text in the locale's encoding, and sends `?` for what is not in it | Dnene270 |
| stops reading a child's output when the child ends: a child of the child that wrote later was lost | Dnene271 |
| a child `SIGKILL` ended and one that ended with 137 both answer 137 | Dnene272 |
| `error=2`, `13` or `20` is in a failed start's message, whatever the language | the failure's kind |
| starting `true` and waiting: 0.34 ms with its own pipes, 0.70 ms with one named pipe; `mkfifo` of 32: 7.5 ms, once | |

- **Dnene270: words that are not text in the locale go through `sh`.** The program
  is `/bin/sh -c` and a script of ASCII, in which `printf` makes each word from
  octal and `exec` runs the program with them, by `env -i` when variables are given.
  The child is the program itself, with the same id. Whether the file is there and
  can be executed is asked first, or `sh` would start and end with 126 or 127 where
  native fails to start. Words that are text go as they are.
- **Dnene271: a child's pipes are named pipes**, made 24 at a time by `mkfifo` in a
  temporary directory only this user reads, and each deleted once both ends are
  open. A read then ends when every writer has closed, as native's does, and closing
  a handle ends a read under way. Windows has its own pipes from Java.
- **Dnene272: a signal's end is `ExitedWith` 128 and its number.** `KilledBy` never
  happens on Java. To answer it for 137 would be a guess.

A child's end is a quiet post until something waits for it (D774).

**Differs from native**: the above; a name given twice among the variables is there
once, with the first value, since Java's are a map and `env` keeps one; a signal the
program was started ignoring stays ignored in the child; no terminal. The first two
are `divergence.txt` in `os-process-run`, `os-process-spawn` and `os-euc-kr`.
**Needs** `/bin/sh`, `env` and `mkfifo`, which POSIX has.

**Held by** those cases, `os-process-many-arguments`, `os-process-reaped`, `os-fifo`,
`os-file-fifo-write`, `os-stalled-beside-child`, and `os-process-words`, new: bytes no
encoding has, each failed start with them, late output, sixty children at once. It
found two mistakes in the `sh` route, a word that begins with a dash and a file that
cannot be executed. **Not run**: Windows and macOS.

## JV25 · `os` on Java: connections

`Os.Net`'s rows. `Os.Net` itself is unchanged: it still races the addresses of a
name (Happy Eyeballs) over the same small rows.

- **Dnene273: connections never block, and one thread with one selector says when
  they are ready.** The program's thread reads, writes and accepts, as native's does
  with `poll`, so `writeSome` answers what the connection takes and a read that lost
  gives its bytes back. A thread for each connection, as a pipe has (Dnene268), would
  have made both an approximation.
- **Dnene274: a close answers when the system has closed.** A channel a selector
  knows is closed only at the selector's next turn: a listener's port was still taken
  just after `close`. The selector's thread closes it and then answers.
- Names are asked for on a thread. `os` tells Java to keep the system's order of a
  name's addresses, where Java puts IPv4 first, and not to keep answers, where Java
  keeps one for 30 s and a failure for 10. Java reads those once, so in a host that
  has looked a name up already they are the host's.

| on loopback, nene | native | Java |
|---|---|---|
| a round trip of a byte, of 10,000 | 3.5 µs | 14 µs |
| 1 GB in writes of 1 MB | 108 ms | 186 ms |

**Differs from native**: `limitUnsent` does nothing, as on Windows, since Java has no
`TCP_NOTSENT_LOWAT`. What a failed lookup was is read from the C library's words, so
in another language than English every one is `NotFound`. An address in brackets, and
an empty name, which Java would take, are `NotFound` as natively.

**Held by** `os-net`, `os-net-local`, and `os-net-edges`, new: a full connection, a
close under what waits, a reset, a lost accept, two hundred at once, a port free
again. By hand: a Unix socket's exchange with a server in Python. **Not held**: a
connection timing out or unreachable, whose kinds are by Java's class and words.

## JV26 · `os` on Java: signals

`Os.Signal`'s rows, over `sun.misc.Signal` (Dnene261), called by reflection, since
`javac` warns of its name and `geng make` would have shown nine warnings to every
program with `os`. The handler, on a thread of Java's, posts the number.

- **Dnene275: a signal Java keeps makes `listen` fail, naming it, as on Windows**, and
  nothing is taken. `SIGQUIT` always is, since Java prints its threads for it, and
  `SIGHUP`, `SIGINT` and `SIGTERM` are under `java -Xrs`. `Quit` is not marked
  `@targets(native)`: what can be listened for depends on how `java` was started too,
  so a program has that failure to handle anyway.

**Differs from native**: a `SIGUSR2` nobody listens for does not end the program, as
Java uses it for itself. Java starts a thread for each signal, so two different ones
sent close together may arrive in either order.

**Held by** `os-signal`, whose rows about native's two threads moved to
`os-signal-masks`, and `os-signal-quit`, new, with a `divergence.txt`.
`os-race-give-back` runs on Java too now, with a child's pipe where it had a terminal,
which moved to `os-race-give-back-terminal`.

`os` is complete on Java but for what it leaves out by marks, 19 of them: terminals,
and §JV23's `tryLock`, `owner`, `handleMetadata` and `executable`.

**Next**: step 6, plugins.

## JV27 · Step 6 surveyed: a library for a Java host

*Status: designed 2026-12-30, and 2 and 4 agreed by Gilbert the same day. Built: §JV28.* `ghidra-geng` is the first user (Dnene259): Ghidra finds a Java class ending in `Analyzer`, and that class, a
shell of a page (Dnene245), calls Geng for the work.

### What was measured

A program's JAR, `os-net-edges`'s, and small Java programs, on JDK 21, nene.

| question | answer |
|---|---|
| can the runtime move to another package? | yes: the names in each class's constants were rewritten, 1,299 of them in 34 ms, and the program ran under `my.lib` with `-Xverify:all` |
| what does a 1 GiB stack cost? | a new thread with one, started and joined, 26 µs, as one with 1 MB; work handed to one kept thread, 3.4 µs |
| how deep does a host's thread go? | 18,000 to 59,000 small frames, against millions on Geng's own |
| may several threads call in? | ropes and arrays are written for it (§JV12, §JV13), top-level values are **not**: `done_` is a plain field, so a thread could see it set and the value still null |

### The design

1. **A library is `runtime = "host"` with `target = "jvm"`**, D619's row for
   another target: one module, no `main`, what it exposes is what Java calls, each
   of one type, and the same refusals (D622, D623). `geng make Lib
   --output=lib.jar`.
2. **Dnene276: every class goes under a package the manifest has to name**,
   `java-package = "org.example.lib"`: the module is `org.example.lib.Lib`, with a static method for
   each export, and the runtime and the program's own classes are under
   `org.example.lib.geng`. It answers §JV4.1's two extensions in one loader. A
   package's own Java that names `geng.Task` is rewritten with the rest. No default:
   a library with no name of its own is the fault to avoid.
3. **Values cross as Dnene258 has them**, both ways and checked: numbers, `String`,
   `byte[]`, arrays of those, functions. A record, a `Maybe` or a custom type is a
   class of the library's with a method for each field and one that says which
   constructor, as `m3-embed.md` §EM18 has in C. An analyzer's answer is an array of
   records, so this is needed and not a refinement.
4. **Dnene277: a call runs on a thread of Geng's with the 1 GiB stack, and the caller waits**,
   as D615 has it on a stack of its own. Recursion that works in a program works in
   a library. Several calls run at once, each on a thread, kept for the next. The
   price is some microseconds a call, so a shell hands over a whole function's bytes
   and not one byte at a time.
5. **A crash is an exception the caller gets**, `GengException`, unchecked, with the
   crash's text, and the library goes on. An exhausted stack or heap is one too.
   Nothing calls `System.exit`.
6. **No `Task` in an export**, as D620, so no scheduler runs in a host yet, and `os`
   is not for a library. An analyzer needs none: Java reads the program and Geng
   answers. Jenkins's build steps will want them.
7. **The shell is the application's own Java**, `src/Ext/**/*.java`, compiled with
   the library against `java-libraries = [ … ]`, a list of jars and directories, as
   `erlang-libraries` is. For Ghidra those are its `lib` directories.

The order: 1, 2 and 5 with scalars; 3's records; 7; then `ghidra-geng`'s first
analyzer, on `/bin/true`'s place in the probe, headless, and a gate that calls the
pure corpus from Java as `embed.py` does from C.

The other way for 4 was the caller's own thread: nothing to pay for a small call, and
a deep recursion throwing at a depth the host chose. A call from Geng back into Java,
through a function an export was given, is then on Geng's thread and not the
caller's, which a shell has to know: Swing, and a host that keeps things by thread,
will notice.

**To fix first**: `done_` becomes volatile, so that a top-level value one thread made
is whole for another.

Sources: [Ghidra 12.2](https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.2_build),
[Jenkins 2.555.1 changelog](https://www.jenkins.io/changelog/2.555.1/),
[Play's target API levels](https://support.google.com/googleplay/android-developer/answer/11926878),
[Android developer verification](https://developer.android.com/developer-verification/guides),
[the Compose compiler](https://developer.android.com/jetpack/androidx/releases/compose-compiler),
[AOSP's `Thread.java`](https://android.googlesource.com/platform/libcore/+/refs/heads/android16-release/ojluni/src/main/java/java/lang/Thread.java).

## JV28 · A library for a Java host, built

*Status: built 2026-12-30, all of §JV27's design, and `ghidra-geng`'s first
analyzer with it.*

An application with `runtime = "host"`, `target = "jvm"` and a `java-package` is a
JAR that a Java program puts on its class path. `docs/user/java.md` is how to use one.

### What Java sees

`Low` had it all already for C (`m3-embed.md` §EM17, §EM18): the exports, a maker and a
reader for each type that crosses, and names for the types. A gate says now which
of those it is and its Geng types, and `Geng.Jvm.Library` writes a class where
`Print` writes C.

| Geng | Java |
|---|---|
| the module `Library` | `final class Library`, a static method for each value |
| `Int`, `Float`, `String`, `Bytes`, `Bool`, `Array Int`, … | as a `java` row has them (Dnene258); `BigInt` is a `BigInteger` |
| a record `Point` | `final class Point`: `new Point(3, 4)`, `p.x()` |
| `type Shape = Circle … \| Rect …` | `sealed class Shape`, with `Shape.Circle` and `Shape.Rect` inside it |
| a type with one constructor | that constructor, as a record is |
| a type whose constructors hold nothing | an `enum` |
| `Maybe Int` | `Maybe_Int`, with `Just` and `Nothing` |
| `Int -> Int` | an interface `Fn1_Int_Int` with one method, `call`, so a lambda is one |
| a type its module keeps closed, a `Dict` | a class with nothing on it, to hold and hand back |

- **Dnene278: a value is held and not copied.** A class of the library's has the Geng
  value inside, and an accessor reads one field, so a tree of any size crosses for the
  price of one object. An **array is copied both ways**: Java may write to its
  own, and to one it was given, and neither is to change a Geng value. (A `java`
  row's still are not, as Dnene258 has it: a package's author is told.) Two values
  that are equal in Geng are two objects to Java, whose `equals` is not Geng's `==`.
- **Dnene279: a custom type is a sealed class and not a tag.** Java 21's `switch` over
  one is held to every constructor by `javac`, which is Geng's own rule. C's `Shape_tag`
  is not there. A constructor with the type's own name is given an underscore
  when there are others, since a class may not have the name of the one it is in, and
  so is a method that is one of Java's words or every object's (`new_`, `hashCode_`).
- Two types of one name in the package, the module's own included, are refused, and
  two methods. A module `Shape` that exposes a type `Shape` is the usual way to meet it.

### How a call runs

- An export crosses its arguments where it is called, so a wrong one, `null` most
  often, is refused with the caller's own trace. Then `Host.apply` runs it on a
  thread of Geng's (Dnene277): a daemon's, with the stack a program has, kept ten
  seconds. A function of the host's that calls the library again is on such a thread
  already and stays on it. Making a value and reading a field compute nothing
  and run where they are.
- `GengException` is what a crash is, thrown anew where the host waits, with Geng's
  as its cause; an exhausted stack or heap is one too. **Whatever a host's own function
  threw goes back to the host as it was.** An interrupt while the host waits is
  still set when the call returns, and does not end it.
- Top-level values are read by several threads now, so the flag that says one is made
  is volatile (§JV27). Two threads may both make one; they are equal.

### Where the classes go

`Geng.Jvm.Move` rewrites each class file's constants: the program's, the runtime's and
the packages' own Java, which goes under `org.example.lib.geng` with the rest. No code is
rewritten, and a class's name in a string is not, so a package that looks its own class
up by text would not find it.

**Dnene280: a library's own `src/Ext` is compiled last, against the finished library.** It
is the shell a host loads by name, and it names `org.example.lib.Library`. So the
runtime's classes are `org.example.lib.geng` to it, not `geng`, and the `java`
rows of the library's own modules, which may name classes there, are held to them
after that compile. `java-libraries` in the manifest is what else it is compiled
against: JARs, or directories of JARs, by the project's directory. They are not
put in the JAR, since a host has its own. The compiler lists a directory's JARs itself,
since `javac` takes no `lib/*` in an argument file: Ghidra's were the first
to be named, and were not found.

`java-package` and `java-libraries` are read by the compiler from the manifest and are not
in `Compiler.Outline`'s `AppOutline`, as `nursery-mib` is not (Dgmk103).

**A package that says `runtime = "host"` now claims both targets**, as `any` claims
all, so one whose rows are only C is refused until it says `target = ["native"]`
or marks its exports (Dnene263). The harness's C++ package was the one here.

### Measured

On JDK 21, nene, by a warm program:

| | |
|---|---|
| a call | 3.1 µs, which is the handing over |
| a record made | 17 ns |
| a field read | 1.3 ns |
| 1,048,576 `Int`s handed over, copied, and summed | 0.4 ms |
| a call from Geng to a Java lambda | 1.8 ns |
| the fixture's JAR | 131 KB |

### The check

The `jvm` gate builds `harness/jvm-library/`, with every kind of value, a package with
Java of its own and a shell, and a Java program beside it calls all of it under
`-Xverify:all`, 2,000 calls from 16 threads among them, and holds each refusal
to its words. Then the corpus's pure cases, 214 of them, are each built as a library and
**all loaded into one Java program by one class loader**, which is what Jenkins and Ghidra
do with plugins, and each is called from four threads. The library's shell implements an
interface from a JAR the gate makes in a directory, as a plugin does. Both failed when
they were given a wrong answer to want or a directory with nothing in it.

### In Ghidra

`ghidra-geng`'s analyzer is a Geng module that reads the C backend's symbols and a Java
shell of about 100 lines. Ghidra 12.2 found it, and ran it with no window on puritty: all 12,463
names and 5,164 strings were as the binary's own symbols have them, in 1.0 s of
Ghidra's 2 minutes. One call hands over every name, as an `Array String`.

Not done: Java's generics for `Maybe` and arrays of one type parameter (each use is a
class of its own, as in C); `equals`; a `Task` in an export (D620).

### Found by its first user

**A type that only an array had was not found**, and the library was refused with "has
an array of {}, which Java has no type for": a `Board` with `cells : Array Cell`, when no export
names `Cell`. `Low` looks for the types that cross by walking from the exports, and an
`Array` had nothing inside it, which is right for C, where a host cannot reach an
item. The walk now goes into an array for Java alone, so C's headers are as they
were. `harness/jvm-library`'s `Board` holds it, with a record, an enumeration and a
custom type that only arrays have. It turned up when `ghidra-geng` read its symbol file
(`native-symbols.md`).

## JV29 · puritty surveyed: a function has to be shorter

2026-12-30. puritty is the first Android program, and its own survey is
`docs/android.md` on its `android` branch. This is what it asks of Geng.
§JV30 is what was built.

**puritty's terminal core gives native's screen on Java**, on all 13 of its
throughput inputs, with no change to its source: a JAR of 0.9 MB, and 0.8 MB
after D8.

**It is 5 to 70 times slower than native, for one reason.** HotSpot does not
compile a method of over 8,000 bytes, and the parser's loop, functions that call
each other made into one method, is 21,683. A second, `dispatchRare`, is 10,989,
and the next is 7,233. With `-XX:-DontCompileHugeMethods` the same JAR takes 1.5
to 2.6 times native's time. §JV11 said that nothing was so long; puritty is.

**The whole app is refused.** All 96 modules compile, and two of these loops are
past the 32 KB a branch can cross: 44,658 bytes in `Main` and 52,157 in the
parser. With the inliner off they are 33,788 and 46,827, so inlining less is not
enough.

**So a method needs a bound of 8,000 bytes that the backend keeps**, by moving
arms of a long `when` into methods of their own. A loop's arm that goes round
again has to say so to the loop, which is the part to design. Android's limit is
10,000 of its own instructions (`kDefaultHugeMethodThreshold` in ART's
`compiler_options.h`); 21,683 bytes of Java's were 4,364 of those.

**The C backend's output runs on arm64**: the same 13 screens under QEMU, built by
`zig cc` against musl. It is the first time it has run there. The collector
needed `NO_GETCONTEXT`, which it sets itself for Android.

**`argparse-os` does not list `jdk`**, so a program on Java that uses `Argparse` is
refused, with a message that offers `argparse-beam`. It asks `Os.Env` whether
output is a terminal, which has no `java` row.

## JV30 · A long function is cut into methods

2026-12-30. **Dnene288 · No method is longer than HotSpot compiles**, 8,000 bytes,
where cutting can help it. `Geng.Jvm.Cut` moves parts of a longer one into methods
of their own, **pieces**, and `Emit` writes them. A function that fits is written
as it was.

**How it cuts.** The function is written whole and measured. If it is too long,
each node of its body is weighed, and from the leaves up, the largest children of
a node that does not fit are moved out until it does. What was written is
measured again, and the target lowered if a method is still too long. A `when` of
more arms than a method could call pieces from is nested first, as D784 does. A
piece takes the locals it reads as parameters.

**A piece may leave.** The C backend's split (D784) moves only what is closed, and
leaves a trampolined group whole, since its tails go round again. Here that is
nearly everything that is too long: puritty's parser is one such loop. So a piece
in tail position may hold a jump to a join outside it, or a bounce to another
member. It writes where to, and the arguments, into an object it was handed
(`geng/x/Exit`), and returns; the method that holds the join reads them and goes
on. That object is made once each time the function is entered, never per round,
and only by a function that has such a piece. What it held is let go of when it
is read, so a long loop keeps nothing alive by it.

A piece whose value is still wanted where it stood may not leave, and is not moved
if it would.

**Measured on puritty's core** (nene, milliseconds for one pass, warm):

| input | native | before | before, with no size limit | cut |
|---|---|---|---|---|
| gitlog | 72 | 1,194 | 105 | 100 |
| ls | 41 | 616 | 59 | 55 |
| cup | 57 | 2,719 | 112 | 77 |
| dense cells | 22 | 1,477 | 54 | 32 |
| unicode | 15 | 66 | 26–35 | 26–34 |
| scrolling | 36 | 1,260 | 64–77 | 48–63 |

It is faster than turning HotSpot's limit off. puritty's whole app, 96 modules
over empty stand-ins for its C, is written, where it was refused: a JAR of 6.5 MB,
no method in it over 8,000 bytes, and 6.1 MB of DEX. The build took 176 s, and
181 s before, when it ended in the refusal.

**On Android it makes little difference.** The same core, in the emulator (Android
16, x86-64), compiled ahead of time: 500 ms cut and 461 not on gitlog, 377 and 369
on cup, 305 and 295 on ls, 180 and 204 on dense cells. ART compiled the long
methods too, and takes 5 to 8 times native's time either way. It is the first Geng
to run on Android: the DEX that D8 makes, with the runtime as it is for `jdk`,
under `dalvikvm64`. What a class Android lacks would do was not tried. On Gilbert's
Chromebook (Pentium Silver N6000, Android 13), the core as a library in a small app
takes 10 to 52 MB a second (puritty's `docs/android.md` AN12).

**How it is held.** Few programs are long enough to be cut, so `GENG_JVM_METHOD_LIMIT`
sets the limit, and the `jvm` gate runs its corpus and the native gate's programs
a second time with 150 bytes, where any function of some size is cut. It found two faults the first day: a piece
that does not leave but holds the join another leaves for had no object to leave
by, and a first guess that rounded to nothing, so that nothing was cut.
`accept/long-loop-split` is three functions that call each other, 50,906 bytes
as one method, which was refused.

**Found with it: a string literal of over 65,535 bytes made a class file no Java
reads.** A constant holds no more. puritty's table of tmux's options is 100 KB, and
the refusals above hid it. Long text is put together from parts of 10,000
characters now, held by `accept/string-literal-long`. A literal in a function is put
together each time it is evaluated, so one that long belongs at the top level.

**Not covered**: a method that is one long run of values no part of which is large,
an array of 2,000 calls say, is cut no further than its items, and is still
refused past 64 KB.

**Two races the gate met, now that it runs the corpus twice at once:**

- **`Os.Net`'s poll ended the program with a `CancelledKeyException`** (§JV25). It told
  a wait that its channel was ready and then used the channel's key, which the
  program could have closed by then. It is done with the key first now, and a
  channel closed meanwhile answers all who waited. `accept/os-net-edges`, 160 runs,
  40 at once: 24 crashed before, and none after.
- **`accept/os-signal-quit` printed a line after the `SIGTERM` that ends it**, since
  Java goes on for a moment. That was the case's own, and it does not print there
  now.

## JV31 · Part of a string, and a terminal

*Status: built 2026-12-30.* puritty's ssh client runs on Java (its `docs/android.md`
AN13), and found both.

**Dnene289 · A slice of a long string is a view of it.** `popFirst`'s documentation
says that walking along a string costs O(n) in all on every target. On Java each
step copied the rest, so `String.trimLeft` of 8 MB did not finish. `Str` has a
third form beside Java's own and the rope: a `Part`, which is a string of Java's,
where it starts in it and how long it is. The rule is an array's (§JV13): a slice under 256 units is
copied, and so is one that would keep over four times itself. A walk's copies
then shrink by four each time, and their sum is linear.

- What reads by an offset (`str_char_at`, `str_next`, `str_eq`, `str_cmp` and so on) adds the
  part's start. `str_find` searches the whole where the part ends with it, as each
  rest does of a string being split. The others make a string of Java's of it, once.
- `Model.java` holds each of those to Java's own answer on random strings, ropes and
  parts. An offset left out of `str_char_at`, `str_find` or `str_eq` fails it.
- `bench/jvm/run.py --strings`, before and after: a new program, `walk`, at 200,000
  characters, 38.04 s and 0.13 s (native 0.10, node 0.07). `small`, `back`, `front`,
  `reads` and `record` moved by 0.01 s at most.
- `String.findLast` in a part copies it once.

**Dnene290 · `Os.Env.standardOutputTerminal` and `standardErrorTerminal` have a
`java` row.** Java cannot ask a terminal its size, so it is 0 by 0, which their
documentation already had for one not given a size. On Linux `/proc/self/fd` says
whether it is a terminal. Elsewhere `System.console()` does for standard output,
and standard error is said to be none. With them **`test-runner-os` and
`argparse-os` serve `jdk`**, so a test program runs on Java unchanged. (`geng test` does
not build one yet.)

**What Android lacks of what we call**, 2026-12-30: every reference in the class
files of the runtime, `os`, `log`, `test` and puritty's ssh crypto, 636 of them,
looked up in the SDK's `api-versions.xml`, for those newer than API 26.

| what | Android | |
|---|---|---|
| `Path.of` | 14 | now `Paths.get`, which every version has |
| `ProcessHandle`, `Process.onExit`, `Redirect.DISCARD` | not listed | `Os.Process` only; answered since (§JV32) |
| `UnixDomainSocketAddress`, `SocketChannel.open(ProtocolFamily)` | not listed | the second is TCP's too, which this table first missed (§JV32) |
| `OperatingSystemMXBean` | not listed | `geng/Core` |
| lambdas, string `+`, records, `List.of`, `String.repeat` | D8's to rewrite | the timing app and the vectors ran on 13 |

This reads names, not behavior: a call that is there may still do otherwise.

## JV32 · A whole app on Android

puritty, 6.5 MB of JAR, runs on Android 13 (its `docs/android.md` AN14). Two calls the
table in §JV31 had passed over as rare ended it at once:

- `Os.Process.currentId`, which a program that writes a file safely asks for;
- `SocketChannel.open(ProtocolFamily)`, which every TCP connection made, and
  `ServerSocketChannel`'s.

**Dnene291 · Where Android lacks a call of Java's, the row asks for it and answers its
absence.** `NoSuchMethodError` and `NoClassDefFoundError` are caught at the call, so Java
runs what it did before, and no row asks which system it is on.

| what | without it |
|---|---|
| `ProcessHandle` | `/proc/self`, and `/proc/<id>` for whether one runs |
| `Process.onExit` | a thread of its own waits for the child |
| `Redirect.DISCARD` | a redirect to `/dev/null`, now on every system |
| `open(ProtocolFamily)` | `open()`, whose channel serves both families there |
| Unix sockets | a failure, as for an address family that is not supported |

The first, and TCP's `open`, have run on Android. Children, listening and the Unix
sockets' failure have not.

## JV33 · `main`'s layout fixes, and random programs on Java

`main` is merged on 2026-12-30, with its fixes for records that extend a variable and for
generic functions a loop captures (`m4-self-host.md` §SH101, §SH103). The first is
what made Java stop with a `ClassCastException`. This backend puts no types for variables
itself, so it needed no change.

`fuzz.py`'s part `layout` (§SH102) now builds each program for Java as well, and all three
must print the same. In the merge's gate 99 programs did.

## JV34 · A watched directory's last changes were lost on Java

`Os.Directory.watch` on Java could miss the last changes before `Gone`. The merge's gates
found it, at load: `corpus/accept/os-directory-watch-gone` had `Removed d, Gone` for
`Removed a, Removed d, Gone`, in both of its runs, and passes 6 times of 6 on a quiet machine.

A key's events are read, and then the key is `reset`, which answers false once the directory is
gone. What came between the two was still the key's, and nobody read it. It is read once
more now, and so is what waits when the path is found to be another directory or none.

**Held**: with a pause of 60 ms before each entry is removed and of 300 ms before the
`reset`, put in for the test and taken out after, the case fails every time without the
fix and passes with it. The gate has no such pause, so it holds this only by chance.
