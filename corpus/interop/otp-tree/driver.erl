-module(driver).
-export([main/0]).

%% Starts the build as the OTP application it is (D433), whose tree the
%% manifest names (D436), and prints what each part of the tree does.
main() ->
    register(observer, self()),
    ok = logger:remove_handler(default),
    {ok, _} = application:ensure_all_started(lib),
    [Top] = [P || {supervisor, P, supervisor, _} <- supervisor:which_children(top(lib))],
    io:format("the tree's children: ~0p~n", [lists:sort([Id || {Id, _, _, _} <- supervisor:which_children(Top)])]),
    io:format("notes: ~0p~n", [notes()]),
    Children = supervisor:which_children(Top),
    io:format("labels: ~0p~n", [lists:sort([proc_lib:get_label(P) || {_, P, _, _} <- Children])]),
    io:format("geng:name and geng:module: ~0p, ~0p, ~0p~n",
              [geng:name('app@Store'), geng:name('github_dcom@geng_hlanguage@beam@Beam@Supervisor'), geng:module("Tree")]),

    io:format("store: add 5 ~0p, get ~0p~n", [gen_server:call(store, {add, 5}), gen_server:call(store, get)]),
    ok = gen_server:cast(store, bump),
    io:format("after a cast of bump: get ~0p~n", [gen_server:call(store, get)]),
    io:format("an update of the store: ~0tp~n", [update(store, geng_server)]),
    io:format("and after it: get ~0p~n", [gen_server:call(store, get)]),
    First = whereis(store),
    io:format("store's min_heap_size (D448): ~0p~n", [process_info(First, min_heap_size)]),
    io:format("a bad request: ~s~n", [crash(catch gen_server:call(store, {subtract, 1}))]),
    Second = restarted(store, First),
    io:format("restarted by its supervisor: ~s, get ~0p~n", [atom_to_list(Second =/= none), gen_server:call(store, get)]),
    io:format("and after the restart: ~0p~n", [process_info(whereis(store), min_heap_size)]),

    io:format("addJob j1: ~0p~n", [shape(run('app@Tree':addJob(<<"j1">>)))]),
    io:format("addJob j1 again: ~0p~n", [run('app@Tree':addJob(<<"j1">>))]),
    io:format("notes: ~0p~n", [notes()]),
    io:format("jobs' children: ~0p~n", [[Id || {Id, _, _, _} <- supervisor:which_children(jobs)]]),
    io:format("removeJob j1: ~0p, jobs' children: ~0p~n", [run('app@Tree':removeJob(<<"j1">>)), supervisor:which_children(jobs)]),

    Names = [store, jobs],
    ok = application:stop(lib),
    io:format("after stopping the application: ~0p~n", [[{N, whereis(N)} || N <- Names]]),
    erlang:halt(0).

top(App) ->
    {_, Pid} = lists:keyfind(App, 1, [{A, application_master:get_child(M)} || {A, M} <- masters()]),
    element(1, Pid).

masters() ->
    [{A, M} || {A, _, _} <- application:which_applications(), M <- [application_controller:get_master(A)], is_pid(M)].

run(Task) -> geng_rt:run(Task).

shape({ok, {pid, P}}) when is_pid(P) -> {ok, pid};
shape(Other) -> Other.

notes() ->
    timer:sleep(50),
    notes([]).
notes(Acc) ->
    receive {started, Name} -> notes([Name | Acc]) after 0 -> lists:sort(Acc) end.

crash({'EXIT', {{{geng_boundary, Where, _, _}, _}, _}}) -> ["a boundary crash at ", Where];
crash(Other) -> io_lib:format("~0p", [Other]).

restarted(Name, Old) -> restarted(Name, Old, 200).
restarted(_, _, 0) -> none;
restarted(Name, Old, N) ->
    case whereis(Name) of
        New when is_pid(New), New =/= Old -> New;
        _ -> timer:sleep(5), restarted(Name, Old, N - 1)
    end.

%% D457 · what an OTP `update` of a Geng process answers, the process
%% suspended as a relup suspends it; it goes on as it was.
update(Name, Module) ->
    ok = sys:suspend(Name),
    Answer = sys:change_code(Name, Module, "0.1.0", []),
    ok = sys:resume(Name),
    case Answer of
        {error, {error, {geng_upgrade, Why}}} -> {refused, Why};
        Other -> Other
    end.
