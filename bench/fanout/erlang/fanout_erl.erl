%% The Erlang side of m2-beam-toptier.md §TT41's fan-out: each workload as an
%% Erlang program would write it. A request to several servers at once is
%% send_request to each and receive_response for each, with no process started;
%% the race against a timeout is the deadline receive_response takes; and the
%% Geng processes of `fibers` are Erlang processes, which is what an Erlang
%% program has for them.
-module(fanout_erl).
-behaviour(gen_server).
-export([start/0, sequential/2, fanout/2, fanout_raced/2, fibers/3]).
-export([init/1, handle_call/3, handle_cast/2]).

start() ->
    {ok, P} = gen_server:start(?MODULE, [], []),
    P.

init(_) -> {ok, maps:from_list([{I, I * 7} || I <- lists:seq(1, 1000)])}.
handle_call({lookup, K}, _, M) -> {reply, maps:get(K, M, 0), M}.
handle_cast(_, M) -> {noreply, M}.

key(N) -> N rem 1000 + 1.
add(A, V) -> (A + V) rem 1000003.

sequential([S | _], N) -> worker(S, N, 0).

worker(_, 0, Acc) -> Acc;
worker(S, N, Acc) -> worker(S, N - 1, add(Acc, gen_server:call(S, {lookup, key(N)}))).

lookup_all(Servers, K, Timeout) ->
    Reqs = [gen_server:send_request(S, {lookup, K}) || S <- Servers],
    lists:foldl(fun(R, A) -> {reply, V} = gen_server:receive_response(R, Timeout), add(A, V) end,
                0, Reqs).

fanout(Servers, N) -> fanout(Servers, N, 0, fun(K) -> lookup_all(Servers, K, 5000) end).

fanout_raced(Servers, N) ->
    fanout(Servers, N, 0, fun(K) ->
        lookup_all(Servers, K, {abs, erlang:monotonic_time(millisecond) + 5000})
    end).

fanout(_, 0, Acc, _) -> Acc;
fanout(Servers, N, Acc, One) -> fanout(Servers, N - 1, add(Acc, One(key(N))), One).

fibers(Servers, M, Each) ->
    Self = self(),
    K = length(Servers),
    Pids = [spawn_link(fun() -> Self ! {self(), worker(lists:nth(I rem K + 1, Servers), Each, 0)} end)
            || I <- lists:seq(1, M)],
    lists:foldl(fun(P, A) -> receive {P, V} -> add(A, V) end end, 0, Pids).
