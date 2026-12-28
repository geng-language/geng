%% The Geng runtime on the BEAM: `m1b-bracket.md` §E18's scheduler, as D375
%% runs it.
%%
%% Every program the BEAM backend emits calls this module. It is an ordinary
%% Erlang module and not emitted code, which is the one place the BEAM backend
%% is smaller than the JavaScript one: `Generate.CoreJS.Prim` emits about 500
%% lines of scheduler into every program because a JavaScript bundle has no
%% modules, and a `.beam` file is loaded once (`m2-beam.md` §BM17.4).
%%
%% D375 · The Geng processes of one tree are green threads in the Erlang
%% process that runs the tree. `concurrent`, `race` and `map2` copy nothing,
%% because nothing leaves the process. An Erlang process is started only for a
%% child of `Task.parallel` (D373), for a helper that answers a wait — a timer,
%% or `call_blocking` — and for a `Source` (§BM5).
%%
%% D376 · That process traps exits. Its parent's exit cancels the whole tree
%% and release handlers run; an abnormal exit from anything else linked to it
%% ends it with that reason and takes the tree unreleased, as a crash does on
%% JavaScript.
%%
%% This module grew out of `bench/beam-survey/geng_gt.erl`, the prototype
%% §BM13 measured. The survey's `geng_rt.erl` is the *other* mapping, one
%% Erlang process per Geng process, which D375 rejected; it stays in `bench/`
%% as the evidence and shares nothing with this file but the name.
%%
%% D254 · No helper here names a Geng value. `source_next` answers a list of
%% nought or one element rather than a `Maybe`, and `task_kill` answers the
%% empty record as `#{}`.

-module(geng_rt).

%% The `task_` and `source_` primitives, in `Core.Prim`'s spelling (C13). The
%% backend emits a call to one of these for each of them.
-export([task_succeed/1, task_fail/1, task_and_then/2, task_on_error/2, task_map/2,
         task_bracket/3, task_concurrent/1, task_race/2, task_map2/3,
         task_spawn/1, task_kill/1, task_context/0, task_with_context/2,
         source_new/0, source_next/1, source_close/1,
         source_emit/2, source_deliver/2]).

%% What an `erlang` extern's wrapper and `Task.parallel` are built out of.
-export([binding/1, extern/2, extern/3, direct_succeed/1, direct_fail/1,
         direct_ok/1, direct_error/1, direct_outcome/3, parallel/1, call_blocking/1, source_handle/1, source_handle/2, emit/2]).

%% D572 · what the `beam` package's externs call before a value leaves for a pid.
-export([leaving/2, ids_leaving/2]).

%% D445 · a `gen_server` request this scheduler waits on itself; D470 · a
%% sleep, which a tree of one makes in place.
-export([request/4, sleep/2, call/3]).

%% `main`, and how a program ends (§E18.7).
-export([run_main/1, run_main/2, run_main/3, args/0, set_exit_code/1, setup_io/0, logger_geng/0]).

%% Dgmk117 · what runs as the program ends, `Beam.Terminal`'s restore.
-export([on_ending/1, ending/0]).

%% A tree run from Erlang: a `gen_server` whose callback is Geng (§BM4), or a
%% supervised `Task Never {}` (D368).
-export([run/1, run/2, spawn_tree/2, kill_tree/1]).

%% D567 · a source's tag, and the pass's floor and its budget in words a
%% source. A binary over 64 bytes is reference-counted rather than copied.
-define(SOURCE_TAG, <<0:520>>).
-define(SOURCE_TAG_BYTES, 65).
%% D574 · a `Process.Id`'s tag, a size no source's tag has.
-define(ID_TAG, <<0:528>>).
-define(ID_TAG_BYTES, 66).
-define(PASS_FLOOR, 100).
-define(PASS_WORDS, 256).

%% D412 · a top-level value that is not a constant, computed once.
-export([memo/2]).

%% D404 · what `sys` calls back into, for a tree in a process of its own.
-export([system_continue/3, system_terminate/4, system_get_state/1,
         system_code_change/4]).

%% ---------------------------------------------------------------------------
%% §E18.1 · Tasks are values
%%
%% A task is an immutable tree of seven kinds of node. A node holds no run-time
%% state, so one node may be run by any number of processes at once — an extern
%% with no arguments is one binding for the whole program.
%%
%%   {succeed, V}            a value
%%   {fail, E}               an error
%%   {binding, Start}        a start function (§E18.4)
%%   {extern, Label, Start}  an `erlang` row's start function (D387, `extern/2`)
%%   {and_then, K, T}        a continuation and a task
%%   {on_error, K, T}        a continuation and a task
%%   {bracket, Release, Use, T}  what releases a resource, what uses it, and
%%                           the task that acquires it
%%   {map, F, T}             a function and a task (D477): F applied to T's
%%                           value, as a frame `{map, F}` a failure passes
%%
%%   {kill, Gid}             `Process.kill`, a wait that knows whose it is
%%                           (Dnene252)
%%
%% and four for a `Source` (D567, Dnene122):
%%
%%   {source_next, S}        a read of the source `S`, a wait whose process
%%                           the scheduler marks as parked on it
%%   {source_answer, Pid, V} an event a source handed to a reader (D377),
%%                           which a step reads as a `[V]`
%%   {carried_answer, Pid, E, V}  a race's answer `V`, which carries the
%%                           event `E` its winner read and did only pure
%%                           work after: a kill before it is stepped gives
%%                           `E` back (Dnene122)
%%   {source_pass, T}        the task `T`, stepped once the pass that frees
%%                           unreachable sources has run: a new source's
%%                           answer, or a `Task.parallel` child's that hands
%%                           its parent sources (D569)
%%
%% A continuation is a Geng function value and is applied to one argument.
%% ---------------------------------------------------------------------------

task_succeed(V) -> {succeed, V}.
task_fail(E) -> {fail, E}.
task_and_then(K, T) -> {and_then, K, T}.

%% D477 · `Task.map`, which was `and_then` of a closure answering `succeed`:
%% a node of its own, stepped by applying `F` to the value where it stands
%% (m2-beam-toptier.md §TT46).
task_map(F, T) -> {map, F, T}.
task_on_error(K, T) -> {on_error, K, T}.

%% D449 · A Geng process's context, an `Array { key : String, value : String }`
%% the runtime keeps and never reads (m2-beam-toptier.md §TT21): read by
%% `{context}`, and set for a task by `{with_context, Context, Task}`, whose
%% frame `{context, Before}` puts the one before back when the task ends either
%% way. A process the running one makes starts with its context (`new_proc`),
%% and a tree starts with the empty array, `{}`, which is Geng's empty `Array`
%% on the BEAM (C7) and not a constructor (D254).
task_context() -> {context}.
task_with_context(Context, T) -> {with_context, Context, T}.

%% `bracket acquire release use` is a BRACKET over `acquire`, whose frame,
%% `{acquiring, Release, Use}`, becomes `{release, Rel}` over `use resource`
%% when the resource reaches it. A failure passes it, so a failed acquisition
%% releases nothing (§E2 clause 3), and a kill that comes when the acquisition
%% has been answered finds it (Dnene251, `acquired/4`).
task_bracket(Acquire, Release, Use) -> {bracket, Release, Use, Acquire}.

%% A start function is called with an answer function and returns a cancel
%% function or the atom `none`.
binding(Start) -> {binding, Start}.

%% D387 · An `erlang` extern, as a binding.
%%
%% `Start` is given the `Succeed` and `Fail` an `@extern` implementation takes
%% after its arguments, and answers whatever the implementation answered: a
%% cancel `fun/0`, or anything else, which means there is nothing to cancel.
%%
%% D447 · A second `Succeed` or `Fail` is reported by the scheduler, not by a
%% flag of the extern's own. The scheduler drops a second answer by itself (a
%% wait carries a token, and `deliver` checks it); what the answer carries here
%% is the extern's label, so that `deliver`, finding it is for the wait its Geng
%% process last finished, ends the tree with `{geng_extern_twice, Label}`, as
%% `_Extern_twice` reports it on JavaScript. That sees every second answer
%% given before the Geng process finishes its next wait, which is an extern
%% that answers twice in a row; one that comes later is dropped unreported.
%% The flag it replaced, an `atomics` array per call because D387 lets either be
%% called from any process, was 118 ns of a call's 1 µs (m2-beam-toptier.md
%% §TT16.3).
%%
%% An extern is a node of its own rather than the binding it stands for, so that
%% a tree of one (`one/5`) makes the `Succeed` and `Fail` it hands the row with
%% nothing between them and the wait: no answer function, no function around
%% the start function, and no `extern_answer` wrapper on an answer given in
%% this process. The scheduler makes it the binding below (m2-beam-toptier.md
%% §TT24: a client call's 120 words were 111 without them).
extern(Label, Start) -> {extern, Label, Start}.

%% D476 · An extern whose row declares, with `-geng_direct([{Fn, Arity}])` in
%% its own module, that in a tree of one it answers before it returns: every
%% row that answers at once, and one that waits through `request/4` or
%% `sleep/2`, which wait in place there (D470). The backend emits it as this,
%% and a tree of one runs it as `direct/6` does; everywhere else it is the
%% extern it always was (m2-beam-toptier.md §TT44.3, §TT46).
extern(Label, Start, direct) -> {extern, Label, Start, direct};
%% A row declared with a direct function of its own, `{Fn, Arity, Direct}`:
%% `Direct` does the whole wait with nothing handed to it and answers the
%% outcome, which a tree of one steps on at once (`one/5`).
extern(Label, Start, Direct) when is_function(Direct, 0) -> {extern, Label, Start, Direct}.

%% What a direct function's `{ok, V}` or `{error, E}` is made into, through
%% the checks the backend writes for the row's declared type (`Ok`, `Error`).
direct_outcome({ok, V}, Ok, _) -> Ok(V);
direct_outcome({error, E}, _, Error) -> Error(E).

direct_ok(V) -> {succeed, V}.
direct_error(E) -> {fail, E}.

extern_binding(Label, Start) ->
    {binding, fun(Answer) ->
        Cancel = Start(fun(V) -> Answer({extern_answer, Label, {succeed, V}}) end,
                       fun(E) -> Answer({extern_answer, Label, {fail, E}}) end),
        case is_function(Cancel, 0) of
            true -> Cancel;
            false -> none
        end
    end}.

%% ---------------------------------------------------------------------------
%% §E18.3 · The run queue
%%
%% The scheduler's state is the Erlang process's, in its process dictionary:
%%
%%   geng_queue    the processes enqueued for the next batch, newest first
%%   geng_main     the tree's root process
%%   geng_result   the root's outcome, once it has one
%%   {gp, Gid}     one Geng process
%%   {scope, Sid}  one `concurrent` or `race`
%%   geng_reqs     the `gen_server` requests waited on, by request id (D445)
%%   geng_soon     their soonest deadline, or one earlier (D467)
%%   geng_one      a tree of one's answer given in this process (§TT19)
%%   geng_inplace  `{Parent}` while the tree is a tree of one, whose waits
%%                 may be made in place (D470)
%%   {geng_src, Pid}  a source this process made, and its tag (D567)
%%   geng_srcs     how many there are, and when the next pass runs (D567)
%%
%% The process dictionary is per Erlang process by construction, which is
%% exactly one scheduler, and `run/2` refuses a second in the same process.
%% §BM13 measured the cost: an `andThen` step is 0.37 µs here against 0.25 for
%% the mapping that kept its state in a loop's arguments. A tree of one keeps
%% it in `one/5`'s arguments (§TT19); a tree of several keeps it here (D468):
%% it would need its processes by id in a map in place of the dictionary, and
%% the dictionary is at most 10 to 15% of such a tree's time (m2-beam-toptier.md
%% §TT41.3).
%% ---------------------------------------------------------------------------

%% Run a task to its outcome, `{ok, V}` or `{error, E}`, in this process.
run(Task) -> run(Task, undefined).

%% Parent is the Erlang process whose exit cancels this tree (D376).
%%
%% D403 · One scheduler to a process, so a `run` inside a running tree -- an
%% extern, or a callback an Erlang library calls synchronously, running Geng
%% again -- is refused by name. Making it work would stall the outer tree for
%% as long as the inner one ran, which is the blocking call D375 rules out:
%% run the inner tree in a process of its own, as `call_blocking` does.
run(Task, Parent) ->
    case get(geng_queue) of
        undefined -> ok;
        _ -> erlang:error({geng_rt, nested_run})
    end,
    %% The queue is there from the first step, so D403's refusal is the same
    %% whether a nested run comes before the tree's first wait or after it.
    put(geng_queue, []),
    %% A `Task.parallel` child is handed its parent's context here (`remote`).
    Context = case erase(geng_ctx) of undefined -> {}; C -> C end,
    try quick(Task, [], Context) of
        {done, Outcome} -> erase(geng_queue), Outcome;
        {wait, Rest, Stack, Context2} -> run_tree(Rest, Stack, Context2, Parent)
    catch
        Class:Reason:Stack -> forget(), erlang:raise(Class, Reason, Stack)
    end.

%% A task's steps before its first wait need no scheduler: `succeed`, `fail`,
%% `and_then` and `on_error` are stepped here on a stack of this function's
%% own, and a task that never waits -- most of a `gen_server`'s callbacks --
%% answers without one, which was half of a server's cost per call
%% (m2-beam-toptier.md §TT16.2). At anything else the task that is left, the
%% node with the stack folded back around it, runs as it always did. Nothing
%% here receives, so an exit from `Parent` waits in the mailbox as it did.
quick({succeed, V}, [{ok, K} | S], C) -> quick(K(V), S, C);
quick({succeed, V}, [{map, F} | S], C) -> quick({succeed, F(V)}, S, C);
quick({fail, _} = T, [{map, _} | S], C) -> quick(T, S, C);
quick({succeed, _} = T, [{error, _} | S], C) -> quick(T, S, C);
quick({fail, E}, [{error, K} | S], C) -> quick(K(E), S, C);
quick({fail, _} = T, [{ok, _} | S], C) -> quick(T, S, C);
quick(T, [{context, Before} | S], _) when element(1, T) =:= succeed; element(1, T) =:= fail -> quick(T, S, Before);
quick({succeed, V}, [], _) -> {done, {ok, V}};
quick({fail, E}, [], _) -> {done, {error, E}};
quick({and_then, K, T}, S, C) -> quick(T, [{ok, K} | S], C);
quick({map, F, T}, S, C) -> quick(T, [{map, F} | S], C);
quick({on_error, K, T}, S, C) -> quick(T, [{error, K} | S], C);
quick({context}, S, C) -> quick({succeed, C}, S, C);
quick({with_context, C2, T}, S, C) -> quick(T, [{context, C} | S], C2);
%% The stack is `one/5`'s, frame for frame, so the tree takes it as it is.
quick(T, S, C) -> {wait, T, S, C}.

%% D569 · A tree that ends frees the sources it made that its outcome does not
%% hold (`tree_end/1`) before `forget/0` drops its registry.
run_tree(Task, Stack, Context, Parent) ->
    put(geng_queue, []),
    put(geng_inplace, {Parent}),
    try one(Task, Stack, Parent, none, Context) of
        Outcome -> tree_end(Outcome), Outcome
    catch
        Class:Reason:Trace -> tree_end(Reason), erlang:raise(Class, Reason, Trace)
    after
        forget()
    end.

%% ---------------------------------------------------------------------------
%% §BM19.1 · A tree of one Geng process (m2-beam-toptier.md §TT19)
%%
%% Most trees that wait have one Geng process at a time -- a server's callback,
%% a worker's loop, a client making one call after another -- and for those the
%% run queue, the process's map in the dictionary and the drain do nothing its
%% own task and stack would not do as a loop's arguments. `one/4` is that loop:
%% the task, the stack, the parent, and the token of the wait it last finished
%% (D447's `done`). An answer given in this process goes to one slot,
%% `geng_one`; one from elsewhere is `{geng_answer, one, Token, T}`.
%%
%% When a second Geng process appears -- a binding's start function made one:
%% a spawn, a scope, a kill's cleanup -- or the receive meets what only the
%% scheduler handles -- a kill, the parent's exit, a `sys` request -- the one
%% process is written into the dictionary as `{gp, one}` and the tree goes on in
%% `sched/1` exactly as it always did (`escalate/5`). `one` is the Gid the
%% messages from elsewhere already name, so `deliver` finds it.
%%
%% D470 · Until then a wait may be made in place: `geng_inplace` says so, and
%% `request/4` and `sleep/2` receive their answer themselves, inside the start
%% function, where there is nothing else to run. A kill or the parent's exit
%% met there is put back in the mailbox and the wait becomes the one it would
%% have been, so `one_wait` takes it with that wait still made: a release handler
%% that is waiting runs on to its end (Dnene252).
%% ---------------------------------------------------------------------------

one({succeed, V}, S, P, Done, C) -> one_unwind(ok, V, S, P, Done, C);
one({source_answer, _, V}, S, P, Done, C) -> one_unwind(ok, [V], S, P, Done, C);
one({carried_answer, _, _, V}, S, P, Done, C) -> one_unwind(ok, V, S, P, Done, C);
one({source_next, {geng_source, Pid, _}}, S, P, Done, C) ->
    one({binding, fun(Answer) -> next_from(Pid, Answer) end}, S, P, Done, C);
one({kill, Gid}, S, P, Done, C) ->
    one({binding, fun(Answer) -> killing(Gid, false, Answer) end}, S, P, Done, C);
one({source_pass, T}, S, P, Done, C) ->
    source_pass([T, S, C]),
    one(T, S, P, Done, C);
one({fail, E}, S, P, Done, C) -> one_unwind(error, E, S, P, Done, C);
one({and_then, K, T}, S, P, Done, C) -> one(T, [{ok, K} | S], P, Done, C);
one({map, F, T}, S, P, Done, C) -> one(T, [{map, F} | S], P, Done, C);
one({on_error, K, T}, S, P, Done, C) -> one(T, [{error, K} | S], P, Done, C);
one({bracket, Release, Use, T}, S, P, Done, C) -> one(T, [{acquiring, Release, Use} | S], P, Done, C);
one({and_then_sys, K, T}, S, P, Done, C) -> one(T, [{sys, ok, K} | S], P, Done, C);
one({on_error_sys, K, T}, S, P, Done, C) -> one(T, [{sys, error, K} | S], P, Done, C);
one({context}, S, P, Done, C) -> one_unwind(ok, C, S, P, Done, C);
one({with_context, C2, T}, S, P, Done, C) -> one(T, [{context, C} | S], P, Done, C2);
one({extern, Label, Start, direct}, S, P, Done, C) ->
    direct(Label, Start, S, P, Done, C);
one({extern, Label, Start, Direct}, S, P, Done, C) ->
    try Direct() of
        T -> one(T, S, P, Done, C)
    catch
        throw:geng_adopt ->
            one({extern, Label, Start}, S, P, Done, C)
    end;
one({extern, Label, Start}, S, P, Done, C) ->
    Token = make_ref(),
    Self = self(),
    Succeed = fun(V) -> extern_answer(Self, Token, Label, {succeed, V}) end,
    Fail = fun(E) -> extern_answer(Self, Token, Label, {fail, E}) end,
    Cancel = started(fun() -> Start(Succeed, Fail) end, C),
    Cancels = case is_function(Cancel, 0) of true -> Cancel; false -> none end,
    case get(geng_queue) of
        [] ->
            one_wait(Token, Cancels, S, P, Done, C);
        _ ->
            escalate(Token, Cancels, S, Done, C),
            sched(P)
    end;
one({binding, Start}, S, P, Done, C) ->
    Token = make_ref(),
    Self = self(),
    Answer = fun(T) ->
        case self() of
            Self ->
                case get({gp, one}) of
                    undefined -> answered_here(Token, T);
                    _ -> deliver(one, Token, T)
                end;
            _ ->
                Self ! {geng_answer, one, Token, T}
        end,
        ok
    end,
    Cancel = started(fun() -> Start(Answer) end, C),
    Cancels = case is_function(Cancel, 0) of true -> Cancel; false -> none end,
    case get(geng_queue) of
        [] ->
            one_wait(Token, Cancels, S, P, Done, C);
        _ ->
            escalate(Token, Cancels, S, Done, C),
            sched(P)
    end.

%% D476 · A declared row run in place: handed `Succeed` and `Fail` that only
%% record the outcome, under `geng_direct`, rather than the pair `one/5` makes
%% for an answer that may come later or from elsewhere, with its token and
%% slot. The row has answered when it returns, and the outcome is stepped on at
%% once. A `sys` request, a kill or the parent's exit met by a wait inside it
%% hands the request back (`geng_adopt`, `in_place/5`), and the row runs again as
%% an ordinary extern, whose `request/4` enters the request already sent rather
%% than sending another. A row
%% that answers twice, or does not answer, broke its declaration, and ends the
%% tree naming it.
direct(Label, Start, S, P, Done, C) ->
    put(geng_direct, {waiting, Label}),
    try Start(fun ?MODULE:direct_succeed/1, fun ?MODULE:direct_fail/1) of
        _ ->
            case erase(geng_direct) of
                {answered, _, T} -> one(T, S, P, Done, C);
                _ -> erlang:error({geng_extern_unanswered, Label})
            end
    catch
        throw:geng_adopt ->
            erase(geng_direct),
            one({extern, Label, Start}, S, P, Done, C)
    end.

direct_succeed(V) -> directly({succeed, V}).
direct_fail(E) -> directly({fail, E}).

%% An answer given anywhere else is a row answering after its tree moved on,
%% which is dropped as a late answer is (D286).
directly(T) ->
    case get(geng_direct) of
        {waiting, Label} -> put(geng_direct, {answered, Label, T}), ok;
        {answered, Label, _} -> erlang:error({geng_extern_twice, Label});
        _ -> ok
    end.

%% A start function of a tree of one, under the process's context (D449).
started(F, {}) -> F();
started(F, C) -> started_with(C, fun(_) -> F() end, none).

one_unwind(ok, V, [{map, F} | Rest], P, Done, C) ->
    one_unwind(ok, F(V), Rest, P, Done, C);
one_unwind(Kind, V, [{Kind, K} | Rest], P, Done, C) ->
    one(K(V), Rest, P, Done, C);
one_unwind(Kind, V, [{sys, Kind, K} | Rest], P, Done, C) ->
    one(K(V), Rest, P, Done, C);
one_unwind(ok, V, [{acquiring, Release, Use} | Rest], P, Done, C) ->
    one(Use(V), [{release, fun() -> Release(V) end} | Rest], P, Done, C);
one_unwind(Kind, V, [{release, Rel} | Rest], P, Done, C) ->
    one(Rel(), [{releasing, outcome(Kind, V), C} | Rest], P, Done, C);
one_unwind(_, _, [{releasing, Outcome, Before} | Rest], P, Done, _) ->
    one(Outcome, Rest, P, Done, Before);
one_unwind(Kind, V, [{context, Before} | Rest], P, Done, _) ->
    one_unwind(Kind, V, Rest, P, Done, Before);
one_unwind(Kind, V, [_ | Rest], P, Done, C) ->
    one_unwind(Kind, V, Rest, P, Done, C);
one_unwind(ok, V, [], _, _, _) ->
    {ok, V};
one_unwind(error, E, [], _, _, _) ->
    {error, E}.

%% An extern's answer, to the one process's wait on `Token`: in this process,
%% kept in the slot, or D447's report if the slot has an answer for that wait
%% already; after escalation, delivered as the scheduler delivers one; from
%% elsewhere, sent.
extern_answer(Self, Token, Label, T) ->
    case self() of
        Self ->
            case get({gp, one}) of
                undefined ->
                    case get(geng_one) of
                        {Token, _} -> erlang:error({geng_extern_twice, Label});
                        {done, Token} -> erlang:error({geng_extern_twice, Label});
                        _ -> put(geng_one, {Token, T})
                    end;
                _ -> deliver(one, Token, {extern_answer, Label, T})
            end;
        _ ->
            Self ! {geng_answer, one, Token, {extern_answer, Label, T}}
    end,
    ok.

%% An answer given in this process, to the one process's wait: kept for
%% `one_wait` to take, unless the wait has had one already, which for an
%% extern is D447's report and for anything else is dropped.
answered_here(Token, T) ->
    case get(geng_one) of
        {Token, _} -> twice(T);
        {done, Token} -> twice(T);
        _ -> put(geng_one, {Token, T})
    end.

twice({extern_answer, Label, _}) -> erlang:error({geng_extern_twice, Label});
twice(_) -> ok.

%% As `sched/1`'s receive, clause for clause, for a tree of one.
one_wait(Token, Cancel, S, P, Done, C) ->
    case get(geng_one) of
        {Token, T} ->
            %% The slot keeps this answer rather than `{done, Token}`: its
            %% token is the wait just finished, so a second answer finds it
            %% as it would find `done`, and no later wait's token is the same.
            %% It is one `put` a wait fewer (§TT24), and holds the value until
            %% the next answer given here or the tree's end.
            one(one_answer(T), S, P, Token, C);
        _ ->
            Owned = owned(),
            Reqs = requests(),
            receive
                {geng_answer, one, Token, T} ->
                    put(geng_one, {done, Token}),
                    one(one_answer(T), S, P, Token, C);
                {geng_answer, one, Done, T} ->
                    twice(T),
                    one_wait(Token, Cancel, S, P, Done, C);
                {geng_answer, one, _, _} ->
                    one_wait(Token, Cancel, S, P, Done, C);
                {[alias | R], _} = Msg when is_map_key(R, Reqs) ->
                    answered(R, Msg),
                    one_wait(Token, Cancel, S, P, Done, C);
                {'DOWN', R, process, _, _} = Msg when is_map_key(R, Reqs) ->
                    answered(R, Msg),
                    one_wait(Token, Cancel, S, P, Done, C);
                {geng_kill, From, KRef} ->
                    escalate(Token, Cancel, S, Done, C),
                    killed(P, From, KRef, normal);
                {'EXIT', P, Why} when P =/= undefined ->
                    escalate(Token, Cancel, S, Done, C),
                    killed(P, undefined, undefined, Why);
                {'EXIT', _, normal} ->
                    one_wait(Token, Cancel, S, P, Done, C);
                {'EXIT', _, Reason} ->
                    exit(Reason);
                {system, From, Req} when Owned ->
                    escalate(Token, Cancel, S, Done, C),
                    sys:handle_system_msg(Req, From, P, ?MODULE, [], {sched, P});
                _ when Owned ->
                    one_wait(Token, Cancel, S, P, Done, C)
            after next_deadline(Reqs) ->
                expire(Reqs),
                one_wait(Token, Cancel, S, P, Done, C)
            end
    end.

%% What an answer steps: the task inside a wrapper that says who gave it.
one_answer({extern_answer, _, T}) -> T;
one_answer({remote_answer, Pid, T, Kept}) -> forget_child(Pid), adopt(Kept, T);
one_answer(T) -> T.

%% The one process, written into the dictionary as the scheduler keeps a Geng
%% process, waiting on `Token`, with an answer already given in this process
%% delivered to it; the tree's main process from here on.
%%
%% `started_with/3` applies a start function with the running process's
%% context where `new_proc` finds it, so that a process it makes -- a spawn, a
%% scope's children, a kill's cleanup -- inherits it (D449). Its callers test
%% for the empty context first and apply the function themselves, so a
%% program that uses none pays one comparison a wait and no closure.
started_with(C, F, X) ->
    put(geng_ctx, C),
    try F(X) after erase(geng_ctx) end.

current_context() ->
    case get(geng_ctx) of
        undefined -> {};
        C -> C
    end.

escalate(Token, Cancel, S, Done, C) ->
    erase(geng_inplace),
    put({gp, one}, #{root => waiting, stack => S, wait => Token, cancel => Cancel,
                     done => Done, killed => false, ctx => C,
                     on_done => fun(R) -> put(geng_result, R) end}),
    put(geng_main, one),
    case erase(geng_one) of
        {Token, T} -> deliver(one, Token, T);
        _ -> ok
    end.

%% The scheduler's state, all of it, out of the process dictionary. A tree
%% that answers has emptied most of it by then, and one that crashes has not:
%% a boundary crash (D401) or a `Debug.todo` leaves every process and scope it
%% had, and without this the next `run` in the same process -- a `gen_server`
%% that caught the crash, an Erlang caller that tried again -- found them and
%% was refused as a nested run (§EI14).
forget() ->
    [drop_request(R) || R <- maps:keys(requests())],
    [erase(K) || {K, _} <- get(), scheduler_key(K)],
    ok.

scheduler_key(geng_queue) -> true;
scheduler_key(geng_result) -> true;
scheduler_key(geng_main) -> true;
scheduler_key({gp, _}) -> true;
scheduler_key({scope, _}) -> true;
scheduler_key(geng_reqs) -> true;
scheduler_key(geng_soon) -> true;
scheduler_key(geng_one) -> true;
scheduler_key(geng_inplace) -> true;
scheduler_key(geng_direct) -> true;
scheduler_key(geng_adopt) -> true;
scheduler_key(geng_adopt_sleep) -> true;
scheduler_key(geng_ctx) -> true;
scheduler_key({geng_src, _}) -> true;
scheduler_key(geng_srcs) -> true;
scheduler_key(_) -> false.

%% D404 · A tree in a process the runtime started for it (`spawn_tree`) owns
%% its mailbox, so the scheduler answers `sys`'s messages and drops every
%% message that is not its own, which bounds what a foreign send to a Geng
%% pid can leave behind (§BM5's backlog). A tree run by `run/1` in somebody
%% else's process -- a `gen_server` running a Geng callback -- does neither:
%% that mailbox is the server's, and a `call` queued behind the callback or a
%% `sys` request for the server is not the scheduler's to answer or drop.
%%
%% D409 · `run_main`'s process and a `Task.parallel` child's are the runtime's
%% too, so they own theirs: `Beam.Process.self` hands their pids to Geng code,
%% which may hand them to anything that sends.
owned() -> get(geng_owned) =:= true.

sched(Parent) ->
    drain(),
    case get(geng_result) of
        undefined ->
            Owned = owned(),
            Reqs = requests(),
            receive
                {geng_answer, Gid, Token, T} ->
                    deliver(Gid, Token, T),
                    more_answers(),
                    sched(Parent);
                {[alias | R], _} = Msg when is_map_key(R, Reqs) ->
                    answered(R, Msg),
                    sched(Parent);
                {'DOWN', R, process, _, _} = Msg when is_map_key(R, Reqs) ->
                    answered(R, Msg),
                    sched(Parent);
                {geng_kill, From, KRef} ->
                    killed(Parent, From, KRef, normal);
                {'EXIT', Parent, Why} when Parent =/= undefined ->
                    killed(Parent, undefined, undefined, Why);
                {'EXIT', _, normal} ->
                    sched(Parent);
                {'EXIT', _, Reason} ->
                    exit(Reason);
                {system, From, Req} when Owned ->
                    sys:handle_system_msg(Req, From, Parent, ?MODULE, [], {sched, Parent});
                _ when Owned ->
                    sched(Parent)
            after next_deadline(Reqs) ->
                expire(Reqs),
                sched(Parent)
            end;
        R ->
            R
    end.

%% Every answer already in the mailbox joins this batch, as a JavaScript drain
%% takes every enqueue made before it started.
more_answers() ->
    receive
        {geng_answer, Gid, Token, T} -> deliver(Gid, Token, T), more_answers()
    after 0 ->
        ok
    end.

%% §E18.4 · An answer does anything only while the process's wait is still the
%% token it was made for. A second answer, or one after a kill, is dropped
%% (D286), except an extern's second answer to the wait its process last
%% finished, which is reported (D447, `extern/2`).
deliver(Gid, Token, {remote_answer, Pid, T, Kept}) ->
    forget_child(Pid),
    deliver(Gid, Token, adopt(Kept, T));
deliver(Gid, Token, {extern_answer, Label, T}) ->
    case get({gp, Gid}) of
        #{wait := Token} = P -> answer(Gid, P, Token, T);
        #{done := Token} -> erlang:error({geng_extern_twice, Label});
        _ -> ok
    end;
deliver(Gid, Token, T) ->
    case get({gp, Gid}) of
        #{wait := Token} = P -> answer(Gid, P, Token, T);
        _ -> ok
    end.

%% A `Task.parallel` child has answered and is ending: the link that let its
%% crash or its parent's exit reach the other (D376) has done its work, and its
%% `'EXIT'`, `normal`, would otherwise be left in a mailbox that may be a
%% caller's (m2-beam-toptier.md §TT17). `unlink` and a flush take it out whether
%% it came before the answer or not.
forget_child(Pid) ->
    erlang:unlink(Pid),
    receive {'EXIT', Pid, _} -> ok after 0 -> ok end.

answer(Gid, P, Token, T) ->
    put({gp, Gid}, P#{wait := none, cancel := none, root := T, done := Token}),
    enqueue(Gid).

enqueue(Gid) -> put(geng_queue, [Gid | get(geng_queue)]).

%% The drain takes the whole queue as a batch, replaces it with an empty one,
%% steps each process in order, and repeats. An enqueue during a drain joins the
%% next batch, so no process steps inside another's step.
drain() ->
    case get(geng_queue) of
        [] -> ok;
        Q -> put(geng_queue, []), [step(G) || G <- lists:reverse(Q)], drain()
    end.

%% ---------------------------------------------------------------------------
%% D445 · A `gen_server` request, waited on by the scheduler itself
%%
%% `Beam.Client.call` used to make its `gen_server:call` in a process spawned
%% for it, because the call blocks and D375 says an extern may not block the
%% scheduler. That process was a third of a call's time (m2-beam-toptier.md
%% §TT14.4). OTP's asynchronous half of a call needs none: the request goes
%% out as `gen_server:send_request` sends it -- a monitor that is also the
%% reply's alias, and `{'$gen_call', {self(), [alias | Ref]}, Request}` --
%% and the reply comes back as a message this receive takes among its others.
%% It is written out rather than called because `send_request`'s id is opaque
%% to dialyzer, and this module uses it as the reference it is.
%%
%% The receive matches a reply by its request id only, with `is_map_key` as
%% OTP's own `receive_response` does, so a scheduler inside a `gen_server`
%% callback never takes a message that is the server's (D404). The reply's
%% shapes, the request's and `{[alias | ReqId], Reply}`, are `gen`'s, the same
%% in OTP 27 and 28, and `interop/otp-call` is what would see them change. The time limit is a deadline
%% the receive's `after` keeps, not a timer, so nothing is left in a mailbox
%% the scheduler does not own when a reply wins the race.
%%
%% `OnAnswer` is called in this process with `{reply, Reply}`,
%% `{error, {Reason, Server}}` or `timeout`, once, unless the wait is
%% cancelled first. What `request/4` answers is the cancel function.
%% ---------------------------------------------------------------------------

-dialyzer({no_improper_lists, [sched/1, sched_to_end/1, request/4, in_place/5, call/3, called/4, drop_alias/1, drop_request/1]}).

request(Server, Request, Milliseconds, OnAnswer) ->
    case erase(geng_adopt) of
        undefined ->
            R = erlang:monitor(process, Server, [{alias, demonitor}]),
            _ = erlang:send(Server, {'$gen_call', {self(), [alias | R]}, Request}, [noconnect]),
            case get(geng_inplace) of
                {Parent} -> in_place(R, Milliseconds, OnAnswer, Parent, owned());
                undefined -> requested(R, Milliseconds, OnAnswer)
            end;
        %% D476 · the request a declared row sent before a `sys` request
        %% stopped its wait, entered with the time it had left.
        {R, Left} ->
            requested(R, Left, OnAnswer)
    end.

%% The request entered for the scheduler's receive to take the reply among
%% its others.
%%
%% D467 · The soonest deadline is kept rather than found at every wait, which
%% read every request and made a tree of N processes in calls O(N) a wait: 83
%% µs a call at 4,096 (m2-beam-toptier.md §TT41.2). A request that ends leaves
%% it as it is. A soonest that is too early wakes the receive once, and
%% `expire`, which reads every request anyway, finds the true one.
requested(R, Milliseconds, OnAnswer) ->
    Deadline = erlang:monotonic_time(millisecond) + Milliseconds,
    put(geng_reqs, maps:put(R, {Deadline, OnAnswer}, requests())),
    case get(geng_soon) of
        Soon when is_integer(Soon), Soon =< Deadline -> ok;
        _ -> put(geng_soon, Deadline)
    end,
    fun() -> drop_request(R), ok end.

%% D470 · A tree of one waits for the reply here, as `gen_server:call` does,
%% rather than entering the request and returning to `one_wait`: there is no
%% other Geng process to run meanwhile. The receive takes what `one_wait`'s
%% would have: the reply and the monitor's `'DOWN'` by the request only
%% (D404), the time limit, and a kill, the parent's exit and a `sys` request,
%% which are put back in the mailbox while the call becomes the entered request
%% it would have been, so the scheduler answers `sys` and kills, and the reply
%% still reaches the call. A message that is none of these stays where it
%% is for the next `one_wait`, which is also where a second answer from an
%% extern is reported (D447).
in_place(R, Ms, OnAnswer, Parent, Owned) ->
    receive
        {[alias | R], Reply} ->
            erlang:demonitor(R, [flush]),
            OnAnswer({reply, Reply}),
            none;
        {'DOWN', R, process, Server, Reason} ->
            OnAnswer({error, {Reason, Server}}),
            none;
        {geng_kill, _, _} = Msg ->
            entered(Msg, R, Ms, OnAnswer);
        {'EXIT', Parent, _} = Msg when Parent =/= undefined ->
            entered(Msg, R, Ms, OnAnswer);
        {'EXIT', _, normal} ->
            in_place(R, Ms, OnAnswer, Parent, Owned);
        {'EXIT', _, Reason} ->
            exit(Reason);
        {system, _, _} = Msg when Owned ->
            entered(Msg, R, Ms, OnAnswer)
    after Ms ->
        drop_alias(R),
        OnAnswer(timeout),
        none
    end.

%% The call as the entered request it would have been, and `Msg` for the
%% scheduler's receive.
entered(Msg, R, Ms, OnAnswer) ->
    self() ! Msg,
    case get(geng_direct) of
        {waiting, _} ->
            %% D476: the row's continuations only record, so the request goes
            %% back to the row's ordinary start, whose `request/4` enters it;
            %% the time it had is kept.
            put(geng_adopt, {R, Ms}),
            throw(geng_adopt);
        _ ->
            requested(R, Ms, OnAnswer)
    end.

%% D476 · A call's direct function's wait (`geng_client:call_direct`): the
%% request sent and its answer received here, in a tree of one, as the shape
%% `request/4`'s `OnAnswer` is handed: `{reply, Reply}`, `timeout` or
%% `{error, {Reason, Server}}`. A kill, the parent's exit or a `sys` request
%% hands the request to the row's ordinary start, whose `request/4` enters it
%% (`geng_adopt`).
call(Server, Request, Milliseconds) ->
    R = erlang:monitor(process, Server, [{alias, demonitor}]),
    _ = erlang:send(Server, {'$gen_call', {self(), [alias | R]}, Request}, [noconnect]),
    {Parent} = get(geng_inplace),
    called(R, Milliseconds, Parent, owned()).

called(R, Ms, Parent, Owned) ->
    receive
        {[alias | R], Reply} ->
            erlang:demonitor(R, [flush]),
            {reply, Reply};
        {'DOWN', R, process, Server, Reason} ->
            {error, {Reason, Server}};
        {geng_kill, _, _} = Msg ->
            adopted(Msg, R, Ms);
        {'EXIT', Parent, _} = Msg when Parent =/= undefined ->
            adopted(Msg, R, Ms);
        {'EXIT', _, normal} ->
            called(R, Ms, Parent, Owned);
        {'EXIT', _, Reason} ->
            exit(Reason);
        {system, _, _} = Msg when Owned ->
            adopted(Msg, R, Ms)
    after Ms ->
        drop_alias(R),
        timeout
    end.

adopted(Msg, R, Ms) ->
    self() ! Msg,
    put(geng_adopt, {R, Ms}),
    throw(geng_adopt).

drop_alias(R) ->
    erlang:demonitor(R, [flush]),
    receive {[alias | R], _} -> ok after 0 -> ok end.

%% D470 · `Done` called after `Milliseconds`, or `infinity`, unless cancelled
%% first: in place in a tree of one, as `in_place` waits for a reply, and
%% otherwise in a timer process whose cancel is the answer. A `sys` request, a
%% kill or the parent's exit met in place hands the time that is left to a
%% timer, as a call hands its request to the scheduler.
sleep(Milliseconds, Done) ->
    case erase(geng_adopt_sleep) of
        undefined ->
            case get(geng_inplace) of
                {Parent} -> slept(Milliseconds, none, Done, Parent, owned());
                undefined -> timer(Milliseconds, Done)
            end;
        Left ->
            timer(Left, Done)
    end.

slept(Ms, Deadline, Done, Parent, Owned) ->
    receive
        {geng_kill, _, _} = Msg ->
            timed(Msg, deadline(Ms, Deadline), Done);
        {'EXIT', Parent, _} = Msg when Parent =/= undefined ->
            timed(Msg, deadline(Ms, Deadline), Done);
        {'EXIT', _, normal} ->
            D = deadline(Ms, Deadline),
            slept(left(D), D, Done, Parent, Owned);
        {'EXIT', _, Reason} ->
            exit(Reason);
        {system, _, _} = Msg when Owned ->
            timed(Msg, deadline(Ms, Deadline), Done)
    after Ms ->
        Done(),
        none
    end.

timed(Msg, Deadline, Done) ->
    self() ! Msg,
    case get(geng_direct) of
        {waiting, _} ->
            %% D476: as `in_place`, the rest of the sleep is the ordinary
            %% start's, a timer for the time left.
            put(geng_adopt_sleep, left(Deadline)),
            throw(geng_adopt);
        _ ->
            timer(left(Deadline), Done)
    end.

deadline(infinity, _) -> infinity;
deadline(Ms, none) -> erlang:monotonic_time(millisecond) + Ms;
deadline(_, Deadline) -> Deadline.

left(infinity) -> infinity;
left(Deadline) -> max(0, Deadline - erlang:monotonic_time(millisecond)).

timer(Ms, Done) ->
    Timer = spawn(fun() ->
        receive cancel -> ok
        after Ms -> Done()
        end
    end),
    fun() -> Timer ! cancel, ok end.

%% No requests is no entry, which `requests/0` reads as the empty map: an
%% `erase` stores nothing, where a `put` stores a new tuple.
set_requests(Reqs) when map_size(Reqs) =:= 0 -> erase(geng_soon), erase(geng_reqs);
set_requests(Reqs) -> put(geng_reqs, Reqs).

requests() ->
    case get(geng_reqs) of
        undefined -> #{};
        Reqs -> Reqs
    end.

%% What `gen_server:check_response` answers for the two, read here because the
%% receive has already matched them by their reference.
answered(R, Msg) ->
    {{_, OnAnswer}, Reqs} = maps:take(R, requests()),
    set_requests(Reqs),
    case Msg of
        {'DOWN', R, process, Server, Reason} ->
            OnAnswer({error, {Reason, Server}});
        {_, Reply} ->
            erlang:demonitor(R, [flush]),
            OnAnswer({reply, Reply})
    end.

next_deadline(Reqs) when map_size(Reqs) =:= 0 ->
    infinity;
next_deadline(_) ->
    max(0, get(geng_soon) - erlang:monotonic_time(millisecond)).

%% Every request whose deadline has passed answers `timeout`, as
%% `gen_server:call` exits with one, and the soonest deadline is found again
%% among those left (D467).
expire(Reqs) ->
    Now = erlang:monotonic_time(millisecond),
    [begin drop_request(R), OnAnswer(timeout) end
     || {R, {D, OnAnswer}} <- maps:to_list(Reqs), D =< Now],
    case [D || {D, _} <- maps:values(requests())] of
        [] -> erase(geng_soon);
        Ds -> put(geng_soon, lists:min(Ds))
    end,
    ok.

%% The monitor `send_request` made is also the reply's alias, and removing it
%% deactivates the alias, so a reply the server sends later is dropped by the
%% runtime; one already here is taken out of the mailbox.
drop_request(R) ->
    set_requests(maps:remove(R, requests())),
    erlang:demonitor(R, [flush]),
    receive
        {[alias | R], _} -> ok
    after 0 ->
        ok
    end.

%% The tree is cancelled: kill the root, run what the kill leaves, and only
%% then answer the killer (§E18.5). D404: the process then exits with the
%% reason it was cancelled for, which for a parent's exit is the parent's, so a
%% supervisor that sent `shutdown` sees `shutdown` and not a `shutdown_error`;
%% a `kill_tree` is an orderly stop and exits `normal`.
killed(Parent, From, KRef, Why) ->
    Main = get(geng_main),
    put(geng_result, undefined),
    case rawkill(Main) of
        none -> put(geng_result, killed);
        T -> new_proc(T, fun(_) -> put(geng_result, killed) end)
    end,
    _ = sched_to_end(Parent),
    case From of
        undefined -> ok;
        _ -> From ! {geng_killed, KRef}
    end,
    %% Not a scheduler key, so `forget/0` leaves it for `run_main/3` to read.
    put(geng_cancelled, true),
    exit(Why).

sched_to_end(Parent) ->
    drain(),
    case get(geng_result) of
        undefined ->
            Owned = owned(),
            Reqs = requests(),
            receive
                {geng_answer, Gid, Token, T} -> deliver(Gid, Token, T), sched_to_end(Parent);
                {[alias | R], _} = Msg when is_map_key(R, Reqs) -> answered(R, Msg), sched_to_end(Parent);
                {'DOWN', R, process, _, _} = Msg when is_map_key(R, Reqs) -> answered(R, Msg), sched_to_end(Parent);
                {'EXIT', _, normal} -> sched_to_end(Parent);
                {'EXIT', Parent, _} -> sched_to_end(Parent);
                {'EXIT', _, Reason} -> exit(Reason);
                {system, From, Req} when Owned ->
                    sys:handle_system_msg(Req, From, Parent, ?MODULE, [], {sched_to_end, Parent});
                _ when Owned -> sched_to_end(Parent)
            after next_deadline(Reqs) ->
                expire(Reqs),
                sched_to_end(Parent)
            end;
        R ->
            R
    end.

%% `sys`'s callbacks (D404). The state a `sys:get_state` sees is a summary of
%% the tree, since the scheduler's own is the process dictionary.
system_continue(_Parent, _Debug, {sched, P}) -> sched(P);
system_continue(_Parent, _Debug, {sched_to_end, P}) -> sched_to_end(P).

%% It does not return: `killed` ends the process, which is what `sys` asks of it.
-spec system_terminate(term(), pid(), list(), term()) -> no_return().
system_terminate(Reason, _Parent, _Debug, {_, P}) ->
    killed(P, undefined, undefined, Reason).

system_get_state(_Misc) ->
    Processes = length([K || {{gp, _}, _} = K <- get()]),
    {ok, #{geng_tree => #{processes => Processes, queued => length(get(geng_queue))}}}.

system_code_change(Misc, _Module, _Vsn, _Extra) -> {ok, Misc}.

%% ---------------------------------------------------------------------------
%% §E18.2 · The step, and §E18.1's per-process state
%%
%%   root    the task this process is working on, or none once it is finished;
%%           `waiting` while it waits, or `{reading, Pid}` while it waits on
%%           the source `Pid` (D567)
%%   stack   frames, innermost first: {ok, K}, {error, K}, {map, F} (D477),
%%           {acquiring, Release, Use} (Dnene251), {release, Rel}, or
%%           {releasing, Outcome, Ctx}, whose release handler is running and
%%           which goes on with the outcome under the context (Dnene252)
%%   wait    the identity of the wait in progress, or none
%%   cancel  that wait's cancel function, or none
%%   done    the identity of the wait it last finished, or none (D447)
%%   ctx     its context, which a process it makes starts with (D449)
%%   held    the event of the reader's answer it last stepped, as {Pid, E},
%%           until it next waits, or none (Dnene122)
%%   race    the race it is a branch of, which a reader's answer it steps
%%           commits, if it is one (Dnene122)
%% ---------------------------------------------------------------------------

new_proc(Task) -> new_proc(Task, none).

new_proc(Task, OnDone) ->
    new_proc(make_ref(), Task, OnDone, #{}).

new_proc(Gid, Task, OnDone, Extra) ->
    put({gp, Gid}, Extra#{root => Task, stack => [], wait => none, cancel => none,
                          done => none, killed => false, on_done => OnDone,
                          ctx => current_context()}),
    enqueue(Gid),
    Gid.

step(Gid) ->
    case get({gp, Gid}) of
        undefined -> ok;
        #{killed := true} -> erase({gp, Gid});
        #{root := Root, stack := Stack} = P -> step(Gid, P, Root, Stack)
    end.

step(Gid, P, {succeed, V}, Stack) ->
    unwind(Gid, P, ok, V, Stack);
%% Reading the answer *is* stepping it, so a kill from inside the step that
%% follows gives nothing back (D377). The process holds it instead, for a race
%% to carry while only pure work follows, and a reader's own answer commits
%% the race the process is a branch of (Dnene122). A race's answer that
%% carries one gives back but does not commit.
step(Gid, P, {source_answer, Src, V}, Stack) ->
    case P of
        #{race := Sid} when Sid =/= none -> commit(Sid, Gid);
        _ -> ok
    end,
    unwind(Gid, P#{held => {Src, V}}, ok, [V], Stack);
step(Gid, P, {carried_answer, Src, Given, V}, Stack) ->
    unwind(Gid, P#{held => {Src, Given}}, ok, V, Stack);
%% D567 · A read is a binding whose process says what it is parked on, so the
%% pass can tell a reader nothing reaches from any other wait.
step(Gid, P, {source_next, {geng_source, Pid, _}}, Stack) ->
    wait_on(Gid, P, fun(Answer) -> next_from(Pid, Answer) end, Stack, {reading, Pid});
step(Gid, P, {kill, Killed}, Stack) ->
    wait_on(Gid, P, fun(Answer) -> killing(Killed, Killed =:= Gid, Answer) end, Stack, waiting);
step(Gid, P, {source_pass, T}, Stack) ->
    source_pass([P, T, Stack]),
    step(Gid, P, T, Stack);
step(Gid, P, {fail, E}, Stack) ->
    unwind(Gid, P, error, E, Stack);
step(Gid, P, {map, F, T}, Stack) ->
    step(Gid, P, T, [{map, F} | Stack]);
step(Gid, P, {and_then, K, T}, Stack) ->
    step(Gid, P, T, [{ok, K} | Stack]);
step(Gid, P, {on_error, K, T}, Stack) ->
    step(Gid, P, T, [{error, K} | Stack]);
step(Gid, P, {context}, Stack) ->
    step(Gid, P, {succeed, maps:get(ctx, P)}, Stack);
step(Gid, P, {with_context, C, T}, Stack) ->
    step(Gid, P#{ctx := C}, T, [{context, maps:get(ctx, P)} | Stack]);
step(Gid, P, {and_then_sys, K, T}, Stack) ->
    step(Gid, P, T, [{sys, ok, K} | Stack]);
step(Gid, P, {on_error_sys, K, T}, Stack) ->
    step(Gid, P, T, [{sys, error, K} | Stack]);
step(Gid, P, {bracket, Release, Use, T}, Stack) ->
    step(Gid, P, T, [{acquiring, Release, Use} | Stack]);
step(Gid, P, {extern, Label, Start, _}, Stack) ->
    step(Gid, P, {extern, Label, Start}, Stack);
step(Gid, P, {extern, Label, Start}, Stack) ->
    step(Gid, P, extern_binding(Label, Start), Stack);
step(Gid, P, {binding, Start}, Stack) ->
    wait_on(Gid, P, Start, Stack, waiting).

wait_on(Gid, P, Start, Stack, Root) ->
    Token = make_ref(),
    put({gp, Gid}, P#{root := Root, stack := Stack, wait := Token, cancel := none, held => none}),
    Self = self(),
    %% An answer given in this process -- by a start function before it
    %% returns, by an extern the scheduler's receive calls back, by another
    %% Geng process's step -- is delivered here and not sent to it, as
    %% JavaScript's callback enqueues the process (m2-beam-toptier.md §TT16.3).
    %% `deliver` only enqueues, so the process still steps in the next batch.
    Answer = fun(T) ->
        case self() of
            Self -> deliver(Gid, Token, T);
            _ -> Self ! {geng_answer, Gid, Token, T}
        end,
        ok
    end,
    Cancel = case P of
        #{ctx := {}} -> Start(Answer);
        #{ctx := C} -> started_with(C, Start, Answer)
    end,
    %% A start function that answered before it returned has nothing to cancel.
    case get({gp, Gid}) of
        #{wait := Token} = P2 -> put({gp, Gid}, P2#{cancel := Cancel});
        _ -> ok
    end.

%% Pop frames until the top is a CONTINUE of this outcome. A RELEASE frame
%% matches neither, so both unwinds reach it, which is §E2's clauses 1 and 2 as
%% one control path.
unwind(Gid, P, Kind, V, []) ->
    erase({gp, Gid}),
    case P of
        #{on_done := none} -> ok;
        #{on_done := F} -> F({Kind, V})
    end;
unwind(Gid, P, ok, V, [{map, F} | Rest]) ->
    unwind(Gid, P, ok, F(V), Rest);
unwind(Gid, P, Kind, V, [{Kind, K} | Rest]) ->
    %% A program's continuation is a function from a value to a task, and
    %% cannot reach this process's state, so the state stays in hand.
    step(Gid, P, K(V), Rest);
unwind(Gid, P, Kind, V, [{context, Before} | Rest]) ->
    unwind(Gid, P#{ctx := Before}, Kind, V, Rest);
unwind(Gid, P, Kind, V, [{sys, Kind, K} | Rest]) ->
    %% One of the runtime's own may kill this very process -- a scope child's,
    %% which settles the scope and kills its children, itself among them -- so
    %% the state is written before it runs and read again after (§E18.5, step
    %% 3). Only `child/6` pushes these (m2-beam-toptier.md §TT16.5).
    put({gp, Gid}, P#{root := running, stack := Rest}),
    %% What the process holds of a reader's answer, for a race's child to
    %% carry (Dnene122): the continuation cannot reach this process's state.
    put(geng_held, maps:get(held, P, none)),
    Next = case P of
        #{ctx := {}} -> K(V);
        #{ctx := C} -> started_with(C, K, V)
    end,
    case get({gp, Gid}) of
        #{killed := true} -> erase({gp, Gid});
        undefined -> ok;
        P2 -> step(Gid, P2, Next, Rest)
    end;
unwind(Gid, P, ok, V, [{acquiring, Release, Use} | Rest]) ->
    step(Gid, P, Use(V), [{release, fun() -> Release(V) end} | Rest]);
unwind(Gid, P, Kind, V, [{release, Rel} | Rest]) ->
    %% A release handler is a `Task Never {}`, so the outcome cannot be
    %% replaced by a second failure.
    step(Gid, P, Rel(), [{releasing, outcome(Kind, V), maps:get(ctx, P)} | Rest]);
unwind(Gid, P, _, _, [{releasing, Outcome, Before} | Rest]) ->
    step(Gid, P#{ctx := Before}, Outcome, Rest);
unwind(Gid, P, Kind, V, [_ | Rest]) ->
    unwind(Gid, P, Kind, V, Rest).

outcome(ok, V) -> {succeed, V};
outcome(error, E) -> {fail, E}.

%% ---------------------------------------------------------------------------
%% §E18.5 · Cancellation hands back a task
%% ---------------------------------------------------------------------------

%% What the cancellation still has to run, or `none` if there is nothing left.
%% Every caller waits for it and does not merely start it, which is the
%% difference between a release handler being a guarantee and being a hope.
rawkill(Gid) ->
    case get({gp, Gid}) of
        undefined ->
            none;
        #{stack := Stack} = P ->
            case lists:keymember(releasing, 1, Stack) of
                true -> rawkill_releasing(Gid, P, Stack);
                false -> rawkill(Gid, P)
            end
    end.

%% Dnene252 · Inside a release handler, the outermost if one is inside another,
%% the process runs on to its end, wait and all, with nothing after it: no
%% frames below, and nobody told of its outcome but the kills waiting for it
%% (`end_of/1`). What was after it is done from here, from the outcome the
%% handler was run on.
rawkill_releasing(Gid, P, Stack) ->
    {Outer, [{releasing, Outcome, C} | _] = Inner} =
        lists:splitwith(fun(F) -> element(1, F) =/= releasing end, lists:reverse(Stack)),
    Cut = P#{stack := lists:reverse(Inner)},
    put({gp, Gid}, case Cut of
        #{cut := true} -> Cut;
        _ -> Cut#{cut => true, on_done := none}
    end),
    {Acquired, Left} = acquired(Outcome, lists:reverse(Outer), C, []),
    seq([end_of(Gid) | Acquired ++ [Rel() || {release, Rel} <- Left]]).

%% A task that ends when a process cut at its release handler has.
end_of(Gid) ->
    {binding, fun(Answer) ->
        case get({gp, Gid}) of
            undefined ->
                Answer({succeed, #{}});
            #{on_done := Before} = P ->
                put({gp, Gid}, P#{on_done := fun(R) ->
                    Answer({succeed, #{}}),
                    case Before of none -> ok; _ -> Before(R) end
                end})
        end,
        none
    end}.

rawkill(Gid, P) ->
    case P of
        #{stack := Stack, wait := W, cancel := C, root := Root} ->
            %% Answered by its source but not yet stepped: nobody read the
            %% event, so it goes back to the front of the source's queue
            %% (D377, §BM16). Any other answer may have acquired what a
            %% bracket is to release (Dnene251).
            {Acquired, Left} = case {W, Root} of
                {none, {source_answer, Src, V}} -> Src ! {push_front, V}, {[], Stack};
                {none, {carried_answer, Src, Given, _}} -> Src ! {push_front, Given}, {[], Stack};
                {none, _} -> acquired(Root, Stack, maps:get(ctx, P), []);
                _ -> {[], Stack}
            end,
            %% The wait and its cancel are cleared first, so a late answer is
            %% ignored whether or not the wait could be cancelled. What the
            %% cancel function returns goes first, which orders an inner
            %% scope's releases before this process's own.
            First =
                case W of
                    none -> [];
                    _ ->
                        case C of
                            none -> [];
                            _ ->
                                case C() of
                                    T when is_tuple(T) -> [T];
                                    _ -> []
                                end
                        end
                end,
            %% Each RELEASE frame's thunk is taken and the frame cleared, so a
            %% second kill releases nothing twice.
            Rels = Acquired ++ [Rel() || {release, Rel} <- Left],
            case W of
                none ->
                    put({gp, Gid},
                        P#{killed := true,
                           root := none,
                           stack := [F || F <- Stack, element(1, F) =/= release]});
                _ ->
                    erase({gp, Gid})
            end,
            seq(First ++ Rels)
    end.

%% Dnene251 · A process answered and not stepped since may have acquired what a
%% `bracket` is to release (m1b-bracket.md §E19). If it is acquiring, this runs
%% what is pure between the answer and the resource, and answers the releases it
%% comes to, innermost first and the resource's last, and the stack that is left.
%% A wait is not begun: what needs one had not acquired.
acquired(T, Stack, C, Rels) ->
    case lists:keymember(acquiring, 1, Stack) of
        true -> acquiring(T, Stack, C, Rels);
        false -> {lists:reverse(Rels), Stack}
    end.

acquiring({succeed, V}, [{acquiring, Release, _} | S], _, Rels) ->
    {lists:reverse(Rels, [Release(V)]), S};
acquiring({fail, _} = T, [{acquiring, _, _} | S], C, Rels) -> acquired(T, S, C, Rels);
acquiring({succeed, V}, [{ok, K} | S], C, Rels) -> acquiring(K(V), S, C, Rels);
acquiring({succeed, V}, [{map, F} | S], C, Rels) -> acquiring({succeed, F(V)}, S, C, Rels);
acquiring({fail, E}, [{error, K} | S], C, Rels) -> acquiring(K(E), S, C, Rels);
acquiring(T, [Frame | S], C, Rels) when element(1, T) =:= succeed; element(1, T) =:= fail ->
    case Frame of
        {release, Rel} -> acquiring(T, S, C, [Rel() | Rels]);
        {context, Before} -> acquiring(T, S, Before, Rels);
        _ -> acquiring(T, S, C, Rels)
    end;
acquiring({and_then, K, T}, S, C, Rels) -> acquiring(T, [{ok, K} | S], C, Rels);
acquiring({map, F, T}, S, C, Rels) -> acquiring(T, [{map, F} | S], C, Rels);
acquiring({on_error, K, T}, S, C, Rels) -> acquiring(T, [{error, K} | S], C, Rels);
acquiring({context}, S, C, Rels) -> acquiring({succeed, C}, S, C, Rels);
acquiring({with_context, C2, T}, S, C, Rels) -> acquiring(T, [{context, C} | S], C2, Rels);
acquiring({source_pass, T}, S, C, Rels) -> acquiring(T, S, C, Rels);
acquiring(_, S, _, Rels) -> {lists:reverse(Rels), S}.

seq([]) -> none;
seq([T]) -> T;
seq([T | Ts]) -> {and_then, fun(_) -> seq(Ts) end, T}.

%% §E18.5 as a primitive: `Process.kill` answers when the cancellation is
%% finished (D283). Its argument is `Process.spawn`'s answer (D574).
task_kill({geng_id, Gid, _}) ->
    task_kill(Gid);
task_kill(Gid) ->
    {kill, Gid}.

killing(Gid, Itself, Answer) ->
    case rawkill(Gid) of
        none ->
            Answer({succeed, #{}});
        Pending when Itself ->
            %% A release handler that kills its own process: it cannot wait for
            %% its own end, so the kill takes effect when it gets there.
            new_proc(Pending),
            Answer({succeed, #{}});
        Pending ->
            new_proc({and_then,
                      fun(_) -> Answer({succeed, #{}}), {succeed, #{}} end,
                      Pending})
    end,
    none.

%% `Process.spawn`: a fiber of this scheduler, answered at once (D283).
%%
%% D574 · The answer is `{geng_id, Gid, Tag}`, `Tag` a binary of the process's
%% own that its entry keeps too. A `Gid` is a reference, which nothing counts,
%% so where a copy of it went once it left the heap was not known, and a
%% reader with a release frame was never freed, since a kill naming it had to
%% find its handler. The tag is counted as a source's is, once for each
%% reference to it on every heap, queue and table of this node, so the pass can
%% ask whether anything but this heap holds the `Id` (`ids_escaped/1`).
task_spawn(Task) ->
    {binding, fun(Answer) ->
        Gid = make_ref(),
        Tag = binary:copy(?ID_TAG),
        new_proc(Gid, Task, none, #{id_tag => Tag}),
        Answer({succeed, {geng_id, Gid, Tag}}),
        none
    end}.

%% ---------------------------------------------------------------------------
%% §E18.6 · Scopes: `concurrent` and `race`
%%
%% Both are one scope over a fixed list of children, differing only in what a
%% child's success means. The scope settles at most once, on the first settle,
%% and settling kills every child and waits for what the kills leave.
%% ---------------------------------------------------------------------------

task_concurrent([]) -> {succeed, []};
task_concurrent(Tasks) -> scope(Tasks, all).

%% The first task is apart from the rest, as `Task.race` is, so a race can
%% never be given none (D110).
task_race(First, Rest) -> scope([First | Rest], first).

%% `map2` is `concurrent` of two and then the function, which is why it cannot
%% be Geng over `concurrent`: the two tasks have different result types.
%%
%% D606 · An argument already settled needs no scope (m3-sweep.md §SW15): a
%% `succeed` on either side makes it a `map` of the other, run where it stands,
%% and a `fail` first is that failure, since the scope killed the second before
%% it ran. A `fail` second keeps the scope, which lets the first run until it
%% waits, as the JavaScript scheduler does.
task_map2(F, {succeed, RA}, B) ->
    {map, fun(RB) -> (F(RA))(RB) end, B};
task_map2(_, {fail, _} = A, _) ->
    A;
task_map2(F, A, {succeed, RB}) ->
    {map, fun(RA) -> (F(RA))(RB) end, A};
task_map2(F, A, B) ->
    {and_then, fun([RA, RB]) -> {succeed, (F(RA))(RB)} end, task_concurrent([A, B])}.

scope(Tasks, Mode) ->
    {binding, fun(Answer) ->
        Sid = make_ref(),
        N = length(Tasks),
        put({scope, Sid}, #{settled => false, abandoned => false,
                            committed => false, left => [],
                            results => #{}, kids => []}),
        %% A race's branch knows its race, which a reader's answer it steps
        %% commits (Dnene122).
        Race = case Mode of first -> Sid; all -> none end,
        Kids = [new_proc(make_ref(), child(Sid, I, T, Mode, N, Answer), none, #{race => Race})
                || {I, T} <- lists:zip(lists:seq(1, N), Tasks)],
        S = get({scope, Sid}),
        put({scope, Sid}, S#{kids := Kids}),
        fun() -> scope_cancel(Sid) end
    end}.

child(Sid, I, T, Mode, N, Answer) ->
    {on_error_sys,
     fun(E) -> settle(Sid, {fail, E}, Answer), {succeed, #{}} end,
     {and_then_sys,
      fun(V) ->
          %% What the branch holds of a reader's answer it did only pure work
          %% after, which a race's answer carries on, so that a race killed
          %% before its answer is stepped hands the item back too (Dnene122).
          Held = case erase(geng_held) of
              {_, _} = H -> H;
              _ -> none
          end,
          case Mode of
              first ->
                  case Held of
                      {Src, Given} -> settle(Sid, {carried_answer, Src, Given, V}, Answer);
                      none -> settle(Sid, {succeed, V}, Answer)
                  end;
              all ->
                  S = #{results := Rs} = get({scope, Sid}),
                  Rs2 = Rs#{I => V},
                  put({scope, Sid}, S#{results := Rs2}),
                  case map_size(Rs2) of
                      N -> settle(Sid, {succeed, [maps:get(K, Rs2) || K <- lists:seq(1, N)]}, Answer);
                      _ -> ok
                  end
          end,
          {succeed, #{}}
      end,
      T}}.

%% A race's branch has taken something: its siblings are cancelled now, so
%% that none is killed later holding what it took, and what that leaves to do
%% waits for the settle, when it ran before (Dnene122).
commit(Sid, Winner) ->
    case get({scope, Sid}) of
        #{settled := false, abandoned := false, committed := false, kids := Kids} = S ->
            Left = [T || K <- Kids, K =/= Winner, (T = rawkill(K)) =/= none],
            put({scope, Sid}, S#{committed := true, left := Left});
        _ ->
            ok
    end.

settle(Sid, Outcome, Answer) ->
    case get({scope, Sid}) of
        #{settled := false, kids := Kids, left := Left} = S ->
            put({scope, Sid}, S#{settled := true, left := []}),
            %% Killing a finished child costs nothing, and is how the winners
            %% are disposed of too.
            case seq(Left ++ [T || K <- Kids, (T = rawkill(K)) =/= none]) of
                none ->
                    erase({scope, Sid}),
                    Answer(Outcome);
                Rest ->
                    new_proc({and_then,
                              fun(_) ->
                                  case {erase({scope, Sid}), Outcome} of
                                      %% Nobody takes the answer, so what it
                                      %% carries goes back.
                                      {#{abandoned := true}, {carried_answer, Src, Given, _}} ->
                                          Src ! {push_front, Given};
                                      {#{abandoned := true}, _} -> ok;
                                      _ -> Answer(Outcome)
                                  end,
                                  {succeed, #{}}
                              end,
                              Rest})
            end;
        _ ->
            ok
    end.

%% A scope cancelled from outside is waited for like any other: it marks itself
%% abandoned so that a settle already in flight does not answer, and hands back
%% what killing every child leaves (D107, D108).
scope_cancel(Sid) ->
    case get({scope, Sid}) of
        undefined ->
            none;
        #{kids := Kids, left := Left} = S ->
            put({scope, Sid}, S#{abandoned := true, left := []}),
            seq(Left ++ [T || K <- Kids, (T = rawkill(K)) =/= none])
    end.

%% ---------------------------------------------------------------------------
%% D373 · `Task.parallel`: a child is a scheduler in an Erlang process of its
%% own, so it may use another core, and it copies what it captures and what it
%% answers (§BM2). It has `concurrent`'s contract and differs only in cost.
%% ---------------------------------------------------------------------------

parallel([]) -> {succeed, []};
parallel(Tasks) -> scope([remote(T) || T <- Tasks], all).

remote(T) ->
    {binding, fun(Answer) ->
        Owner = self(),
        Root = root(),
        Context = current_context(),
        Pid = spawn_link(fun() ->
            process_flag(trap_exit, true),
            put(geng_owned, true),
            put(geng_root, Root),
            case Context of
                {} -> ok;
                _ -> put(geng_ctx, Context)
            end,
            Outcome = case run(T, Owner) of
                {ok, V} -> {succeed, V};
                {error, E} -> {fail, E}
            end,
            %% D569 · the sources the child made that its answer may hold,
            %% for the parent to register as its own.
            Answer({remote_answer, self(), Outcome, kept_sources()})
        end),
        %% The cancel is a kill that waits for the child's release handlers,
        %% which run over there.
        fun() -> unlink(Pid), kill_tree(Pid), ok end
    end}.

%% D375 · A blocking Erlang call does not run in the scheduler's process: a
%% `gen_server:call` inside a `Task` extern would stop every fiber in the tree.
%% The cost is one copy of what the fun captures and one of its result.
call_blocking(Fun) ->
    {binding, fun(Answer) ->
        Pid = spawn(fun() -> Answer({succeed, Fun()}) end),
        fun() -> exit(Pid, kill), ok end
    end}.

%% ---------------------------------------------------------------------------
%% §E18.8 · `Source` (D71, F4)
%%
%% A queue of values, at most one parked reader, and a closed flag, in an
%% Erlang process of its own — a `make_ref()` cannot be sent to, and an alias
%% delivers only to its creator, while a `race` child reading its parent's
%% source is an idiom in the corpus (§BM5).
%%
%% D430 · A source belongs to its tree's root, the Erlang process running the
%% outermost tree -- a server, `main`'s process, a worker's, or the Erlang
%% process that called a library root -- and ends when it does, open or not.
%% Every Geng reader of it is in that tree, and every process of the tree ends
%% with the root (D376), so nothing is left that could read it; before D430 an
%% open source watched only its creator and outlived it, and whatever still
%% emitted into it filled a queue nobody could read (m2-interop.md §EI27.2).
%% The root and not the creator, because a `Task.parallel` child may make a
%% source and answer it to its parent.

%%
%% D567 · and before then, once nothing can reach it: a source is
%% `{geng_source, Pid, Tag}`, and the scheduler that made it frees it, and the
%% readers parked on it, when its pass finds it unreachable (below).
%% ---------------------------------------------------------------------------

source_new() ->
    {binding, fun(Answer) ->
        Root = root(),
        Tag = binary:copy(?SOURCE_TAG),
        Pid = spawn(fun() -> monitor(process, Root), source_loop_entry(Tag) end),
        Answer(registered({geng_source, Pid, Tag})),
        none
    end}.

%% Answers `[V]`, or `[]` once the source is closed and drained. A list and not
%% a `Maybe`, so that nothing here names a Geng constructor (D254).
source_next(S) -> {source_next, S}.

%% D430 · A source that has ended answers as a closed and drained one does. Only
%% a reader outside the root's tree can ask one, since the tree ended with it: a
%% source handed on in a message, which nothing promises (D370).
next_from(Pid, Answer) ->
    case ended(Pid) of
        true ->
            Answer({succeed, []}),
            none;
        false ->
            next_parked(Pid, Answer)
    end.

next_parked(Pid, Answer) ->
    Ref = make_ref(),
    Pid ! {next, Ref, self(), Answer},
    %% Cancelling a parked read is a handshake: the source may already have
    %% answered this reader, whose kill would take the event with it, so the
    %% source says which it was and puts a taken event back first. A source
    %% that has ended says nothing, which is the cancel of a `Task.parallel`
    %% child whose root has just died (D430), so the wait watches it too.
    fun() ->
        M = monitor(process, Pid),
        Pid ! {unpark, Ref, self()},
        receive
            {unparked, Ref} -> demonitor(M, [flush]), ok;
            {'DOWN', M, process, _, _} -> ok
        end
    end.

source_close({geng_source, Pid, _}) ->
    {binding, fun(Answer) -> Pid ! close, Answer({succeed, #{}}), none end}.

%% D1100 (geng-lang source-emit.md §SE5) · Geng code pushing into a source.
%% `emit` is the one-way message an extern's handle sends, and drops what a
%% closed source will not take. `deliver` asks the source's process, which takes
%% the event as `emit` does and answers whether it did, so the answer is exact:
%% the process that holds the closed flag is the one that answers. A source that
%% has ended answers `false` here, as `emit/2` answers `closed`.
source_emit(S, V) ->
    {binding, fun(Answer) -> emit(S, V), Answer({succeed, #{}}), none end}.

source_deliver({geng_source, Pid, _}, V) ->
    {binding, fun(Answer) ->
        case ended(Pid) of
            true -> Answer({succeed, false});
            false -> Pid ! {deliver, V, Answer}
        end,
        none
    end}.

%% What an `erlang` extern is handed in place of the source itself: the two
%% things an implementation may do to one, and not the source (F4).
%% Both hold the whole source, tag and all, so that a handle kept elsewhere
%% keeps the source (D567).
%%
%% D570 · Making a handle is a door: what an implementation does with it may
%% take it to another node, where no count here sees it (m3-memory.md §MM17),
%% so the source is told it has escaped, and keeps it for good.
source_handle(S) ->
    escape(S),
    #{emit => fun(V) -> emit(S, V) end,
      close => fun() -> close(S) end}.

%% The same handle for a `Source` whose type checks something: each event
%% passes through `Check` in the emitting process, so a bad one is a boundary
%% crash in the implementation that emitted it rather than a value no Geng code
%% expects in the reader's (F3, D401).
source_handle(S, Check) ->
    escape(S),
    #{emit => fun(V) -> emit(S, Check(V)) end,
      close => fun() -> close(S) end}.

close({geng_source, Pid, _}) -> Pid ! close, ok.

%% D571 · A source escapes by being sent a copy of its tag, before the handle is
%% handed on. The copy counts in the tag's count from the moment it is sent,
%% on this node, so a pass between the send and its arrival sees one more
%% holder than the tree and the source (`escaped/3`); the source marks itself
%% when it takes the message, and the pass asks for the mark from then on.
%% The mark is the source's own, so it ends with the source and nothing else
%% can take it away. A source on another node is not counted on its own node
%% while the message is on its way.
escape({geng_source, Pid, Tag}) ->
    Pid ! {geng_escaped, Tag},
    ok.

%% D572 · `Outbound`'s door is the node's edge (m3-memory.md §MM22). A value
%% Geng sends to a process on this node holds each source's tag where the
%% source's count sees it, so the pass keeps the source while it is held there
%% and frees it once it is dropped; one sent to a process on another node is a
%% copy whose tag is another binary there, so every source in it escapes,
%% before the send. The `beam` package's externs that send (`send`, `call`,
%% `cast`) call this with the pid the value goes to. A server's or a state
%% machine's reply needs no call: its callback is a tree whose kept sources
%% are left unregistered when it ends (D569), so no pass looks at them. The
%% walk has no budget: a send to another node encodes every
%% word of the term, sharing flattened, and the walk is the same order.
%% Erlang code on this node that relays to another node a source it was sent
%% is not seen; the raw term is nothing it is promised (D370), and the handle
%% has its own door (D570).
%%
%% D574 · A `Process.Id` of this tree in the term escapes too, for good: its
%% tag's copy on the other node is not counted here.
leaving(Dest, _Term) when node(Dest) =:= node() ->
    ok;
leaving(_Dest, Term) ->
    Found = sources_in(Term, #{}),
    [escape(S) || {geng_source, _, _} = S <- maps:values(Found)],
    [id_escapes(Gid) || {geng_id, Gid, _} <- maps:values(Found)],
    ok.

%% D574 · The `Process.Id`s of this tree in a term, marked escaped, for a timer
%% that sends it to another node later from a process of its own, where this
%% tree's entries are not (`geng_process:send_after/5`).
ids_leaving(Dest, _Term) when node(Dest) =:= node() ->
    ok;
ids_leaving(_Dest, Term) ->
    [id_escapes(Gid) || {geng_id, Gid, _} <- maps:values(sources_in(Term, #{}))],
    ok.

id_escapes(Gid) ->
    case get({gp, Gid}) of
        #{} = P -> put({gp, Gid}, P#{id_escaped => true});
        undefined -> ok
    end.

%% Every source in a term, by pid, and every `Process.Id`, by `Gid`, a
%% closure's captured terms included.
sources_in({geng_source, Pid, Tag} = S, Found)
  when is_pid(Pid), is_binary(Tag), byte_size(Tag) =:= ?SOURCE_TAG_BYTES ->
    Found#{Pid => S};
sources_in({geng_id, Gid, Tag} = I, Found)
  when is_reference(Gid), is_binary(Tag), byte_size(Tag) =:= ?ID_TAG_BYTES ->
    Found#{Gid => I};
sources_in(T, Found) when is_tuple(T) ->
    sources_in_tuple(T, tuple_size(T), Found);
sources_in([H | Tl], Found) ->
    sources_in(Tl, sources_in(H, Found));
sources_in(T, Found) when is_map(T) ->
    maps:fold(fun(K, V, F) -> sources_in(V, sources_in(K, F)) end, Found, T);
sources_in(T, Found) when is_function(T) ->
    {env, Env} = erlang:fun_info(T, env),
    sources_in(Env, Found);
sources_in(_, Found) ->
    Found.

sources_in_tuple(_, 0, Found) -> Found;
sources_in_tuple(T, I, Found) -> sources_in_tuple(T, I - 1, sources_in(element(I, T), Found)).

%% Emitting into a closed source is a no-op rather than an error: an event that
%% arrives while a program is shutting down is the ordinary case.
%%
%% D430 · Emitting into a source that has ended answers `closed`, and one that
%% is there answers `ok`, so an implementation that emits for as long as it is
%% let (`Time.every`'s ticker) knows when to stop. A source is on its root's
%% node, so an emitter on another node is always answered `ok`.
emit({geng_source, Pid, _}, V) ->
    case ended(Pid) of
        true -> closed;
        false -> Pid ! {emit, V}, ok
    end.

ended(Pid) when node(Pid) =:= node() -> not is_process_alive(Pid);
ended(_) -> false.

%% D430 · The Erlang process running the outermost tree: this one, unless this
%% is a `Task.parallel` child, which is handed its parent's.
root() ->
    case get(geng_root) of
        undefined -> self();
        Root -> Root
    end.

%% The source keeps its tag for as long as it runs, so that the tag's count
%% is the root's heap, this one's, and whatever else holds the source (D567).
source_loop_entry(Tag) ->
    put(geng_source_tag, Tag),
    source_loop(queue:new(), none, false, none).

%% `Parked` is the reader waiting, as its reference, the Erlang process it
%% waits in and its answer. `Last` is the reader answered most recently and
%% what it was given. Under
%% structured concurrency a cancelled reader's unpark arrives before any other
%% reader can ask, since whoever cancels it waits for it (D107), so one is
%% enough.
source_loop(Q, Parked, Closed, Last) ->
    receive
        {deliver, _, Answer} when Closed ->
            Answer({succeed, false}),
            source_loop(Q, Parked, Closed, Last);
        {deliver, V, Answer} ->
            Answer({succeed, true}),
            source_take(V, Q, Parked, Last);
        {emit, _} when Closed ->
            source_loop(Q, Parked, Closed, Last);
        {emit, V} ->
            source_take(V, Q, Parked, Last);
        {next, Ref, From, Answer} ->
            case queue:out(Q) of
                {{value, V}, Q2} ->
                    Answer({source_answer, self(), V}),
                    source_loop(Q2, Parked, Closed, {Ref, V});
                {empty, _} when Closed ->
                    Answer({succeed, []}),
                    source_loop(Q, Parked, Closed, Last);
                {empty, _} ->
                    source_loop(Q, {Ref, From, Answer}, Closed, Last)
            end;
        {unpark, Ref, From} ->
            From ! {unparked, Ref},
            case {Parked, Last} of
                {{Ref, _, _}, _} -> source_loop(Q, none, Closed, Last);
                {_, {Ref, V}} -> source_loop(queue:in_r(V, Q), Parked, Closed, none);
                _ -> source_loop(Q, Parked, Closed, Last)
            end;
        %% D377 · an event handed to a reader that was killed before it read it.
        %% A closed source still delivers it before answering `[]`, since it
        %% was emitted before the close.
        {push_front, V} ->
            case Parked of
                {Ref, _, Answer} ->
                    Answer({source_answer, self(), V}),
                    source_loop(Q, none, Closed, {Ref, V});
                none ->
                    source_loop(queue:in_r(V, Q), none, Closed, Last)
            end;
        close ->
            case Parked of
                {_, _, Answer} -> Answer({succeed, []});
                none -> ok
            end,
            source_loop(Q, none, true, Last);
        %% The root is gone, and every reader in its tree with it (D430); or
        %% the root's pass found nothing reaches the source (D567). A reader
        %% parked from outside the tree, which may be on another node, is told
        %% the source is closed, where a kill would leave it waiting. One in
        %% the root's tree is not: the pass has erased it, and an answer would
        %% only fill a mailbox the root may not read until much later.
        {'DOWN', _, process, _, _} ->
            answer_end(Parked, none);
        {geng_source_end, Root} ->
            answer_end(Parked, Root);
        {geng_escaped, _} ->
            put(geng_source_escaped, true),
            source_loop(Q, Parked, Closed, Last)
    end.

%% An event an open source takes, from an `emit` or a `deliver`: to the parked
%% reader if there is one, onto the queue otherwise.
source_take(V, Q, none, Last) ->
    source_loop(queue:in(V, Q), none, false, Last);
source_take(V, Q, {Ref, _, Answer}, _) ->
    Answer({source_answer, self(), V}),
    source_loop(Q, none, false, {Ref, V}).

answer_end({_, Root, _}, Root) -> ok;
answer_end({_, _, Answer}, _) -> Answer({succeed, []}), ok;
answer_end(none, _) -> ok.

%% ---------------------------------------------------------------------------
%% D567 · The pass that frees sources nothing reaches (m3-memory.md §MM16)
%%
%% A source is an Erlang process and a reader parked on it an entry in this
%% process's dictionary, and both are roots to the BEAM's collector, so an
%% abandoned reader whose frames hold its source, or a source made and dropped
%% whether it was closed or not, is kept until the root ends (§MM15). The
%% scheduler traces them itself:
%%
%% - **Roots**: every dictionary entry but the registry and the readers parked
%%   on a registered source, this process's mailbox, and what the step that
%%   runs the pass has in hand.
%% - **Edges**: a registered source's pid reached makes the readers parked on
%%   it roots, and a reader's `Gid` reached makes its entry one.
%% - **Escape**: the source's tag is a binary off any heap, counted once for
%%   each reference to it on a heap, in a queue or in a table. A source whose
%%   count is above the references this process and the source have to it
%%   has escaped, to a `Task.parallel` child, an extern's process, a message,
%%   a table, and is reached (`escaped/3`). Another node holds no count
%%   (m3-memory.md §MM17), so a source a handle is made for keeps a mark of
%%   its own for as long as it runs (`escape/1`, D570, D571).
%% - **Garbage**: a registered source not reached and not escaped, which is
%%   told to end, and a reader parked on one, whose entry is erased. A reader with
%%   an `on_done` is never one. A reader with a `release` frame is one only if
%%   `Process.spawn` gave it an `Id` (D574) and the `Id`'s tag has no reference
%%   but this heap's (`ids_escaped/1`), since a kill naming an `Id` that left
%%   the heap must still find what it releases; a scope's child, whose `Gid`
%%   only the runtime holds, is kept as before.
%%
%% It runs when a source is made and the sources registered have reached
%% `Due`: twice those the last pass left, or that many and a hundred more. An
%% Erlang walk cannot see sharing, so the mark is held to a budget of words for
%% each source made since the last pass; a mark over it keeps everything, and
%% the next pass waits for twice as many sources, with twice the budget.
%% ---------------------------------------------------------------------------

%% The new source, registered, as the answer its binding gives: one that runs
%% the pass first once enough sources have been made.
registered({geng_source, Pid, Tag} = S) ->
    put({geng_src, Pid}, Tag),
    {N, Due, Base} = case get(geng_srcs) of
        undefined -> {0, ?PASS_FLOOR, 0};
        Srcs -> Srcs
    end,
    put(geng_srcs, {N + 1, Due, Base}),
    case N + 1 >= Due of
        true -> {source_pass, {succeed, S}};
        false -> {succeed, S}
    end.

source_pass(InHand) ->
    {N, _, Base} = get(geng_srcs),
    Dict = get(),
    Sources = maps:from_list([{Pid, Tag} || {{geng_src, Pid}, Tag} <- Dict]),
    {Parked, ByPid, Roots} = parked(Dict, Sources, #{}, #{}, []),
    {messages, Mailbox} = process_info(self(), messages),
    %% Reading the dictionary is part of the pass's cost, a few words an entry.
    Budget = ?PASS_WORDS * max(?PASS_FLOOR, N - Base) - 4 * length(Dict),
    St0 = #{sources => Sources, parked => Parked, by_pid => ByPid, reached => #{}},
    case mark([InHand, Mailbox | Roots], Budget, St0) of
        over ->
            put(geng_srcs, {N, 2 * N, Base});
        {Left, St1} ->
            Reached1 = maps:get(reached, St1),
            Unreached = [Pid || Pid <- maps:keys(Sources), not is_map_key(Pid, Reached1)],
            Here = here([maps:get(Pid, Sources) || Pid <- Unreached]),
            Escaped = [Pid || Pid <- Unreached, escaped(Pid, maps:get(Pid, Sources), Here)]
                ++ ids_escaped([{Gid, P} || {Gid, #{id_tag := _, stack := Stack} = P} <- maps:to_list(Parked),
                                            not is_map_key(Gid, Reached1),
                                            lists:keymember(release, 1, Stack)]),
            %% An escaped source makes its readers roots, and what they reach,
            %% and an escaped reader is a root (D574).
            case mark(Escaped, Left, St1) of
                over ->
                    put(geng_srcs, {N, 2 * N, Base});
                {_, St2} ->
                    Reached = maps:get(reached, St2),
                    [erase({gp, Gid}) || Gid <- maps:keys(Parked), not is_map_key(Gid, Reached)],
                    Dead = [Pid || Pid <- Unreached, not is_map_key(Pid, Reached)],
                    [begin erase({geng_src, Pid}), Pid ! {geng_source_end, self()} end || Pid <- Dead],
                    L = N - length(Dead),
                    put(geng_srcs, {L, max(L + ?PASS_FLOOR, 2 * L), L})
            end
    end,
    ok.

%% D569 · When a tree ends, the sources it made and registered are freed unless
%% something still holds them: what the tree answers (`Held`, its outcome or the
%% reason it crashed or was killed for), this process's own dictionary entries
%% (the scheduler's are dropped with the tree), its mailbox, and, by the tag's
%% count, anything else. Without it the registry went with the tree and every
%% source it made lived until the root ended: a `Beam.Server`'s, a
%% `Beam.Worker`'s and a `Task.parallel` child's, whose root is its parent's.
%% A mark over the budget keeps them all, as before. A `Task.parallel` child
%% hands what it keeps to its parent with its answer (`remote/1`), whose
%% scheduler registers them as its own (`adopt/1`); any other tree's are left
%% unregistered, since what it answers goes where no pass looks (a server's
%% state, an Erlang caller's variables).
tree_end(Held) ->
    case get(geng_srcs) of
        undefined ->
            ok;
        {N, _, _} ->
            Dict = get(),
            Sources = maps:from_list([{Pid, Tag} || {{geng_src, Pid}, Tag} <- Dict]),
            Own = [E || {K, _} = E <- Dict, not scheduler_key(K)],
            {messages, Mailbox} = process_info(self(), messages),
            St0 = #{sources => Sources, parked => #{}, by_pid => #{}, reached => #{}},
            Kept0 = case mark([Held, Own, Mailbox], ?PASS_WORDS * max(?PASS_FLOOR, N), St0) of
                over ->
                    maps:to_list(Sources);
                {_, #{reached := Reached}} ->
                    Here = here([E || {Pid, E} <- maps:to_list(Sources), not is_map_key(Pid, Reached)]),
                    lists:filter(fun({Pid, E}) ->
                        case is_map_key(Pid, Reached) orelse escaped(Pid, E, Here) of
                            true -> true;
                            false -> Pid ! {geng_source_end, self()}, false
                        end
                    end, maps:to_list(Sources))
            end,
            Kept = [{Pid, tag(E)} || {Pid, E} <- Kept0],
            case get(geng_root) of
                undefined -> ok;
                _ -> put(geng_kept_sources, Kept)
            end
    end.

kept_sources() ->
    case erase(geng_kept_sources) of
        undefined -> [];
        Kept -> Kept
    end.

%% A `Task.parallel` child's sources, registered here as this tree's own, and
%% its answer `T`, which runs the pass first once they bring the sources
%% registered to the next due count, as a new source's does: a parent that
%% makes none itself would otherwise never run one.
adopt([], T) ->
    T;
adopt(Kept, T) ->
    [put({geng_src, Pid}, {adopted, Tag}) || {Pid, Tag} <- Kept],
    {N, Due, Base} = case get(geng_srcs) of
        undefined -> {0, ?PASS_FLOOR, 0};
        Srcs -> Srcs
    end,
    N2 = N + length(Kept),
    put(geng_srcs, {N2, Due, Base}),
    case N2 >= Due of
        true -> {source_pass, T};
        false -> T
    end.

%% The readers parked on a registered source, by `Gid` and by the source's pid,
%% and every other entry as a root.
parked([], _, Parked, ByPid, Roots) ->
    {Parked, ByPid, Roots};
parked([{{geng_src, _}, _} | Rest], Sources, Parked, ByPid, Roots) ->
    parked(Rest, Sources, Parked, ByPid, Roots);
parked([{geng_srcs, _} | Rest], Sources, Parked, ByPid, Roots) ->
    parked(Rest, Sources, Parked, ByPid, Roots);
parked([{{gp, Gid}, #{root := {reading, Pid}, on_done := none, killed := false,
                     stack := Stack} = P} = E | Rest], Sources, Parked, ByPid, Roots) ->
    case is_map_key(Pid, Sources) andalso
         (not lists:keymember(release, 1, Stack) orelse
          (is_map_key(id_tag, P) andalso not is_map_key(id_escaped, P))) of
        true ->
            parked(Rest, Sources, Parked#{Gid => P},
                   ByPid#{Pid => [Gid | maps:get(Pid, ByPid, [])]}, Roots);
        false ->
            parked(Rest, Sources, Parked, ByPid, [E | Roots])
    end;
parked([E | Rest], Sources, Parked, ByPid, Roots) ->
    parked(Rest, Sources, Parked, ByPid, [E | Roots]).

%% The walk, over a list of terms still to visit, answering `over` once it has
%% visited more words than `Budget`, or the budget left and the state.
mark(_, B, _) when B < 0 -> over;
mark([], B, St) -> {B, St};
mark([T | Rest], B, St) when is_tuple(T) ->
    mark(tuple_to_list(T) ++ Rest, B - tuple_size(T) - 1, St);
mark([[H | Tl] | Rest], B, St) ->
    mark([H, Tl | Rest], B - 2, St);
mark([T | Rest], B, St) when is_map(T) ->
    mark(maps:keys(T) ++ maps:values(T) ++ Rest, B - 2 * map_size(T) - 1, St);
mark([T | Rest], B, St) when is_function(T) ->
    {env, Env} = erlang:fun_info(T, env),
    mark(Env ++ Rest, B - length(Env) - 1, St);
mark([T | Rest], B, #{sources := Sources, reached := Reached} = St) when is_pid(T) ->
    case is_map_key(T, Sources) andalso not is_map_key(T, Reached) of
        true ->
            %% Whoever holds the source may emit into it, and wake its readers.
            Readers = maps:get(T, maps:get(by_pid, St), []),
            mark(Readers ++ Rest, B - 1, St#{reached := Reached#{T => true}});
        false ->
            mark(Rest, B - 1, St)
    end;
mark([T | Rest], B, #{parked := Parked, reached := Reached} = St) when is_reference(T) ->
    case Parked of
        #{T := P} when not is_map_key(T, Reached) ->
            mark([P | Rest], B - 1, St#{reached := Reached#{T => true}});
        _ ->
            mark(Rest, B - 1, St)
    end;
mark([_ | Rest], B, St) ->
    mark(Rest, B - 1, St).

%% Whether the source has escaped by a handle made for it (D570, the mark
%% `escape/1` leaves, D571), or anything but this process and the source holds the
%% source's tag. A binary's count is one for each reference to it, not for each heap: a term
%% holding the tag twice adds two when a message copies it, and a heap keeps a
%% reference it no longer uses until it is next collected (m3-memory.md §MM18).
%%
%% For a source this tree made, the registry's reference and the source's are
%% two, and above 2 has escaped: a copy of the tag this heap no longer uses
%% only keeps the source until the heap is collected, which is safe. A
%% `Task.parallel` child's source (`{adopted, Tag}`) came in a message that
%% held its tag twice, its source and the list of kept ones, so every one of
%% them would be kept until then, and asked again at every pass. Its count is
%% compared instead with the references this process's heap has to it
%% (`Here`, by the binary's id) and the source's own, both of which
%% `process_info(_, binary)` lists one by one. That lists every reference on
%% the heap, old ones included, so it is asked only for those. A reference in
%% a message not yet received is on no heap, and counts as someone else's. A
%% source that has ended holds nothing; another binary of the tag's size on
%% the source's heap is judged the same way, and can only keep more.
escaped(Pid, Entry, Here) ->
    case process_info(Pid, [{dictionary, geng_source_escaped}, binary]) of
        [{_, true}, _] ->
            true;
        [_, {binary, Bins}] ->
            Tags = [B || {_, ?SOURCE_TAG_BYTES, _} = B <- Bins],
            case Entry of
                {adopted, _} ->
                    Own = counts([Id || {Id, _, _} <- Tags]),
                    lists:any(fun({Id, _, Refc}) -> Refc > maps:get(Id, Own) + maps:get(Id, Here, 0) end, Tags);
                _ ->
                    lists:any(fun({_, _, Refc}) -> Refc > 2 end, Tags)
            end;
        undefined ->
            false
    end.

tag({adopted, Tag}) -> Tag;
tag(Tag) -> Tag.

%% The references this process's heap has to each binary of the tag's size, by
%% id, when some unreached source is adopted.
here(Entries) ->
    case lists:keymember(adopted, 1, [E || E <- Entries, is_tuple(E)]) of
        false ->
            #{};
        true ->
            {binary, Bins} = process_info(self(), binary),
            counts([Id || {Id, ?SOURCE_TAG_BYTES, _} <- Bins])
    end.

counts(Ids) ->
    lists:foldl(fun(Id, M) -> M#{Id => maps:get(Id, M, 0) + 1} end, #{}, Ids).

%% D574 · Which of these bracketed readers, not reached by the mark, have an
%% `Id` something other than this heap holds: a table, another process, a
%% message, by their tags' counts. `process_info(_, binary)` names a binary by
%% its address, not its content, so a helper holding nothing else is handed
%% each tag in turn and answers the address and the count; this heap's
%% references to those addresses are then counted, once. A count above them
%% and the helper's one has escaped. The verdict is kept in the entry, so each
%% reader is asked once and an escaped one is a root from then on (m3-memory.md
%% §MM23, §MM24). A reader on another node's heap is not counted; D572's edge
%% marks an `Id` sent there (`leaving/2`).
ids_escaped([]) ->
    [];
ids_escaped(Readers) ->
    Me = self(),
    H = spawn(fun() -> M = monitor(process, Me), id_helper(M) end),
    Asked = [{Gid, P, id_address(H, maps:get(id_tag, P))} || {Gid, P} <- Readers],
    H ! stop,
    {binary, Bins} = process_info(self(), binary),
    Want = maps:from_list([{A, 0} || {_, _, {A, _}} <- Asked]),
    Here = lists:foldl(fun({A, ?ID_TAG_BYTES, _}, Cs) when is_map_key(A, Cs) -> Cs#{A := map_get(A, Cs) + 1};
                          (_, Cs) -> Cs
                       end, Want, Bins),
    [begin put({gp, Gid}, P#{id_escaped => true}), Gid end
     || {Gid, P, {A, Refc}} <- Asked, Refc > 1 + map_get(A, Here)].

id_address(H, Tag) ->
    H ! {geng_id_ask, self(), Tag},
    receive {geng_id_answer, H, [{A, ?ID_TAG_BYTES, Refc}]} -> {A, Refc} end.

%% The tag handed over is dropped and collected before the next is taken, so
%% the helper's heap holds one at a time. It ends with the tree that asks.
id_helper(M) ->
    receive
        {geng_id_ask, From, Tag} ->
            {binary, Bins} = process_info(self(), binary),
            From ! {geng_id_answer, self(), [B || {_, ?ID_TAG_BYTES, _} = B <- Bins]},
            _ = byte_size(Tag),
            id_helper_next(M);
        stop ->
            ok;
        {'DOWN', M, process, _, _} ->
            ok
    end.

id_helper_next(M) ->
    garbage_collect(),
    id_helper(M).

%% ---------------------------------------------------------------------------
%% §E18.7 · `main`, and how a program ends
%%
%% | how | report | status |
%% |---|---|---|
%% | `main` completes | nothing | 0, or what `set_exit_code` set |
%% | a crash, at any step | the error, on standard error | 1 |
%% | `main` is waiting and nothing can answer it | — | D372: it hangs |
%%
%% The third row is the BEAM's divergence. Knowing that nothing can answer
%% means knowing everything that can still emit, and on the BEAM that is every
%% process in the node; node's event loop emptying is what tells JavaScript
%% (D263). `accept/main-stalled-exit-status` is recorded against this (D372).
%% ---------------------------------------------------------------------------

%% Answers the exit status. The caller halts with it, and halts rather than
%% returning, because the program ends when `main` does even if a host resource
%% it opened would otherwise keep the node alive (D257, D72).
run_main(Task) -> run_main(Task, []).

%% `Args` is the program's command line, which `Beam.getEnvironment` answers
%% (D406, m2-interop.md §EI15). It and the exit status are the program's rather
%% than the scheduler's process's, since a `Task.parallel` child is another
%% process of the same program, so they are `persistent_term`s: written once or
%% a few times, and read from anywhere.
run_main(Task, Args) -> run_main(Task, Args, undefined).

%% D434 · `Parent` is the process whose exit cancels the tree, as `run/2`'s
%% is: the application's supervisor when `main` runs in a release, so that its
%% shutdown runs `main`'s release handlers; `undefined` in the escript, whose
%% node is the program's.
run_main(Task, Args, Parent) ->
    Status = run_main_tree(Task, Args, Parent),
    ending(),
    Status.

run_main_tree(Task, Args, Parent) ->
    persistent_term:put({geng_rt, args}, Args),
    persistent_term:put({geng_rt, status}, 0),
    %% D376 · the process hosting a tree traps exits, so a foreign process an
    %% extern linked answers as a message the scheduler can classify rather
    %% than as a signal that takes this process out from under it.
    process_flag(trap_exit, true),
    put(geng_owned, true),
    setup_io(),
    [logger_to_stderr() || Parent =:= undefined],
    logger_geng(),
    try run(Task, Parent) of
        {ok, _} -> persistent_term:get({geng_rt, status});
        {error, E} -> crashed(E)
    catch
        %% Cancelled by its parent, the supervisor of a release that is
        %% stopping: the release handlers have run, and it ends as its parent
        %% asked, which is no crash of the program's (D434).
        exit:Why:Stack when Parent =/= undefined ->
            case get(geng_cancelled) of
                true -> exit(Why);
                _ -> crashed({exit, Why, Stack})
            end;
        Class:Reason:Stack -> crashed({Class, Reason, Stack})
    end.

%% D441 · a program that owns its node, the escript or `erl -s geng_main`,
%% logs to standard error, so that no log line is part of its output: `Log`'s
%% lines and OTP's own reports. The default handler writes to standard output
%% and its `type` cannot be changed while it runs, so it is added again. A
%% release's handlers are its `sys.config`'s, and are left alone.
logger_to_stderr() ->
    case logger:get_handler_config(default) of
        {ok, #{module := logger_std_h, config := #{type := standard_io}} = Config} ->
            ok = logger:remove_handler(default),
            ok = logger:add_handler(default, logger_std_h,
                     (maps:with([level, filter_default, filters, formatter], Config))#{config => #{type => standard_error}});
        _ ->
            ok
    end.

%% D441, D458 · Geng's lines, `Log`'s and the runtime's own, are in the domain
%% `[geng]`, and OTP's default handler logs only what has no domain or is under
%% `[otp, sasl]`: its `filter_default` is `stop`, so without this every Geng
%% line was dropped before it was written (m2-beam-toptier.md §TT29). The
%% filter lets `[geng]` and every domain under it through, and adding it again
%% changes nothing. A node whose `sys.config` has no `default` handler is left
%% as it is.
logger_geng() ->
    _ = logger:add_handler_filter(default, geng, {fun logger_filters:domain/2, {log, sub, [geng]}}),
    ok.

%% §E18.7's second row: a crash is reported on standard error and the status
%% is 1. **The words are JavaScript's, because the corpus pins them**: a Core
%% `Crash` is `erlang:error/1` with the crash as the payload (`core.md`,
%% `m2-beam.md` §BM17.3), and on the other backend `Debug.todo` is
%% `throw new Error(place + "\n\n" + message)`, which node reports with
%% `Error: ` and the place on the first line. `accept/debug-todo` is that
%% first line and is the same case on both, so this is where the payload
%% becomes those bytes rather than an Erlang term.
%%
%% Core produces no other `ECrash` today (`m1a-lowering.md` §L4), so the other
%% three tags and an unclassified exception fall to `~p`, which names the term
%% and is better than a wording nothing pins.
crashed({error, {geng_todo, Place, Message}, _Stack})
  when is_binary(Place), is_binary(Message) ->
    report([<<"Error: ">>, Place, <<"\n\n">>, Message]);
%% A primitive past a length's limit (D863), in node's words for the `Error`
%% the JavaScript primitive throws.
crashed({error, {geng_limit, Message}, _Stack}) when is_binary(Message) ->
    report([<<"Error: ">>, Message]);
crashed(E) ->
    report([io_lib:format("~p", [E])]).

report(Chars) ->
    io:put_chars(standard_error, [Chars, $\n]),
    1.

%% The standard streams write a Geng `String` — a UTF-8 binary — through byte
%% for byte only where their encoding is `unicode`. The default is the
%% locale's, and on a `latin1` device `io:put_chars` decodes the binary and
%% re-encodes it, which loses everything past U+00FF. A program sets it once,
%% here; a host that runs a Geng tree without `run_main` — a `gen_server`
%% whose callbacks are Geng (§BM4) — calls this itself if it writes.
%%
%% There is nothing to flush. `io:put_chars` is synchronous, so 20 MB written
%% and then `halt(0)` arrives whole through a pipe, where node needed a write
%% callback for §E18.7's third sentence (m1b-source.md §SO12).
setup_io() ->
    _ = io:setopts(standard_io, [{encoding, unicode}]),
    _ = io:setopts(standard_error, [{encoding, unicode}]),
    ok.

%% Dgmk117 · a function of no arguments run once as the program ends: when
%% `run_main` has its status, after a crash's report, and before
%% `Beam.exitWithCode` halts. `Beam.Terminal` registers its restore here
%% (geng-lang docs/m4-terminal.md §TU17). Registering one twice keeps one; a
%% failure in one is caught, so the next still runs and the program still
%% ends with its status. A release stopped by its supervisor does not end
%% through either, and `Beam.Terminal`'s `SIGTERM` handler covers that.
on_ending(Fun) when is_function(Fun, 0) ->
    Was = persistent_term:get({geng_rt, ending}, []),
    case lists:member(Fun, Was) of
        true -> ok;
        false -> persistent_term:put({geng_rt, ending}, Was ++ [Fun])
    end.

ending() ->
    case persistent_term:get({geng_rt, ending}, []) of
        [] ->
            ok;
        Funs ->
            persistent_term:put({geng_rt, ending}, []),
            lists:foreach(fun(F) -> catch F() end, Funs)
    end.

%% `Beam.setExitCode`, from whichever process of the program calls it.
set_exit_code(N) -> persistent_term:put({geng_rt, status}, N), ok.

%% The arguments `run_main/2` was started with, or none for a tree an Erlang
%% program runs itself.
args() -> persistent_term:get({geng_rt, args}, []).

%% ---------------------------------------------------------------------------
%% A tree run from Erlang (§BM4, §BM6, D368)
%% ---------------------------------------------------------------------------

%% Run a tree in an Erlang process of its own, linked to this one, and hand its
%% outcome to `Report`. D376: this process's exit cancels it, and then the tree
%% exits with that exit's reason and `Report` is not called, since there is
%% nobody to report to.
%%
%% D404: the process is a `proc_lib` one, so it has `'$ancestors'` and a crash
%% is a crash report, and it owns its mailbox (`owned/0`).
spawn_tree(Task, Report) ->
    Parent = self(),
    proc_lib:spawn_link(fun() ->
        process_flag(trap_exit, true),
        put(geng_owned, true),
        Report(run(Task, Parent))
    end).

%% Cancel a tree and wait for it, release handlers included.
kill_tree(Pid) ->
    M = monitor(process, Pid),
    KRef = make_ref(),
    Pid ! {geng_kill, self(), KRef},
    receive
        {geng_killed, KRef} -> demonitor(M, [flush]), ok;
        {'DOWN', M, _, _, _} -> ok
    end.

%% ---------------------------------------------------------------------------
%% D412 · A top-level value is computed once (m2-beam.md §BM31)
%% ---------------------------------------------------------------------------

%% The first reference to a value that is not a constant: compute it and keep it
%% under `Key`, `{Module, Name}`, where the emitted `Name/0` looks first. Two
%% processes that both find nothing both compute it; the second to finish takes
%% the first's term rather than replacing it, because `persistent_term:put` over
%% an existing key starts a global garbage collection and a new key does not.
%% Between the second `get` and the `put` the race is still open, and losing it
%% costs that collection and nothing else, since the two terms are equal.
memo(Key, Compute) ->
    V = Compute(),
    case persistent_term:get(Key, '$geng_unset') of
        '$geng_unset' ->
            persistent_term:put(Key, V),
            V;
        Earlier ->
            Earlier
    end.
