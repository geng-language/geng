# `Outbound`'s door: the choice, explained with examples

A companion to `m3-memory.md` §MM21, written 2026-10-03 for Gilbert to read
before choosing. Nothing here is built. The figures are §MM15–§MM21's,
measured on this machine. The programs below are sketches written for this
note, not corpus cases, and their `Beam.Server` calls are simplified.

---

## 1. What the pass does, in one page

On the BEAM a `Source` is an Erlang process. A Geng value holding a source
holds the term

```erlang
{geng_source, Pid, Tag}
```

where `Tag` is a 65-byte binary made for that source alone. Binaries that big
live outside every process heap, and the BEAM keeps a **reference count** on
each: one for every place that refers to it, whether a process heap, a message
waiting in a mailbox or an ETS row.

Every so often (§MM16) the tree's scheduler runs **the pass**. For each source
the tree registered it asks:

1. **Is it reached?** It walks from the tree's live state. A source some live
   Geng process can still get to is kept.
2. **If not, has it escaped?** The tree holds one reference to the tag and
   the source process holds one. **A count above 2 means someone else holds
   it**: another process, a message in flight, a table. The source is kept.
3. **If neither, it is garbage.** The pass tells the source to end and erases
   the readers parked on it.

Before the pass (D567), every source lived until its root ended:
`accept/source-closed-freed` peaked at 350–360 MB and now peaks at 81–86.

**The blind spot is another node.** When a value goes to a process on another
node, the BEAM serializes it and the other node gets *its own* binary. Our
node's count does not go up. If nothing on this node still holds the source,
the count reads 2, the pass decides the source is garbage, and ends it while
the other node is still using it.

A **door** is a place where the runtime can see a source leaving and mark it
"escaped, keep it". The source keeps that mark in its own process dictionary
(D571), and the pass treats a marked source as reached. The mark is for good:
a marked source lives until its root ends.

D570 built the first door, **the handle**. An `erlang` extern handed a
`Source` gets an `#{emit, close}` map, and making that map marks the source.
The second door, the one to choose now, is **values Geng sends out**.

---

## 2. Example A: a source sent to another node (the bug)

A price feed on node `a` asks a collector on node `b` to push prices into a
source of `a`'s. The collector is a Geng server on `b`, so it gets the source
itself, in a request:

```gren
type FeedRequest
    = Subscribe { symbol : String, into : Source Price }


-- node a
watchPrices : Pid -> Task Never {}
watchPrices collectorOnB =
    Source.new
        |> Task.andThen
            (\prices ->
                Client.cast collectorOnB (Subscribe { symbol = "ACME", into = prices })
                    |> Task.andThen (\_ -> Process.spawn (printEach prices))
            )
        |> Task.andThen (\_ -> serveRequests)
```

After `watchPrices` has started `printEach` and moved on, the only things on
node `a` holding `prices` are `printEach`'s own frames, and `printEach` is
parked on `prices`. That pair is exactly what the pass frees: a reader nobody
holds, on a source reached only through it. The count is 2, because node `b`'s
copy is not counted here.

**What happens today:** once `serveRequests` has made enough sources for a pass
to run, `prices` is ended and `printEach` erased. Node `b`'s server goes on
emitting, and the events vanish. The listener stops, silently. §MM17 measured
the same shape with an `emit` function on node `b`: 12 events in the 300 ms
before the pass, **0** after. With the handle's door, the `emit` function case
gives 15 after. The case above, a raw source in a request, has not been run.
The handle's door does not touch it, so by the same count it should still
lose its events, and the corpus case in §10 would be the measurement.

**Both options fix this.** Under option 1 the `Outbound` walk of
`FeedRequest` marks `prices` as `cast` converts it. Under option 2 `cast` sees
that `collectorOnB` is on another node, walks the request, and marks `prices`.

---

## 3. Example B: a source sent to a worker on the same node (where they differ)

A server that answers each request by streaming results through a source,
which a local worker process fills and then closes:

```gren
handleCall : Request -> Server.Call State Reply
handleCall request =
    Server.call
        (\state ->
            Source.new
                |> Task.andThen
                    (\results ->
                        -- worker is a pid on THIS node
                        Process.send state.worker (Run { query = request.query, into = results })
                            |> Task.andThen (\_ -> collectAll results)
                    )
                |> Task.map (\rows -> { next = Server.Continue state, reply = rows })
        )
```

The worker gets `Run`, emits rows into `into`, closes it and forgets it. Once
`collectAll` has read to the end, nothing holds `results`.

**What happens today:** while the `Run` message is in the worker's mailbox or
on its heap, the copy counts, so the tag's count is 3 and the source is kept.
When the worker drops it and its heap is collected, the count goes back to 2,
nothing reaches it, and the next pass (or the callback tree's end, D569) frees
it. **One request, one source, freed.** This is what node and the native
runtime do too: a source nobody holds is collected.

**Under option 1:** the `Outbound` walk of `Run` marks `results` as escaped *for
good*, because at that point it cannot know the pid is local. From then on the
pass keeps it until its root ends. A `Beam.Server`'s callbacks are each a tree
of their own (D569), but the source is kept by the mark, not by the tree. So:

| requests served | sources kept, option 1 | sources kept, option 2 / today |
|---:|---:|---:|
| 1,000 | 1,000 (~2.8 MB) | 0 |
| 1,000,000 | 1,000,000 (~2.8 GB) | 0 |

A source process is 2,784 bytes (§MM20). **Option 1 turns this pattern into a
leak** that neither node nor native has, which is the opposite of the aim you
gave in §MM17.1: collect sources as well as the other targets do.

**Under option 2:** `send` sees the worker is on this node and does nothing.
The count works as it does today. Cost: one `node(Pid) =:= node()` comparison.

---

## 4. Example C: an Erlang process that relays (what option 2 misses)

Now suppose the thing in the middle is not Geng but Erlang: a broker process
the application wrote in Erlang that forwards subscriptions to whichever node
owns a topic.

```gren
-- node a, Geng
subscribe : Pid -> Source Price -> Task Never {}
subscribe brokerOnA prices =
    -- brokerOnA is a plain Erlang gen_server on THIS node
    Process.send brokerOnA (Subscribe { symbol = "ACME", into = prices })
```

```erlang
%% node a, Erlang: the broker
handle_info({'Subscribe', #{symbol := Sym, into := Src}}, State) ->
    Owner = owner_node(Sym),                 % say, node b
    {feed, Owner} ! {subscribe, Sym, Src},   % the source goes to node b
    {noreply, State}.                        % ...and the broker forgets it
```

The Geng `send` is local, so under option 2 nothing is marked. While the
message sits in the broker's mailbox the count is 3. Once the broker has
forwarded it to node `b` and dropped its copy, the count is back to 2. The
pass on node `a` frees the source while node `b` is using it. **This is Example
A again, with an Erlang relay in the middle, and option 2 does not catch it.**

Option 1 catches it, because it marks at the `Outbound` conversion before the
message ever reaches the broker.

How much this matters:

- The broker receives `{geng_source, Pid, Tag}`, a term whose shape is the
  runtime's own. D370 says a source handed on in a message is something
  nothing promises, and `Inbound` *believes* a `Source` rather than checking
  it (§EI23): the representation is not an interface Erlang code is offered.
- An Erlang broker that wants to push events into Geng is meant to be handed
  the **handle**, through an `erlang` extern taking a `Source`. That is the
  `#{emit, close}` map, and since D570 it has its own door, which marks the
  source the moment the handle is made. If the broker above were given a
  handle instead, both options would keep the source.
- No corpus case or package does what the broker does.

So option 2's hole is Erlang code relaying the raw source term, which it does
receive but which no interface promises it may hold or relay. It is a real
hole, and it would be documented, not hidden.

---

## 5. Example D: a function or a `Task` going out

Values can carry sources where no type shows them: inside a closure.

```gren
type Job
    = Job (Int -> Task Never {})


-- node a
offload : Pid -> Source Int -> Task Never {}
offload remoteRunner results =
    Process.send remoteRunner (Job (\n -> emitInto results n))
```

The type `Job` has no `Source` in it, but the closure captured `results`. A
walk generated from the type alone would find nothing.

§MM17's sketch said: when a function or a `Task` goes out, mark *every* source
the tree has registered, since we cannot see inside. That is heavy-handed: one
callback sent to Erlang would pin every source the tree had at that moment.

**Erlang can see inside**, and this was new in §MM21. `erlang:fun_info(F, env)`
lists a closure's captured terms, so a runtime walk finds `results` in the
closure (`bench/memory/beam/beam_walk.erl`: "closure finds 1"). Either option
can use it:

- Option 1 would call the runtime walk at every function- or `Task`-typed part
  of every value going out, local or not. A closure that captures a big
  structure would be walked on every send.
- Option 2 calls it only on sends to another node, which already pay for
  serialization and the network.

---

## 6. Example E: a reply to a caller on another node

```gren
-- a Beam.Server on node a; the caller is on node b
handleCall : Request -> Server.Call State (Maybe (Source Event))
handleCall (OpenStream topic) =
    Server.call (\state -> Source.new |> Task.map (\s -> { next = Server.Continue state, reply = Just s }))
```

The reply leaves through `Outbound` (D427) and crosses to the caller's node.
Option 1 marks it in the reply's generated walk. Option 2 marks it in
`geng_server`, which has the caller's `From` and so knows the caller's node.
Both catch it. The same holds for `Beam.StateMachine`'s replies.

---

## 7. Side by side

| example | today | option 1: every `Outbound` crossing | option 2: the node's edge |
|---|---|---|---|
| A: source sent to another node | **freed while used** | kept | kept |
| B: source sent to a local worker, then dropped | freed | **kept for good (leak)** | freed |
| C: local Erlang process relays it to another node | **freed while used** | kept | **freed while used** |
| D: closure holding a source sent to another node | **freed while used** | kept (walk) | kept (walk) |
| D': closure holding a source sent locally, then dropped | freed | **kept for good** | freed |
| E: reply holding a source to a remote caller | **freed while used** | kept | kept |
| a source given to an extern as a handle (D570) | kept | kept | kept |
| `Beam.Table` row holding a source | kept while the row is there, then freed | **kept for good** | kept while the row is there, then freed |

Bold marks something wrong.

---

## 8. What each costs

| | option 1 | option 2 |
|---|---|---|
| a send of a type that cannot hold a source or a function | nothing (no walk is generated) | one node comparison |
| a send of a type holding a `Source`, local | generated walk + 0.22–0.38 µs per source marked | one node comparison |
| the same, remote | the same | runtime walk: 0.16–0.27 µs for a small record, 2.3–4.7 ns a word, + 0.22–0.38 µs per source |
| a closure, local | runtime walk of its environment | one node comparison |
| memory | every source that ever crossed is kept until its root ends | nothing kept beyond what is held |
| where the code goes | the backend's `Inbound.outward` and its generated walks (`Geng.Beam.Inbound`), plus a runtime walk for functions, `Task`s and type variables | `geng_process:send`/`send_after`, `geng_client:call`/`cast`, `geng_server`'s and `geng_statem`'s reply, plus the one runtime walk; the backend does not change |

---

## 9. A third option, if C matters to you

**Edge walk, plus a mark at `Outbound.out` into user `erlang` rows.** The
`beam` package's own externs (`geng_process`, `geng_client`, `geng_table`,
the server's reply) are known: use the edge walk there. Any other row that
takes a value through `Outbound.out` is code we cannot see, so mark at the
crossing, as option 1 does, but only there. That closes C when the broker is
reached through a row, but not when it is a plain pid that Geng `send`s to.
`send` to a local Erlang pid would have to mark too, which brings Example B's
leak back for any worker that is not Geng. So I do not think it buys enough to
be worth its rules.

---

## 10. What I would build, if you choose option 2

*As built (`m3-memory.md` §MM22), three things differ: `send_after` cannot
take a pid on another node at all, so it needs no door; a reply's source is
left unregistered when its callback's tree ends (D569), so Example E is kept
today and the replies need no door either; and the walk has no budget, since
the send it precedes encodes every word anyway.*

1. `geng_rt:escape_term/1`: the runtime walk (tuples, lists, maps, closure
   environments), calling `escape/1` on each `{geng_source, Pid, Tag}` found,
   under a word budget. Past the budget it marks every source the tree has
   registered, the §MM17 fallback, so a huge term cannot stall a send.
2. Called when the destination is on another node, from `geng_process:send`
   and `send_after`, `geng_client:call` and `cast`, and the reply paths of
   `geng_server` and `geng_statem`.
3. A corpus case: `interop/process-remote` grows a source sent to the peer
   node, emitted into there, and read on node `a` after a pass has run. It
   fails today the way Example A does, and passes with the door.
4. `geng_rt_rules` rows: a local send of a source is not marked (Example B's
   freeing stays), and a remote-shaped send is. Each is checked to fail with
   the door taken out.
5. §MM22 in `m3-memory.md` with what was measured, and Example C written into
   the register as the documented hole.

If you choose option 1, items 3–5 are the same. Items 1–2 become generated
walks in `Geng.Beam.Inbound` plus the runtime walk for closures, and §MM22
would also measure Example B's retention, so the leak is written down as a
number.

---

## The question

**Option 1 (every crossing, sound against relays, leaks local sends) or option
2 (the node's edge, exact for Geng, misses an Erlang relay of the raw term)?**
My leaning is option 2, for Example B: it keeps the BEAM collecting where node
and native collect. Its one hole is Erlang code that relays to another node the
raw source term it was handed in a Geng message. Erlang code does receive that
term, since Geng's types let a `Source` be sent to any pid, but no interface
promises it may hold or relay it (D370, §EI23); the supported way to give
Erlang a source is the handle, which has its own door (D570).

**Chosen 2026-10-04: option 2** (D572, `m3-memory.md` §MM22). Example C is
recorded as a documented hole, and it is one of the things a first release's
notes for the BEAM target will list.
