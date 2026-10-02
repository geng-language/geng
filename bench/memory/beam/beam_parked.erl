%% docs/m3-memory.md §MM15: where the BEAM keeps an abandoned reader, and what
%% a pass of the scheduler's own that found it would cost. `run.sh` builds
%% `Parked.geng` and runs each of these in a memory-capped erl.
%%
%%   split    every reader parked: erlang:memory, the root, the sources, the
%%            allocators' carriers and RSS, before and after a GC of the root
%%   trace    a prototype of the pass over a copy of the root's dictionary
%%   procs    100,000 processes waiting as a source waits: plain, hibernated
%%   refc     whether a refc binary's count says which heaps hold it
%%   closed   `Closed.geng`: 100,000 sources made and closed, none read
-module(beam_parked).
-export([split/0, trace/0, procs/1, refc/0, closed/0, wake/0]).

%% ---- the program, once every reader is parked --------------------------------

%% `Parked.geng` sleeps after its loop, so the root waits in its receive with
%% every reader parked. `split` leaves it so, since a suspended process does
%% not do the collection `garbage_collect` asks of it; `trace` suspends it,
%% since copying 58 MB of dictionary out of the running root did not finish in
%% five minutes, and out of the suspended one takes a few hundred ms.
parked() ->
    Base = erlang:system_info(process_count),
    Root = spawn(fun() -> geng_main:run([], undefined) end),
    wait(Base + 100000, -1),
    Root.

%% Polled every 500 ms: polling `process_count` every millisecond slowed the
%% program from 1.4 s to minutes.
wait(N, Last) ->
    receive after 500 -> ok end,
    C = erlang:system_info(process_count),
    case C >= N andalso C =:= Last of
        true -> ok;
        false -> wait(N, C)
    end.

%% ---- split -------------------------------------------------------------------

split() ->
    show("idle"),
    Root = parked(),
    show("parked"),
    {memory, RootRun} = erlang:process_info(Root, memory),
    Sources = [P || P <- erlang:processes(), is_source(P)],
    N = length(Sources),
    SrcMem = lists:sum([M || P <- Sources, {memory, M} <- [erlang:process_info(P, memory)]]),
    io:format("~p sources, process_info memory ~p B each; the root ~.1f MB, ~p B a reader~n",
              [N, SrcMem div N, RootRun / 1.0e6, RootRun div N]),
    io:format("a source: ~p~n",
              [erlang:process_info(hd(Sources), [memory, heap_size, total_heap_size, stack_size, message_queue_len])]),
    erlang:garbage_collect(Root),
    {memory, RootGc} = erlang:process_info(Root, memory),
    io:format("the root after a GC ~.1f MB, ~p B a reader~n", [RootGc / 1.0e6, RootGc div N]),
    show("after the GC"),
    halt(0).

show(What) ->
    Total = erlang:memory(total), Rss = rss(),
    {Blocks, Carriers} = alloc_sizes(),
    io:format("~s: erlang:memory ~.1f MB, processes ~.1f MB; allocators' blocks ~.1f MB in carriers of ~.1f MB; RSS ~.1f MB~n",
              [What, Total / 1.0e6, erlang:memory(processes) / 1.0e6, Blocks / 1.0e6, Carriers / 1.0e6, Rss / 1.0e6]).

is_source(P) ->
    erlang:process_info(P, current_function) =:= {current_function, {geng_rt, source_loop, 4}}.

alloc_sizes() ->
    lists:foldl(fun(A, Acc) ->
        case erlang:system_info({allocator_sizes, A}) of
            L when is_list(L) -> lists:foldl(fun instance/2, Acc, L);
            _ -> Acc
        end
    end, {0, 0}, erlang:system_info(alloc_util_allocators)).

instance({instance, _, Kinds}, Acc) ->
    lists:foldl(fun({K, Info}, {B, C}) when K =:= mbcs; K =:= sbcs; K =:= mbcs_pool ->
                        {B + blocks(Info), C + val(carriers_size, Info)};
                   (_, A) -> A
                end, Acc, Kinds);
instance(_, Acc) -> Acc.

blocks(Info) ->
    case lists:keyfind(blocks, 1, Info) of
        {blocks, Bs} -> lists:sum([val(size, I) || {_, I} <- Bs]);
        false -> val(blocks_size, Info)
    end.

val(K, Info) ->
    case lists:keyfind(K, 1, Info) of
        {K, V, _, _} -> V;
        {K, V} when is_integer(V) -> V;
        _ -> 0
    end.

rss() ->
    {ok, B} = file:read_file("/proc/self/status"),
    [L] = [L || L <- binary:split(B, <<"\n">>, [global]), binary:part(L, 0, min(6, byte_size(L))) =:= <<"VmRSS:">>],
    [_, Kb | _] = binary:split(L, [<<" ">>, <<"\t">>], [global, trim_all]),
    binary_to_integer(Kb) * 1024.

%% ---- trace -------------------------------------------------------------------

%% Mark the sources reachable from everything that is not a reader parked on a
%% source; what is left parked on an unmarked source is garbage. The prototype
%% finds a parked reader's source by the pid its cancel closure captured
%% (`next_parked`); a pass in the scheduler would record it when the reader
%% parks. It does not loop to a fixpoint, since the program marks no source.
trace() ->
    Root = parked(),
    erlang:suspend_process(Root),
    {Tcopy, {dictionary, D}} = timer:tc(fun() -> erlang:process_info(Root, dictionary) end),
    {messages, Ms} = erlang:process_info(Root, messages),
    W = erlang:system_info(wordsize),
    %% Flat, not `erts_debug:size/1`, which respects sharing and over this
    %% dictionary ran for minutes; `split`'s root after a GC is the shared size.
    io:format("dictionary: ~p entries, ~.1f MB flat, ~p B an entry with its key; copied out in ~.1f ms~n",
              [length(D), erts_debug:flat_size(D) * W / 1.0e6,
               erts_debug:flat_size(D) * W div length(D), Tcopy / 1000]),
    {Tc, {Parked, Roots}} = timer:tc(fun() -> classify(D) end),
    io:format("classify by the cancel closure: ~p parked on a source, ~p other entries, ~.1f ms~n",
              [map_size(Parked), length(Roots), Tc / 1000]),
    {Tm, {Marked, Words}} = timer:tc(fun() -> walk_all(Roots ++ Ms) end),
    io:format("mark from the rest: ~p words walked, ~p sources marked, ~.1f ms~n",
              [Words, map_size(Marked), Tm / 1000]),
    Garbage = [G || {G, Src} <- maps:to_list(Parked), not is_map_key(Src, Marked)],
    io:format("garbage readers: ~p~n", [length(Garbage)]),
    {Ta, {_, WordsAll}} = timer:tc(fun() -> walk_all([V || {_, V} <- D]) end),
    io:format("the worst case, every entry live: ~p words in ~.1f ms, ~.1f ns a word~n",
              [WordsAll, Ta / 1000, Ta * 1000 / WordsAll]),
    {Tt, _} = timer:tc(fun() -> erlang:term_to_binary([V || {_, V} <- D]) end),
    io:format("term_to_binary of every entry, C's own walk, for scale: ~.1f ms~n", [Tt / 1000]),
    L = lists:duplicate(1000, list_to_tuple(lists:seq(1, 10000))),
    io:format("sharing: 1,000 references to one 10,000-tuple are ~p words, ~p walked flat~n",
              [erts_debug:size(L), erts_debug:flat_size(L)]),
    halt(0).

classify(D) ->
    lists:foldl(fun
        ({{gp, G}, #{root := waiting, cancel := C} = P}, {Pk, Rs}) when is_function(C) ->
            case source_of(C) of
                none -> {Pk, [P | Rs]};
                Src -> {Pk#{G => Src}, Rs}
            end;
        ({_, V}, {Pk, Rs}) -> {Pk, [V | Rs]}
    end, {#{}, []}, D).

source_of(C) ->
    {name, N} = erlang:fun_info(C, name),
    case string:find(atom_to_list(N), "next_parked") of
        nomatch -> none;
        _ -> {env, Env} = erlang:fun_info(C, env), hd([P || P <- Env, is_pid(P)])
    end.

walk_all(Ts) -> lists:foldl(fun walk/2, {#{}, 0}, Ts).

walk({geng_source, Pid}, {M, N}) -> {M#{Pid => true}, N + 3};
walk(T, {M, N}) when is_tuple(T) -> walk_tuple(T, 1, tuple_size(T), {M, N + 1 + tuple_size(T)});
walk([H | T], {M, N}) -> walk(T, walk(H, {M, N + 2}));
walk(T, {M, N}) when is_map(T) -> maps:fold(fun(K, V, A) -> walk(V, walk(K, A)) end, {M, N + 2}, T);
walk(F, {M, N}) when is_function(F) ->
    case erlang:fun_info(F, type) of
        {type, local} -> {env, E} = erlang:fun_info(F, env), walk(E, {M, N + 4});
        _ -> {M, N + 1}
    end;
walk(_, {M, N}) -> {M, N + 1}.

walk_tuple(_, I, S, A) when I > S -> A;
walk_tuple(T, I, S, A) -> walk_tuple(T, I + 1, S, walk(element(I, T), A)).

%% ---- procs -------------------------------------------------------------------

procs(Kind) ->
    Me = self(),
    M0 = erlang:memory(processes),
    Ps = [spawn(fun() -> monitor(process, Me), loop(Kind) end) || _ <- lists:seq(1, 100000)],
    receive after 1000 -> ok end,
    M1 = erlang:memory(processes),
    {memory, One} = erlang:process_info(hd(Ps), memory),
    {total_heap_size, H} = erlang:process_info(hd(Ps), total_heap_size),
    io:format("~s: ~p B a process by erlang:memory, ~p by process_info, heap ~p words~n",
              [Kind, (M1 - M0) div 100000, One, H]),
    %% The escape test's two costs: asking each of them for its binaries, and
    %% the root listing its own.
    Qs = [spawn(fun() -> T = binary:copy(<<0:520>>), Me ! {tag, self(), T}, receive stop -> T end end)
          || _ <- lists:seq(1, 100000)],
    Tags = [receive {tag, Q, T} -> T end || Q <- Qs],
    {T1, _} = timer:tc(fun() -> [[R || {_, 65, R} <- element(2, erlang:process_info(Q, binary))] || Q <- Qs] end),
    {T2, Own} = timer:tc(fun() -> [x || {_, 65, _} <- element(2, erlang:process_info(self(), binary))] end),
    %% `Tags` is printed so that it is live until here: a bare `length(Tags)`
    %% whose result is dropped is compiled away, and the tags with it.
    io:format("process_info(P, binary) over ~p sources ~.1f ms; the root's own list, ~p of them, ~.1f ms~n",
              [length(Tags), T1 / 1000, length(Own), T2 / 1000]),
    halt(0).

loop(hibernate) -> erlang:hibernate(?MODULE, wake, []);
loop(plain) -> wake().

wake() -> receive stop -> ok end.

%% ---- refc --------------------------------------------------------------------

refc() ->
    B = binary:copy(<<0:1024>>),
    C = fun() -> [R || {_, 128, R} <- element(2, erlang:process_info(self(), binary)), R > 0] end,
    io:format("~-58s ~p~n", ["this heap only:", C()]),
    P = spawn(fun() -> receive go -> ok end end),
    P ! {hold, B},
    io:format("~-58s ~p~n", ["sent to a process that leaves it in its queue:", C()]),
    put(k, B), put(k2, {B, B}),
    io:format("~-58s ~p~n", ["stored twice more in this dictionary:", C()]),
    self() ! {mine, B},
    receive {mine, _} -> ok end, erlang:garbage_collect(),
    io:format("~-58s ~p~n", ["sent to itself, received, and a GC:", C()]),
    exit(P, kill), receive after 10 -> ok end, erlang:garbage_collect(),
    io:format("~-58s ~p~n", ["the other process killed:", C()]),
    halt(0).

%% ---- closed ------------------------------------------------------------------

closed() ->
    B = erlang:system_info(process_count),
    M = erlang:memory(total),
    _ = spawn(fun() -> geng_main:run([], undefined) end),
    wait(B + 100000, -1),
    io:format("100,000 sources made and closed: ~p processes left, erlang:memory +~.1f MB~n",
              [erlang:system_info(process_count) - B, (erlang:memory(total) - M) / 1.0e6]),
    halt(0).
