-module(linker_ext).
-export([link/3]).

%% `erlang:link/1` from the process running the task, which is the server in a
%% callback and a process of its own in a `Task.parallel` child.
link({pid, P}, Succeed, _Fail) when is_pid(P) ->
    true = erlang:link(P),
    Succeed(#{}),
    none.
