%% docs/m3-memory.md §MM23: what doors for a `Process.Id` cost, two ways.
%% erlc beam_id_doors.erl && erl -noshell -s beam_id_doors main
%%
%% A · a walk at every door. A `Gid` is a reference, which no count sees, so
%% every way a value leaves the tree's process walks it for references and
%% asks the dictionary about each. Timed beside what the door already does: a
%% send to a process on this node and an ETS insert, both of which copy.
%%
%% B · a counted Id. `Process.spawn` answers `{geng_id, Gid, Tag}`, `Tag` a
%% 66-byte binary of its own, off any heap and counted as a source's tag is;
%% a bracketed reader the mark does not reach is kept only if its tag has a
%% reference somewhere other than this heap. What a spawn, a live Id and the
%% pass's question cost.
-module(beam_id_doors).
-export([main/0]).

-define(ID_TAG, <<0:528>>).

main() ->
    Gid = make_ref(),
    put({gp, Gid}, #{root => none}),
    Id = {geng_id, Gid, binary:copy(?ID_TAG)},
    Rec = {note, #{name => <<"x">>, count => 3, tags => [a, b, c], who => Id}},
    Plain = {note, #{name => <<"x">>, count => 3, tags => [a, b, c], who => 7}},
    Big = [#{k => I, v => {I, <<"abc">>, [1, 2, 3]}} || I <- lists:seq(1, 10000)],
    Clo = fun(X) -> {X, Rec} end,
    Words = erts_debug:flat_size(Big),
    io:format("A: a walk for references at the door, beside the door's own copy~n"),
    Sink = spawn(fun sink/0),
    Tab = ets:new(t, [set, public]),
    [begin
        W = per(fun() -> refs_in(Rec, #{}) end, 100000),
        Wp = per(fun() -> refs_in(Plain, #{}) end, 100000),
        Wc = per(fun() -> refs_in(Clo, #{}) end, 100000),
        S = per(fun() -> Sink ! Rec end, 100000),
        E = per(fun() -> ets:insert(Tab, {k, Rec}) end, 100000),
        Wb = per(fun() -> refs_in(Big, #{}) end, 5),
        Sb = per(fun() -> Sink ! Big end, 5),
        Eb = per(fun() -> ets:insert(Tab, {k, Big}) end, 5),
        io:format("  record holding an Id: walk ~.3f us (no Id ~.3f, in a closure ~.3f); send ~.3f us, ets insert ~.3f us~n",
                  [W, Wp, Wc, S, E]),
        io:format("  ~B words, no Id: walk ~B us, send ~B us, ets insert ~B us~n",
                  [Words, round(Wb), round(Sb), round(Eb)])
     end || _ <- [1, 2, 3]],
    io:format("B: a counted Id~n"),
    [begin
        R = per(fun() -> make_ref() end, 1000000),
        T = per(fun() -> {geng_id, make_ref(), binary:copy(?ID_TAG)} end, 1000000),
        P = per(fun() -> new_proc() end, 200000),
        Pt = per(fun() -> new_proc_tagged() end, 200000),
        io:format("  make_ref ~.3f us, an Id with its tag ~.3f us; an entry made ~.3f us, with its tag ~.3f us~n",
                  [R, T, P, Pt])
     end || _ <- [1, 2, 3]],
    erase(),
    [mem() || _ <- [1, 2, 3]],
    [probe(K) || K <- [0, 1000, 100000]],
    holders(),
    halt().

%% Microseconds a call, over N calls.
per(F, N) ->
    {T, _} = timer:tc(fun() -> loop(F, N) end),
    T / N.
loop(_, 0) -> ok;
loop(F, N) -> F(), loop(F, N - 1).

sink() -> receive _ -> sink() end.

%% A's walk: every reference in the term that names a Geng process of this
%% tree, closures included, as geng_rt:sources_in/2 walks for sources.
refs_in(R, Found) when is_reference(R) ->
    case get({gp, R}) of
        undefined -> Found;
        _ -> Found#{R => true}
    end;
refs_in(T, Found) when is_tuple(T) -> tup(T, tuple_size(T), Found);
refs_in([H | Tl], Found) -> refs_in(Tl, refs_in(H, Found));
refs_in(T, Found) when is_map(T) -> maps:fold(fun(K, V, F) -> refs_in(V, refs_in(K, F)) end, Found, T);
refs_in(T, Found) when is_function(T) -> {env, Env} = erlang:fun_info(T, env), refs_in(Env, Found);
refs_in(_, Found) -> Found.
tup(_, 0, F) -> F;
tup(T, I, F) -> tup(T, I - 1, refs_in(element(I, T), F)).

%% geng_rt:new_proc/2's dictionary entry, without the run queue.
new_proc() ->
    Gid = make_ref(),
    put({gp, Gid}, #{root => none, stack => [], wait => none, cancel => none,
                     done => none, killed => false, on_done => none, ctx => none}),
    erase({gp, Gid}),
    Gid.
new_proc_tagged() ->
    Gid = make_ref(),
    Tag = binary:copy(?ID_TAG),
    put({gp, Gid}, #{root => none, stack => [], wait => none, cancel => none,
                     done => none, killed => false, on_done => none, ctx => none,
                     id_tag => Tag}),
    erase({gp, Gid}),
    {geng_id, Gid, Tag}.

%% What 100,000 live Ids cost, each held in its entry and in a list, as an Id
%% Geng holds is: words on the heap and bytes off it.
mem() ->
    N = 100000,
    Run = fun(Make) ->
        Me = self(),
        P = spawn(fun() ->
            garbage_collect(),
            B0 = erlang:memory(binary),
            {memory, H0} = process_info(self(), memory),
            L = [Make() || _ <- lists:seq(1, N)],
            garbage_collect(),
            Me ! {words, erts_debug:flat_size({get(), L}) / N},
            {memory, H1} = process_info(self(), memory),
            B1 = erlang:memory(binary),
            Me ! {self(), (H1 - H0) / N, (B1 - B0) / N, length(L)}
        end),
        receive {words, W} -> io:format("    ~.1f words~n", [W]) end,
        receive {P, H, B, _} -> {H, B} end
    end,
    Plain = fun() ->
        Gid = make_ref(),
        put({gp, Gid}, #{root => none, stack => [], wait => none, cancel => none,
                         done => none, killed => false, on_done => none, ctx => none}),
        Gid
    end,
    Tagged = fun() ->
        Gid = make_ref(),
        Tag = binary:copy(?ID_TAG),
        put({gp, Gid}, #{root => none, stack => [], wait => none, cancel => none,
                         done => none, killed => false, on_done => none, ctx => none,
                         id_tag => Tag}),
        {geng_id, Gid, Tag}
    end,
    {Hp, Bp} = Run(Plain),
    {Ht, Bt} = Run(Tagged),
    io:format("  a live Id: ~.1f B of heap and ~.1f off it; tagged ~.1f B of heap and ~.1f off it~n",
              [Hp, Bp, Ht, Bt]).

%% The pass's question for one bracketed reader it did not reach: does its tag
%% have a reference that is not on this heap? `process_info(_, binary)` gives
%% each reference's binary by address, not by content, so a helper that holds
%% nothing else is sent the tag to learn its address and count, and this
%% heap's references to that address are counted. K other tagged Ids on the
%% heap, which the heap's list grows with.
probe(K) ->
    Me = self(),
    P = spawn(fun() ->
        _Others = [binary:copy(?ID_TAG) || _ <- lists:seq(1, K)],
        Tags = [binary:copy(?ID_TAG) || _ <- lists:seq(1, 100)],
        Tab = ets:new(t, [set, public]),
        [ets:insert(Tab, {I, T}) || {I, T} <- lists:zip(lists:seq(1, 50), lists:sublist(Tags, 50))],
        H = spawn(fun helper/0),
        %% Each reader's tag's address and count from the helper, then this
        %% heap's references to those addresses only.
        {Tr, Asked} = timer:tc(fun() -> [address(H, Tag) || Tag <- Tags] end),
        {Tl, {binary, Here}} = timer:tc(fun() -> process_info(self(), binary) end),
        {Tc, Verdicts} = timer:tc(fun() ->
            Want = maps:from_list([{A, 0} || {A, _} <- Asked]),
            Counts = lists:foldl(fun({A, 66, _}, M) when is_map_key(A, M) -> M#{A := map_get(A, M) + 1};
                                    (_, M) -> M end, Want, Here),
            [Refc > 1 + map_get(A, Counts) || {A, Refc} <- Asked]
        end),
        Me ! {self(), Tl, Tc, Tr, length([V || V <- Verdicts, V]), length(_Others)}
    end),
    receive
        {P, Tl, Tc, Tr, Esc, _} ->
            io:format("  ~B other Ids on the heap: the heap's list ~B us and its counts ~B us once a pass, and ~.2f us a reader; ~B of 100 escaped, 50 in a table~n",
                      [K, Tl, Tc, Tr / 100, Esc])
    end.

helper() ->
    receive
        {ask, From, Tag} ->
            {binary, Bins} = process_info(self(), binary),
            From ! {answer, [B || {_, 66, _} = B <- Bins]},
            _ = byte_size(Tag),
            helper_clear()
    end.
%% Drop the tag before the next question, so the helper holds only that one.
helper_clear() ->
    garbage_collect(),
    helper().

address(H, Tag) ->
    H ! {ask, self(), Tag},
    receive {answer, [{A, 66, Refc}]} -> {A, Refc} end.

%% That the count sees each holder on this node.
holders() ->
    Me = self(),
    spawn(fun() ->
        Tag = binary:copy(?ID_TAG),
        garbage_collect(),
        C = fun() -> [R || {_, 66, R} <- element(2, process_info(self(), binary))] end,
        Alone = C(),
        Tab = ets:new(t, [set, public]),
        ets:insert(Tab, {1, Tag}),
        InTable = C(),
        ets:delete(Tab),
        Other = spawn(fun() -> receive stop -> ok end end),
        Other ! {held, Tag},
        InQueue = C(),
        Other ! stop,
        timer:sleep(10),
        garbage_collect(),
        After = C(),
        _ = byte_size(Tag),
        Me ! {Alone, InTable, InQueue, After}
    end),
    receive {A, T, Q, F} ->
        io:format("  the tag's count alone ~w, in a table ~w, in another process's queue ~w, that process gone ~w~n", [A, T, Q, F])
    end.
