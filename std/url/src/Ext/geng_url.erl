%% `Url.percentEncode` and `Url.percentDecodeWith` on the BEAM (geng-lang
%% `m2-beam-toptier.md` D459): JavaScript's `encodeURIComponent` and
%% `decodeURIComponent`, over a Geng string's UTF-8, which is what those two
%% escape and unescape.
-module(geng_url).
-export([percent_encode/1, percent_decode_with/3]).

%% Every byte but a letter, a digit and `-_.!~*'()` is `%XX`, upper-case.
percent_encode(S) ->
    << <<(encode(B))/binary>> || <<B>> <= S >>.

encode(B) when B >= $a, B =< $z; B >= $A, B =< $Z; B >= $0, B =< $9 -> <<B>>;
encode(B) when B =:= $-; B =:= $_; B =:= $.; B =:= $!; B =:= $~; B =:= $*;
               B =:= $'; B =:= $(; B =:= $) -> <<B>>;
encode(B) -> <<$%, (hex(B bsr 4)), (hex(B band 15))>>.

hex(N) when N < 10 -> $0 + N;
hex(N) -> $A + N - 10.

%% `Nothing` for a `%` not followed by two hex digits, or bytes that are not
%% UTF-8, as `decodeURIComponent` throws for both.
percent_decode_with(Just, Nothing, S) ->
    case decode(S, <<>>) of
        error -> Nothing;
        Bytes ->
            case unicode:characters_to_binary(Bytes) of
                Bytes -> Just(Bytes);
                _ -> Nothing
            end
    end.

decode(<<$%, H, L, Rest/binary>>, Acc) ->
    case {digit(H), digit(L)} of
        {Hi, Lo} when is_integer(Hi), is_integer(Lo) -> decode(Rest, <<Acc/binary, (Hi * 16 + Lo)>>);
        _ -> error
    end;
decode(<<$%, _/binary>>, _) -> error;
decode(<<C, Rest/binary>>, Acc) -> decode(Rest, <<Acc/binary, C>>);
decode(<<>>, Acc) -> Acc.

digit(C) when C >= $0, C =< $9 -> C - $0;
digit(C) when C >= $a, C =< $f -> C - $a + 10;
digit(C) when C >= $A, C =< $F -> C - $A + 10;
digit(_) -> error.
