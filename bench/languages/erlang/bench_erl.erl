%% The Erlang side of m2-beam-toptier.md §TT10's benchmark: each workload as
%% an Erlang program would write it, the baseline the others are measured
%% against.
-module(bench_erl).
-behaviour(gen_server).
-export([fib/1, map_sum/1, word_count/1, server_calls/1]).
-export([init/1, handle_call/3, handle_cast/2]).

fib(N) when N < 2 -> N;
fib(N) -> fib(N - 1) + fib(N - 2).

%% N inserts of I => I rem 1000 into a map, then the values summed.
map_sum(N) -> sum(fill(1, N, #{})).

fill(I, N, M) when I > N -> M;
fill(I, N, M) -> fill(I + 1, N, M#{I => I rem 1000}).

sum(M) -> maps:fold(fun(_, V, S) -> S + V end, 0, M).

%% The distinct words of a text, split on single spaces, counted into a map.
word_count(Text) ->
    Counts = lists:foldl(fun(W, M) -> maps:update_with(W, fun(C) -> C + 1 end, 1, M) end,
                         #{}, binary:split(Text, <<" ">>, [global])),
    map_size(Counts).

%% A counter gen_server, N synchronous calls to it, and its final count.
server_calls(N) ->
    {ok, P} = gen_server:start(?MODULE, 0, []),
    Final = calls(P, N),
    gen_server:stop(P),
    Final.

calls(P, 0) -> gen_server:call(P, get);
calls(P, N) -> gen_server:call(P, add), calls(P, N - 1).

init(C) -> {ok, C}.
handle_call(add, _, C) -> {reply, ok, C + 1};
handle_call(get, _, C) -> {reply, C, C}.
handle_cast(_, C) -> {noreply, C}.
