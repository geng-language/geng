%% §BM4 · a `gen_server` whose `handle_call` is a Geng function returning a
%% Task. The Erlang side runs the Task with `geng_rt:run` in the server's own
%% process — D375's scheduler is per Erlang process, and a server is one — and
%% a failed Task stops the server with the Geng error as its reason.
%%
%% This is the survey's probe glue (m2-interop.md §EI2, §EI4), and was
%% `geng_rt_rules`' until §EI16. The real wrapper is the `beam` package's
%% `geng_server` (D406), whose callbacks are `Task Never` and whose state never
%% goes back through a root; this one stays as the probes wrote it.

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
