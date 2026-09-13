My plan:

> **Status note (2026-09-05).** This is the original statement of goals and is
> kept as written. Where it conflicts with `DESIGN.md`, DESIGN.md wins; the
> conflicts are marked inline with *[DESIGN:]* notes. The open work that has to
> finish before implementation starts is the checklist in `docs/open-items.md`.

I want to fork the Gren language and start creating my own language, because I
want to take it in directions that will be hard for the Gren team to accept,
and because they have a "no AI" policy which means they fix bugs very slowly,
while I work very quickly and find bugs very often.  I also want to have a higher
focus on quality, with loads of unit tests on all the pieces, because I keep
finding bugs in Gren.

At first I will target more platforms, and then later I will tweak libraries
and change or add language features. I will have an AI positive policy,
but require lots of automted tests.

I've been thinking about this for a while, mostly because I want to target
more platforms than just Javascript. I want to target:

* Javascript
* Native executable (x86, arm) on Linux, MacOS, and Windows
* Native library for embeddeding in other applications (like Lua does)
* The Erlang BEAM
* Eventually, WASM

*[DESIGN: the JVM is added after WASM, as M6 — D173, `docs/jvm.md`.]*

Platforms:

Targeting the BEAM is a major goal for me, as is native executables. Keeping
Javascript is nice too. I want BEAM because I want to write distributed
programs on the BEAM, and I'd love to do it in a Gren-like syntax.

Native executables are also very imporant. I want people to see fast
execution, and work in a Linux/x86 environment, so it has to work there.

I found a functional programming language called gluon (here in the
vendor/gluon directory) which is meant to be embedded in other executables, like
Lua. That's very cool.

Javascript is there because that's Gren's and Elm's heritage, and it's
useful. Both nodejs (CLI) and in the browser.

WASM is on the list because someone will want it in the future; for me it's
not a priority, but we should take it into consideration for the design.

I know that supporting such a diverse set of platforms is going to cause
use to consider some difficult decisionss.

Changes:

At this point, I won't change much in the Gren syntax other than things
necessary to support the diverse platforms. We might need extra syntax to
support the BEAM, for example. We might soon need new types (Uint64, Int32, for
example) to support native executables.  I do have some idea for grammar
changes, but all that will happen after Geng starts to work.

*[DESIGN: superseded by D17 — there is **no** target-specific syntax. BEAM
capabilities (processes, `receive`, links) are packages behind the typed FFI
(§3.5), and Core is uniform across targets. The sized numeric types are D2
(`Int` becomes 32-bit; `Int64`, `UInt32`, `UInt64`, `Float32` are added), and
the "not much syntax change" expectation no longer holds: typeclass constraints
in signatures (D10), the loss of `++` (D13), and the `Int`/`String` rework are
all visible to every program. See DESIGN.md §3.]*

I really enjoy the simple syntax of Gren and the fact it's a pure functional language.
I like having no exceptions, and doing all the non-pure things outside the
language.

I want protobufs to be easily supported, and the docs for elm-protobuf say that
they had to do some special things because Elm doesn't have nested packages.
Gren is like Elm. As we explore that we may need to re-think namespaces / packaging.
While protobufs are not a "platform", they are ubiquitous and if we need
to adjust the language to better suppor them, we should.

We need to think about "ports" vs FFI on the native platforms. Maybe on
Javascript oo. Do we stay with the port system, or provide an FFI? That's
something to think about.

I continue to find bugs frequently in Gren; in Geng I want lots of tests, and
a useful test harness by default. I want to provide more developer tools.
Like Go, tools should be included... testing, profiling, coverage. This can
be a later deliverable.

In /home/gram/prj/gren-beam I did a lot of analysis of what it would take to
make Gren run on the BEAM. Regarding support for a typed languge on the BEAM,
we were going to follow the Gleam model. Now that I'm going to fork, we have
much more liberty to change things. We can add supporting syntax where needed.

*[DESIGN: the liberty is used for language-wide changes (§3), not BEAM-specific
syntax (D17). Most of `gren-beam/prototype.md` survives, except its choice of
`AST.Optimized` as the IR, which DESIGN.md §2.1 replaces with a typed Core.]*

Gren can create node programs; they need to acquire permissions when they
start, like for reading the filesystem. I believe this is a node-thing, and
not just made up for Gren. Thus, there may be different things needed for
starting up on different platformfs (JS vs WASM vs BEAM vs native)

For native exectuables, we can leverage LLVM just like rustc does.

For the support for various platforms, we can get insipiration from the Go
compiler, since it targets native executables, Javascript, and WASM, too,
but not the BEAM.

Future:
We don't need to plan this now, but eventually I will explore doing
CSP (like Go) in Geng, and having an actor model inside Geng (inside a
single instance of a program, different from a Geng program being an
actor on the BEAM).

The design:

We will need to spend a lot of time iterating on the design. There are
no design decisions in this document. However, once we come up with a
design, or a high-level plan at least, then how to proceed?

Like this, I think:

*[DESIGN: the milestone list below is superseded by D1 and D22 (DESIGN.md §5).
Self-hosting moves to M4, gated on byte-identical Core against the Haskell
frontend; the Core IR comes first (M1a), then classes and the `core` rewrite
(M1b), then BEAM (M2) and native (M3). Steps 1 and 2 below survive unchanged as
DESIGN.md §9's first actions.]*

Milestone 1 - a Gren-based compiler for Gren, without Haskell,
    compiling to Javascript, as normal

This is a big change as Gren is still using its Haskell-based compiler,
not a Gren-based one. It's compiler-common parser (Gren based) has
many bugs filed against it which we will need to fix.

1. Clone all the gren-lang repos we need for Geng 0.0.1. Make a "geng" branch
   in them.

2. Fix the known issues in compiler-common and core that have affected
    gren-format, which means they will affect a Gren-based compiler. We can use
    our findings in gren-format-lib to create unit tests to exercises these
    bugs.

3. Port the Haskell-based compiler to Gren.

Milestone 2 - support for new syntax (if any) required to support
    the platforms we want to support. This is yet to be designed.

Milestone 3a - support platform A (which ever one we decide to do first)
Milestone 3b - support platform B
etc.


More changes will come in later; not planned yet. But maybe:

* Rename core packages from '.gren' suffixes to '.geng' suffixes.

* Move from JSON config files (gren.json) to TOML (geng.toml)

Note that I have written various gren packages according to my preferences
and needs, and will look to use these:
* gilramir/gren-argparse
* gilramir/gren-unit-node
* gilramir/gren-toml (and its dependencies)

*[DESIGN: D23 — Gren package compatibility ends at the fork. No existing Gren
package typechecks against Geng, these three included; they are ported by hand
at M1b.]*
