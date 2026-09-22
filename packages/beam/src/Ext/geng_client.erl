%% `Beam.Client`'s externs (geng-lang m2-interop.md D416, §EI23.6): a call to
%% a gen_server, made in a process of its own, and a cast.
%%
%% D375 · An extern may not block the process running its task, and
%% `gen_server:call` blocks, so the call is made in a process this spawns.
%% `Succeed` and `Fail` may be called from any process (D387), and cancelling
%% the task kills the waiting process.
%%
%% D367 · A `CallError` is `noServer`, `timedOut` or `{crashed, Reason}`: a
%% constructor's atom is its name with the first letter lowercased, and the
%% reason is what Erlang prints, since no Geng type holds one.
%%
%% The waiting process is linked, so that a crash in it — F3 refusing what
%% this hands `Fail`, say — ends the tree with that reason (D376) instead of
%% being lost in a process nothing watches, which would leave the task
%% waiting for an answer that can never come.

-module(geng_client).
-export([call/5, cast/4]).

call(Milliseconds, {pid, Server}, Request, Succeed, Fail) ->
    Waiting = erlang:spawn_link(fun() -> answer(Server, Request, Milliseconds, Succeed, Fail) end),
    fun() -> erlang:exit(Waiting, kill), ok end.

answer(Server, Request, Milliseconds, Succeed, Fail) ->
    try gen_server:call(Server, Request, Milliseconds) of
        Reply -> Succeed(Reply)
    catch
        exit:{timeout, _} -> Fail(timedOut);
        exit:{noproc, _} -> Fail(noServer);
        exit:{{nodedown, _}, _} -> Fail(noServer);
        exit:{Reason, _} -> Fail({crashed, printed(Reason)})
    end.

cast({pid, Server}, Request, Succeed, _Fail) ->
    gen_server:cast(Server, Request),
    Succeed(#{}),
    none.

%% A reason as Erlang prints it, without the stack trace an `error` carries,
%% which names files and lines and is not the caller's to read.
printed({Term, Stack}) when erlang:is_list(Stack) ->
    printed(Term);
printed(Reason) ->
    erlang:iolist_to_binary(io_lib:format("~0tkp", [Reason])).
