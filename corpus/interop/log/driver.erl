-module(driver).
-export([main/0, log/2]).

%% A logger handler that hands every event to this process, so the case sees
%% what a release's handlers would be given.
main() ->
    register(observer, self()),
    ok = logger:add_handler(driver_capture, ?MODULE, #{level => all}),
    ok = logger:remove_handler(default),
    io:format("primary level: ~0p~n", [maps:get(level, logger:get_primary_config())]),
    run('app@Logs':everyLevel()),
    io:format("every level, at notice: ~0p~n", [[L || {L, _, _} <- events()]]),
    run('app@Logs':rejected()),
    [{Level, Report, Meta}] = events(),
    io:format("with fields: ~0p ~0p, domain ~0p~n", [Level, lists:sort(maps:to_list(Report)), maps:get(domain, Meta)]),
    {Format, Args} = (maps:get(report_cb, Meta))(Report),
    io:format("as text: ~ts~n", [io_lib:format(Format, Args)]),
    run('app@Logs':inRequest()),
    io:format("in a request: ~0p~n", [[lists:sort(maps:to_list(R)) || {_, R, _} <- events()]]),
    run('app@Logs':verbose()),
    io:format("after setLevel Debug, the primary level: ~0p~n", [maps:get(level, logger:get_primary_config())]),
    run('app@Logs':everyLevel()),
    io:format("every level, at debug: ~0p~n", [[L || {L, _, _} <- events()]]),
    erlang:halt(0).

run(Task) -> {ok, #{}} = geng_rt:run(Task).

log(#{level := Level, msg := {report, Report}, meta := Meta}, _) ->
    observer ! {event, Level, Report, Meta};
log(_, _) ->
    ok.

events() ->
    timer:sleep(20),
    events([]).
events(Acc) ->
    receive {event, L, R, M} -> events([{L, R, M} | Acc]) after 0 -> lists:reverse(Acc) end.
