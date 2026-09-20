%% `gen.js`'s rows through `geng_prim` (`harness/beam-prim-diff/README.md`,
%% `docs/m2-beam.md` §BM19.5).
%%
%% Reads the table `gen.js` wrote, applies the named primitive to the decoded
%% arguments, and compares. Halts 0 when every row agrees and 1 otherwise,
%% printing the first twenty disagreements with the primitive and its
%% arguments, because a wrong coercion is wrong on thousands of rows at once
%% and a full listing would bury the second defect under the first.

-module(check).
-export([main/1]).

-define(SHOWN, 20).

main([File]) ->
    {ok, Bin} = file:read_file(File),
    Lines = binary:split(Bin, <<"\n">>, [global, trim_all]),
    {Bad, Names} = lists:foldl(fun check/2, {[], #{}}, Lines),
    io:format("~p rows over ~p primitives: ~p disagreed~n",
              [length(Lines), maps:size(Names), length(Bad)]),
    lists:foreach(
      fun({Name, Args, Want, Got}) ->
              io:format("  ~s(~s): the JavaScript answers ~s, geng_prim ~s~n",
                        [Name, Args, Want, Got])
      end,
      lists:sublist(lists:reverse(Bad), ?SHOWN)),
    halt(case Bad of [] -> 0; _ -> 1 end).

check(Line, {Bad, Names}) ->
    [Name, Args, Want] = binary:split(Line, <<"\t">>, [global]),
    Fun = binary_to_atom(Name, utf8),
    Decoded = [decode(A) || A <- binary:split(Args, <<"|">>, [global])],
    Got = encode(erlang:apply(geng_prim, Fun, Decoded)),
    Seen = Names#{Name => true},
    case Got =:= Want of
        true -> {Bad, Seen};
        false -> {[{Name, Args, Want, Got} | Bad], Seen}
    end.

%% The README's tags. A value is tagged so that the two sides cannot disagree
%% about how a number is printed, which is the one way a differential like this
%% fails silently.

decode(<<"i", N/binary>>) -> binary_to_integer(N);
decode(<<"b1">>) -> true;
decode(<<"b0">>) -> false.

encode(N) when is_integer(N) -> <<"i", (integer_to_binary(N))/binary>>;
encode(true) -> <<"b1">>;
encode(false) -> <<"b0">>.
