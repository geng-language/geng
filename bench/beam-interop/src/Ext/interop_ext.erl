-module(interop_ext).
-export([reenter/3]).
%% An Erlang extern that calls back into Geng, synchronously, in the scheduler's process.
reenter(N, Succeed, Fail) ->
    case catch geng_rt:run(geng_rt:task_succeed(N + 1)) of
        {ok, V} -> Succeed(V);
        Other -> Fail(iolist_to_binary(io_lib:format("~p", [Other])))
    end.
