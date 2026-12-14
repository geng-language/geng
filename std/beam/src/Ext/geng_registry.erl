%% `Beam.Registry`: processes named by string (geng-lang m2-beam-toptier.md
%% Dgmk2, §TT49), for a program with a process per user, per board or per
%% document, whose names are made up as it goes and so cannot be atoms.
%%
%% A registry is a server, registered locally under its own name (an atom,
%% and a fixed one), that owns a `protected` ETS table of the same name whose
%% rows are `{Key, Pid, Monitor}`. Only the server writes: it adds a row when a
%% process registers, and takes it out when that process ends, which it learns
%% from its monitor. Anyone reads the table directly, without a call.
%%
%% It is OTP's `{via, geng_registry, {Registry, Key}}`, so a `gen_server`, a
%% `gen_statem` or a `supervisor` started with that name is registered before
%% its `init` runs, and a second with the same key is `already_started`. A
%% supervisor that restarts such a child starts it under the same name, so the
%% new process takes the name the old one left.

-module(geng_registry).
-behaviour(gen_server).
-export([start_link/1, register_name/2, unregister_name/1, whereis_name/1, send/2]).
-export([enrol/2]).
-export([whereis/4, count/3]).
-export([init/1, handle_call/3, handle_cast/2, handle_info/2]).

-geng_direct([{whereis, 4}, {count, 3}]).

start_link(Name) ->
    gen_server:start_link({local, Name}, ?MODULE, Name, []).

%% ---------------------------------------------------------------------------
%% The `via` callbacks. `Key` is a Geng `String`, a binary.

register_name({Registry, Key}, Pid) ->
    try gen_server:call(Registry, {register, Key, Pid}, infinity)
    catch exit:{noproc, _} -> no
    end.

unregister_name({Registry, Key}) ->
    try gen_server:call(Registry, {unregister, Key}, infinity)
    catch exit:{noproc, _} -> ok
    end,
    ok.

whereis_name({Registry, Key}) ->
    try ets:lookup(Registry, Key) of
        [{_, Pid, _}] ->
            %% A process that has ended but whose `'DOWN'` the registry has
            %% not handled yet is not there.
            case erlang:is_process_alive(Pid) of
                true -> Pid;
                false -> undefined
            end;
        [] ->
            undefined
    catch
        error:badarg -> undefined
    end.

send({Registry, Key} = Name, Message) ->
    case whereis_name(Name) of
        undefined -> erlang:exit({badarg, {{Registry, Key}, Message}});
        Pid -> Pid ! Message, Pid
    end.

%% A child OTP has no `via` start for (a worker, a nested tree): registered
%% once it has started, by the supervisor's process that started it. A name
%% that is taken stops the new process, so that a key is never two processes.
enrol({via, ?MODULE, Name}, {ok, Pid}) when is_pid(Pid) ->
    case register_name(Name, Pid) of
        yes ->
            {ok, Pid};
        no ->
            erlang:unlink(Pid),
            erlang:exit(Pid, kill),
            {error, {already_started, whereis_name(Name)}}
    end;
enrol(_, Other) ->
    Other.

%% ---------------------------------------------------------------------------
%% `Beam.Registry`'s externs. A registry's name is looked up, never made an
%% atom, so asking a registry that is not there grows nothing.

whereis(Registry, Key, Succeed, _Fail) ->
    Succeed(case existing(Registry) of
        {ok, Atom} ->
            case whereis_name({Atom, Key}) of
                undefined -> nothing;
                Pid -> {just, {pid, Pid}}
            end;
        error ->
            nothing
    end),
    none.

count(Registry, Succeed, _Fail) ->
    Succeed(case existing(Registry) of
        {ok, Atom} ->
            %% Not the table's size: a process that has ended keeps its row
            %% until the registry handles its `'DOWN'`, and like `whereis`,
            %% `count` does not see it (m4-simulation.md §SM8).
            %% One `select` rather than `foldl`, which fixes the table and
            %% which Concuerror does not support; it is faster too.
            try ets:select(Atom, [{{'_', '$1', '_'}, [], ['$1']}]) of
                Pids -> length([Pid || Pid <- Pids, erlang:is_process_alive(Pid)])
            catch error:badarg -> 0
            end;
        error ->
            0
    end),
    none.

existing(Name) ->
    try {ok, erlang:binary_to_existing_atom(Name, utf8)}
    catch error:badarg -> error
    end.

%% ---------------------------------------------------------------------------
%% The server.

init(Name) ->
    proc_lib:set_label({geng_registry, Name}),
    Name = ets:new(Name, [named_table, protected, set, {read_concurrency, true}]),
    {ok, #{name => Name, monitors => #{}}}.

handle_call({register, Key, Pid}, _From, #{name := Name, monitors := Monitors} = State) ->
    case ets:lookup(Name, Key) of
        [{_, Old, OldRef}] ->
            case erlang:is_process_alive(Old) of
                true ->
                    {reply, no, State};
                false ->
                    erlang:demonitor(OldRef, [flush]),
                    add(Key, Pid, State#{monitors := maps:remove(OldRef, Monitors)})
            end;
        [] ->
            add(Key, Pid, State)
    end;
handle_call({unregister, Key}, _From, #{name := Name, monitors := Monitors} = State) ->
    case ets:lookup(Name, Key) of
        [{_, _, Ref}] ->
            erlang:demonitor(Ref, [flush]),
            true = ets:delete(Name, Key),
            {reply, ok, State#{monitors := maps:remove(Ref, Monitors)}};
        [] ->
            {reply, ok, State}
    end.

add(Key, Pid, #{name := Name, monitors := Monitors} = State) ->
    Ref = erlang:monitor(process, Pid),
    true = ets:insert(Name, {Key, Pid, Ref}),
    {reply, yes, State#{monitors := Monitors#{Ref => Key}}}.

handle_cast(_, State) ->
    {noreply, State}.

handle_info({'DOWN', Ref, process, _, _}, #{name := Name, monitors := Monitors} = State) ->
    case maps:take(Ref, Monitors) of
        {Key, Rest} ->
            %% Only the row this monitor made: the key may already be a newer
            %% process's.
            _ = ets:select_delete(Name, [{{Key, '_', Ref}, [], [true]}]),
            {noreply, State#{monitors := Rest}};
        error ->
            {noreply, State}
    end;
handle_info(_, State) ->
    {noreply, State}.
