%% Is the fast path's tree the Geng parser's? `dump` decodes every text in a
%% directory with whichever build is on the path, the rows' (app.otp) or every
%% extern's body (bodies.otp, GENG_EXTERN_BODIES=1), and saves the answers;
%% `compare` holds the two to each other.
-module(check).
-export([dump/1, compare/1]).
dump([Dir, Out]) ->
    {ok, Files} = file:list_dir(Dir),
    Answers = [{F, answer(filename:join(Dir, F))} || F <- lists:sort(Files)],
    ok = file:write_file(Out, term_to_binary(Answers)),
    %% How many the fast path answered itself, with builders that only tag.
    Id = fun(X) -> X end,
    Found = [F || F <- Files, {ok, T} <- [file:read_file(filename:join(Dir, F))], unicode:characters_to_binary(T) =:= T,
                  code:is_loaded(geng_core_json) =/= false orelse code:ensure_loaded(geng_core_json) =:= {module, geng_core_json},
                  erlang:function_exported(geng_core_json, parse_with, 9),
                  case geng_core_json:parse_with(null, Id, Id, Id, Id, fun(K, V) -> {K, V} end, fun(X) -> {found, X} end, given_back, T) of {found, _} -> true; given_back -> false end],
    io:format("~s: ~b texts, the fast path answered ~b~n", [Out, length(Files), length(Found)]),
    halt().
answer(Path) ->
    {ok, Text} = file:read_file(Path),
    case unicode:characters_to_binary(Text) of
        Text -> {'app@Bench':decodeValue(Text), [{I, 'app@Bench':reencodeAt(I, Text)} || I <- [0, 2, 11, -3]]};
        _ -> not_utf8
    end.
compare([A, B]) ->
    {ok, TA} = file:read_file(A), {ok, TB} = file:read_file(B),
    Pairs = lists:zip(binary_to_term(TA), binary_to_term(TB)),
    Bad = [{F, X, Y} || {{F, X}, {F, Y}} <- Pairs, X =/= Y],
    io:format("~b texts, ~b differ~n", [length(Pairs), length(Bad)]),
    [io:format("  ~p~n", [D]) || D <- lists:sublist(Bad, 8)],
    halt().
