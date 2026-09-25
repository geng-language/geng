%% `Beam.Supervisor`'s externs and its supervisor (geng-lang m2-otp-app.md
%% D436, §OA10): a tree declared in Geng, as OTP child specifications.
%%
%% A `Supervisor` crosses as its D367 shape, `{supervisor, #{strategy,
%% intensity, period, children}}`, and each `Child` as `{child, #{id, start,
%% restart, shutdown}}`, whose `start` is what to run: a server's spec, a
%% state machine's, a worker's task, a tree, or `startDynamic`. The specs and
%% the task are Geng values handed through `erase/1` untouched, and only
%% `geng_server`, `geng_statem` and `geng_worker` look inside them.

-module(geng_supervisor).
-behaviour(supervisor).
-export([erase/1, start_link/1, start_link/2, start_dynamic/1, init/1]).
-export([start_child/4, terminate_child/4]).

%% A Geng value as a `Handle`, unchanged: a `Server.Spec` or a task a child
%% carries to the process that runs it.
erase(Value) -> Value.

start_link(Tree) ->
    supervisor:start_link(?MODULE, {tree, Tree}).

start_link(Id, Tree) ->
    supervisor:start_link(?MODULE, {tree, Id, Tree}).

start_dynamic(Name) ->
    supervisor:start_link({local, Name}, ?MODULE, {dynamic, Name}).

init({tree, Id, Tree}) ->
    %% D440 · what observer and `sys` call a nested tree: its id.
    proc_lib:set_label({geng_supervisor, Id}),
    init({tree, Tree});
%% A `Supervisor` and a `Child` are D443's flat tuples, their records' fields
%% in alphabetical order.
init({tree, {supervisor, Children, Intensity, Period, Strategy}}) ->
    {ok, {#{strategy => strategy(Strategy), intensity => Intensity, period => Period},
          [child(C) || C <- erlang:tuple_to_list(Children)]}};
init({dynamic, Name}) ->
    proc_lib:set_label({geng_supervisor, Name}),
    {ok, {#{strategy => one_for_one, intensity => 1, period => 5}, []}}.

strategy(oneForOne) -> one_for_one;
strategy(oneForAll) -> one_for_all;
strategy(restForOne) -> rest_for_one.

restart(permanent) -> permanent;
restart(transient) -> transient;
restart(temporary) -> temporary.

%% An id is a name: an atom, and a server's registered name.
child({child, Id, Restart, Shutdown, Start}) ->
    Name = erlang:binary_to_atom(Id, utf8),
    Common = #{id => Name, restart => restart(Restart)},
    case Start of
        {startServer, Spec} ->
            Common#{start => {geng_server, start_spec, [{local, Name}, Spec]},
                    shutdown => Shutdown, type => worker};
        {startStateMachine, Spec} ->
            Common#{start => {geng_statem, start_spec, [{local, Name}, Spec]},
                    shutdown => Shutdown, type => worker};
        {startWorker, Task} ->
            Common#{start => {geng_worker, start_task, [Name, Task]},
                    shutdown => Shutdown, type => worker};
        {startTree, Tree} ->
            Common#{start => {?MODULE, start_link, [Name, Tree]},
                    shutdown => infinity, type => supervisor};
        startDynamic ->
            Common#{start => {?MODULE, start_dynamic, [Name]},
                    shutdown => infinity, type => supervisor}
    end.

%% `startChild`. A supervisor call waits for the child's start, so it is made
%% in a process of its own rather than in the scheduler's (D375), linked so
%% that a crash in it is not lost, as `Beam.Client`'s call is.
start_child(Name, Child, Succeed, Fail) ->
    Waiting = erlang:spawn_link(fun() ->
        case supervisor_named(Name) of
            none ->
                Fail(noSupervisor);
            Sup ->
                case supervisor:start_child(Sup, child(Child)) of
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
                Child = erlang:binary_to_atom(Id, utf8),
                _ = supervisor:terminate_child(Sup, Child),
                _ = supervisor:delete_child(Sup, Child),
                ok
        end,
        Succeed(#{})
    end),
    fun() -> erlang:unlink(Waiting), erlang:exit(Waiting, kill), ok end.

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
