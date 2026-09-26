%% m2-beam-toptier.md §TT42: the client's side of each shape, in one process,
%% on whichever runtime the build has: geng_rt as built (base/), or
%% geng_direct (direct/). Tasks are made through geng_prim, as emitted code
%% makes them, so each build makes its own.
-module(client_micro).
-export([main/0]).

-define(N, 1000000).
-define(RUNS, 9).

rt() ->
    case code:which(geng_direct) of
        non_existing -> geng_rt;
        _ -> geng_direct
    end.

main() ->
    ok = logger:set_primary_config(level, error),
    io:format("runtime ~s; median of ~B runs~n", [rt(), ?RUNS]),
    io:format("~-44s ~9s ~8s~n", ["", "ns each", "words"]),
    [row(Name, N, Make) || {Name, N, Make} <- rows()],
    erlang:halt(0).

%% A loop of N steps, each `andThen` over Shape(I), as `worker` is.
loop(Shape, N) -> loop(Shape, N, 0).
loop(_, 0, Acc) -> geng_prim:task_succeed(Acc);
loop(Shape, I, Acc) ->
    geng_prim:task_and_then(fun(V) -> loop(Shape, I - 1, Acc + V) end, Shape(I)).

rows() ->
    Rt = rt(),
    Bound = fun(V) -> Rt:binding(fun(Answer) -> Answer({succeed, V}), none end) end,
    [{"andThen of succeed", ?N, fun() -> loop(fun geng_prim:task_succeed/1, ?N) end},
     {"andThen of a binding answered at once", ?N, fun() -> loop(Bound, ?N) end},
     {"andThen of an extern answered at once", ?N, fun() -> loop(fun(I) -> geng_rt:extern(<<"x">>, fun(Succeed, _) -> Succeed(I), none end) end, ?N) end},
     {"the same, with a direct form (basex)", ?N, fun() -> loop(fun(I) -> direct_extern(I) end, ?N) end},
     {"a call, replied to at once (selfreply)", ?N, fun() -> put(geng_selfreply, true), 'app@Fanout':sequential({{pid, self()}}, ?N) end},
     {"concurrent [binding]", ?N div 5, fun() -> loop(fun(I) -> first(geng_prim:task_concurrent({Bound(I)})) end, ?N div 5) end},
     {"concurrent [binding x4]", ?N div 20, fun() -> loop(fun(I) -> first(geng_prim:task_concurrent({Bound(I), Bound(I), Bound(I), Bound(I)})) end, ?N div 20) end},
     {"race binding [binding]", ?N div 5, fun() -> loop(fun(I) -> geng_prim:task_race(Bound(I), {Bound(I)}) end, ?N div 5) end}].

direct_extern(I) ->
    case erlang:function_exported(geng_rt, extern, 3) of
        true -> geng_rt:extern(<<"x">>, fun(Succeed, _) -> Succeed(I), none end, fun(_) -> {succeed, I} end);
        false -> geng_rt:extern(<<"x">>, fun(Succeed, _) -> Succeed(I), none end)
    end.

%% A scope answers an `Array`, a tuple; the loop adds its first element.
first(T) -> geng_prim:task_and_then(fun(R) -> geng_prim:task_succeed(element(1, R)) end, T).

row(Name, N, Make) ->
    Rt = rt(),
    Ts = lists:sort([fresh(fun() -> T = Make(), {Us, {ok, _}} = timer:tc(fun() -> Rt:run(T) end), Us end)
                     || _ <- lists:seq(1, ?RUNS)]),
    Us = lists:nth((?RUNS + 1) div 2, Ts),
    io:format("~-44s ~9.1f ~8.1f~n", [Name, 1000 * Us / N, words(fun() -> Rt:run(Make()) end) / N]).

%% What the collections reclaimed while it ran (bench/languages/micro/alloc.erl).
words(F) ->
    S = self(),
    {_, R0, _} = erlang:statistics(garbage_collection),
    spawn(fun() -> {ok, _} = F(), erlang:garbage_collect(), S ! done end),
    receive done -> ok end,
    {_, R1, _} = erlang:statistics(garbage_collection),
    R1 - R0.

fresh(F) ->
    {Pid, Ref} = spawn_monitor(fun() -> exit({done, F()}) end),
    receive
        {'DOWN', Ref, process, Pid, {done, R}} -> R;
        {'DOWN', Ref, process, Pid, Why} -> io:format("crashed: ~p~n", [Why]), erlang:halt(1)
    end.
