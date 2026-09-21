-module(sup_probe).
-behaviour(supervisor).
-export([init/1, start/1]).
init(Start) -> {ok, {#{strategy => one_for_one, intensity => 5, period => 10},
                     [#{id => tree, start => {sup_probe, start, [Start]}, shutdown => 2000}]}}.
start(Start) -> Start().
