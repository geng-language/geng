-module(host_app).
-behaviour(application).
-behaviour(supervisor).
-export([start/2, stop/1, init/1]).

%% An Erlang application whose supervisor runs a Geng server, as a release
%% that uses a Geng library would: the server's code is the Geng application's,
%% and its process is this one's.
start(_, _) -> supervisor:start_link({local, host_sup}, ?MODULE, []).
stop(_) -> ok.
init([]) ->
    {ok, {#{strategy => one_for_one, intensity => 10, period => 10},
          [#{id => counter_srv, start => {geng_server, start_link, [{local, counter_srv}, 'app@Counter', #{}]}}]}}.
