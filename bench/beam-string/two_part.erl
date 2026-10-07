%% m3-sweep.md §SW17 · A String in two parts on the BEAM.
%%
%% {gs, Rev, Back}: the bytes before the split held reversed, so a prepend is
%% an append to Rev and gets the BEAM's reuse of a binary's spare room, as an
%% append to Back does. Below ?T bytes a string stays a binary. `next` reads
%% the two parts where they are, so a walk over a two-part string flattens
%% nothing; only its ASCII step is written fast, which the digits need.
%%
%%   erlc two_part.erl && erl -noshell -run two_part main 1024000
-module(two_part).
-export([main/1]).
-define(T, 64).
rev(B) -> list_to_binary(lists:reverse(binary_to_list(B))).
sz(B) when is_binary(B) -> byte_size(B);
sz({gs, R, B}) -> byte_size(R) + byte_size(B).
app(A, B) when is_binary(A), is_binary(B) ->
    if byte_size(A) < byte_size(B), byte_size(B) >= ?T -> {gs, rev(A), B};
       true -> <<A/binary, B/binary>> end;
app(A, {gs, R, B}) when is_binary(A), byte_size(A) =< byte_size(R) + byte_size(B) ->
    RA = rev(A), {gs, <<R/binary, RA/binary>>, B};
app({gs, R, B}, C) when is_binary(C), byte_size(C) =< byte_size(R) + byte_size(B) ->
    {gs, R, <<B/binary, C/binary>>};
app(A, B) -> FA = flat(A), FB = flat(B), <<FA/binary, FB/binary>>.
flat(B) when is_binary(B) -> B;
flat({gs, R, B}) -> RR = rev(R), <<RR/binary, B/binary>>.
byte(B, I) when is_binary(B) -> binary:at(B, I);
byte({gs, R, B}, I) -> RL = byte_size(R),
    if I < RL -> binary:at(R, RL - 1 - I); true -> binary:at(B, I - RL) end.
%% next: answers {Codepoint, NextOffset} or done; flat fast path by pattern.
next(B, I) when is_binary(B) ->
    case B of <<_:I/binary, C/utf8, _/binary>> -> {C, I + byte_size(<<C/utf8>>)}; _ -> done end;
next({gs, R, B}, I) when I >= byte_size(R) ->
    case next(B, I - byte_size(R)) of done -> done; {C, J} -> {C, J + byte_size(R)} end;
next({gs, R, _}, I) ->
    RL = byte_size(R), P = RL - 1 - I,
    case R of
      <<_:P/binary, B0, _/binary>> when B0 < 16#80 -> {B0, I + 1};
      _ -> next2({gs, R, <<>>}, I)
    end.
next2(S, I) ->
    case I >= sz(S) of true -> done; false ->
      B0 = byte(S, I),
      N = if B0 < 16#80 -> 1; B0 < 16#E0 -> 2; B0 < 16#F0 -> 3; true -> 4 end,
      Bs = << <<(byte(S, I + K))>> || K <- lists:seq(0, N - 1) >>,
      <<C/utf8>> = Bs, {C, I + N} end.
walk(S) -> walk(S, 0, 0).
walk(S, I, Acc) -> case next(S, I) of done -> Acc; {C, J} -> walk(S, J, (Acc * 3 + C) rem 1000003) end.
digit(I) -> integer_to_binary(I rem 10).
t(F) -> {T, V} = timer:tc(F), {T / 1.0e6, V}.
fold(N, Acc, F) -> fold(1, N, Acc, F).
fold(I, N, Acc, _) when I > N -> Acc;
fold(I, N, Acc, F) -> fold(I + 1, N, F(I, Acc), F).
main([NS]) ->
    N = list_to_integer(NS),
    {Tf, Front} = t(fun() -> fold(N, <<>>, fun(I, A) -> app(digit(I), A) end) end),
    {Tw, Wrap} = t(fun() -> fold(N div 2, <<>>, fun(I, A) -> D = digit(I), app(app(D, A), D) end) end),
    {Tb, Back} = t(fun() -> fold(N, <<>>, fun(I, A) -> app(A, digit(I)) end) end),
    {Tbb, BinBack} = t(fun() -> fold(N, <<>>, fun(I, A) -> D = digit(I), <<A/binary, D/binary>> end) end),
    FlatFront = flat(Front),
    {Twf, H1} = t(fun() -> walk(FlatFront) end),
    {Twg, H2} = t(fun() -> walk(Front) end),
    {Tfl, _} = t(fun() -> flat(Front) end),
    io:format("front ~p wrap ~p back ~p binback ~p | walk flat ~p walk two-part ~p (same ~p) | flatten ~p | sizes ~p ~p ~p~n",
              [Tf, Tw, Tb, Tbb, Twf, Twg, H1 =:= H2, Tfl, sz(Front), sz(Wrap), byte_size(BinBack) =:= sz(Back)]),
    halt().
