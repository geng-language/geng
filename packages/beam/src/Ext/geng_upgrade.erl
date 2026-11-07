%% An upgrade that keeps state (geng-lang m2-beam-toptier.md D452–D455, D458,
%% §TT28): what the appup `geng release` writes calls, and what `geng_server`,
%% `geng_statem` and `geng_supervisor` ask while their code is changed.
%%
%% The appup, in the order `release_handler` runs it:
%%
%%   prepare(Reloaded)   before anything is suspended: the modules the new
%%                       build reloads, and every Geng supervisor's children
%%                       as the old build started them
%%   (suspend the supervisors, servers and machines; load the new code)
%%   forget()            the values the application's modules kept (D412), so
%%                       that the new build computes its own (§TT25.2)
%%   (change the supervisors' code, then the servers' and the machines')
%%   (resume them)
%%   finish()            restart what could not be kept, and each worker whose
%%                       task the new build made again (D455); stop each
%%                       dynamic child that holds reloaded code; start a child
%%                       the new tree added and stop one it dropped
%%   (the old code is purged)
%%
%% Between `prepare` and `finish` the upgrade's facts are an ETS table named
%% for this module, owned by the process running the relup. A `code_change`
%% that finds no table is not in one of these upgrades, and refuses (D457).

-module(geng_upgrade).
-export([prepare/1, forget/0, finish/0, active/0]).
-export([tree/1, spec/2, state/5, outcome/3, restart/4]).

-define(T, ?MODULE).

%% ---------------------------------------------------------------------------
%% The appup's three steps

prepare(Reloaded) ->
    _ = case ets:whereis(?T) of
        undefined -> ok;
        _ -> ets:delete(?T)
    end,
    ?T = ets:new(?T, [named_table, public, bag]),
    true = ets:insert(?T, {reloaded, Reloaded}),
    [true = ets:insert(?T, {before, App, Sup, Kind, children(Sup)})
     || {App, Sup, Kind} <- supervisors()],
    ok.

%% Every value the application's modules kept, not only the reloaded modules':
%% a kept value of a module the upgrade leaves alone can hold one of a module it
%% reloads, as the tree `Tree.supervisor` keeps holds each server's spec.
forget() ->
    Modules = lists:append([Ms || {App, _, _} <- application:which_applications(),
                                  {ok, _} <- [application:get_env(App, geng_supervisor)],
                                  {ok, Ms} <- [application:get_key(App, modules)]]),
    Kept = [Key || {Key = {Module, _}, _} <- persistent_term:get(),
                   is_atom(Module), lists:member(Module, Modules)],
    _ = [persistent_term:erase(Key) || Key <- Kept],
    ok.

finish() ->
    Reloaded = reloaded(),
    Restarts = [{Sup, Id} || {restart, Sup, Id} <- ets:lookup(?T, restart)],
    Before = ets:lookup(?T, before),
    Changed = lists:append([tree_changes(App, Sup, Kind, Old, Reloaded) || {before, App, Sup, Kind, Old} <- Before]),
    _ = [notice(What, Id) || {What, _Sup, Id} <- Changed],
    _ = [begin _ = supervisor:terminate_child(Sup, Id), _ = supervisor:delete_child(Sup, Id) end
         || {stop, Sup, Id} <- Changed],
    _ = [begin _ = supervisor:terminate_child(Sup, Id), _ = supervisor:restart_child(Sup, Id) end
         || {Sup, Id} <- lists:usort(Restarts ++ [{S, I} || {restart, S, I} <- Changed])],
    _ = [supervisor:restart_child(Sup, Id) || {start, Sup, Id} <- Changed],
    true = ets:delete(?T),
    ok.

active() ->
    ets:whereis(?T) =/= undefined.

reloaded() ->
    case ets:lookup(?T, reloaded) of
        [{reloaded, Modules}] -> Modules;
        [] -> []
    end.

%% ---------------------------------------------------------------------------
%% What changed in a tree: each child the old build started, against the new
%% build's tree for the same supervisor.

tree_changes(App, Sup, {tree, Path}, Old, Reloaded) ->
    New = case subtree(App, Path) of
        {ok, Tree} -> [{child_id(C), start(C)} || C <- tree_children(Tree)];
        none -> []
    end,
    NewIds = [Id || {Id, _} <- New],
    OldIds = [Id || {Id, _, _} <- Old],
    Dropped = [{stop, Sup, Id} || Id <- OldIds, not lists:member(Id, NewIds)],
    Added = [{start, Sup, Id} || Id <- NewIds, not lists:member(Id, OldIds)],
    %% A worker whose task the new build made again: its task's term holds a
    %% function of a reloaded module, since a function's term names the
    %% version of its module that made it.
    Workers = [{restart, Sup, Id}
               || {Id, {startWorker, Task}, _} <- Old,
                  case lists:keyfind(Id, 1, New) of
                      {Id, {startWorker, Task2}} -> Task2 =/= Task orelse touches(Task, Reloaded);
                      _ -> false
                  end],
    Dropped ++ Added ++ Workers;
tree_changes(_App, Sup, dynamic, Old, Reloaded) ->
    [{stop, Sup, Id} || {Id, Start, _} <- Old, touches(Start, Reloaded)].

%% ---------------------------------------------------------------------------
%% Every Geng supervisor in the node: each Geng application's tree, and every
%% tree and dynamic supervisor under it, with the path of ids that finds its
%% tree in the application's root.

supervisors() ->
    lists:append([below(App, Top, []) || {App, Top} <- trees()]).

trees() ->
    [{App, Tree}
     || {App, _, _} <- application:which_applications(),
        {ok, _} <- [application:get_env(App, geng_supervisor)],
        {ok, Top} <- [application:get_supervisor(App)],
        {supervisor, Tree, supervisor, _} <- [lists:keyfind(supervisor, 1, supervisor:which_children(Top))],
        is_pid(Tree)].

below(App, Sup, Path) ->
    Children = supervisor:which_children(Sup),
    [{App, Sup, {tree, Path}}
     | lists:append(
         [case supervisor:get_childspec(Sup, Id) of
              {ok, #{start := {geng_supervisor, start_link, _}}} -> below(App, Pid, Path ++ [Id]);
              {ok, #{start := {geng_supervisor, start_dynamic, _}}} -> [{App, Pid, dynamic}];
              _ -> []
          end
          || {Id, Pid, supervisor, _} <- Children, is_pid(Pid)])].

%% A supervisor's children as the old build started them: id, what starts it,
%% and its process.
children(Sup) ->
    [{Id, what(supervisor:get_childspec(Sup, Id)), Pid} || {Id, Pid, _, _} <- supervisor:which_children(Sup)].

what({ok, #{start := {geng_server, start_spec, [_, Spec]}}}) -> {startServer, Spec};
what({ok, #{start := {geng_statem, start_spec, [_, Spec]}}}) -> {startStateMachine, Spec};
what({ok, #{start := {geng_worker, start_task, [_, Task | _]}}}) -> {startWorker, Task};
what({ok, #{start := {geng_supervisor, start_link, [_, Tree | _]}}}) -> {startTree, Tree};
what({ok, #{start := {geng_supervisor, start_dynamic, _}}}) -> startDynamic;
what(_) -> other.

%% ---------------------------------------------------------------------------
%% The new build's tree (`Beam.Supervisor`'s D443 flat tuples): the root the
%% application's environment names, and a subtree by the ids on the path to it.

tree(Path) ->
    {ok, App} = application:get_application(),
    subtree(App, Path).

subtree(App, Path) ->
    case application:get_env(App, geng_supervisor) of
        {ok, {Module, _Starter}} -> walk(Module:supervisor(), Path);
        undefined -> none
    end.

walk(Tree, []) ->
    {ok, Tree};
walk(Tree, [Id | Rest]) ->
    case [T || C <- tree_children(Tree), child_id(C) =:= Id, {startTree, T} <- [start(C)]] of
        [Sub | _] -> walk(Sub, Rest);
        [] -> none
    end.

tree_children({supervisor, Children, _Intensity, _Period, _Strategy}) ->
    erlang:tuple_to_list(Children).

child_id({child, Id, _Registry, _Restart, _Shutdown, _Start}) -> erlang:binary_to_atom(Id, utf8).

start({child, _Id, _Registry, _Restart, _Shutdown, Start}) -> Start.

%% A child's id as a process knows it: the atom, or in a registry the string
%% (Dgmk2).
named({child, Text, _, _, _, _} = C, Id) -> Id =:= Text orelse child_id(C) =:= Id.

%% A server's or a machine's spec in the new build, by its id: `Kind` is
%% `startServer` or `startStateMachine`. Ids are registered names, so one is
%% enough to find it anywhere in the tree.
spec(Kind, Id) ->
    case tree([]) of
        {ok, Root} -> find(Kind, Id, [Root]);
        none -> none
    end.

find(_, _, []) ->
    none;
find(Kind, Id, [Tree | Trees]) ->
    Children = tree_children(Tree),
    case [Spec || C <- Children, named(C, Id), {K, Spec} <- [start(C)], K =:= Kind] of
        [Spec | _] -> {ok, Spec};
        [] -> find(Kind, Id, [T || C <- Children, {startTree, T} <- [start(C)]] ++ Trees)
    end.

%% ---------------------------------------------------------------------------
%% A state across the upgrade (D458)

%% `Keep` is the new spec's `Migrate state`, `Migration` its `withMigration`,
%% each a Geng function of two arguments, curried (C3). A check that fails
%% raises `geng_boundary`, and so does a migration's reading of `old`; any
%% error at all is taken as the state not being kept, so that it restarts one
%% server rather than failing the relup, which would restart the node.
%%
%% A function or a task in the state is kept when none of its code is
%% reloaded, which the check asks of `geng_reloaded` (`geng_in:fun_kept/2`).
state(Keep, Migration, Place, State, Parent) ->
    put(geng_reloaded, reloaded()),
    try
        read(Keep, Migration, Place, State, Parent)
    after
        erase(geng_reloaded)
    end.

read(Keep, Migration, Place, State, Parent) ->
    try (Keep(Place))(State) of
        Kept -> {kept, Kept}
    catch
        error:Why ->
            case Migration of
                {just, Make} ->
                    try geng_rt:run((Make(Place))(State), Parent) of
                        {ok, Made} -> {migrated, Made}
                    catch
                        Class:Reason -> {restart, {Class, Reason}}
                    end;
                nothing ->
                    {restart, Why}
            end
    end.

outcome(Kind, Id, Outcome) ->
    logger:notice(#{geng_upgrade => Kind, id => Id, state => Outcome},
                  #{domain => [geng], report_cb => fun report/1}).

%% Why is said without the state itself, which can be large and is the
%% program's: what the new type admits where the old state was not one, or the
%% migration's crash.
restart(Kind, Id, Sup, Why) ->
    true = ets:insert(?T, {restart, Sup, Id}),
    logger:notice(#{geng_upgrade => Kind, id => Id, state => restarted, why => why(Why)},
                  #{domain => [geng], report_cb => fun report/1}).

why({geng_boundary, _Where, _Given, Says}) -> ["the new type admits ", Says];
why({error, {geng_boundary, _, _, Says}}) -> ["the migration's type admits ", Says];
why({Class, Reason}) -> io_lib:format("the migration failed, ~0tp:~0tP", [Class, Reason, 8]);
why(Other) -> io_lib:format("~0tP", [Other, 8]).

%% What `finish` did to a tree's child, which no `code_change` saw: a worker
%% whose task changed, a child the new tree added or dropped, a dynamic child
%% that held reloaded code.
notice(What, Id) ->
    logger:notice(#{geng_upgrade => child, id => Id, done => What},
                  #{domain => [geng], report_cb => fun report/1}).

report(#{geng_upgrade := child, id := Id, done := What}) ->
    {"the child ~s after the upgrade: ~s", [Id, done(What)]};
report(#{geng_upgrade := Kind, id := Id, state := State} = R) ->
    Why = case R of
        #{why := W} -> [": ", W];
        _ -> ""
    end,
    {"the ~s ~s's state after the upgrade: ~s~s", [kind(Kind), Id, State, Why]}.

kind(state_machine) -> "state machine";
kind(Kind) -> atom_to_list(Kind).

done(restart) -> "restarted, its code changed";
done(start) -> "started, the new tree adds it";
done(stop) -> "stopped, the new tree drops it or it held reloaded code".

touches(Term, Modules) ->
    geng_in:touches(Term, Modules).
