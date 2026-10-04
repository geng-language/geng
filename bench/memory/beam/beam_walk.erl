%% docs/m3-memory.md §MM21: what a runtime walk for sources costs on a term
%% going out, closures included. erlc beam_walk.erl && erl -noshell -s beam_walk main
-module(beam_walk).
-export([main/0]).
%% Find every {geng_source, Pid, Tag} in a term, closures included.
walk({geng_source, P, T} = S, Acc) when is_pid(P), is_binary(T) -> [S | Acc];
walk(T, Acc) when is_tuple(T) -> walk_list(tuple_to_list(T), Acc);
walk([H | R], Acc) -> walk(R, walk(H, Acc));
walk(M, Acc) when is_map(M) -> maps:fold(fun(K, V, A) -> walk(V, walk(K, A)) end, Acc, M);
walk(F, Acc) when is_function(F) ->
    case erlang:fun_info(F, type) of
        {type, local} -> {env, E} = erlang:fun_info(F, env), walk_list(E, Acc);
        _ -> Acc
    end;
walk(_, Acc) -> Acc.
walk_list(L, Acc) -> lists:foldl(fun walk/2, Acc, L).
main() ->
    S = {geng_source, self(), crypto:strong_rand_bytes(65)},
    F = fun(X) -> {X, S} end,
    io:format("closure finds ~p~n", [length(walk(F, []))]),
    Rec = #{name => <<"x">>, count => 3, tags => [a,b,c], src => S},
    Big = [#{k => I, v => {I, <<"abc">>, [1,2,3]}} || I <- lists:seq(1, 10000)],
    Words = erts_debug:flat_size(Big),
    [begin
        {T1, _} = timer:tc(fun() -> [walk(Rec, []) || _ <- lists:seq(1, 100000)] end),
        {T2, _} = timer:tc(fun() -> walk(Big, []) end),
        io:format("record of 4 fields: ~.3f us; ~B words: ~B us, ~.1f ns a word~n", [T1/100000, Words, T2, T2*1000/Words])
     end || _ <- [1,2,3]],
    halt().
