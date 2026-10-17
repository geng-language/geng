%% The host side of D71's mailbox, as `Emitter.js` is: a row is handed F4's
%% `emit` and `close`, and never the source itself.
-module(emitter).
-export([burst/5, later/4, shut/3, afterClose/3]).

burst(#{emit := Emit}, Label, Count, Succeed, _Fail) ->
    [Emit(<<Label/binary, (integer_to_binary(I))/binary>>) || I <- lists:seq(0, Count - 1)],
    Succeed({}),
    none.

%% Emits after the reader has already parked on `next`.
later(#{emit := Emit}, Value, Succeed, _Fail) ->
    spawn(fun() -> timer:sleep(1), Emit(Value) end),
    Succeed({}),
    none.

shut(#{close := Close}, Succeed, _Fail) ->
    Close(),
    Succeed({}),
    none.

afterClose(#{emit := Emit, close := Close}, Succeed, _Fail) ->
    Close(),
    Emit(<<"ignored">>),
    Succeed({}),
    none.
