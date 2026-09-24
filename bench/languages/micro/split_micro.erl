%% m2-beam-toptier.md §TT13: where Geng's String.split spends its time. Each
%% row is core's splitHelp loop with one of its parts changed.
-module(split_micro).
-export([main/0]).

-define(RUNS, 9).

main() ->
    Text = driver:text(200000),
    N = length(binary:split(Text, <<" ">>, [global])),
    row("emitted String.split", fun() -> tuple_size('core@String':split(<<" ">>, Text)) end, N),
    row("match+part, array acc", fun() -> tuple_size(loop_arr(Text, 0, geng_prim:tr_new(0))) end, N),
    row("match+part, list acc", fun() -> length(loop_list(Text, 0, [])) end, N),
    row("compiled pattern, list", fun() -> length(loop_cp(Text, binary:compile_pattern(<<" ">>), 0, [])) end, N),
    row("array:set alone x N", fun() -> array:size(fill_array(0, N, array:new())) end, N),
    Parts = binary:split(Text, <<" ">>, [global]),
    row("tr_push parts, no toArray", fun() -> geng_prim:tr_length(lists:foldl(fun(P, A) -> geng_prim:tr_push(A, P) end, geng_prim:tr_new(0), Parts)) end, N),
    row("tr_push parts + toArray", fun() -> tuple_size(geng_prim:tr_to_array(lists:foldl(fun(P, A) -> geng_prim:tr_push(A, P) end, geng_prim:tr_new(0), Parts))) end, N),
    row("tr_push ints + toArray", fun() -> tuple_size(geng_prim:tr_to_array(lists:foldl(fun(P, A) -> geng_prim:tr_push(A, P) end, geng_prim:tr_new(0), lists:seq(1, N)))) end, N),
    row("binary:split global", fun() -> length(binary:split(Text, <<" ">>, [global])) end, N),
    halt().

fresh(F) ->
    {Pid, Ref} = spawn_monitor(fun() -> exit({done, F()}) end),
    receive {'DOWN', Ref, process, Pid, {done, R}} -> R end.

row(Name, F, Expect) ->
    Expect = F(),
    Ts = lists:sort([fresh(fun() -> element(1, timer:tc(F)) end) || _ <- lists:seq(1, ?RUNS)]),
    io:format("  ~-26s ~9B~n", [Name, lists:nth((?RUNS + 1) div 2, Ts)]).

%% core's loop, through geng_prim, as emitted.
loop_arr(S, Start, Acc) ->
    case geng_prim:str_find(S, <<" ">>, Start) of
        -1 -> geng_prim:tr_to_array(geng_prim:tr_push(Acc, binary:part(S, Start, byte_size(S) - Start)));
        F -> loop_arr(S, F + 1, geng_prim:tr_push(Acc, binary:part(S, Start, F - Start)))
    end.

loop_list(S, Start, Acc) ->
    case binary:match(S, <<" ">>, [{scope, {Start, byte_size(S) - Start}}]) of
        nomatch -> lists:reverse([binary:part(S, Start, byte_size(S) - Start) | Acc]);
        {F, _} -> loop_list(S, F + 1, [binary:part(S, Start, F - Start) | Acc])
    end.

loop_cp(S, P, Start, Acc) ->
    case binary:match(S, P, [{scope, {Start, byte_size(S) - Start}}]) of
        nomatch -> lists:reverse([binary:part(S, Start, byte_size(S) - Start) | Acc]);
        {F, _} -> loop_cp(S, P, F + 1, [binary:part(S, Start, F - Start) | Acc])
    end.

fill_array(I, N, A) when I >= N -> A;
fill_array(I, N, A) -> fill_array(I + 1, N, array:set(I, I, A)).
