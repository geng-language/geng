-module(holder_ext).
-export([start_helper/2]).

%% A process of the server's that nothing links to it, as a row that starts a
%% connection or a port's owner would. It says hello to the driver's observer
%% so the driver knows its pid, and then waits forever.
start_helper(Succeed, _Fail) ->
    P = spawn(fun() -> receive never -> ok end end),
    observer ! {helper, P},
    Succeed({helper, 0}),
    none.
