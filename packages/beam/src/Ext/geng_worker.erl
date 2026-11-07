%% `Beam.Worker`'s start function (geng-lang m2-interop.md D368, D406, §EI16):
%% a Geng `Task Never {}` as an OTP child.
%%
%% `Module:Function(Arguments...)` is a root, so its arguments are checked
%% (D401), and it is called here, in the supervisor's process, so a term the
%% type cannot hold is a start that failed rather than a child that crashed
%% once it had started. It answers a `Beam.Worker`, `{worker, Task}` (D367),
%% and `geng_rt:spawn_tree` runs the task in a `proc_lib` process linked to the
%% supervisor, which is the tree's parent (D376, D404).

-module(geng_worker).
-export([start_link/3, start_task/1, start_task/2, start_task/3]).

start_link(Module, Function, Arguments) ->
    {module, Module} = code:ensure_loaded(Module),
    {worker, Task} = root(Module, Function, Arguments),
    %% A `Task Never {}` answers `{ok, #{}}`, and nobody is waiting for it: the
    %% process ends `normal` when it returns.
    {ok, geng_rt:spawn_tree(Task, fun(_) -> ok end)}.

root(Module, Function, Arguments) ->
    case erlang:function_exported(Module, Function, length(Arguments)) of
        true -> erlang:apply(Module, Function, Arguments);
        false -> lists:foldl(fun(A, F) -> F(A) end, Module:Function(), Arguments)
    end.

%% A worker a `Beam.Supervisor` tree declares (geng-lang m2-otp-app.md D436):
%% its task is a Geng value the tree already holds, so there is no root to
%% call and nothing from Erlang to check.
start_task(Task) ->
    {ok, geng_rt:spawn_tree(Task, fun(_) -> ok end)}.

%% The same, labelled with the tree's id for it, which observer and `sys`
%% show (D440). The label is set in the worker's own process, before its task.
start_task(Id, Task) ->
    Labelled = geng_rt:binding(fun(Answer) ->
        proc_lib:set_label({geng_worker, Id}),
        Answer({succeed, #{}}),
        none
    end),
    {ok, geng_rt:spawn_tree(geng_rt:task_and_then(fun(_) -> Task end, Labelled), fun(_) -> ok end)}.

%% The same, named in a registry once it has started (Dgmk2): OTP has no
%% `via` start for a process that is not a `gen_*`.
start_task(Id, Task, Via) ->
    geng_registry:enrol(Via, start_task(Id, Task)).
