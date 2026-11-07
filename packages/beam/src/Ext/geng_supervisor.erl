%% `Beam.Supervisor`'s externs and its supervisor (geng-lang m2-otp-app.md
%% D436, §OA10): a tree declared in Geng, as OTP child specifications.
%%
%% A `Supervisor` crosses as its D367 shape, `{supervisor, #{strategy,
%% intensity, period, children}}`, and each `Child` as `{child, #{id, registry,
%% start, restart, shutdown}}`, whose `start` is what to run: a server's spec, a
%% state machine's, a worker's task, a tree, or `startDynamic`. The specs and
%% the task are Geng values handed through `erase/1` untouched, and only
%% `geng_server`, `geng_statem` and `geng_worker` look inside them.

-module(geng_supervisor).
-behaviour(supervisor).
-export([erase/1, start_link/1, start_link/2, start_link/3, start_dynamic/1, init/1]).
-export([start_child/4, terminate_child/4]).

%% A Geng value as a `Handle`, unchanged: a `Server.Spec` or a task a child
%% carries to the process that runs it.
erase(Value) -> Value.

start_link(Tree) ->
    supervisor:start_link(?MODULE, {tree, Tree}).

%% A nested tree, by the ids on the path to it from the application's root
%% (`none` under a dynamic supervisor, which no root names), the last its own.
start_link(Path, Tree) ->
    supervisor:start_link(?MODULE, {tree, Path, Tree}).

%% The same, named in a registry (Dgmk2).
start_link(Path, Tree, Via) ->
    supervisor:start_link(Via, ?MODULE, {tree, Path, Tree}).

start_dynamic(Name) ->
    supervisor:start_link({local, Name}, ?MODULE, {dynamic, Name}).

init({tree, Tree}) ->
    init({tree, [], Tree});
init({tree, Path, Tree}) ->
    %% D440 · what observer and `sys` call a nested tree: its id.
    _ = case Path of
        {dynamic, Id} -> proc_lib:set_label({geng_supervisor, Id});
        [_ | _] -> proc_lib:set_label({geng_supervisor, lists:last(Path)});
        [] -> ok
    end,
    tree(Path, current(Path, Tree));
init({dynamic, Name}) ->
    proc_lib:set_label({geng_supervisor, Name}),
    {ok, {#{strategy => one_for_one, intensity => 1, period => 5}, []}}.

%% D452 · During an upgrade that keeps state, `supervisor` asks `init` again
%% for its children with the arguments it was started with, which hold the old
%% build's tree; the new build's is found by the path from the application's
%% root instead, so that every child a restart starts is the new build's
%% (m2-beam-toptier.md §TT25.2, §TT28).
current(Path, Tree) when is_list(Path) ->
    case geng_upgrade:active() andalso geng_upgrade:tree(Path) of
        {ok, New} -> New;
        _ -> Tree
    end;
current(_, Tree) ->
    Tree.

%% A `Supervisor` and a `Child` are D443's flat tuples, their records' fields
%% in alphabetical order.
tree(Path, {supervisor, Children, Intensity, Period, Strategy}) ->
    {ok, {#{strategy => strategy(Strategy), intensity => Intensity, period => Period},
          [child(Path, C) || C <- erlang:tuple_to_list(Children)]}}.
strategy(oneForOne) -> one_for_one;
strategy(oneForAll) -> one_for_all;
strategy(restForOne) -> rest_for_one.

restart(permanent) -> permanent;
restart(transient) -> transient;
restart(temporary) -> temporary.

%% An id is a name: an atom, and a server's registered name. `Path` is the
%% tree's own, which a nested tree extends. A child in a registry (Dgmk2) is
%% named by its id in that registry instead, `{via, geng_registry, ...}`, and
%% under a dynamic supervisor its id stays the string it is, so that a child
%% made up as the program goes costs no atom.
child(Path, {child, Id, Registry, Restart, Shutdown, Start}) ->
    {ChildId, Name} = names(Path, Id, Registry),
    Common = #{id => ChildId, restart => restart(Restart)},
    case Start of
        {startServer, Spec} ->
            Common#{start => {geng_server, start_spec, [Name, Spec]},
                    shutdown => Shutdown, type => worker};
        {startStateMachine, Spec} ->
            Common#{start => {geng_statem, start_spec, [Name, Spec]},
                    shutdown => Shutdown, type => worker};
        {startWorker, Task} ->
            Common#{start => {geng_worker, start_task, [label(Name), Task] ++ via(Name)},
                    shutdown => Shutdown, type => worker};
        {startTree, Tree} ->
            Common#{start => {?MODULE, start_link, [below(Path, ChildId), Tree] ++ via(Name)},
                    shutdown => infinity, type => supervisor};
        startDynamic ->
            %% Always its atom: `startChild` finds it by that name.
            {Atom, _} = names(Path, Id, nothing),
            Common#{id => Atom, start => {?MODULE, start_dynamic, [Atom]},
                    shutdown => infinity, type => supervisor};
        startRegistry ->
            Common#{start => {geng_registry, start_link, [label(Name)]},
                    shutdown => Shutdown, type => worker}
    end.

names(_Path, Id, nothing) ->
    Atom = erlang:binary_to_atom(Id, utf8),
    {Atom, {local, Atom}};
names(Path, Id, {just, Registry}) ->
    Via = {via, geng_registry, {erlang:binary_to_atom(Registry, utf8), Id}},
    case Path of
        {dynamic, _} -> {Id, Via};
        _ -> {erlang:binary_to_atom(Id, utf8), Via}
    end.

%% What observer and `sys` call it (D440): its id.
label({local, Atom}) -> Atom;
label({via, geng_registry, {_, Id}}) -> Id.

via({via, _, _} = Name) -> [Name];
via(_) -> [].

%% `startChild`. A supervisor call waits for the child's start, so it is made
%% in a process of its own rather than in the scheduler's (D375), linked so
%% that a crash in it is not lost, as `Beam.Client`'s call is.
start_child(Name, Child, Succeed, Fail) ->
    Waiting = erlang:spawn_link(fun() ->
        case supervisor_named(Name) of
            none ->
                Fail(noSupervisor);
            Sup ->
                case supervisor:start_child(Sup, child({dynamic, Name}, Child)) of
                    {ok, Pid} when is_pid(Pid) -> Succeed({pid, Pid});
                    {ok, Pid, _} when is_pid(Pid) -> Succeed({pid, Pid});
                    {error, {already_started, _}} -> Fail(alreadyStarted);
                    {error, already_present} -> Fail(alreadyStarted);
                    Other -> Fail({startFailed, text(Other)})
                end
        end
    end),
    fun() -> erlang:unlink(Waiting), erlang:exit(Waiting, kill), ok end.

%% `terminateChild`: stopped, then removed, so that the id can be used again.
terminate_child(Name, Id, Succeed, _Fail) ->
    Waiting = erlang:spawn_link(fun() ->
        case supervisor_named(Name) of
            none ->
                ok;
            Sup ->
                %% A child in a registry has its string for an id; any
                %% other, the atom, which is looked up, never made.
                Child = case supervisor:get_childspec(Sup, Id) of
                    {ok, _} -> Id;
                    {error, _} ->
                        try erlang:binary_to_existing_atom(Id, utf8)
                        catch error:badarg -> Id
                        end
                end,
                _ = supervisor:terminate_child(Sup, Child),
                _ = supervisor:delete_child(Sup, Child),
                ok
        end,
        Succeed(#{})
    end),
    fun() -> erlang:unlink(Waiting), erlang:exit(Waiting, kill), ok end.

below(Path, Name) when is_list(Path) -> Path ++ [Name];
below(_, Name) -> {dynamic, Name}.

supervisor_named(Name) ->
    try erlang:binary_to_existing_atom(Name, utf8) of
        Atom ->
            case erlang:whereis(Atom) of
                Pid when is_pid(Pid) -> Pid;
                _ -> none
            end
    catch
        error:badarg -> none
    end.

text(Term) ->
    unicode:characters_to_binary(io_lib:format("~0tp", [Term])).
