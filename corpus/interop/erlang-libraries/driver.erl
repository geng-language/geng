-module(driver).
-export([main/0]).

%% The library build's roots, over the third-party library, which the driver
%% finds on ERL_LIBS as the build did.
main() ->
    G = 'app@Greet',
    io:format("greet = ~0kp~n", [G:greet(<<"geng">>)]),
    io:format("shout = ~0kp~n", [G:shout(<<"quiet">>)]),
    io:format("greeter is from the library: ~0kp~n",
              [lists:suffix("libs/greeter/ebin/greeter.beam", code:which(greeter))]),
    erlang:halt(0).
