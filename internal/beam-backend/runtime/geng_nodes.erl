%% D371's rule, checked (geng-lang m2-beam-toptier.md §TT9, D440): every node
%% that exchanges Geng closures or tasks runs the same build, since a fun
%% crosses as a reference to the code that made it and a node with another
%% build answers `badfun` (`m2-beam.md` §BM7).
%%
%% Every Geng application's supervisor runs one of these. On a distributed
%% node it watches nodes connect, and asks each whether it runs this
%% application and under which build (`geng_build`, which the `.app` writer
%% computes from the code of every module the build wrote). A different build
%% is an `error` in the domain `[geng]`, naming both; a node that does not run
%% the application is nothing. It does not disconnect the node: a moment with
%% two builds is also what a rolling upgrade is, and the operator decides.

-module(geng_nodes).
-behaviour(gen_server).
-export([start_link/1, init/1, handle_call/3, handle_cast/2, handle_info/2]).

start_link(App) ->
    gen_server:start_link(?MODULE, App, []).

init(App) ->
    proc_lib:set_label({geng_nodes, App}),
    %% A node that is not distributed has nothing to watch; one that becomes
    %% distributed later is checked from the next restart of the application.
    _ = (catch net_kernel:monitor_nodes(true)),
    [self() ! {nodeup, N} || N <- nodes()],
    {ok, App}.

handle_call(_, _, App) -> {reply, ok, App}.
handle_cast(_, App) -> {noreply, App}.

handle_info({nodeup, Node}, App) ->
    Mine = application:get_env(App, geng_build),
    case rpc:call(Node, application, get_env, [App, geng_build], 5000) of
        {ok, Theirs} when {ok, Theirs} =/= Mine ->
            {ok, Own} = Mine,
            logger:error(#{message => <<"another node runs a different build of this application">>,
                           application => App, node => Node, this_build => Own, their_build => Theirs,
                           consequence => <<"a closure or a task sent between them fails with badfun">>},
                         #{domain => [geng]});
        _ ->
            ok
    end,
    {noreply, App};
handle_info(_, App) ->
    {noreply, App}.
