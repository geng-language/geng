-module(triv).
-behaviour(gen_server).
-export([init/1, handle_call/3, handle_cast/2]).
init(S) -> {ok, S}.
handle_call({run, T}, _F, S) -> {reply, geng_rt:run(T), S};
handle_call(_R, _F, S) -> {reply, ok, S}.
handle_cast(_, S) -> {noreply, S}.
