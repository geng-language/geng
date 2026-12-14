%% `Test.Runner.Beam`'s and `Test.Beam`'s externs (geng-lang
%% `m2-beam-toptier.md` D460, D462, §TT35.2).
-module(geng_test_runner_beam).
-export([set_heap_limit/3, start_scope/2, stop_scope/3, mailbox/4, checked/4]).

%% The heap limit, in megabytes, that `gren-lang/test`'s `runThunkWith` gives
%% each test's process, kept where its row reads it.
set_heap_limit(Mb, Succeed, _Fail) ->
    persistent_term:put(geng_test_heap_limit, Mb),
    Succeed(#{}),
    none.

%% A scope's supervisor: `geng_supervisor`'s dynamic one, registered under a
%% name of its own, and unlinked from the runner at once, so that its
%% children's crashes, which can end it, cannot end the run.
start_scope(Succeed, _Fail) ->
    Name = erlang:list_to_atom("geng_test_scope_" ++ erlang:integer_to_list(erlang:unique_integer([positive]))),
    {ok, Pid} = geng_supervisor:start_dynamic(Name),
    erlang:unlink(Pid),
    Succeed(erlang:atom_to_binary(Name, utf8)),
    none.

%% Stop a scope's supervisor, which stops what was started under it, and wait
%% for it to have stopped. One that is already gone is stopped.
stop_scope(Name, Succeed, _Fail) ->
    case erlang:whereis(erlang:binary_to_existing_atom(Name, utf8)) of
        undefined ->
            ok;
        Pid ->
            Ref = erlang:monitor(process, Pid),
            erlang:exit(Pid, shutdown),
            receive
                {'DOWN', Ref, process, Pid, _} -> ok
            end
    end,
    Succeed(#{}),
    none.

%% A mailbox: a process that emits what it is sent into the test's `Source`,
%% until its scope's supervisor ends, or, outside a scope, the process that
%% made it.
mailbox(Scope, #{emit := Emit}, Succeed, _Fail) ->
    Owner =
        case Scope of
            <<>> -> erlang:self();
            _ ->
                case erlang:whereis(erlang:binary_to_existing_atom(Scope, utf8)) of
                    undefined -> erlang:self();
                    Sup -> Sup
                end
        end,
    Mailbox = erlang:spawn(fun() ->
        Ref = erlang:monitor(process, Owner),
        relay(Ref, Emit)
    end),
    Succeed({pid, Mailbox}),
    none.

relay(Ref, Emit) ->
    receive
        {'DOWN', Ref, process, _, _} -> ok;
        Message -> Emit(Message), relay(Ref, Emit)
    end.

%% A check whose crash is answered: its place, what it was given and what that
%% is not, as `geng_in` raises it.
checked(Check, Term, Ok, Err) ->
    try Check(Term) of
        Value -> Ok(Value)
    catch
        error:{geng_boundary, Where, Given, Says} ->
            Err(unicode:characters_to_binary(io_lib:format("~ts: ~0tp is not ~ts", [Where, Given, Says])));
        Class:Reason ->
            Err(unicode:characters_to_binary(io_lib:format("~0tp:~0tp", [Class, Reason])))
    end.
