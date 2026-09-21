-module(driver).
-export([main/0]).

%% `shout` is a root because the build named `Greeting`; `main` never reaches it.
main() ->
    G = 'app@Greeting',
    show("greet", G:greet(<<"erlang">>)),
    show("shout", G:shout(<<"hey">>)),
    show("geng_main", is_list(code:which(geng_main))),
    erlang:halt(0).

show(Name, Value) ->
    io:format("~s = ~0kp~n", [Name, Value]).
