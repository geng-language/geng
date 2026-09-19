%% BEAM survey Q3 · a gen_server whose handle_call is a Geng function returning
%% a Task. The Erlang side runs the Task with geng_rt:run in the server's own
%% process; a failed Task stops the server with the Geng error as its reason.

-module(geng_server).
-behaviour(gen_server).
-export([init/1, handle_call/3, handle_cast/2]).

init({HandleCall, State}) -> {ok, {HandleCall, State}}.

handle_call(Request, _From, {HandleCall, State}) ->
    case geng_rt:run(HandleCall(Request, State)) of
        {ok, {Reply, State2}} -> {reply, Reply, {HandleCall, State2}};
        {error, E} -> {stop, {geng_failed, E}, {HandleCall, State}}
    end.

handle_cast(_, S) -> {noreply, S}.
