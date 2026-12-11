# Geng: one language, four runtimes, a compiler you can trust

*A pitch for people who build distributed systems in C++, Python and Rust.*

Geng is a small, statically typed, pure functional language that compiles to
JavaScript, to native executables and shared libraries, to the Erlang virtual
machine (the BEAM), and later to WebAssembly. It is a fork of
[Gren](https://gren-lang.org), which is itself a descendant of Elm, and it
keeps their defining property: **a Geng program has no exceptions, no null, no
mutation and no data races, and the compiler checks all of that.** What Geng
adds is the thing Elm and Gren never had: a way to run that kind of program
somewhere other than a browser.

The design is finished and written down in `DESIGN.md` and `docs/`; the
compiler is not written yet. This document explains why the project is worth
your attention before there is anything to download.

## The pitch in one paragraph

We write distributed systems, and most of our bugs are the same bugs: a value
that was null, an exception nobody caught three layers up, a shared structure
mutated from two threads, a `switch` that didn't handle the new enum case, an
integer that was 64 bits on one machine and 53 on another. Rust eliminates a
lot of this with the borrow checker, at the cost of a large language and a
long fight with lifetimes. Pure functional languages eliminate it differently:
if nothing is ever mutated, there is nothing to race on; if errors are
ordinary return values, there is nothing to forget to catch; if every type is
closed, every `case` is checked for completeness. Geng takes that approach in
a language you can learn in a weekend, and then lets you run the result on the
platform that fits the job, including one that most of us have never used and
that was built for exactly the systems we write.

## What "pure functional" buys you, in our terms

You do not need to know any category theory. Here is what changes in practice.

**Errors are values.** A function that can fail says so in its type, and the
caller has to handle both outcomes or the code does not compile.

```gren
lookup : Dict CustomerId Customer -> CustomerId -> Result Error Customer
lookup customers id =
    when Dict.get id customers is
        Just customer -> Ok customer
        Nothing -> Err (UnknownCustomer id)
```

There is no `throw`, so there is no invisible control flow. This is Rust's
`Result` without `unwrap()` as an escape hatch, and without `panic!`.

**Nothing is mutated.** Every value is immutable. "Modifying" a record
produces a new record and the old one is unchanged. That sounds expensive and
mostly is not (the compiler and runtime are built around it), and it means a
value can be handed to another thread, another process, or a callback with no
lock, no copy and no `Arc<Mutex<>>`. In Geng there is no such thing as a data
race on program data, because there is no shared mutable state to race on.

**Every `case` is exhaustive.** Add a variant to a type and every place that
matches on it fails to compile until you handle it. This is the feature
people miss most when they leave Rust for Python, and it is the whole language
here, not a lint.

**Effects are explicit.** A function that reads a file, opens a socket or
reads the clock returns a `Task`, which is a description of work for the
runtime to perform, and it must be handed a capability token to do it:

```gren
readConfig : FileSystem.Permission -> Os.Path -> Task Os.Error Config
```

The signature tells you what the function can touch. A dependency cannot
quietly read the filesystem, because it cannot obtain the token unless you
pass it one. For anyone who has audited a third-party library for what it
does at import time, this is the property you wanted.

**The compiler is the reviewer.** The practical consequence of all of the
above is that a much larger fraction of mistakes are caught before the code
runs, and refactoring is safe in a way that it is not in Python and is
laborious in C++. Elm is famous for "if it compiles, it works." That is an
exaggeration, but it is a much smaller exaggeration than it is for any other
language we use.

What you give up: mutation as a tool, and therefore some algorithms are
written differently; a garbage collector, so there is no manual memory
management and no borrow checker either; and a language that is deliberately
small. Geng has no user-defined operators, no macros, no inheritance, no
higher-kinded types, and no `Monad`. If you have been burned by Haskell or
Scala codebases that read like a different language per author, that
smallness is the point.

## The platforms, and what each one is for

Gren runs in the browser and on Node. Geng keeps those and adds three more.
The interesting part is that they are one language and one compiler, not
four dialects, and every backend has to produce the same answers for the same
program (more on that below).

### JavaScript: browser and Node

The heritage platform. Web front ends, CLI tools, anything that has to run
where JavaScript already runs. Geng programs compile to a single JavaScript
file with no runtime dependency.

### Native: executables and embeddable libraries

Geng compiles through C to a native binary on Linux first, with macOS and
Windows following. It uses a mature garbage collector (Boehm) and a portable
`os` layer for files, processes, the environment and the clock, designed so
that no file descriptor, `errno` or signal number ever appears in a portable
signature.

The second native product is the one to notice: **a Geng package compiles to
a shared library with a generated C header, loadable from C, Python or Go.**
Every exported function returns a status code and can never abort the host
process; values that are not scalars cross as opaque handles, so the host's
garbage collector and Geng's never fight. The design was checked against Go
first because Go is the hardest host to embed anything in (it forbids
retaining Go pointers from C and moves its own stacks), and a design that
survives Go survives Python.

The use case is the one Lua fills today: the part of a system that is pure
logic (parsing, validation, pricing, protocol state machines, anything you
would like to unit test to death) written once in a language where it cannot
crash, and called from whatever the rest of the system is written in.

### The BEAM: the Erlang virtual machine

This is the platform most of us have not used, and it is the reason the
project exists.

The BEAM is the runtime underneath Erlang and Elixir. It was built by Ericsson
in the 1980s to run telephone switches, which is to say soft real-time
systems that must not go down, must handle enormous numbers of concurrent
connections, and must be upgraded while running. It has been doing that in
production for thirty-five years. Systems you may have used that run on it:

- **WhatsApp**, which handled two million TCP connections per server with a
  small engineering team, and was famously acquired with roughly fifty
  engineers serving hundreds of millions of users.
- **RabbitMQ**, the message broker.
- **Discord**, whose real-time messaging infrastructure is Elixir.
- **ejabberd** and **MongooseIM**, the XMPP servers behind a great deal of
  the world's chat.
- **CouchDB** and **Riak**, distributed databases.
- A large share of the telephone network's signalling and 4G/5G core
  infrastructure, which is where it came from.

What it does that we build by hand in C++:

- **Processes are cheap.** A BEAM process is a few hundred bytes with its own
  heap and its own stack. A single machine runs millions of them. They are
  not OS threads and not coroutines; they are preemptively scheduled by the
  VM, so one process stuck in a loop cannot starve the others.
- **No shared memory.** Processes communicate only by sending messages, and
  every process has a mailbox. This is the actor model, and it is enforced by
  the VM rather than by convention.
- **Isolation and supervision.** A process that crashes takes nothing else
  down. Supervisors, which are ordinary processes, restart their children
  according to a declared policy. "Let it crash" is the design philosophy:
  rather than defensively handling every error everywhere, you structure the
  system so that the failing part is restarted from a known good state. This
  is the same idea as a Kubernetes restart policy, at the granularity of a
  single connection instead of a container.
- **Distribution is built in.** Two BEAM nodes on different machines can send
  each other messages with the same syntax as two processes on one machine.
  Clustering, remote monitoring of processes and location transparency are
  in the VM, not a library.
- **Hot code loading.** A running system can be upgraded to a new version of a
  module without stopping.
- **Per-process garbage collection.** Each process collects its own small
  heap, so there is no global stop-the-world pause. Latency is predictable
  under load in a way that JVM and Go services have to work hard to match.

The BEAM is not fast at arithmetic and it is not the platform for a
number-crunching kernel. It is the platform for the *coordination* part of a
distributed system: connection handling, state machines per session,
supervision, message routing, anything where the hard problem is "keep a
million small things alive and talking" rather than "multiply matrices."
That is a large fraction of what we write, and today we write it in C++ with
thread pools, or in Python with asyncio, and reinvent supervision every time.

Erlang's syntax is idiosyncratic and it is dynamically typed. Elixir fixed the
syntax and is also dynamically typed. Gleam, a newer language, brought a
static type system to the BEAM and demonstrated the demand. Geng's aim is the
same platform with a stricter and simpler language, and with the same code
also running natively and on JavaScript. In Geng, BEAM processes, supervisors,
and OTP's building blocks are packages reached through a typed foreign
function interface; there is no Erlang-specific syntax in the language. A
Geng program that uses structured concurrency runs on the BEAM using
`spawn_link` and monitors underneath, and runs natively on a scheduler of our
own, and the program does not change.

### WebAssembly, later

Geng targets WasmGC, the garbage-collected flavour of WebAssembly that
shipped as a W3C standard in 2025. The host browser owns the heap, so Geng
ships no collector and its values interoperate with JavaScript objects
directly rather than being marshalled through a byte array. This is the last
milestone and is not needed for anything above.

## Why the compiler design is interesting

If the platforms are the reason to use Geng, the compiler is the reason to
work on it. A few of the decisions, chosen for people who like systems.

**One typed intermediate representation is the whole architecture.** The
frontend (parser, type checker) produces a typed IR called Core, which is
serialized in a versioned, deterministic protobuf format. Each backend is a
separate program that reads Core and writes text: JavaScript, Erlang, C, or
WebAssembly. A backend can be written in whatever language suits it. Because
Core carries the type of every expression, the native backend can lay out a
record as a real C struct and unbox integers and floats, which Elm's and
Gren's untyped IR cannot support.

**The backends audit each other.** There is one conformance corpus of
programs, and every backend must produce byte-identical output for every
program in it. The expected outputs are written by hand from the
specification, never captured from a run, so four backends agreeing on a
wrong answer is a failing test. To make this possible, Geng specifies things
most languages leave to the platform: transcendental functions and float
formatting are implemented once in Geng (ports of fdlibm and Ryu) so `sin 1.0`
gives the same bits on V8, glibc and the BEAM; string case mapping uses tables
from a pinned Unicode version instead of whatever the host has. A
differential harness across four independent implementations is a testing
resource that single-target languages simply do not have.

**Integer semantics are frozen, and they match protobuf.** `Int` is exactly
32 bits with defined wrapping on every platform. `Int64`, `UInt32`, `UInt64`
and `Float32` are real types. Overflow wraps, division by zero is total, and
a `checked` family returns `Maybe` when you want to know. The result is that
`int32`, `int64`, `uint32`, `uint64`, `fixed32` and `fixed64` in a `.proto`
file map to native types with no library emulation, and the compiler ships
its own `geng generate protobuf` generator with a specified name mangling so every
generated codebase agrees. Floats are IEEE 754 everywhere, including on the
BEAM, which cannot natively represent NaN or infinity and gets a tagged
representation to make it honest.

**Self-hosting has a machine-checkable gate.** The frontend starts as a fork
of Gren's Haskell compiler and is ported to Geng one phase at a time. The
test for each phase is that the old and new frontends emit byte-identical
Core for the whole corpus. That turns a 38,000-line rewrite from a leap of
faith into a mechanical grind with an oracle, which is also the shape of work
where AI assistance is genuinely reliable, because every step is verified
rather than trusted.

**Concurrency is structured, and nothing is fire-and-forget.** There is no
`spawn` that returns a handle and discards the error. Concurrent work is
started inside a scope, the scope does not finish until its children do, and
the first failure cancels the siblings and propagates. This is what Trio
brought to Python and what Erlang's supervision trees do at runtime, and it
follows from the language's own rule that an error is a value you cannot
ignore. `Task.bracket` guarantees resource release on success, failure and
cancellation.

**Typeclasses, in the subset that stays tractable.** Custom types can be
dictionary keys, equality and ordering are derived for you, and comparing two
functions with `==` is a compile error rather than the runtime crash it is in
Elm and Gren today. What is deliberately excluded: multi-parameter classes,
higher-kinded types, user-defined operators, and the entire
`Functor`/`Monad` tower. Error messages are a stated design goal of the
constraint solver, not an afterthought.

**Batteries, Go-style.** `geng fmt` is canonical and has no options. `geng
test`, coverage and profiling attach to Core, so they work on every backend
from one implementation. There is no package registry: a package identifier
is a URL path like `github.com/team/pkg` or `git.corp.example/team/pkg`,
fetched straight from the git server, with the commit hash pinned in a lock
file. Private packages behind a firewall work the same way as public ones.

**AI-positive, test-gated.** Gren has a no-AI policy, which is a legitimate
choice and one reason this is a fork. Geng's policy is the opposite, with a
condition: every change is covered by tests, the conformance corpus is the
specification, and the differential harness catches what a reviewer would
not. The design documents in this repository were written that way, as
decision records with the reasoning and the rejected alternatives spelled
out, and the same standard applies to the code.

## Where the project is, honestly

Nothing runs yet. The design took the form of seventy-eight recorded
decisions, each with its reasoning and the alternatives it rejected, and the
benchmarks that a few of them needed (the cost of 32-bit masking on the BEAM,
of `BigInt` on JavaScript) have been run. The milestones, in order:

1. **Core IR in the Haskell frontend**, the JavaScript backend re-targeted to
   read it, the conformance corpus and the differential harness, and a small
   Core-to-C spike to prove the IR carries enough for native layout.
2. **The language changes**: typeclasses, sized integers, the new string
   model, the rewrite of the standard library, and the death of the kernel
   splicer in favour of a typed FFI.
3. **The BEAM backend**, written in Geng, consuming serialized Core.
4. **The native backend**: C, Boehm, the `os` runtime, and the embedding ABI
   with a Go host as the proof.
5. **Self-hosting the frontend**, gated on byte-identical Core.
6. **WebAssembly.**

Gren package compatibility ends at the fork; existing Gren code will not
compile unchanged, and that is deliberate. The license is BSD-3-Clause.

## Why get involved now

Because the interesting problems are the ones that come next, and they are
unusually well-defined. Each backend is a separate program against a
specified IR with a conformance suite waiting for it. The C runtime, the
Erlang shim, the embedding handle table, the Go host test, the deterministic
protobuf encoder, the fdlibm and Ryu ports, the Unicode table generator, the
differential harness itself: each is a bounded piece of systems work with a
clear definition of done, and each is the kind of thing a distributed-systems
engineer already knows how to build.

Start with `DESIGN.md`, which is the architecture and the decision register,
then `docs/core.md` for the IR and `docs/portable-core.md` for what a
"platform" actually has to provide. `docs/concurrency-native.md` is the one
to read if the BEAM section above made you curious about what a native
actor runtime would look like. Every document ends with the tests it
obligates, and the corpus in `corpus/` is where those tests go.

If you have ever wanted a language where the compiler does the reviewing,
a runtime where the supervision is built in, and a codebase where every
platform keeps every other platform honest, this is an attempt to build all
three at once, and it is early enough that the shape is still yours to
influence.
