-module(driver).
-export([main/0]).

%% Starts the build as its application, a registry and the dynamic
%% supervisor whose children it names (Dgmk2), and drives them from here.
main() ->
    ok = logger:remove_handler(default),
    {ok, _} = application:ensure_all_started(lib),
    T = 'app@Tree',
    Names = [<<"geng_registry_board_", (integer_to_binary(N))/binary>> || N <- lists:seq(1, 50)],
    Opened = [run(T:open(N)) || N <- Names],
    io:format("fifty opened: ~0p~n", [lists:all(fun({ok, {pid, P}}) -> is_pid(P); (_) -> false end, Opened)]),
    show("bump the first, twice", fun() -> [run(T:bump(hd(Names))), run(T:bump(hd(Names)))] end),
    io:format("count: ~0p~n", [run(T:count())]),
    io:format("not one of the names is an atom: ~0p~n", [lists:all(fun not_an_atom/1, Names)]),
    io:format("the pool's child ids are the names, as strings: ~0p~n", [lists:sort([Id || {Id, _, _, _} <- supervisor:which_children(pool)]) =:= lists:sort(Names)]),

    First = hd(Names),
    Via = {via, geng_registry, {counters, First}},
    {ok, {pid, Pid}} = hd(Opened),
    io:format("Erlang finds it by via: ~0p~n", [geng_registry:whereis_name({counters, First}) =:= Pid]),
    show("the same name again", fun() -> run(T:open(First)) end),

    %% A crash: the supervisor starts it again under the same name.
    exit(Pid, kill),
    Second = restarted(Via, Pid),
    io:format("restarted under its name: ~0p~n", [is_pid(Second) andalso Second =/= Pid]),
    show("bump the restarted one", fun() -> run(T:bump(First)) end),

    show("stop the second by its string", fun() -> run(T:stop(lists:nth(2, Names))) end),
    show("found after it stopped", fun() -> run(T:found(<<"counters">>, lists:nth(2, Names))) end),
    io:format("count: ~0p~n", [run(T:count())]),

    show("a worker named", fun() -> shape(run(T:openWorker(<<"geng_registry_worker">>))) end),
    show("the worker found", fun() -> run(T:found(<<"counters">>, <<"geng_registry_worker">>)) end),
    show("the worker's name again", fun() -> run(T:openWorker(<<"geng_registry_worker">>)) end),
    show("a server under the worker's name", fun() -> run(T:open(<<"geng_registry_worker">>)) end),

    show("a name never registered", fun() -> run(T:found(<<"counters">>, <<"geng_registry_nobody">>)) end),
    show("a registry that is not there", fun() -> run(T:found(<<"geng_registry_no_such">>, First)) end),
    io:format("and it is still not an atom: ~0p~n", [not_an_atom(<<"geng_registry_no_such">>)]),

    %% A worker ends while the registry is suspended, so its row is still
    %% there: neither count nor whereis gives it (§SM8).
    Worker = geng_registry:whereis_name({counters, <<"geng_registry_worker">>}),
    ok = sys:suspend(counters),
    exit(Worker, kill),
    io:format("ended, before the registry hears: count ~0p, found ~0p~n",
              [run(T:count()), run(T:found(<<"counters">>, <<"geng_registry_worker">>))]),
    ok = sys:resume(counters),

    %% The registry restarts: every name is gone, and restForOne restarts the
    %% pool after it, empty.
    OldPool = whereis(pool),
    exit(whereis(counters), kill),
    NewPool = restarted(pool, OldPool),
    io:format("the pool restarted after the registry: ~0p~n", [is_pid(NewPool)]),
    io:format("count: ~0p~n", [run(T:count())]),
    show("open the first again", fun() -> shape(run(T:open(First))) end),
    show("bump it, from 0", fun() -> run(T:bump(First)) end),
    ok = application:stop(lib),
    show("a registry after the application stopped", fun() -> run(T:found(<<"counters">>, First)) end),
    erlang:halt(0).

run(Task) -> geng_rt:run(Task).

not_an_atom(Name) ->
    try binary_to_existing_atom(Name, utf8) of _ -> false catch error:badarg -> true end.

shape({ok, {pid, P}}) when is_pid(P) -> {ok, pid};
shape(Other) -> Other.

show(Name, Call) ->
    try Call() of
        V -> io:format("~s: ~0tp~n", [Name, V])
    catch
        Class:Reason -> io:format("~s: ~p ~0P~n", [Name, Class, Reason, 8])
    end.

restarted(Name, Old) -> restarted(Name, Old, 200).
restarted(_, _, 0) -> none;
restarted(Name, Old, N) ->
    case where(Name) of
        New when is_pid(New), New =/= Old -> New;
        _ -> timer:sleep(5), restarted(Name, Old, N - 1)
    end.

where({via, M, Name}) -> M:whereis_name(Name);
where(Name) -> whereis(Name).
