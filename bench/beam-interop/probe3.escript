#!/usr/bin/env escript
%%! -pa app.otp/ebin -pa .
-mode(compile).
main(_) ->
    io:format("classify: ~p ~p ~p~n", [('app@Counter':classify(1)), 'app@Counter':classify(0), 'app@Counter':classify(-4)]),
    process_flag(trap_exit, true),
    Self = self(),
    Say = fun(Line) -> geng_rt:binding(fun(A) -> Self ! {said, Line}, A(geng_rt:task_succeed(#{})), none end) end,
    Held = fun() -> H0 = 'app@Counter':held(), H1 = H0(Say), H2 = H1({add, 1}), H2('app@Counter':init()) end,
    %% D368: an OTP child whose body is a tree, started with spawn_tree from the supervisor's process
    Start = fun() -> {ok, geng_rt:spawn_tree(Held(), fun(R) -> Self ! {report, R} end)} end,
    put(start, Start),
    {ok, Sup} = supervisor:start_link(sup_probe, Start),
    timer:sleep(50),
    [{_, Child, _, _}] = supervisor:which_children(Sup),
    io:format("child ~p: proc_lib? ~p, $ancestors ~p~n", [Child, erlang:process_info(Child, initial_call), element(2, erlang:process_info(Child, dictionary)) =/= [] ]),
    ok = supervisor:terminate_child(Sup, tree),
    Said = receive {said, L} -> L after 1000 -> nothing end,
    Rep = receive {report, R} -> R after 200 -> none end,
    io:format("supervisor shutdown: release said ~p, report ~p~n", [Said, Rep]),
    %% the tree crashes: the supervisor restarts it
    {ok, _} = supervisor:restart_child(Sup, tree),
    timer:sleep(20),
    [{_, C2, _, _}] = supervisor:which_children(Sup),
    exit(C2, boom),
    timer:sleep(50),
    [{_, C3, _, _}] = supervisor:which_children(Sup),
    io:format("after a crash: restarted? ~p~n", [is_pid(C3) andalso C3 =/= C2]),
    %% sys:get_state on the child, which a proc_lib process answers
    io:format("sys:get_status on the tree: ~p~n", [catch sys:get_status(C3, 500)]),
    ok.
