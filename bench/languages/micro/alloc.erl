%% m2-beam-toptier.md §TT13: words each map_sum allocates, and the words its
%% finished Dict holds. What a run allocated is the words the VM reclaimed
%% while it ran, once its process has dropped the result and collected, plus
%% nothing left live -- statistics(garbage_collection) counts every word a
%% collection frees.
-module(alloc).
-export([main/0]).

main() ->
    N = 200000,
    Cases = [
        {"geng emitted", fun() -> 'app@Bench':fill(1, N, rBEmpty_gren_builtin) end},
        {"map_node", fun() -> dict_micro:mn_fill(1, N, empty) end},
        {"tuple_node", fun() -> dict_micro:tn_fill(1, N, empty) end},
        {"maps", fun() -> dict_micro:mp_fill(1, N, #{}) end}
    ],
    [measure(Name, F) || {Name, F} <- Cases],
    halt().

measure(Name, F) ->
    S = self(),
    Live = erts_debug:flat_size(F()),
    {_, R0, _} = erlang:statistics(garbage_collection),
    spawn(fun() -> _ = F(), erlang:garbage_collect(), S ! done end),
    receive done -> ok end,
    {_, R1, _} = erlang:statistics(garbage_collection),
    Alloc = R1 - R0,
    io:format("~-14s allocated ~10B words (~5.1f per insert), live ~9B words (~4.1f per key)~n",
              [Name, Alloc, Alloc / 200000, Live, Live / 200000]).
