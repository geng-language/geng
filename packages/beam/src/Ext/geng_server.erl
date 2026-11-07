%% `Beam.Server`'s `gen_server` (geng-lang m2-interop.md D406, §EI16): a
%% `gen_server` whose callback module is a Geng module.
%%
%% Each callback calls the Geng module's root with only what Erlang handed in,
%% the argument, the request or the message, so D401 checks exactly that. The
%% root answers one of `Beam.Server`'s three types, in D367's shape
%% (`{init, Task}`, `{call, F}`, `{cast, F}`), and `F` is applied to the state
%% here: the state is Geng's own value, never handed back through a root, so
%% it is never walked by a check (D407).
%%
%% Each task answers a `Next` (D415, §EI21): `{continue, State}`, or `stop`.
%% From `init` a `stop` is `ignore`; from a call it is `{stop, normal, Reply,
%% _}`, which sends the reply before the server stops; from a cast or a
%% message it is `{stop, normal, _}`.
%%
%% Each task runs to its answer with `geng_rt:run/2` in the server's own
%% process, one scheduler per process (D375), with the server's parent as the
%% tree's parent, so a supervisor's `shutdown` during a callback cancels the
%% tree and its release handlers run (§BM4, §EI4). A callback is a
%% `Task Never`, so `run` always answers `{ok, _}`.
%%
%% D436 · The callbacks come from one of two places (m2-otp-app.md §OA10): a
%% Geng module Erlang names, whose exposed values are roots and so check what
%% they are handed (D401), or a `Beam.Server.Spec` a Geng supervisor started,
%% `{spec, Call, Cast, Info, Init, Keep, Migration, MinHeapSize, Release}`
%% (D443), whose functions take a `Handle` and
%% check it through `Inbound` themselves, and whose reply is already outbound.
%% Everything after the lookup is the same.

-module(geng_server).
-behaviour(gen_server).
-export([start_link/2, start_link/3, start_spec/2, upgrade_refused/0]).
-export([init/1, handle_call/3, handle_cast/2, handle_info/2, terminate/2, code_change/3]).

start_link(Module, Argument) ->
    gen_server:start_link(?MODULE, {Module, Argument}, []).

start_link(Name, Module, Argument) ->
    gen_server:start_link(Name, ?MODULE, {Module, Argument}, []).

%% A server a `Beam.Supervisor` tree declares, registered under its id.
start_spec({local, Id} = Name, Spec) ->
    gen_server:start_link(Name, ?MODULE, {{spec, Id, Spec}, none}, heap(Spec));
%% Or in a registry, under its string id (Dgmk2).
start_spec({via, geng_registry, {_, Id}} = Name, Spec) ->
    gen_server:start_link(Name, ?MODULE, {{spec, Id, Spec}, none}, heap(Spec)).

%% D448 · the process's heap, when the spec asks for more than the default.
heap({spec, _Call, _Cast, _Info, _Init, _Keep, _Migration, Words, _Release}) when Words > 0 ->
    [{spawn_opt, [{min_heap_size, Words}]}];
heap(_) ->
    [].

init({Source, Argument}) ->
    %% Trapping exits is how the parent's exit reaches a running tree as a
    %% message rather than killing the process under it (D376).
    process_flag(trap_exit, true),
    loaded(Source),
    %% D440 · what observer and `sys` call the process: the id a tree gave it,
    %% or the module Erlang named.
    proc_lib:set_label({geng_server, label(Source)}),
    Parent = parent(),
    {init, Task} = initial(Source, Argument),
    case geng_rt:run(Task, Parent) of
        {ok, {continue, State}} ->
            put(geng_server_call, {call_of(Source), out_of(Source)}),
            {ok, #{module => Source, parent => Parent, state => State}};
        {ok, stop} -> ignore
    end.

handle_call(Request, _From, #{parent := Parent, state := State} = S) ->
    {Call, Out} = get(geng_server_call),
    {call, F} = Call(Request),
    case geng_rt:run(F(State), Parent) of
        {ok, #{reply := Reply, next := {continue, State2}}} -> {reply, Out(Reply), S#{state := State2}};
        {ok, #{reply := Reply, next := stop}} -> {stop, normal, Out(Reply), S}
    end.

%% What `handle_call` calls, found once, at `init`, and kept in the process
%% dictionary, which a read of allocates nothing, rather than in the state map,
%% which `handle_call` copies on every call (m2-beam-toptier.md §TT24): the
%% callback, and what takes its reply out. Found on every call, they were two
%% `function_exported/3`s and, for a spec's server, the place a boundary crash
%% names, built again; a module's server took 133 ns a call, and 88 without
%% them.
%%
%% A module's callback is kept as an external fun, so a new version of the
%% module is the one called. A root that is `handleCall/0` answers a Geng
%% function, a fun of the module's current version, so that one is asked for
%% on each call, as it was.
call_of({spec, Id, {spec, Call, _Cast, _Info, _Init, _, _, _, _}}) ->
    Call(place(Id, handleCall));
call_of(Module) ->
    case erlang:function_exported(Module, handleCall, 1) of
        true -> fun Module:handleCall/1;
        false -> fun(Request) -> (Module:handleCall())(Request) end
    end.

%% The reply leaves Geng, so a `Dict' or a `Set' in it goes out as an Erlang
%% map, as one does everywhere else a value crosses (D425, D427). The backend
%% emits the walk as `handleCall$reply'/1 beside the root when the reply's type
%% holds a collection, and emits nothing when it does not, which is the reply
%% of every server that does not carry one. A spec's reply is outbound before
%% it leaves `Beam.Server.spec`.
out_of({spec, _, _}) ->
    fun(Reply) -> Reply end;
out_of(Module) ->
    case erlang:function_exported(Module, 'handleCall$reply', 1) of
        true -> fun Module:'handleCall$reply'/1;
        false -> fun(Reply) -> Reply end
    end.

handle_cast(Request, S) ->
    cast(handleCast, Request, S).

%% The server traps exits only so that its parent's reaches a running tree
%% (gen_server itself takes the parent's between callbacks), so every other
%% link behaves as if it did not trap: an abnormal exit stops the server with
%% its reason and a normal one is nothing. `geng_rt`'s scheduler does the same
%% with a link's exit that arrives during a callback.
handle_info({'EXIT', _, normal}, S) ->
    {noreply, S};
handle_info({'EXIT', _, Reason}, S) ->
    {stop, Reason, S};
%% A `'DOWN'` for a watch `Beam.Process.monitorMessage` made is the Geng
%% message it stands for (D429), and goes to `handleInfo` as any message does.
handle_info({'DOWN', _, process, _, _} = Down, S) ->
    case geng_process:down(Down) of
        {message, Message} -> cast(handleInfo, Message, S);
        none -> cast(handleInfo, Down, S)
    end;
handle_info(Message, S) ->
    cast(handleInfo, Message, S).

%% A callback the module does not expose drops what it would have been given.
cast(Name, Given, #{module := Module, parent := Parent, state := State} = S) ->
    case exposes(Module, Name) of
        false ->
            {noreply, S};
        true ->
            {cast, F} = callback(Module, Name, Given),
            case geng_rt:run(F(State), Parent) of
                {ok, {continue, State2}} -> {noreply, S#{state := State2}};
                {ok, stop} -> {stop, normal, S}
            end
    end.

%% D464 · The server's release, its work on the way out
%% (m2-beam-toptier.md §TT39): `withRelease`'s function, or a module's exposed
%% `release`, handed the state and run to its end before the process exits.
%% `gen_server` calls this at every stop but a kill: a callback's `stop`, a
%% crash, a link's abnormal exit above, and the parent's exit, which it takes
%% itself between callbacks. During a callback the parent's exit cancels the
%% callback's tree, whose releases run, and `geng_rt:killed/4` then exits
%% inside `run`, which `gen_server` catches as it catches any exit from a
%% callback, and calls this with the state that callback was handed. The
%% release is not told the reason (D465).
terminate(_Reason, #{module := Source, parent := Parent, state := State}) ->
    case release_of(Source) of
        none -> ok;
        F -> {ok, _} = geng_rt:run(F(State), Parent), ok
    end.

release_of({spec, _, {spec, _Call, _Cast, _Info, _Init, _, _, _, Release}}) ->
    case Release of
        nothing -> none;
        {just, F} -> F
    end;
%% A module's `release` is a value, `Release F`, so `release/0`.
release_of(Module) ->
    case erlang:function_exported(Module, release, 0) of
        true ->
            {release, F} = Module:release(),
            F;
        false ->
            none
    end.

%% D452, D458 · An upgrade that keeps state (m2-beam-toptier.md §TT28). The
%% relup has suspended every Geng process, loaded the new build's changed
%% modules and changed the supervisors' code; `geng_upgrade` says what was
%% reloaded. A spec's server finds its spec again in the new build's tree by
%% its id and asks it what to do with the state it has:
%%
%%   - the new spec's `Migrate state` reads it: kept, as the check built it;
%%   - it does not, and the spec has `withMigration`: the old state read as the
%%     migration's `old` and handed to its task;
%%   - neither: restarted on the new spec, once every process is changed.
%%
%% A server no tree names, a dynamic supervisor's child, is left as it is:
%% `geng_upgrade:finish/0` stops it if its spec holds code the upgrade
%% reloaded, and otherwise its state and spec go on (D455). A module-based server follows its
%% module, as an external fun does, and keeps its state unchecked (§OA5).
%%
%% An `update` that is not one of `geng release`'s upgrades has not loaded the
%% whole build nor told `geng_upgrade`, and is refused with the reason (D457).
code_change(_OldVsn, S, _Extra) ->
    case geng_upgrade:active() of
        true -> upgraded(S);
        false -> {error, {geng_upgrade, upgrade_refused()}}
    end.

upgraded(#{module := {spec, Id, _}} = S) ->
    case geng_upgrade:spec(startServer, Id) of
        {ok, New} -> changed(Id, New, S);
        none -> {ok, S}
    end;
upgraded(S) ->
    {ok, S}.

changed(Id, {spec, _, _, _, _, Keep, Migration, _, _} = New, #{state := State, parent := Parent} = S) ->
    Place = <<"the server ", (id_text(Id))/binary, "'s state, after an upgrade">>,
    case geng_upgrade:state(Keep, Migration, Place, State, Parent) of
        {restart, Why} ->
            geng_upgrade:restart(server, Id, Parent, Why),
            {ok, S};
        {Outcome, State2} ->
            geng_upgrade:outcome(server, Id, Outcome),
            put(geng_server_call, {call_of({spec, Id, New}), out_of({spec, Id, New})}),
            {ok, S#{module := {spec, Id, New}, state := State2}}
    end.

%% The callback module has to be in the build. A `beam' build compiles every
%% module the project has (D426), so a module that is not here is one no source
%% directory holds: a child specification naming a module that does not exist,
%% or a dependency's callback module, which a build roots only for its own
%% package. Saying so beats the `badmatch' on `{error, nofile}' this was.
-spec loaded(module() | {spec, atom(), term()}) -> ok.
loaded({spec, _, _}) ->
    ok;
loaded(Module) ->
    case code:ensure_loaded(Module) of
        {module, Module} ->
            ok;
        {error, Reason} ->
            missing(Module, Reason)
    end.

-spec missing(module(), term()) -> no_return().
missing(Module, Reason) ->
    erlang:error(
        {geng_no_callback_module, Module, Reason,
            <<"no such module in this build: a beam build compiles every module "
                "of the project, so check the name this child specification gives">>}
    ).

%% A root of one argument is `f/1` when its body is a lambda of one parameter,
%% and otherwise only `f/0`, which answers a checked function (C3, §EI14).
root(Module, Name, Argument) ->
    case erlang:function_exported(Module, Name, 1) of
        true -> Module:Name(Argument);
        false -> (Module:Name())(Argument)
    end.

%% A `Spec` is D443's flat tuple, its record's fields in alphabetical order:
%% call, cast, info, init, keep, migration, minHeapSize, release.
exposes({spec, _, {spec, _Call, Cast, Info, _Init, _, _, _, _}}, Name) ->
    case Name of
        handleCast -> Cast =/= nothing;
        handleInfo -> Info =/= nothing
    end;
exposes(Module, Name) ->
    erlang:function_exported(Module, Name, 1) orelse erlang:function_exported(Module, Name, 0).

%% `init`'s answer: the root called with the argument, or the spec's own,
%% whose argument its supervisor closed over.
initial({spec, _, {spec, _Call, _Cast, _Info, Init, _, _, _, _}}, none) ->
    Init;
initial(Module, Argument) ->
    root(Module, init, Argument).

%% A cast's or a message's callback's answer for what Erlang handed in (a
%% call's is found once, by `call_of/1`). A spec's function is Geng's,
%% curried (C3): the place a boundary crash names, then the term.
callback({spec, Id, {spec, _Call, Cast, Info, _Init, _, _, _, _}}, Name, Given) ->
    Place = place(Id, Name),
    F = case Name of
        handleCast -> just(Cast);
        handleInfo -> just(Info)
    end,
    (F(Place))(Given);
callback(Module, Name, Given) ->
    root(Module, Name, Given).

just({just, F}) -> F.

place(Id, Name) ->
    <<"the server ", (id_text(Id))/binary, "'s ", (what(Name))/binary>>.

label({spec, Id, _}) -> Id;
label(Module) -> Module.

what(handleCall) -> <<"call request">>;
what(handleCast) -> <<"cast request">>;
what(handleInfo) -> <<"message">>.

% What an `update` of a Geng process answers, `geng_statem`'s too.
upgrade_refused() ->
    <<"a Geng application is upgraded by the appup `geng release` writes, which loads the whole "
      "new build and finds every process's callbacks again in it; this update is not one "
      "(D452, D457)">>.

% `gen_server`'s parent, as `gen` finds it: the process that started this one,
%% which `proc_lib` records by name when it has one.
parent() ->
    case get('$ancestors') of
        [P | _] when is_pid(P) -> P;
        [Name | _] when is_atom(Name) -> whereis(Name);
        _ -> undefined
    end.

%% An id is its tree's atom, or a string in a registry (Dgmk2).
id_text(Id) when erlang:is_atom(Id) -> erlang:atom_to_binary(Id, utf8);
id_text(Id) -> Id.
