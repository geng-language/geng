%% `Beam.Process`'s externs (geng-lang m2-interop.md D406, §EI17): a pid, a
%% send, and a monitor that delivers into a `Source` or as a message (D429).
%%
%% A `Pid` is `{pid, P}` and a `Monitor` `{monitor, Watcher}`, or
%% `{monitor, {Host, Ref}}` for D429's, D367's shape for
%% the package's own types, and a `Down` is the map its record is. Each `Task`
%% extern takes its arguments and then a `Succeed` and a `Fail` (D387).

-module(geng_process).
-export([self/2, send/4, monitor/4, monitor_message/4, demonitor/3, same/2]).
-export([down/1]).
-export([register/3, whereis/3, send_after/5, cancel_timer/3]).

%% D476 · these rows answer before they return in a tree of one, so it runs
%% them in place (geng-lang m2-beam-toptier.md §TT46).
-geng_direct([{self, 2}, {send, 4}, {monitor_message, 4}, {register, 3}, {whereis, 3}, {send_after, 5}, {cancel_timer, 3}]).

%% An extern's start function runs in the process hosting the tree, which is
%% the process a message to this pid reaches.
self(Succeed, _Fail) ->
    Succeed({pid, erlang:self()}),
    none.

%% D572 · A source in a message to another node escapes before it is sent.
send({pid, P}, Message, Succeed, _Fail) when erlang:is_pid(P) ->
    geng_rt:leaving(P, Message),
    erlang:send(P, Message),
    Succeed(#{}),
    none.

%% The watch is a process of its own, never the host's own monitor: a `'DOWN'`
%% in the host's mailbox would be a message for `handleInfo` in a server,
%% where no Geng type holds it, and dropped anywhere else. The watcher answers
%% once it is watching, so a process that ends after `monitor` completes is
%% `Down` with its own reason and not `noproc`. It watches the host too, and
%% ends with it, so a monitor never outlives the tree that made it.
%%
%% Cancelled before it answers, the watcher is stopped, since nobody will
%% have its `Monitor` to stop it with.
monitor({pid, P}, #{emit := Emit}, Succeed, _Fail) when erlang:is_pid(P) ->
    Host = erlang:self(),
    Watcher = erlang:spawn(fun() ->
        H = erlang:monitor(process, Host),
        M = erlang:monitor(process, P),
        Succeed({monitor, erlang:self()}),
        receive
            {'DOWN', M, process, _, Reason} -> Emit(#{pid => {pid, P}, reason => reason(Reason)});
            {'DOWN', H, process, _, _} -> ok
        end
    end),
    fun() -> erlang:exit(Watcher, kill), ok end.

%% D429 · A monitor whose `Down` is a message to the host. It is the host's
%% own monitor, unlike `monitor/4`'s, so Erlang's order holds: the `'DOWN'`
%% arrives after every message the watched process sent the host. What turns
%% it into the Geng message is kept in the host's dictionary under the
%% monitor's reference, and `geng_server` asks `down/1` for it before
%% `handleInfo` sees the `'DOWN'`. A host that is not a server never asks: the
%% scheduler drops the `'DOWN'` with every other foreign message (D404, D409).
monitor_message({pid, P}, ToMessage, Succeed, _Fail) when erlang:is_pid(P) ->
    Ref = erlang:monitor(process, P),
    erlang:put({geng_monitor, Ref}, ToMessage),
    Succeed({monitor, {erlang:self(), Ref}}),
    none.

%% The Geng message a `'DOWN'` for a `monitor_message/4` watch stands for, or
%% `none` for any other.
down({'DOWN', Ref, process, P, Reason}) ->
    case erlang:erase({geng_monitor, Ref}) of
        undefined -> none;
        ToMessage -> {message, ToMessage(#{pid => {pid, P}, reason => reason(Reason)})}
    end;
down(_) ->
    none.

%% A `monitor_message/4` watch is the host's own, so only the host can stop it,
%% and `flush` takes a `'DOWN'` already delivered back out of the mailbox. From
%% any other process `erlang:demonitor/2` would do nothing and say nothing, so
%% that is a crash naming what happened.
demonitor({monitor, {Owner, Ref}}, Succeed, _Fail) when erlang:is_reference(Ref) ->
    case erlang:self() of
        Owner ->
            erlang:demonitor(Ref, [flush]),
            _ = erlang:erase({geng_monitor, Ref}),
            Succeed(#{}),
            none;
        _ ->
            erlang:error({geng_demonitor_elsewhere, Owner,
                <<"a watch made by Beam.Process.monitorMessage is stopped only by the "
                  "process that made it, which is not this one">>})
    end;
%% Answers once the watcher has ended, so nothing is emitted for this monitor
%% afterwards. The wait is a helper's, because a monitor held by the host would
%% put a `'DOWN'` in its mailbox, for the reason `monitor/4` gives.
demonitor({monitor, Watcher}, Succeed, _Fail) when erlang:is_pid(Watcher) ->
    _ = erlang:spawn(fun() ->
        M = erlang:monitor(process, Watcher),
        erlang:exit(Watcher, kill),
        receive {'DOWN', M, process, _, _} -> Succeed(#{}) end
    end),
    none.

same({pid, A}, {pid, B}) -> A =:= B.

%% Names (D416, m2-interop.md §EI21). `register` makes the atom; `whereis`
%% only looks one up, so a lookup never grows the atom table.
register(Name, Succeed, Fail) ->
    case name(Name, fun binary_to_atom/2) of
        error ->
            Fail(notAName);
        {ok, undefined} ->
            Fail(notAName);
        {ok, Atom} ->
            case erlang:process_info(erlang:self(), registered_name) of
                {registered_name, Mine} ->
                    Fail({alreadyNamed, atom_to_binary(Mine, utf8)});
                _ ->
                    try erlang:register(Atom, erlang:self()) of
                        true -> Succeed(#{})
                    catch
                        error:badarg -> Fail(nameTaken)
                    end
            end
    end,
    none.

whereis(Name, Succeed, _Fail) ->
    Succeed(case name(Name, fun binary_to_existing_atom/2) of
        {ok, Atom} ->
            case erlang:whereis(Atom) of
                P when erlang:is_pid(P) -> {just, {pid, P}};
                _ -> nothing
            end;
        error ->
            nothing
    end),
    none.

name(Name, ToAtom) ->
    try ToAtom(Name, utf8) of
        Atom -> {ok, Atom}
    catch
        error:_ -> error
    end.

%% A timer is Erlang's own, `{timer, Ref}`: it is not the tree's, and ends
%% only if the process it sends to does (D416).
%%
%% D573 · Erlang's timer takes only a pid of this node, and answers `badarg`
%% for another node's, which ended the tree (m2-interop.md §EI29). A timer to
%% another node's pid is `{timer, Pid}`, a process of this node's that waits
%% and then sends, as `send/4` does, D572's door included; it ends without
%% sending if the process it sends to ends first, or its node goes away, as
%% Erlang's timer does when its process ends.
send_after(Ms, {pid, P}, Message, Succeed, _Fail) when erlang:is_pid(P), erlang:node(P) =:= erlang:node() ->
    Succeed({timer, erlang:send_after(Ms, P, Message)}),
    none;
send_after(Ms, {pid, P}, Message, Succeed, _Fail) when erlang:is_pid(P) ->
    %% D574 · The timer sends from a process of its own, where this tree's
    %% `Process.Id`s are not, so they escape here.
    geng_rt:ids_leaving(P, Message),
    Succeed({timer, erlang:spawn(fun() -> remote_timer(Ms, P, Message) end)}),
    none.

remote_timer(Ms, P, Message) ->
    M = erlang:monitor(process, P),
    receive
        {'DOWN', M, process, _, _} -> ok
    after Ms ->
        geng_rt:leaving(P, Message),
        erlang:send(P, Message)
    end.

cancel_timer({timer, Ref}, Succeed, _Fail) when erlang:is_reference(Ref) ->
    _ = erlang:cancel_timer(Ref, [{async, false}, {info, false}]),
    Succeed(#{}),
    none;
%% A process timer is stopped and waited for, so that nothing is sent once
%% this answers, as `{async, false}` waits for Erlang's: the wait is for a
%% kill of a process on this node, not for anything another node does.
cancel_timer({timer, Timer}, Succeed, _Fail) when erlang:is_pid(Timer) ->
    M = erlang:monitor(process, Timer),
    erlang:exit(Timer, kill),
    receive {'DOWN', M, process, _, _} -> ok end,
    Succeed(#{}),
    none.

%% `Beam.Process.Reason`.
reason(normal) -> normal;
reason(shutdown) -> shutdown;
reason(killed) -> killed;
reason(noproc) -> noProcess;
reason(noconnection) -> noConnection;
reason(Other) -> {other, unicode:characters_to_binary(io_lib:format("~0tp", [Other]))}.
