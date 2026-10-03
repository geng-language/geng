%% docs/m3-memory.md §MM17: a source whose only holder besides its tree is on
%% another node. Node b runs `relay/0`, which keeps every `emit` function it is
%% handed and calls each every 20 ms. Node a runs `a([BNode, Mode])`: a tree
%% makes a source, hands its handle's `emit` to b (and, when `Mode` is `local`,
%% to a process on a as well), spawns a reader that sends each event to a
%% collector and drops it, waits 300 ms, makes 300 sources so the pass runs,
%% and waits 300 ms more. It prints how many events arrived in each window.
%% `remote_reader/0` on b and `a_reader([BNode])` on a are Example B: b reads a
%% source of a's while a's tree drops it, makes 300 sources and ends three
%% seconds later, and a prints what b's read got.
%%
%% Both nodes must load the same `geng_rt`, since b calls a function of it:
%%
%%   erl -sname b -noshell -pa . -pa RT -eval 'beam_remote:relay().' &
%%   erl -sname a -noshell -pa . -pa RT -eval "beam_remote:a(['b@HOST', remote])."
-module(beam_remote).
-export([relay/0, a/1, remote_reader/0, a_reader/1]).

%% Node b: keeps whatever emit functions it is handed and calls each every 20 ms.
relay() ->
    register(relay, self()),
    relay_loop([], 0).
relay_loop(Emits, N) ->
    receive
        {subscribe, Emit} -> relay_loop([Emit | Emits], N)
    after 20 ->
        [Emit(N) || Emit <- Emits],
        relay_loop(Emits, N + 1)
    end.

then(T1, T2) -> geng_rt:task_and_then(fun(_) -> T2 end, T1).
do(F) -> geng_rt:binding(fun(A) -> F(), A(geng_rt:task_succeed(#{})), none end).

%% A reader that hands every event to Collector, forever.
reader(S, Collector) ->
    geng_rt:task_and_then(fun([V]) -> then(do(fun() -> Collector ! {got, V} end), reader(S, Collector));
                             ([]) -> geng_rt:task_succeed(#{}) end,
                          geng_rt:source_next(S)).

churn(0) -> geng_rt:task_succeed(#{});
churn(N) -> then(geng_rt:source_new(), churn(N - 1)).

sleep(Ms) -> geng_rt:binding(fun(A) -> spawn(fun() -> timer:sleep(Ms), A(geng_rt:task_succeed(#{})) end), none end).

%% Node a. Local: the emit function is held by a process on this node too.
a([B, Mode]) ->
    Self = self(),
    Collector = spawn(fun() -> collect(Self, []) end),
    Tree = geng_rt:task_and_then(fun(S) ->
        then(do(fun() ->
                 #{emit := Emit} = geng_rt:source_handle(S),
                 case Mode of
                     local -> Keeper = spawn(fun() -> receive never -> Emit after infinity -> ok end end), Keeper;
                     remote -> ok
                 end,
                 {relay, B} ! {subscribe, Emit}
             end),
        then(geng_rt:task_spawn(reader(S, Collector)),
        then(sleep(300),
        then(do(fun() -> Collector ! mark end),
        then(churn(300),
             sleep(300))))))
    end, geng_rt:source_new()),
    {ok, _} = geng_rt:run(Tree),
    Collector ! report,
    receive {report, Before, After} -> io:format("~p: events in the 300 ms before the pass ~p, after it ~p~n", [Mode, Before, After]) end,
    halt().

collect(Parent, Got) ->
    receive
        {got, V} -> collect(Parent, [V | Got]);
        mark -> collect2(Parent, length(Got), 0)
    end.
collect2(Parent, Before, After) ->
    receive
        {got, _} -> collect2(Parent, Before, After + 1);
        report -> Parent ! {report, Before, After}
    end.

%% Example B: node b reads a source of node a's, parked there, while node a's
%% tree drops it and makes 300 sources. Answers what b's read got, or
%% `waiting` after five seconds, two after node a's root ends.
remote_reader() ->
    register(reader, self()),
    receive {read, S, Tree, From} ->
        Me = self(),
        spawn(fun() -> Me ! {got, geng_rt:run(geng_rt:source_next(S))} end),
        Tree ! parked,
        receive {got, R} -> From ! {read, R} after 5000 -> From ! {read, waiting} end
    end.

a_reader([B]) ->
    Self = self(),
    Tree = geng_rt:task_and_then(fun(S) ->
        then(do(fun() -> {reader, B} ! {read, S, self(), Self}, receive parked -> ok end end),
        then(sleep(100),
             churn(300)))
    end, geng_rt:source_new()),
    spawn(fun() -> {ok, _} = geng_rt:run(then(Tree, sleep(3000))) end),
    receive {read, R} -> io:format("the reader on b got ~p~n", [R]) end,
    halt().
