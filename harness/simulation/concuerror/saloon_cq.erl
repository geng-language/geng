-module(saloon_cq).
-export([test/0]).
%% Two pages make a room at once, with SALOON_MAX_ROOMS=1: no more than one
%% room may be open after both have done (docs/m4-simulation.md §SM4).
test() ->
    {ok, _} = geng_registry:start_link('rooms-by-code'),
    {ok, _} = geng_supervisor:start_dynamic(rooms),
    Me = self(),
    Make = fun() ->
        Task = 'app@Saloon@Server@Socket':openRoom(#{deck => fibonacci, pm => <<"pm">>}),
        Me ! {made, geng_rt:run(Task)}
    end,
    spawn(Make),
    spawn(Make),
    receive {made, _} -> ok end,
    receive {made, _} -> ok end,
    %% rooms alive: a row whose room has ended waits for the registry's DOWN
    Open = length([P || {_, P, _} <- ets:tab2list('rooms-by-code'), erlang:is_process_alive(P)]),
    case Open =< 1 of
        true -> ok;
        false -> erlang:error({rooms_over_the_limit, Open})
    end.
