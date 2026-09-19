%% BEAM survey Q5 · What does it cost to hand a Geng value to another process?
%%
%% A Geng value on the BEAM is an ordinary term (representation.md R2): a
%% custom type is a tagged tuple, a record a map with atom keys, an Array a
%% tuple, a String a binary. A Geng Dict is core's red-black tree, so it is a
%% tree of tagged tuples, not an Erlang map. Three ways a value reaches another
%% process, and each copies it into the receiving heap:
%%   send    Pid ! V, answered with an ack
%%   spawn   spawn(fun() -> use(V) end): the closure's environment is copied
%%   return  a child process sends its result back, as Task.concurrent's child
%%           would answer its scope
%% The baseline is a local call, which copies nothing.

-module(msg_cost).
-export([main/0]).

-define(REPS, 200).

%% core's Dict: a red-black tree of `RBNode_gren_builtin color key value left right`
%% and `RBEmpty_gren_builtin`, as tagged tuples.
dict(N) -> dict_build(lists:seq(1, N)).
dict_build([]) -> rbempty;
dict_build(Ks) ->
    {L, [K | R]} = lists:split(length(Ks) div 2, Ks),
    {rbnode, black, K, K * 2, dict_build(L), dict_build(R)}.

record(N) -> maps:from_list([{list_to_atom("f" ++ integer_to_list(I)), I} || I <- lists:seq(1, N)]).
array(N) -> list_to_tuple(lists:seq(1, N)).
string(N) -> binary:copy(<<"a">>, N).

shapes() ->
    [{"Dict Int Int", fun dict/1, [10, 1000, 100000]},
     {"Array Int", fun array/1, [10, 1000, 100000]},
     {"record", fun record/1, [10, 100]},
     {"String", fun string/1, [10, 64, 65, 100000]}].

time_us(F) ->
    {T, _} = timer:tc(fun() -> [F() || _ <- lists:seq(1, ?REPS)] end),
    T / ?REPS.

echo() -> receive {From, _V} -> From ! ack, echo(); stop -> ok end.

%% Kept out of line so the local baseline is a real call.
-compile({inline, []}).
touch(V) -> element(1, {V}).

measure(V) ->
    Echo = spawn(fun echo/0),
    Self = self(),
    Local = time_us(fun() -> touch(V) end),
    Send = time_us(fun() -> Echo ! {Self, V}, receive ack -> ok end end),
    Spawn = time_us(fun() ->
        spawn(fun() -> _ = touch(V), Self ! done end),
        receive done -> ok end end),
    %% the child builds nothing and captures nothing: V reaches it as a
    %% message, and comes back as its answer
    Return = time_us(fun() ->
        C = spawn(fun() -> receive {go, W} -> Self ! {done, W} end end),
        C ! {go, V},
        receive {done, _} -> ok end end),
    Empty = time_us(fun() ->
        spawn(fun() -> Self ! done end),
        receive done -> ok end end),
    Echo ! stop,
    {Local, Send, Spawn, Return, Empty}.

main() ->
    io:format("OTP ~s, erts ~s, ~p schedulers~n",
              [erlang:system_info(otp_release), erlang:system_info(version),
               erlang:system_info(schedulers_online)]),
    io:format("~-14s ~8s ~9s | ~9s ~9s ~9s ~9s ~9s  (microseconds per operation)~n",
              ["shape", "n", "words", "local", "send", "spawn", "send+return", "spawn-empty"]),
    [begin
         V = Make(N),
         _ = measure(V),                       % warm
         {L, S, Sp, R, E} = measure(V),
         io:format("~-14s ~8b ~9b | ~9.2f ~9.2f ~9.2f ~9.2f ~9.2f~n",
                   [Name, N, erts_debug:flat_size(V), L, S, Sp, R, E])
     end || {Name, Make, Ns} <- shapes(), N <- Ns],
    halt().
