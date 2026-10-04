%% docs/m3-memory.md §MM22 (D572): what the edge costs. erlc beam_edge.erl && erl -noshell -s beam_edge main
%% A local send's node comparison, and the walk beside the encoding a send to another node makes.
-module(beam_edge).
-export([main/0]).
main() ->
    S = {geng_source, self(), <<0:520>>},
    Rec = {note, #{name => <<"x">>, count => 3, tags => [a,b,c], src => S}},
    Big = [#{k => I, v => {I, <<"abc">>, [1,2,3]}} || I <- lists:seq(1, 10000)],
    Words = erts_debug:flat_size(Big),
    Me = self(),
    N = 1000000,
    [begin
        {Tcmp, _} = timer:tc(fun() -> cmp(N, Me) end),
        {Tnone, _} = timer:tc(fun() -> none(N, Me) end),
        {Tw, _} = timer:tc(fun() -> [geng_rt_walk(Rec) || _ <- lists:seq(1, 100000)] end),
        {Te, _} = timer:tc(fun() -> [term_to_iovec(Rec) || _ <- lists:seq(1, 100000)] end),
        {Twb, _} = timer:tc(fun() -> geng_rt_walk(Big) end),
        {Teb, _} = timer:tc(fun() -> term_to_iovec(Big) end),
        io:format("node comparison: ~.2f ns a send; record: walk ~.3f us, encode ~.3f us; ~B words: walk ~B us, encode ~B us~n",
                  [(Tcmp - Tnone) * 1000 / N, Tw / 100000, Te / 100000, Words, Twb, Teb])
     end || _ <- [1, 2, 3]],
    halt().
cmp(0, _) -> ok;
cmp(K, P) -> _ = (node(P) =:= node()) andalso ok, cmp(K - 1, P).
none(0, _) -> ok;
none(K, P) -> _ = is_pid(P) andalso ok, none(K - 1, P).
%% The walk geng_rt:leaving/2 makes, without the escape.
geng_rt_walk(T) -> sources_in(T, #{}).
sources_in({geng_source, Pid, Tag} = S, Found) when is_pid(Pid), is_binary(Tag), byte_size(Tag) =:= 65 -> Found#{Pid => S};
sources_in(T, Found) when is_tuple(T) -> tup(T, tuple_size(T), Found);
sources_in([H | Tl], Found) -> sources_in(Tl, sources_in(H, Found));
sources_in(T, Found) when is_map(T) -> maps:fold(fun(K, V, F) -> sources_in(V, sources_in(K, F)) end, Found, T);
sources_in(T, Found) when is_function(T) -> {env, Env} = erlang:fun_info(T, env), sources_in(Env, Found);
sources_in(_, Found) -> Found.
tup(_, 0, F) -> F;
tup(T, I, F) -> tup(T, I - 1, sources_in(element(I, T), F)).
