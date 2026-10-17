%% Waits that end only when `wake` ends them, as `CancelStops.js`'s do. The
%% parked answers are kept in the process dictionary of the scheduler, which
%% runs every row of a program that does not use `Task.parallel` (D375).
-module(cancel_stops).
-export([park/3, parkShared/2, wake/2]).

%% No cancel: a cancelled caller is still parked, and `wake` still answers it,
%% which is dropped.
park(_Label, Succeed, _Fail) ->
    push(make_ref(), fun() -> Succeed({}) end),
    none.

%% Its cancel takes this run's entry out.
parkShared(Succeed, _Fail) ->
    Ref = make_ref(),
    push(Ref, fun() -> Succeed({}) end),
    fun() -> put(?MODULE, lists:keydelete(Ref, 1, parked())) end.

wake(Succeed, _Fail) ->
    All = parked(),
    put(?MODULE, []),
    [Answer() || {_, Answer} <- All],
    Succeed(length(All)),
    none.

push(Ref, Answer) -> put(?MODULE, parked() ++ [{Ref, Answer}]).

parked() ->
    case get(?MODULE) of
        undefined -> [];
        List -> List
    end.
