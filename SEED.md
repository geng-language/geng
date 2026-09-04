My plan:

I want to fork the Gren language and start creating my own language, because I
want to take it in directions that will be hard for the Gren team to accept,
and because they have a "no AI" policy which means they fix bugs very slowly,
while I work very quickly and find bugs very often.  I also want to have a higher
focus on quality, with loads of unit tests on all the pieces, because I keep
finding bugs in Gren.

I've been thinking about this for a while, mostly because I want to target
more platforms than just Javascript. I want to target:

* Javascript
* Native executable (x86, arm) on Linux, MacOS, and Windows
* The Erlang BEAM
* Eventually, WASM

Targeting the BEAM is a major goal for me, as is native executables. Keeping
Javascript is nice too. I want BEAM because I want to write distributed
programs on the BEAM, and I'd love to do it in a Gren-like syntax.
WASM is on the list because someone will want it in the future; for me it's
not a priority, but we should take it into consideration for the design.

I know that supporting such a diverse set of platforms is going to cause
use to consider some difficult decisionss.

At this point, I won't change anything in the Gren syntax other than things
necessary to support the diverse platforms. We might need extra syntax to
support the BEAM, for example. We might soon need new types (Uint64, Int32, for
example) to support native executables.  I do have some idea for grammar
changes, but all that will happen after Geng starts to work.

Good things and bad things:

I really enjoy the simple syntax of Gren and the fact it's a pure functional language.
I like having no exceptions, and doing all the non-pure things outside the
language.

I want protobufs to be easily supported, and the docs for elm-protobuf say that
they had to do some special things because Elm doesn't have nested packages.
Gren is like Elm. As we explore that we may need to re-think namespaces / packaging.

We need to think about "ports" on the native platforms? Or even on JS.
Do we stay with the port system, or provide an FFI? For pureness, I think
ports are the answer.

I continue to find bugs frequently in Gren; in Geng I want lots of tests, and
a useful test harness by default. I want to provide more developer tools.
Like Go, tools should be included... testing, profiling, coverage. This can
be a later deliverable.

In /home/gram/prj/gren-beam I did a lot of analysis of what it would take to
make Gren run on the BEAM. Regarding support for a typed languge on the BEAM,
we were going to follow the Gleam model. Now that I'm going to fork, we have
much more liberty to change things. We can add supporting syntax where needed.

Gren can create node programs; they need to acquire permissions when they
start, like for reading the filesystem. I believe this is a node-thing, and
not just made up for Gren. Thus, there may be different things needed for
starting up on different platformfs (JS vs WASM vs BEAM vs native)

For native exectuables, we can leverage LLVM just like rustc does.

The design:

We will need to spend a lot of time iterating on the design.

My thoughts on the order of work:

1. Fix the known issues in compiler-common and core that have affected
gren-format, which means they will affect a Gren-based compiler.

2. Port the Haskell-based compiler to Gren.

3. Now with a completely Gren-based compiler, begin to extend the
compilation stages and intermediate representations to support the
various platforms we need.

4. This also means extending the syntax if we decided we need to do
that for certain platforms.

5. We now have the first Geng compiler.

