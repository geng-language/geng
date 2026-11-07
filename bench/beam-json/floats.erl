%% `String.fromFloat` and `Json.Encode.float` with the `erlang` rows against
%% the bodies: `dump` writes what the build on the path answers for the same
%% floats, `compare` holds two dumps to each other.
-module(floats).
-export([dump/1, compare/1]).
dump([Out, Count]) ->
    rand:seed(exsss, {7, 8, 9}),
    Random = [F || _ <- lists:seq(1, list_to_integer(Count)), F <- [bits(rand:uniform(1 bsl 64) - 1)], is_float(F)],
    Decimal = [round(rand:uniform() * 1000000) / math:pow(10, rand:uniform(12)) || _ <- lists:seq(1, 100000)],
    Edges = [0.0, -0.0, 1.0, -1.0, 2147483647.0, 2147483648.0, -2147483648.0, -2147483649.0, 1.0e21, 9.99999999999999e20, 1.0e-7,
             1.0e-6, 9.9999e-7, 123456789012345680000.0, 5.0e-324, 2.2250738585072014e-308, 1.7976931348623157e308, 0.1, 0.2, 0.30000000000000004,
             1.5e-7, 100.0, 1.0e15, 1.0e16, 4.35, 0.000001, 1.0e300, nan, infinity, neg_infinity],
    Floats = list_to_tuple(Random ++ Decimal ++ Edges),
    ok = file:write_file(Out, term_to_binary({'app@Bench':floatsAsJson(Floats), 'app@Bench':floatsAsStrings(Floats), tuple_size(Floats)})),
    halt().
bits(N) -> case <<N:64>> of <<F:64/float>> -> F; _ -> nan end.
compare([A, B]) ->
    {ok, TA} = file:read_file(A), {ok, TB} = file:read_file(B),
    {JA, SA, N} = binary_to_term(TA), {JB, SB, N} = binary_to_term(TB),
    J = diffs(binary:split(JA, <<",">>, [global]), binary:split(JB, <<",">>, [global])),
    S = diffs(binary:split(SA, <<",">>, [global]), binary:split(SB, <<",">>, [global])),
    io:format("~b floats: Json.Encode.float ~b differ, String.fromFloat ~b differ~n", [N, length(J), length(S)]),
    [io:format("  ~p~n", [D]) || D <- lists:sublist(J ++ S, 8)],
    halt().
diffs(X, Y) -> [{P, Q} || {P, Q} <- lists:zip(X, Y), P =/= Q].
