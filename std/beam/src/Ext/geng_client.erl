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
-export([call/5, call_direct/3, cast/4]).

%% D476 · in a tree of one: a call waits through `call_direct/3`, the direct
%% function its declaration names, and a cast answers before it returns, so
%% both run in place (geng-lang m2-beam-toptier.md §TT46).
-geng_direct([{call, 5, call_direct}, {cast, 4}]).

%% D572 · A source in a request to another node escapes before it is sent.
call(Milliseconds, {pid, Server}, Request, Succeed, Fail) ->
    geng_rt:leaving(Server, Request),
    geng_rt:request(Server, Request, Milliseconds, fun(Answer) ->
        case answered(Answer) of
            {ok, Reply} -> Succeed(Reply);
            {error, Why} -> Fail(Why)
        end
    end).

%% The call's direct function: the same call, waited for where it is made, its
%% outcome answered rather than handed to a continuation.
call_direct(Milliseconds, {pid, Server}, Request) ->
    geng_rt:leaving(Server, Request),
    answered(geng_rt:call(Server, Request, Milliseconds)).

answered({reply, Reply}) -> {ok, Reply};
answered(timeout) -> {error, timedOut};
answered({error, {noproc, _}}) -> {error, noServer};
answered({error, {noconnection, _}}) -> {error, noServer};
answered({error, {Reason, _}}) -> {error, {crashed, printed(Reason)}}.

cast({pid, Server}, Request, Succeed, _Fail) ->
    geng_rt:leaving(Server, Request),
    gen_server:cast(Server, Request),
    Succeed(#{}),
    none.

%% A reason as Erlang prints it, without the stack trace an `error` carries,
%% which names files and lines and is not the caller's to read.
printed({Term, Stack}) when erlang:is_list(Stack) ->
    printed(Term);
printed(Reason) ->
    erlang:iolist_to_binary(io_lib:format("~0tkp", [Reason])).
