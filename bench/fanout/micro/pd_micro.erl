%% m2-beam-toptier.md §TT41: what one of the scheduler's dictionary operations
%% costs, in the shape it makes them: a `{gp, Ref}` key and the Geng process's
%% eight-key map, updated and stored back. The loop's own cost is the "map
%% update only" row, subtracted in the reading.
-module(pd_micro).
-export([main/0]).

-define(N, 2000000).

main() ->
    [row(Name, F) || {Name, F} <- rows()],
    erlang:halt(0).

gp() -> #{root => waiting, stack => [], wait => none, cancel => none,
          done => none, killed => false, on_done => none, ctx => {}}.

rows() ->
    [{"map update only", fun() -> K = {gp, make_ref()}, only(?N, K, gp()) end},
     {"get + update + put, 1 key in the dictionary", fun() -> K = {gp, make_ref()}, put(K, gp()), cycle(?N, K) end},
     {"get + update + put, 50 keys", fun() -> fill(49), K = {gp, make_ref()}, put(K, gp()), cycle(?N, K) end},
     {"put + erase of a new key (new_proc and unwind)", fun() -> churn(?N) end},
     {"put of a list head (enqueue)", fun() -> put(geng_queue, []), enqueue(?N) end},
     {"tuple of eight, setelement only", fun() -> tonly(?N, gpt()) end},
     {"get + setelement + put, tuple of eight", fun() -> K = {gp, make_ref()}, put(K, gpt()), tcycle(?N, K) end},
     {"empty loop", fun() -> empty(?N) end},
     {"put of the same term", fun() -> K = {gp, make_ref()}, T = gpt(), sameput(?N, K, T) end},
     {"get only", fun() -> K = {gp, make_ref()}, put(K, gpt()), getonly(?N, K, 0) end},
     {"put of an atom key, small integer", fun() -> atomput(?N) end}].

sameput(0, _, _) -> ok;
sameput(I, K, T) -> put(K, T), sameput(I - 1, K, T).

getonly(0, _, A) -> A;
getonly(I, K, A) -> getonly(I - 1, K, A + tuple_size(get(K))).

atomput(0) -> ok;
atomput(I) -> put(geng_x, I), atomput(I - 1).

gpt() -> {gp, waiting, [], none, none, none, false, none, {}}.

tonly(0, T) -> T;
tonly(I, T) -> tonly(I - 1, setelement(4, T, I)).

tcycle(0, K) -> get(K);
tcycle(I, K) -> put(K, setelement(4, get(K), I)), tcycle(I - 1, K).

empty(0) -> ok;
empty(I) -> empty(I - 1).

fill(0) -> ok;
fill(I) -> put({gp, make_ref()}, gp()), fill(I - 1).

only(0, _, M) -> M;
only(I, K, M) -> only(I - 1, K, M#{wait := I}).

cycle(0, K) -> get(K);
cycle(I, K) -> put(K, (get(K))#{wait := I}), cycle(I - 1, K).

churn(0) -> ok;
churn(I) -> K = {gp, make_ref()}, put(K, gp()), erase(K), churn(I - 1).

enqueue(0) -> ok;
enqueue(I) -> put(geng_queue, [I]), enqueue(I - 1).

row(Name, F) ->
    Ts = lists:sort([fresh(fun() -> element(1, timer:tc(F)) end) || _ <- lists:seq(1, 7)]),
    io:format("~-50s ~6.1f ns~n", [Name, 1000 * lists:nth(4, Ts) / ?N]).

fresh(F) ->
    {Pid, Ref} = spawn_monitor(fun() -> exit({done, F()}) end),
    receive {'DOWN', Ref, process, Pid, {done, R}} -> R end.
