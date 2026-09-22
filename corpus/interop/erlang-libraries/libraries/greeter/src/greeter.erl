-module(greeter).
-export([hello/1, shout/1]).
-include("greeter.hrl").

%% A third-party library's API: what D418 lets a Geng build find.
hello(Name) -> <<?GREETING/binary, ", ", Name/binary>>.

shout(Text) -> string:uppercase(Text).
