-module(driver).
-export([main/0]).

%% Starts the server, makes 10,000 calls that each make a source and drop it,
%% and counts the source processes left; then keeps three in the server's
%% state, drops 1,000 more, and counts again, and asks how many of the kept
%% three are still open. A source is an Erlang process running
%% `geng_rt:source_loop/4` (D71, D430), which is what is counted.
main() ->
    logger:set_primary_config(level, none),
    Keeper = erlang:spawn(fun keeper/0),
    ok = awaitRegistered(sourcer),
    Before = sources(),
    Drops = lists:last([call(<<"drop">>) || _ <- lists:seq(1, 10000)]),
    io:format("drops: ~p~n", [Drops]),
    io:format("sources left by them: ~p~n", [settled() - Before]),
    Kept = lists:last([call(<<"keep">>) || _ <- lists:seq(1, 3)]),
    io:format("kept: ~p~n", [Kept]),
    _ = [call(<<"drop">>) || _ <- lists:seq(1, 1000)],
    io:format("sources left after 1,000 more drops: ~p~n", [settled() - Before]),
    io:format("kept sources still open: ~p~n", [call(<<"open">>)]),
    Keeper ! stop,
    erlang:halt(0).

call(Op) -> gen_server:call(sourcer, #{op => Op}).

keeper() ->
    erlang:process_flag(trap_exit, true),
    {ok, _} = geng_server:start_link({local, sourcer}, 'app@Sourcer', #{}),
    receive stop -> ok end.

awaitRegistered(Name) ->
    case erlang:whereis(Name) of
        undefined -> timer:sleep(5), awaitRegistered(Name);
        _ -> ok
    end.

%% A source told to end ends when it next runs, so the count is taken once it
%% has stopped falling.
settled() -> settled(sources(), 20).

settled(N, 0) -> N;
settled(N, Tries) ->
    timer:sleep(20),
    case sources() of
        N -> N;
        M -> settled(M, Tries - 1)
    end.

sources() ->
    length([P || P <- erlang:processes(),
                 erlang:process_info(P, current_function) =:= {current_function, {geng_rt, source_loop, 4}}]).
