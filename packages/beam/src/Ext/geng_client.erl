%% `Beam.Client`'s externs (geng-lang m2-interop.md D416, §EI23.6): a call to
%% a gen_server, and a cast.
%%
%% D445 · The call is a `gen_server:send_request`, and the scheduler running
%% the task waits for its reply among its other messages (`geng_rt:request/4`),
%% so the call blocks nothing, as D375 asks, without a process to wait in.
%% This runs in the scheduler's process, since an extern's start function is
%% called by the step that reaches it; `Succeed` and `Fail` are called there
%% too, so a crash in either — F3 refusing what this hands `Fail`, say — ends
%% the tree with that reason (D376). Cancelling the task drops the request, and
%% a reply that comes after is dropped with it.
%%
%% D367 · A `CallError` is `noServer`, `timedOut` or `{crashed, Reason}`: a
%% constructor's atom is its name with the first letter lowercased, and the
%% reason is what Erlang prints, since no Geng type holds one. The reasons are
%% the ones `gen_server:call` exits with: a server that is not there is
%% `noproc`, one on a node that cannot be reached `noconnection`.

-module(geng_client).
-export([call/5, cast/4]).

call(Milliseconds, {pid, Server}, Request, Succeed, Fail) ->
    geng_rt:request(Server, Request, Milliseconds, fun
        ({reply, Reply}) -> Succeed(Reply);
        (timeout) -> Fail(timedOut);
        ({error, {noproc, _}}) -> Fail(noServer);
        ({error, {noconnection, _}}) -> Fail(noServer);
        ({error, {Reason, _}}) -> Fail({crashed, printed(Reason)})
    end).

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
