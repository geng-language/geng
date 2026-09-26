#!/usr/bin/env python3
"""m2-beam-toptier.md §TT44: a build's sources with a declared direct form for
`Beam.Client.call`, on the runtime as D470 built it.

    declared.py SRC_DIR OUT_DIR

`geng_rt` gains `extern/3`, `{extern, Label, Start, Direct}`: a tree of one
runs `Direct(Parent)` in place, which answers the outcome, `{cancel, …}` for a
kill or the parent's exit, or `{adopt, Start}` for a `sys` request, whose
request the scheduler then waits on (§TT42.3); everywhere else it is the
extern it always was. `call_direct/4` is `Client.call`'s. The emitted
`callExtern` is given it, as a backend would emit a row declared to have one.
Only the changed files are written to OUT_DIR.
"""
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)


def edit(name, pairs):
    p = next(src.rglob(name))
    s = p.read_text()
    for old, new in pairs:
        assert s.count(old) == 1, (name, old[:60])
        s = s.replace(old, new)
    (out / p.name).write_text(s)


edit("geng_rt.erl", [
    ("-export([binding/1, extern/2, parallel/1,",
     "-export([binding/1, extern/2, extern/3, call_direct/4, parallel/1,"),
    ("extern(Label, Start) -> {extern, Label, Start}.",
     """extern(Label, Start) -> {extern, Label, Start}.

%% §TT44 · an extern with a declared direct form.
extern(Label, Start, Direct) -> {extern, Label, Start, Direct}.

-dialyzer({no_improper_lists, [call_direct/4, call_wait/5]}).
call_direct(Milliseconds, {pid, Server}, Request, Parent) ->
    R = erlang:monitor(process, Server, [{alias, demonitor}]),
    _ = erlang:send(Server, {'$gen_call', {self(), [alias | R]}, Request}, [noconnect]),
    call_wait(R, Server, Milliseconds, none, Parent).

call_wait(R, Server, Ms, Deadline, Parent) ->
    Owned = owned(),
    receive
        {[alias | R], Reply} ->
            erlang:demonitor(R, [flush]),
            {succeed, Reply};
        {'DOWN', R, process, _, Reason} ->
            {fail, call_error(Reason)};
        {geng_kill, From, KRef} ->
            drop_alias(R), {cancel, From, KRef, normal};
        {'EXIT', Parent, Why} when Parent =/= undefined ->
            drop_alias(R), {cancel, undefined, undefined, Why};
        {'EXIT', _, normal} ->
            D = case Deadline of none -> erlang:monotonic_time(millisecond) + Ms; _ -> Deadline end,
            call_wait(R, Server, max(0, D - erlang:monotonic_time(millisecond)), D, Parent);
        {'EXIT', _, Reason} ->
            exit(Reason);
        {system, _, _} = Msg when Owned ->
            self() ! Msg,
            D = case Deadline of none -> erlang:monotonic_time(millisecond) + Ms; _ -> Deadline end,
            {adopt, fun(Succeed, Fail) ->
                requested(R, max(0, D - erlang:monotonic_time(millisecond)), fun
                    ({reply, Reply}) -> Succeed(Reply);
                    (timeout) -> Fail(timedOut);
                    ({error, {Reason, _}}) -> Fail(call_error(Reason))
                end)
            end}
    after Ms ->
        drop_alias(R), {fail, timedOut}
    end.

call_error(noproc) -> noServer;
call_error(noconnection) -> noServer;
call_error(Reason) -> {crashed, iolist_to_binary(io_lib:format("~0tkp", [Reason]))}."""),
    ("one({extern, Label, Start}, S, P, Done, C) ->",
     """one({extern, Label, Start, Direct}, S, P, Done, C) ->
    case Direct(P) of
        {cancel, From, KRef, Why} ->
            escalate(make_ref(), none, S, Done, C),
            killed(P, From, KRef, Why);
        {adopt, Start2} ->
            one({extern, Label, Start2}, S, P, Done, C);
        T ->
            one(T, S, P, Done, C)
    end;
one({extern, Label, Start}, S, P, Done, C) ->"""),
    ("step(Gid, P, {extern, Label, Start}, Stack) ->",
     """step(Gid, P, {extern, Label, Start, _}, Stack) ->
    step(Gid, P, {extern, Label, Start}, Stack);
step(Gid, P, {extern, Label, Start}, Stack) ->"""),
])

edit("github_dcom@geng_hlanguage@beam@Beam@Client.erl", [
    ("""geng_client:call(Va0_x, Va1_x, Va2_x, Succeed, fun(X) -> Fail('$in$0'(<<"the extern Beam.Client.callExtern's failure">>, X)) end) end).""",
     """geng_client:call(Va0_x, Va1_x, Va2_x, Succeed, fun(X) -> Fail('$in$0'(<<"the extern Beam.Client.callExtern's failure">>, X)) end) end, fun(P) -> case geng_rt:call_direct(Va0_x, Va1_x, Va2_x, P) of {fail, X} -> {fail, '$in$0'(<<"the extern Beam.Client.callExtern's failure">>, X)}; T -> T end end)."""),
])
print(f"written to {out}")
