-module(greet_ext).
-behaviour(greeter_handler).
%% An undefined behaviour is only a warning to erlc, so it is made an error
%% here: the case fails unless erlc can see the library.
-compile([warnings_as_errors]).
-include_lib("greeter/include/greeter.hrl").
-export([greet/1]).

greet(Name) -> <<(greeter:hello(Name))/binary, " (", ?GREETING/binary, " from the header)">>.
