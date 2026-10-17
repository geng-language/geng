%% The host side of the case, as `Emitter.js` is: each row settles or emits in
%% one call, so the scheduler sees both before either runs.
-module(emitter).
-export([burst/4, shut/3, failThenEmit/4, emitThenFail/4]).

burst(#{emit := Emit}, Value, Succeed, _Fail) ->
    Emit(Value),
    Succeed({}),
    none.

shut(#{close := Close}, Succeed, _Fail) ->
    Close(),
    Succeed({}),
    none.

failThenEmit(#{emit := Emit}, Value, _Succeed, Fail) ->
    Fail(<<"deadline">>),
    Emit(Value),
    none.

emitThenFail(#{emit := Emit}, Value, _Succeed, Fail) ->
    Emit(Value),
    Fail(<<"deadline">>),
    none.
