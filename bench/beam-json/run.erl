%% `Json` on the BEAM against OTP's `json`, over a document shaped like a
%% whiteboard's: many objects, most holding a stroke's points as floats,
%% some holding text with Chinese in it.
%%
%%   ./run.sh [ITEMS] [profile]
-module(run).
-export([main/1, item/1]).

main(Args) ->
    Items = case Args of [N | _] -> list_to_integer(N); [] -> 5000 end,
    Doc = document(Items),
    Text = iolist_to_binary(json:encode(Doc)),
    io:format("document: ~b items, ~b kB~n", [Items, byte_size(Text) div 1000]),
    B = 'app@Bench',
    {ok, Value} = B:decodeValue(Text),
    time("OTP json:decode", fun() -> json:decode(Text) end),
    time("OTP json:encode", fun() -> iolist_to_binary(json:encode(Doc)) end),
    time("Geng decodeString to a Value", fun() -> B:decodeValue(Text) end),
    time("Geng decodeString to records", fun() -> B:decodeTyped(Text) end),
    time("Geng encode a Value", fun() -> B:encodeValue(Value) end),
    Same = json:decode(B:encodeValue(Value)) == json:decode(Text),
    io:format("Geng's encoding reads back as the same numbers and text: ~p~n", [Same]),
    case lists:member("profile", Args) of
        true ->
            profile("encode", fun() -> B:encodeValue(Value) end),
            profile("decode", fun() -> B:decodeValue(Text) end);
        false -> ok
    end,
    ok.

time(What, F) ->
    _ = F(),
    {T, _} = timer:tc(F),
    io:format("~-32s ~8.1f ms~n", [What, T / 1000]).

profile(What, F) ->
    io:format("~n== profile: ~s~n", [What]),
    tprof:profile(F, #{type => call_time, report => {total, {measurement, descending}}}).

document(N) ->
    rand:seed(exsss, {1, 2, 3}),
    #{<<"items">> => [item(I) || I <- lists:seq(1, N)],
      <<"pages">> => [integer_to_binary(I) || I <- lists:seq(1, 80)]}.

item(I) ->
    Base = #{<<"id">> => integer_to_binary(3458764636000000000 + I),
             <<"x">> => f(), <<"y">> => f(), <<"w">> => f(), <<"h">> => f(),
             <<"z">> => <<"0", (integer_to_binary(I))/binary, "V">>},
    case I rem 7 of
        0 -> Base#{<<"k">> => #{<<"t">> => <<"text">>,
                                <<"text">> => <<"我会说中文。 Wǒ huì shuō Zhōngwén. \"quoted\" line\nbreak"/utf8>>}};
        _ -> Base#{<<"k">> => #{<<"t">> => <<"stroke">>,
                                <<"pts">> => [f() || _ <- lists:seq(1, 44)],
                                <<"line">> => #{<<"c">> => 12388874, <<"w">> => 10.07, <<"o">> => 1}}}
    end.

f() -> round(rand:uniform() * 2000000) / 100.
