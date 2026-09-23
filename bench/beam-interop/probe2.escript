#!/usr/bin/env escript
%%! -pa app.otp/ebin -pa .
-mode(compile).
us(F, N) -> {T, _} = timer:tc(fun() -> loop(F, N) end), round(T / N * 1000) / 1000.
loop(_, 0) -> ok;
loop(F, N) -> F(), loop(F, N - 1).
main(_) ->
    S0 = 'app@Counter':init(),
    {ok, P} = gen_server:start(triv, x, []),
    io:format("trivial gen_server:call: ~p us~n", [us(fun() -> gen_server:call(P, ping) end, 50000)]),
    T = 'app@Counter':fast({add, 1}, S0),
    io:format("gen_server:call running a succeed: ~p us~n", [us(fun() -> gen_server:call(P, {run, geng_rt:task_succeed(1)}) end, 50000)]),
    io:format("gen_server:call running fast: ~p us~n", [us(fun() -> gen_server:call(P, {run, T}) end, 50000)]),
    Big = 'app@Counter':init(),
    HC = fun(Req, St) -> geng_rt:task_and_then(fun(#{reply := R, state := S2}) -> geng_rt:task_succeed({R, S2}) end, 'app@Counter':fast(Req, St)) end,
    {ok, Srv} = gen_server:start(geng_rt_server, {HC, Big}, []),
    [begin
         {Ti, _} = timer:tc(fun() -> loop(fun() -> gen_server:call(Srv, {add, 0}) end, 1000) end),
         io:format("geng_rt_server, calls ~p..~p: ~p us each; log length ~p~n", [K * 1000, K * 1000 + 999, Ti / 1000, tuple_size(maps:get(log, element(2, sys:get_state(Srv))))])
     end || K <- [0, 1, 2, 3]],
    ok.
