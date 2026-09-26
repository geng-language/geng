%% m2-beam-toptier.md §TT41: what a scope costs, apart from any server or
%% message. Each row runs N iterations of one task shape through geng_rt as the
%% emitted code builds it, and counts the dictionary operations one iteration
%% makes by call_count tracing on the BIFs.
-module(scope_micro).
-export([main/0]).

-define(N, 200000).
-define(RUNS, 7).

main() ->
    io:format("~B iterations, median of ~B runs~n", [?N, ?RUNS]),
    io:format("~-42s ~10s ~8s ~6s ~6s ~6s~n", ["", "ns each", "words", "put", "get", "erase"]),
    [row(Name, Make) || {Name, Make} <- rows()],
    erlang:halt(0).

succeed(V) -> geng_rt:task_succeed(V).
then(K, T) -> geng_rt:task_and_then(K, T).

%% An `andThen` loop of N steps whose each step is Shape(I), as `worker` is.
loop(Shape) -> loop(Shape, ?N).
loop(_, 0) -> succeed(0);
loop(Shape, I) -> then(fun(_) -> loop(Shape, I - 1) end, Shape(I)).

%% A step that waits on nothing but still binds: an answer given at once, in
%% this process, as an extern that answers synchronously does.
bound(V) -> geng_rt:binding(fun(Answer) -> Answer({succeed, V}), none end).

rows() ->
    [{"andThen of succeed", fun() -> loop(fun succeed/1) end},
     {"andThen of a binding answered at once", fun() -> loop(fun bound/1) end},
     {"concurrent [succeed]", fun() -> loop(fun(I) -> geng_rt:task_concurrent([succeed(I)]) end) end},
     {"concurrent [binding]", fun() -> loop(fun(I) -> geng_rt:task_concurrent([bound(I)]) end) end},
     {"concurrent [binding x4]", fun() -> loop(fun(I) -> geng_rt:task_concurrent([bound(I) || _ <- [1,2,3,4]]) end) end},
     {"race binding [binding]", fun() -> loop(fun(I) -> geng_rt:task_race(bound(I), [bound(I)]) end) end},
     {"map2 binding binding", fun() -> loop(fun(I) -> geng_rt:task_map2(fun(A) -> fun(_) -> A end end, bound(I), bound(I)) end) end}].

row(Name, Make) ->
    Ts = lists:sort([fresh(fun() -> T = Make(), {Us, {ok, _}} = timer:tc(fun() -> geng_rt:run(T) end), Us end)
                     || _ <- lists:seq(1, ?RUNS)]),
    Us = lists:nth((?RUNS + 1) div 2, Ts),
    Words = words(Make),
    {P, G, E} = fresh(fun() -> counts(Make) end),
    io:format("~-42s ~10.1f ~8.1f ~6.1f ~6.1f ~6.1f~n",
              [Name, 1000 * Us / ?N, Words / ?N, P / ?N, G / ?N, E / ?N]).

%% Words the run allocated, the task's construction included, since the loop
%% builds each step's task as it goes: what the VM's collections reclaimed while
%% it ran in a process of its own, which then drops everything and collects
%% (bench/languages/micro/alloc.erl's measure). A quiet VM is assumed.
words(Make) ->
    S = self(),
    {_, R0, _} = erlang:statistics(garbage_collection),
    spawn(fun() -> {ok, _} = geng_rt:run(Make()), erlang:garbage_collect(), S ! done end),
    receive done -> ok end,
    {_, R1, _} = erlang:statistics(garbage_collection),
    R1 - R0.

counts(Make) ->
    T = Make(),
    Fs = [{erlang, put, 2}, {erlang, get, 1}, {erlang, erase, 1}],
    [erlang:trace_pattern(F, true, [call_count]) || F <- Fs],
    erlang:trace(self(), true, [call]),
    {ok, _} = geng_rt:run(T),
    erlang:trace(self(), false, [call]),
    [P, G, E] = [begin {call_count, C} = erlang:trace_info(F, call_count), C end || F <- Fs],
    [erlang:trace_pattern(F, false, [call_count]) || F <- Fs],
    {P, G, E}.

fresh(F) ->
    {Pid, Ref} = spawn_monitor(fun() -> exit({done, F()}) end),
    receive {'DOWN', Ref, process, Pid, {done, R}} -> R end.
