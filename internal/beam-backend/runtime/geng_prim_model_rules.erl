%% `geng_prim`'s arrays, strings and transients held to a model: a list, a
%% flat binary and a list again (review-2026-11-21 E6). The rules files state
%% edges a reader can see; this runs thousands of random sequences of
%% operations from a fixed seed, so it meets the shapes the rows are too small
%% to reach: an array as a tree (m3-pushlast.md §PL20), a slice of one, a
%% string in two parts (D609) and a transient grown, filled, copied within,
%% rotated and sliced. After each operation it checks the value against the
%% model, and that the value it came from is unchanged.
%%
%% It began as the review's `bench/review-2026-11-21/beam/fz.erl`.
%% `harness/beam.py` compiles and runs this as it runs the other rules
%% modules: `main/0` halts 0 when every sequence holds, and 1 at the first
%% that does not, after printing its last operations. The shapes'
%% thresholds are `geng_limits`', which the gate writes.
-module(geng_prim_model_rules).
-export([main/0]).
-define(P, geng_prim).

main() ->
    rand:seed(exsss, {1, 2, 3}),
    arrs(3000),
    strs(3000),
    trs(2000),
    io:format("~n8000 rows: 8000 held, 0 failed (random sequences of operations)~n"),
    erlang:halt(0).

%% ---- arrays
check_arr(Tag, A, L) ->
    N = length(L),
    N = ?P:arr_length(A),
    L = ?P:arr_to_list(A),
    case N < geng_limits:arr_tree_from() of true -> true = is_tuple(A); false -> ok end,
    case is_tuple(A) of
        true -> ok;
        false -> [{_,_,_,_,_}] = A
    end,
    [begin X = ?P:arr_get(A, I) end || {I, X} <- lists:zip(lists:seq(0, N-1), L), (I rem 7 =:= 0) orelse (I > N - 40) orelse I < 40],
    Tag.

rnd_arr() ->
    N = case rand:uniform(6) of 1 -> rand:uniform(10)-1; 2 -> 60 + rand:uniform(10); 3 -> rand:uniform(200); 4 -> 1000 + rand:uniform(200); 5 -> 31+rand:uniform(3); _ -> rand:uniform(3000) end,
    L = [rand:uniform(1000) || _ <- lists:seq(1, N)],
    {list_to_tuple(L), L}.

arrs(0) -> ok;
arrs(K) ->
    {A0, L0} = rnd_arr(),
    try arr_ops(A0, L0, 40, []) catch C:R:St -> io:format("ARR FAIL ~p ~p~n~p~n", [C, R, St]), erlang:halt(1) end,
    arrs(K - 1).

arr_ops(_, _, 0, _) -> ok;
arr_ops(A, L, K, Hist) ->
    N = length(L),
    Op = rand:uniform(9),
    {A1, L1, H} =
      case Op of
        1 -> {B, LB} = small(), {?P:arr_append(A, B), L ++ LB, {append, length(LB)}};
        2 -> {B, LB} = small(), {?P:arr_append(B, A), LB ++ L, {prepend, length(LB)}};
        3 when N > 0 -> I = rand:uniform(N) - 1, {?P:arr_set(A, I, -1), set_nth(I, L, -1), {set, I}};
        4 -> F = rand:uniform(N + 1) - 1, T = F + rand:uniform(N - F + 1) - 1, {?P:arr_slice(A, F, T), lists:sublist(L, F + 1, T - F), {slice, F, T}};
        5 when N > 0 -> F = case rand:uniform(3) of 1 -> 1; 2 -> 0; 3 -> min(N, rand:uniform(33)) end, T = case F of 0 -> N - 1; _ -> N end, {?P:arr_slice(A, F, T), lists:sublist(L, F + 1, T - F), {slice, F, T}};
        6 -> I = case rand:uniform(3) of 1 -> 0; 2 -> N; 3 -> rand:uniform(N + 1) - 1 end, {?P:arr_insert(A, I, -2), ins(I, L, -2), {insert, I}};
        7 when N > 0 -> I = case rand:uniform(3) of 1 -> 0; 2 -> N - 1; 3 -> rand:uniform(N) - 1 end, {?P:arr_remove(A, I), del(I, L), {remove, I}};
        8 -> {B, LB} = rnd_arr(), {?P:arr_append(A, B), L ++ LB, {appendbig, length(LB)}};
        9 -> {B, LB} = rnd_arr(), {?P:arr_append(B, A), LB ++ L, {prependbig, length(LB)}};
        _ -> {A, L, nop}
      end,
    Hist1 = [{H, N} | Hist],
    try check_arr(ok, A1, L1) catch C:R:St -> io:format("ARR CHECK FAIL after ~p~n~p ~p ~p~n", [lists:sublist(Hist1, 12), C, R, hd(St)]), erlang:halt(1) end,
    %% old version unharmed
    L = ?P:arr_to_list(A),
    arr_ops(A1, L1, K - 1, Hist1).

small() -> N = rand:uniform(3), L = [rand:uniform(9) || _ <- lists:seq(1, N)], {list_to_tuple(L), L}.
set_nth(I, L, V) -> {H, [_ | T]} = lists:split(I, L), H ++ [V | T].
ins(I, L, V) -> {H, T} = lists:split(I, L), H ++ [V | T].
del(I, L) -> {H, [_ | T]} = lists:split(I, L), H ++ T.

%% ---- strings
rnd_str() ->
    N = case rand:uniform(4) of 1 -> rand:uniform(8) - 1; 2 -> rand:uniform(40); 3 -> rand:uniform(300); 4 -> 60 + rand:uniform(8) end,
    unicode:characters_to_binary([rnd_cp() || _ <- lists:seq(1, N)]).
rnd_cp() -> case rand:uniform(6) of 1 -> 16#E9; 2 -> 16#65E5; 3 -> 16#1F389; _ -> $a + rand:uniform(3) end.

strs(0) -> ok;
strs(K) ->
    try str_ops(<<>>, <<>>, 12, []) catch C:R:St -> io:format("STR FAIL ~p ~p~n~p~n", [C, R, St]), erlang:halt(1) end,
    strs(K - 1).

str_ops(_, _, 0, _) -> ok;
str_ops(S, F, K, Hist) ->
    P = rnd_str(),
    {S1, F1, H} = case rand:uniform(4) of
        1 -> {?P:str_append(S, P), <<F/binary, P/binary>>, app};
        2 -> {?P:str_append(P, S), <<P/binary, F/binary>>, pre};
        3 -> P2 = ?P:str_append(rnd_str(), ?P:str_append(P, rnd_str())), {?P:str_append(S, P2), <<F/binary, (?P:str_flat(P2))/binary>>, app2};
        4 -> P2 = ?P:str_append(?P:str_append(rnd_str(), P), rnd_str()), {?P:str_append(P2, S), <<(?P:str_flat(P2))/binary, F/binary>>, pre2}
    end,
    Hist1 = [H | Hist],
    try check_str(S1, F1) catch C:R:St -> io:format("STR CHECK FAIL ~p ~p~n~p ~p ~p~n", [Hist1, S1, C, R, lists:sublist(St, 3)]), erlang:halt(1) end,
    str_ops(S1, F1, K - 1, Hist1).

check_str(S, F) ->
    F = ?P:str_flat(S),
    Sz = byte_size(F),
    Sz = ?P:str_end(S),
    case Sz < geng_limits:str_parts_from() of true -> true = is_binary(S); false -> ok end,
    L = ?P:str_length(F), L = ?P:str_length(S),
    true = ?P:str_eq(S, F), true = ?P:str_eq(F, S), 0 = ?P:str_cmp(S, F),
    %% walk
    walk(S, F, 0, Sz),
    %% slices and finds
    Offs = offs(F, 0, []),
    [begin
        A = lists:nth(rand:uniform(length(Offs)), Offs), B = lists:nth(rand:uniform(length(Offs)), Offs),
        {Lo, Hi} = {min(A, B), max(A, B)},
        X = ?P:str_slice(F, Lo, Hi), X = ?P:str_slice(S, Lo, Hi),
        I1 = ?P:str_offset_to_index(F, Lo), I1 = ?P:str_offset_to_index(S, Lo),
        From = lists:nth(rand:uniform(length(Offs)), Offs),
        Nd = case rand:uniform(3) of 1 -> X; 2 -> rnd_needle(); 3 -> binary:part(X, 0, min(byte_size(X), 3)) end,
        Nd2 = case unicode:characters_to_binary(Nd) of Nd -> Nd; _ -> <<"a">> end,
        R1 = ?P:str_find(F, Nd2, From), R1 = ?P:str_find(S, Nd2, From),
        R2 = ?P:str_find_last(F, Nd2, From), R2 = ?P:str_find_last(S, Nd2, From),
        %% compare with a perturbed string
        Other = <<(binary:part(F, 0, Lo))/binary, "b", (binary:part(F, Hi, Sz - Hi))/binary>>,
        C1 = ?P:str_cmp(F, Other), C1 = ?P:str_cmp(S, Other), C2 = ?P:str_cmp(Other, F), C2 = ?P:str_cmp(Other, S),
        E1 = ?P:str_eq(F, Other), E1 = ?P:str_eq(S, Other),
        SO = ?P:str_append(binary:part(F, 0, Lo), <<"b", (binary:part(F, Hi, Sz - Hi))/binary>>),
        C1 = ?P:str_cmp(S, SO), E1 = ?P:str_eq(SO, S)
     end || _ <- lists:seq(1, 6)],
    ok.

rnd_needle() -> unicode:characters_to_binary([rnd_cp() || _ <- lists:seq(1, rand:uniform(3))]).

offs(<<>>, At, Acc) -> lists:reverse([At | Acc]);
offs(<<C/utf8, R/binary>>, At, Acc) -> offs(R, At + byte_size(<<C/utf8>>), [At | Acc]).

walk(_, _, Sz, Sz) -> ok;
walk(S, F, At, Sz) ->
    C = ?P:str_char_at(F, At), C = ?P:str_char_at(S, At),
    Nx = ?P:str_next(F, At), Nx = ?P:str_next(S, At),
    At = ?P:str_prev(F, Nx), At = ?P:str_prev(S, Nx),
    walk(S, F, Nx, Sz).

%% ---- transients
trs(0) -> ok;
trs(K) ->
    {A0, L0} = rnd_arr(),
    A = case rand:uniform(2) of 1 -> A0; 2 when length(L0) > 70 -> ?P:arr_slice(?P:arr_append(A0, {0}), 3, length(L0) - 2 + 1); _ -> A0 end,
    L = ?P:arr_to_list(A),
    T = ?P:tr_from_array(A),
    try tr_ops(T, L, 60, []) catch C:R:St -> io:format("TR FAIL ~p ~p~n~p~n", [C, R, lists:sublist(St, 4)]), erlang:halt(1) end,
    trs(K - 1).

tr_ops(_, _, 0, _) -> ok;
tr_ops(T, L, K, Hist) ->
    N = length(L),
    {T1, L1, H} = case rand:uniform(9) of
        1 -> {?P:tr_push(T, K), L ++ [K], push};
        2 when N > 0 -> I = rand:uniform(N) - 1, {?P:tr_set(T, I, -K), set_nth(I, L, -K), {set, I}};
        3 when N > 0 -> I = rand:uniform(N) - 1, C = rand:uniform(N - I), {?P:tr_fill(T, I, C, 77), lists:sublist(L, I) ++ lists:duplicate(C, 77) ++ lists:nthtail(I + C, L), {fill, I, C}};
        4 -> C = rand:uniform(70), {?P:tr_fill(T, N, C, 5), L ++ lists:duplicate(C, 5), {fillend, C}};
        5 when N > 2 -> F = rand:uniform(N) - 1, C = rand:uniform(N - F), To = rand:uniform(N - C + 1) - 1,
                 Run = lists:sublist(L, F + 1, C),
                 {?P:tr_copy_within(T, To, F, C), lists:sublist(L, To) ++ Run ++ lists:nthtail(To + C, L), {copy, To, F, C}};
        6 when N > 2 -> F = rand:uniform(N) - 1, C = rand:uniform(N - F), By = rand:uniform(C) - 1,
                 Run = lists:sublist(L, F + 1, C), {Fr, Bk} = lists:split(By, Run),
                 {?P:tr_rotate(T, F, C, By), lists:sublist(L, F) ++ Bk ++ Fr ++ lists:nthtail(F + C, L), {rot, F, C, By}};
        7 when N > 0 -> F = rand:uniform(N) - 1, To = F + rand:uniform(N - F), {?P:tr_append_slice(T, T, F, To), L ++ lists:sublist(L, F + 1, To - F), {apsl, F, To}};
        8 -> {B, LB} = small(), {?P:tr_set_array(T, N, B), L ++ LB, setarr_end};
        9 -> {?P:tr_generate(T, 10, 40, fun(I) -> I end), L ++ lists:seq(10, 49), gen};
        _ -> {T, L, nop}
    end,
    Hist1 = [{H, N} | Hist],
    try
        N1 = length(L1), N1 = ?P:tr_length(T1),
        A = ?P:tr_to_array(T1),
        check_arr(ok, A, L1),
        case N1 > 3 of true -> F2 = rand:uniform(N1) - 1, To2 = F2 + rand:uniform(N1 - F2), SL = lists:sublist(L1, F2 + 1, To2 - F2), SL = ?P:arr_to_list(?P:tr_slice(T1, F2, To2)); false -> ok end,
        [begin X = ?P:tr_get(T1, I) end || {I, X} <- lists:zip(lists:seq(0, N1-1), L1), I rem 5 =:= 0],
        %% persistence
        L = ?P:arr_to_list(?P:tr_to_array(T))
    catch C0:R0:St0 -> io:format("TR CHECK FAIL after ~p~n~p ~p ~p~n", [lists:sublist(Hist1, 12), C0, R0, lists:sublist(St0, 3)]), erlang:halt(1) end,
    tr_ops(T1, L1, K - 1, Hist1).
