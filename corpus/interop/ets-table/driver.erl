-module(driver).
-export([main/0]).

%% Starts the build as the OTP application it is, whose keeper server owns the
%% tables (D451), and runs Geng code against them from this process, which
%% owns none of them.
main() ->
    ok = logger:remove_handler(default),
    {ok, _} = application:ensure_all_started(lib),
    T = 'app@Tree',
    First = whereis(keeper),
    io:format("owner of hosts is the keeper: ~0p~n", [ets:info(hosts, owner) =:= First]),
    io:format("hosts: ~0p, read_concurrency ~0p~n", [ets:info(hosts, protection), ets:info(hosts, read_concurrency)]),
    io:format("Erlang reads a row: ~0tp~n", [ets:lookup(hosts, <<"a">>)]),
    show("host a", fun() -> run(T:host(<<"a">>)) end),
    show("host z", fun() -> run(T:host(<<"z">>)) end),
    show("host a asked for as a String", fun() -> run(T:hostAsString(<<"a">>)) end),
    show("the ports added up by foldl", fun() -> run(T:totalPorts()) end),
    show("a Protected table written by another process", fun() -> run(T:writeHost()) end),

    show("bump seeded, twice", fun() -> [run(T:bump(<<"seeded">>)), run(T:bump(<<"seeded">>))] end),
    show("claim k, twice", fun() -> [run(T:claim(<<"k">>)), run(T:claim(<<"k">>))] end),
    show("forget k", fun() -> run(T:forget(<<"k">>)) end),
    true = ets:insert(counts, {<<"bad">>, <<"7">>}),
    show("a value Erlang wrote as a binary", fun() -> run(T:value(<<"bad">>)) end),
    true = ets:insert(counts, {<<"wide">>, 1, 2}),
    show("a row Erlang wrote with three elements", fun() -> run(T:value(<<"wide">>)) end),
    true = ets:delete(counts, <<"wide">>),

    show("a Dict put and got back", fun() -> run(T:dictRoundTrip()) end),
    io:format("Erlang reads the Dict's row: ~0tp~n", [ets:lookup(dicts, 1)]),

    show("newNamed hosts again", fun() -> run(T:takeName(<<"hosts">>)) end),
    show("newNamed a 256-character name", fun() -> run(T:takeName(binary:copy(<<"n">>, 256))) end),
    show("named a name that was never an atom", fun() -> run(T:missing(<<"geng_table_never_an_atom">>)) end),
    io:format("and it is still not an atom: ~0p~n", [not_an_atom(<<"geng_table_never_an_atom">>)]),

    {ok, #{anonymous := Anonymous}} = run(T:tables()),
    io:format("an unnamed table as it leaves in a reply: ~0p~n", [shape(Anonymous)]),
    show("the Protected unnamed table, read", fun() -> run(T:readAnonymous(Anonymous)) end),
    show("the Private unnamed table, read", fun() -> run(T:readPrivate()) end),

    %% The keeper ends, and its tables with it; its restart makes them anew
    %% under the same names.
    exit(First, kill),
    Second = restarted(keeper, First),
    io:format("restarted: ~0p, hosts owned by the new keeper: ~0p~n", [Second =/= none, ets:info(hosts, owner) =:= Second]),
    show("the old keeper's table, read", fun() -> run(T:readAnonymous(Anonymous)) end),
    show("bump seeded, in the new table", fun() -> run(T:bump(<<"seeded">>)) end),
    ok = application:stop(lib),
    io:format("hosts after the application stopped: ~0p~n", [ets:info(hosts)]),
    erlang:halt(0).

run(Task) -> geng_rt:run(Task).

not_an_atom(Name) ->
    try binary_to_existing_atom(Name, utf8) of _ -> false catch error:badarg -> true end.

shape({table, Ref}) when is_reference(Ref) -> {table, reference};
shape(Other) -> Other.

show(Name, Call) ->
    try Call() of
        V -> io:format("~s: ~0tp~n", [Name, V])
    catch
        error:{geng_boundary, Where, Given, _} ->
            io:format("~s: a boundary crash at ~s, given ~0tp~n", [Name, Where, Given]);
        error:{geng_table, What} ->
            io:format("~s: ~s~n", [Name, What]);
        error:{geng_table, What, Row} ->
            io:format("~s: ~s, ~0tp~n", [Name, What, Row]);
        Class:Reason ->
            io:format("~s: ~p ~0P~n", [Name, Class, Reason, 8])
    end.

restarted(Name, Old) -> restarted(Name, Old, 200).
restarted(_, _, 0) -> none;
restarted(Name, Old, N) ->
    case whereis(Name) of
        New when is_pid(New), New =/= Old -> New;
        _ -> timer:sleep(5), restarted(Name, Old, N - 1)
    end.
