%% A plain Erlang gen_server for Client to call: it answers a record, takes
%% too long, or crashes, by what it is asked.
-module(counter_srv).
-behaviour(gen_server).
-export([start_link/1, init/1, handle_call/3, handle_cast/2]).

start_link(Name) -> gen_server:start_link({local, Name}, ?MODULE, [], []).

init([]) -> {ok, #{count => 1}}.

handle_call(#{ask := <<"count">>}, _From, State) ->
    {reply, State, State};
handle_call(#{ask := <<"slow">>}, _From, State) ->
    timer:sleep(300),
    {reply, State, State};
handle_call(#{ask := <<"crash">>}, _From, _State) ->
    erlang:error(asked_to_crash).

handle_cast(#{bump := By}, #{count := Count} = State) ->
    {noreply, State#{count := Count + By}}.
