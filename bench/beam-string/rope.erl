%% m3-sweep.md §SW17 · A rope on the BEAM, flattened by whatever reads it.
%%
%% A String as a binary or {rope, Size, L, R}. Measures building from the
%% back, the front and both ends, then the cost that rules it out: a rope read
%% a thousand times is flattened a thousand times, since nothing can remember
%% the flat form in a term that cannot change.
%%
%%   erlc rope.erl && erl -noshell -run rope main 1024000
-module(rope).
-export([main/1]).
%% A rope: a binary, or {rope, Size, L, R}.
app(A, B) when is_binary(A), is_binary(B), byte_size(A) + byte_size(B) < 64 -> <<A/binary, B/binary>>;
app(A, B) -> {rope, sz(A) + sz(B), A, B}.
sz(B) when is_binary(B) -> byte_size(B);
sz({rope, N, _, _}) -> N.
flat(B) when is_binary(B) -> B;
flat(R) -> iolist_to_binary(io(R, [])).
io(B, Acc) when is_binary(B) -> [B | Acc];
io({rope, _, L, R}, Acc) -> io(L, io(R, Acc)).
digit(I) -> integer_to_binary(I rem 10).
t(F) -> {T, V} = timer:tc(F), {T / 1.0e6, V}.
fold(N, Acc, F) -> fold(1, N, Acc, F).
fold(I, N, Acc, _) when I > N -> Acc;
fold(I, N, Acc, F) -> fold(I + 1, N, F(I, Acc), F).
main([NS]) ->
    N = list_to_integer(NS),
    R = [
      {bin_back, t(fun() -> byte_size(fold(N, <<>>, fun(I, A) -> D = digit(I), <<A/binary, D/binary>> end)) end)},
      {bin_front, if N =< 256000 -> t(fun() -> byte_size(fold(N, <<>>, fun(I, A) -> D = digit(I), <<D/binary, A/binary>> end)) end); true -> skipped end},
      {rope_back_flat, t(fun() -> byte_size(flat(fold(N, <<>>, fun(I, A) -> app(A, digit(I)) end))) end)},
      {rope_front_flat, t(fun() -> byte_size(flat(fold(N, <<>>, fun(I, A) -> app(digit(I), A) end))) end)},
      {rope_wrap_flat, t(fun() -> byte_size(flat(fold(N div 2, <<>>, fun(I, A) -> D = digit(I), app(app(D, A), D) end))) end)},
      %% hazard: one rope of N bytes consumed 1000 times
      {rope_consumed_1000, begin Ro = fold(N, <<>>, fun(I, A) -> app(digit(I), A) end),
                                 t(fun() -> fold(1000, 0, fun(_, S) -> S + byte_size(flat(Ro)) end) end) end},
      {bin_consumed_1000, begin Bi = flat(fold(N, <<>>, fun(I, A) -> app(digit(I), A) end)),
                                 t(fun() -> fold(1000, 0, fun(_, S) -> S + byte_size(flat(Bi)) end) end) end}
    ],
    [io:format("~p ~p~n", [K, case V of {Tm, _} -> Tm; X -> X end]) || {K, V} <- R],
    io:format("rope words at N: ~p, binary bytes ~p~n", [erts_debug:flat_size(fold(N, <<>>, fun(I, A) -> app(digit(I), A) end)), N]),
    halt().
