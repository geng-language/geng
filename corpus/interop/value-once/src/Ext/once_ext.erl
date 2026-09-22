-module(once_ext).
-export([count/2, slow/2]).

%% Answers `N`, and counts the call under `Label` in the driver's table.
count(Label, N) ->
    ets:update_counter(once_counts, Label, 1, {Label, 0}),
    N.

%% The same, after long enough that every racing process has asked.
slow(Label, N) ->
    timer:sleep(100),
    count(Label, N).
