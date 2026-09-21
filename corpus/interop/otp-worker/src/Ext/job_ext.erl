-module(job_ext).
-export([note/3, boom/2]).

%% What the Geng worker did, sent to the driver's observer in order.
note(What, Succeed, _Fail) ->
    observer ! {note, What},
    Succeed(#{}),
    none.

boom(_Succeed, _Fail) ->
    erlang:error(boom).
