%% BEAM survey §BM13 · the two mappings side by side.
%%   geng_rt  a Geng process is an Erlang process (§BM1)
%%   geng_gt  Geng processes are green threads in one Erlang process, and only
%%            Task.parallel's children get Erlang processes of their own
%% Each row is the same task tree run by both.

-module(compare).
-export([main/0]).

say(Q, A) -> io:format("~-62s ~p~n", [Q, A]).

%% core's Dict, as msg_cost.erl builds it
dict(N) -> dict_build(lists:seq(1, N)).
dict_build([]) -> rbempty;
dict_build(Ks) ->
    {L, [K | R]} = lists:split(length(Ks) div 2, Ks),
    {rbnode, black, K, K * 2, dict_build(L), dict_build(R)}.

spin(0) -> done;
spin(N) -> spin(N - 1).

%% Each row runs in a fresh process, after a warm-up call, so one row's
%% garbage is not another's collection.
per_call_us(F, N) ->
    Self = self(),
    spawn(fun() ->
        F(),
        {T, _} = timer:tc(fun() -> [F() || _ <- lists:seq(1, N)] end),
        Self ! {us, round(T / N * 10) / 10} end),
    receive {us, X} -> X end.

ms(F) ->
    Self = self(),
    spawn(fun() -> {T, _} = timer:tc(F), Self ! {ms, T div 1000} end),
    receive {ms, X} -> X end.

%% A child that looks into the Dict it captured: the lookup is O(1), so what
%% the row measures is getting the Dict to the child. The lookup is inside a
%% continuation, so the child's task holds the Dict, as a Geng closure would.
lookup(D) -> {and_then, fun(_) -> {succeed, element(3, D)} end, {succeed, {}}}.
waiting_lookup(RT, D) -> {and_then, fun(_) -> lookup(D) end, RT:sleep(0)}.

main() ->
    io:format("OTP ~s, ~p schedulers~n", [erlang:system_info(otp_release),
                                          erlang:system_info(schedulers_online)]),
    D = dict(100000),
    [begin
         say(io_lib:format("~s: map2 of two lookups into a 100,000-entry Dict, us", [RT]),
             per_call_us(fun() -> RT:run(RT:concurrent([lookup(D), lookup(D)])) end, 50)),
         say(io_lib:format("~s: the same, each child waiting first, us", [RT]),
             per_call_us(fun() -> RT:run(RT:concurrent([waiting_lookup(RT, D), waiting_lookup(RT, D)])) end, 50))
     end || RT <- [geng_rt, geng_gt]],
    say("geng_gt: Task.parallel of the two lookups, us",
        per_call_us(fun() -> geng_gt:run(geng_gt:parallel([lookup(D), lookup(D)])) end, 50)),
    Small = dict(10),
    [say(io_lib:format("~s: map2 of two lookups into a 10-entry Dict, us", [RT]),
         per_call_us(fun() -> RT:run(RT:concurrent([lookup(Small), lookup(Small)])) end, 10000))
     || RT <- [geng_rt, geng_gt]],
    Work = fun() -> {binding, fun(A) -> A({succeed, spin(50000000)}), none end} end,
    Eight = [Work() || _ <- lists:seq(1, 8)],
    say("8 CPU-bound children, geng_rt concurrent, ms", ms(fun() -> geng_rt:run(geng_rt:concurrent(Eight)) end)),
    say("8 CPU-bound children, geng_gt concurrent, ms", ms(fun() -> geng_gt:run(geng_gt:concurrent(Eight)) end)),
    say("8 CPU-bound children, geng_gt parallel, ms", ms(fun() -> geng_gt:run(geng_gt:parallel(Eight)) end)),
    halt().
