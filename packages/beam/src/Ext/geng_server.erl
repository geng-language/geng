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
%% Each task runs to its answer with `geng_rt:run/2` in the server's own
%% process, one scheduler per process (D375), with the server's parent as the
%% tree's parent, so a supervisor's `shutdown` during a callback cancels the
%% tree and its release handlers run (§BM4, §EI4). A callback is a
%% `Task Never`, so `run` always answers `{ok, _}`.

-module(geng_server).
-behaviour(gen_server).
-export([start_link/2, start_link/3]).
-export([init/1, handle_call/3, handle_cast/2, handle_info/2]).

start_link(Module, Argument) ->
    gen_server:start_link(?MODULE, {Module, Argument}, []).

start_link(Name, Module, Argument) ->
    gen_server:start_link(Name, ?MODULE, {Module, Argument}, []).

init({Module, Argument}) ->
    %% Trapping exits is how the parent's exit reaches a running tree as a
    %% message rather than killing the process under it (D376).
    process_flag(trap_exit, true),
    {module, Module} = code:ensure_loaded(Module),
    Parent = parent(),
    {init, Task} = root(Module, init, Argument),
    {ok, State} = geng_rt:run(Task, Parent),
    {ok, #{module => Module, parent => Parent, state => State}}.

handle_call(Request, _From, #{module := Module, parent := Parent, state := State} = S) ->
    {call, F} = root(Module, handleCall, Request),
    {ok, #{reply := Reply, state := State2}} = geng_rt:run(F(State), Parent),
    {reply, Reply, S#{state := State2}}.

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
handle_info(Message, S) ->
    cast(handleInfo, Message, S).

%% A callback the module does not expose drops what it would have been given.
cast(Name, Given, #{module := Module, parent := Parent, state := State} = S) ->
    case exposes(Module, Name) of
        false ->
            {noreply, S};
        true ->
            {cast, F} = root(Module, Name, Given),
            {ok, State2} = geng_rt:run(F(State), Parent),
            {noreply, S#{state := State2}}
    end.

%% A root of one argument is `f/1` when its body is a lambda of one parameter,
%% and otherwise only `f/0`, which answers a checked function (C3, §EI14).
root(Module, Name, Argument) ->
    case erlang:function_exported(Module, Name, 1) of
        true -> Module:Name(Argument);
        false -> (Module:Name())(Argument)
    end.

exposes(Module, Name) ->
    erlang:function_exported(Module, Name, 1) orelse erlang:function_exported(Module, Name, 0).

%% `gen_server`'s parent, as `gen` finds it: the process that started this one,
%% which `proc_lib` records by name when it has one.
parent() ->
    case get('$ancestors') of
        [P | _] when is_pid(P) -> P;
        [Name | _] when is_atom(Name) -> whereis(Name);
        _ -> undefined
    end.
