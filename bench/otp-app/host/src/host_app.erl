-module(host_app).
-behaviour(application).
-behaviour(supervisor).
-export([start/2, stop/1, init/1]).

%% An Erlang application that depends on the Geng one. Since D436 the Geng
%% server is the Geng application's own, started by its tree as
%% `counter_srv`, so this supervises nothing of Geng's: an upgrade that
%% restarts the Geng application restarts everything running its code.
start(_, _) -> supervisor:start_link({local, host_sup}, ?MODULE, []).
stop(_) -> ok.
init([]) -> {ok, {#{strategy => one_for_one}, []}}.
