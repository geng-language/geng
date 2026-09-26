%% m2-beam-toptier.md §TT42: §E18's rules at a call that basex/ runs in place,
%% against the same rows on base/. Each row prints what happened; the two
%% builds must print the same, except where the row says why not.
-module(rules_probe).
-export([main/0]).

-define(CLIENT, 'github_dcom@geng_hlanguage@beam@Beam@Client').

main() ->
    ok = logger:set_primary_config(level, emergency),
    [io:format("~-52s ~p~n", [Name, catch F()]) || {Name, F} <- rows()],
    erlang:halt(0).

%% A server that takes calls and never answers them.
mute() -> spawn(fun Loop() -> receive _ -> Loop() end end).

call(Ms, P) -> ?CLIENT:callExtern(Ms, {pid, P}, ping).

%% A call inside a bracket whose release sends `released` to Who.
bracketed(Who, Ms, P) ->
    geng_rt:task_bracket(geng_rt:task_succeed(res),
                         fun(_) -> Who ! released, geng_rt:task_succeed(#{}) end,
                         fun(_) -> call(Ms, P) end).

rows() ->
    [{"a kill during a call: release, then the answer", fun() ->
        Self = self(), P = mute(),
        T = geng_rt:spawn_tree(bracketed(Self, 5000, P), fun(_) -> ok end),
        timer:sleep(20),
        ok = geng_rt:kill_tree(T),
        receive released -> released_before_kill_answered after 0 -> no_release end
      end},
     {"the parent's exit during a call: release, exit reason", fun() ->
        Self = self(), P = mute(),
        Parent = spawn(fun() ->
            process_flag(trap_exit, true),
            T = geng_rt:spawn_tree(bracketed(Self, 5000, P), fun(_) -> ok end),
            Self ! {tree, T},
            receive go -> exit(shutdown) end
        end),
        receive {tree, T} -> ok end,
        M = monitor(process, T),
        timer:sleep(20),
        Parent ! go,
        Why = receive {'DOWN', M, _, _, W} -> W after 2000 -> none end,
        Rel = receive released -> released after 0 -> no_release end,
        {Rel, Why}
      end},
     {"a call that times out: onError sees timedOut", fun() ->
        P = mute(),
        geng_rt:run(geng_rt:task_on_error(fun(E) -> geng_rt:task_succeed({caught, E}) end, call(30, P)))
      end},
     {"a call to a server that is gone: noServer", fun() ->
        P = spawn(fun() -> ok end), timer:sleep(10),
        geng_rt:run(call(1000, P))
      end},
     {"sys:get_state while an owned tree is in a call", fun() ->
        P = mute(),
        T = geng_rt:spawn_tree(call(1000, P), fun(_) -> ok end),
        timer:sleep(20),
        R = try sys:get_state(T, 200) of S -> {answered, S} catch exit:{timeout, _} -> timed_out_after_200_ms end,
        exit(T, kill),
        R
      end},
     {"sys:suspend and resume mid-call, then the reply", fun() ->
        Self = self(),
        P = spawn(fun() -> receive {'$gen_call', From, _} -> receive go -> gen_server:reply(From, 42) end end end),
        T = geng_rt:spawn_tree(call(5000, P), fun(R) -> Self ! {answered, R} end),
        timer:sleep(20),
        ok = sys:suspend(T, 200),
        ok = sys:resume(T, 200),
        P ! go,
        receive {answered, R} -> R after 2000 -> no_answer end
      end}].
