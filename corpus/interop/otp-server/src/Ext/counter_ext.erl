-module(counter_ext).
-export([note/3]).

%% What the Geng server did, sent to the driver's observer in order.
note(What, Succeed, _Fail) ->
    observer ! {note, What},
    Succeed(#{}),
    none.
