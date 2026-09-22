-module(driver).
-export([main/0]).

%% Reads the library's values from Erlang, and says how many times each was
%% computed, which `once_ext` counts.
main() ->
    O = 'app@Once',
    ets:new(once_counts, [named_table, public, set]),
    show("table", O:table()),
    show("table, computed", computed(<<"table">>)),
    show("a thousand withTable calls", lists:sum([O:withTable(N) || N <- lists:seq(1, 1000)])),
    show("table, computed after them", computed(<<"table">>)),
    show("doubled", O:doubled()),
    show("table, computed after doubled", computed(<<"table">>)),
    show("the curried withTable", (O:withTable())(1)),
    Self = self(),
    [spawn(fun() -> Self ! {racer, O:racer()} end) || _ <- lists:seq(1, 50)],
    Answers = [receive {racer, V} -> V end || _ <- lists:seq(1, 50)],
    show("fifty racers, the answers", lists:usort(Answers)),
    show("racer, computed at least once", computed(<<"racer">>) >= 1),
    show("racer after the race", O:racer()),
    show("failing", catch_error(fun() -> O:failing() end)),
    show("failing again", catch_error(fun() -> O:failing() end)),
    show("failing, computed", computed(<<"failing">>)),
    show("constant", O:constant()),
    show("stored", lists:sort([Name || {{'app@Once', Name}, _} <- persistent_term:get()])),
    erlang:halt(0).

computed(Label) ->
    case ets:lookup(once_counts, Label) of
        [{_, N}] -> N;
        [] -> 0
    end.

catch_error(F) ->
    try F() of
        V -> V
    catch
        error:{geng_todo, _, Message} -> {todo, Message}
    end.

show(Name, V) ->
    io:format("~s = ~0kp~n", [Name, V]).
