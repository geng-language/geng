%% A case's own rows handed a Geng function (D757): a function of two
%% arguments crosses as a fun of two (D194).
-module(builders).
-export([seven/3, pair/3]).

seven(Build, Succeed, _Fail) ->
    Succeed(Build(7)),
    none.

pair(Build, Succeed, _Fail) ->
    Succeed(Build(3, 4)),
    none.
