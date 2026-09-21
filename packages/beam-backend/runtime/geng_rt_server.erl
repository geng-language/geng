%% §BM4 · a `gen_server` whose `handle_call` is a Geng function returning a
%% Task. The Erlang side runs the Task with `geng_rt:run` in the server's own
%% process — D375's scheduler is per Erlang process, and a server is one — and
%% a failed Task stops the server with the Geng error as its reason.
%%
%% This is glue for `geng_rt_rules`, not part of the runtime. What a `beam`
%% package offers instead is its own business; D368 says a Geng task started
%% outside a scope runs a `Task Never {}`, so a real one has no error to lose.

-module(geng_rt_server).
-behaviour(gen_server).
-export([init/1, handle_call/3, handle_cast/2]).

init({HandleCall, State}) -> {ok, {HandleCall, State}}.

handle_call(Request, _From, {HandleCall, State}) ->
    case geng_rt:run(HandleCall(Request, State)) of
        {ok, {Reply, State2}} -> {reply, Reply, {HandleCall, State2}};
        {error, E} -> {stop, {geng_failed, E}, {HandleCall, State}}
    end.

handle_cast(_, S) -> {noreply, S}.
