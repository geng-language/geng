-module(geng_url).
%% `Url.percentEncode` and `Url.percentDecode` on the BEAM, for
%% m2-beam-toptier.md §TT30: JavaScript's encodeURIComponent and
%% decodeURIComponent, over a Geng string's UTF-8.
-export([percent_encode/1, percent_decode/3]).

%% encodeURIComponent: every byte of the UTF-8 but the unreserved marks is %XX.
percent_encode(S) ->
    << <<(enc(B))/binary>> || <<B>> <= S >>.

enc(B) when B >= $a, B =< $z; B >= $A, B =< $Z; B >= $0, B =< $9 -> <<B>>;
enc(B) when B =:= $-; B =:= $_; B =:= $.; B =:= $!; B =:= $~; B =:= $*; B =:= $'; B =:= $(; B =:= $) -> <<B>>;
enc(B) -> iolist_to_binary(io_lib:format("%~2.16.0B", [B])).

%% decodeURIComponent: Nothing for a bad escape or bytes that are not UTF-8.
percent_decode(Just, Nothing, S) ->
    try dec(S, <<>>) of
        Out -> case unicode:characters_to_binary(Out) of
                   Out -> Just(Out);
                   _ -> Nothing
               end
    catch error:_ -> Nothing
    end.

dec(<<$%, H, L, Rest/binary>>, Acc) -> dec(Rest, <<Acc/binary, (binary_to_integer(<<H, L>>, 16))>>);
dec(<<$%, _/binary>>, _) -> error(badarg);
dec(<<C, Rest/binary>>, Acc) -> dec(Rest, <<Acc/binary, C>>);
dec(<<>>, Acc) -> Acc.
