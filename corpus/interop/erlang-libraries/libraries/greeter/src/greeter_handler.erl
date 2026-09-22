-module(greeter_handler).

%% A behaviour, as cowboy_handler is: erlc warns of one it cannot find.
-callback greet(binary()) -> binary().
