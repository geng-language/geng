#!/usr/bin/env escript
%%! -pa app.otp/ebin
-mode(compile).

us(F, N) ->
    {T, _} = timer:tc(fun() -> loop(F, N) end),
    round(T / N * 1000) / 1000.
loop(_, 0) -> ok;
loop(F, N) -> F(), loop(F, N - 1).

main(_) ->
    S0 = 'app@Counter':init(),
    io:format("init = ~p~n", [S0]),
    %% 1. a pure call, direct
    io:format("update/2 direct: ~p us~n", [us(fun() -> 'app@Counter':update({add, 1}, S0) end, 100000)]),
    %% 2. through the curried value
    U = 'app@Counter':update(),
    io:format("update/0 curried: ~p us~n", [us(fun() -> (U({add, 1}))(S0) end, 100000)]),
    %% 3. a Task, run per call
    io:format("run(fast/2): ~p us~n", [us(fun() -> {ok, _} = geng_rt:run('app@Counter':fast({add, 1}, S0)) end, 100000)]),
    io:format("run(fast) answer: ~p~n", [geng_rt:run('app@Counter':fast({named, #{label => <<"x">>, by => 2}}, S0))]),
    io:format("run(fast) failure: ~p~n", [geng_rt:run('app@Counter':fast({add, 500}, S0))]),
    %% 4. a gen_server whose callback is Geng, via the carried glue
    HC = fun(Req, St) -> geng_rt:task_and_then(fun(#{reply := R, state := S2}) -> geng_rt:task_succeed({R, S2}) end, 'app@Counter':fast(Req, St)) end,
    {ok, Srv} = gen_server:start(geng_rt_server, {HC, S0}, []),
    io:format("gen_server:call: ~p us~n", [us(fun() -> gen_server:call(Srv, {add, 0}) end, 50000)]),
    io:format("gen_server reply: ~p~n", [gen_server:call(Srv, {add, 5})]),
    %% 5. what crosses in: terms that break the representation
    Try = fun(Name, F) -> io:format("~s: ~p~n", [Name, catch F()]) end,
    Try("Int past 32 bits", fun() -> maps:get(count, 'app@Counter':update({add, 1 bsl 40}, S0)) end),
    Try("Int, 2^31 - 1 plus 1", fun() -> maps:get(count, 'app@Counter':update({add, 2147483647}, 'app@Counter':update({add, 1}, S0))) end),
    Try("Float where Int", fun() -> maps:get(count, 'app@Counter':update({add, 1.5}, S0)) end),
    Try("unknown constructor", fun() -> 'app@Counter':update({subtract, 1}, S0) end),
    Try("record with a missing field", fun() -> 'app@Counter':update({named, #{label => <<"x">>}}, S0) end),
    Try("record with an extra field", fun() -> 'app@Counter':update({named, #{label => <<"x">>, by => 1, extra => 9}}, S0) end),
    Try("list where Array", fun() -> 'app@Counter':update({add, 1}, S0#{log := []}) end),
    Try("invalid UTF-8 String", fun() -> 'app@Counter':size(<<255, 254, 65>>) end),
    Try("charlist where String", fun() -> 'app@Counter':size("abc") end),
    Try("Maybe from Erlang", fun() -> {'app@Counter':describe({just, 3}), 'app@Counter':describe(nothing)} end),
    Try("Erlang's undefined as Nothing", fun() -> 'app@Counter':describe(undefined) end),
    %% 6. a caller already inside a run
    Try("run inside run", fun() -> geng_rt:run(geng_rt:binding(fun(A) -> A(geng_rt:task_succeed(geng_rt:run(geng_rt:task_succeed(1)))), none end)) end),
    %% 7. shutdown of a gen_server whose callback is waiting inside a bracket
    process_flag(trap_exit, true),
    Self = self(),
    Say = fun(Line) -> geng_rt:binding(fun(A) -> Self ! {said, Line}, A(geng_rt:task_succeed(#{})), none end) end,
    HC2 = fun(Req, St) -> geng_rt:task_and_then(fun(#{reply := R, state := S2}) -> geng_rt:task_succeed({R, S2}) end, begin H0 = 'app@Counter':held(), H1 = H0(Say), H2 = H1(Req), H2(St) end) end,
    {ok, Srv2} = gen_server:start_link(geng_rt_server, {HC2, S0}, []),
    spawn(fun() -> catch gen_server:call(Srv2, {add, 1}, 1000) end),
    timer:sleep(50),
    exit(Srv2, shutdown),
    R7 = receive {'EXIT', Srv2, Why} -> Why after 2000 -> timeout end,
    Said = receive {said, L} -> L after 200 -> nothing end,
    io:format("shutdown during a callback: exit ~p, release said ~p~n", [R7, Said]),
    ok.
