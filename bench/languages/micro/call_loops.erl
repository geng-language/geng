%% m2-beam-toptier.md §TT16: each side of one call with the other side taken
%% away, so that what a change to one side buys is measured in one process,
%% without the second process and the scheduling between the two, whose noise
%% (5-10% of a call, §TT16.1) is larger than most of the changes.
%%
%%   client, erlang   what gen_server:call does in the caller -- an alias
%%                    monitor, the reply received, the monitor dropped -- with
%%                    the reply sent by the caller to itself;
%%   client, geng     Bench.calls, under variants/selfreply.diff, which makes
%%                    geng_rt:request/4 send that same reply to the caller
%%                    instead of the request to a server;
%%   server, erlang   server_parts' Erlang handle_call, called N times;
%%   server, geng     geng_server:handle_call, called N times on the state its
%%                    init answered.
%%
%% Run it with ./variant.sh (MOD=call_loops), selfreply first.
-module(call_loops).
-export([main/0, main/1]).

-define(N, 1000000).
-define(RUNS, 9).

main() -> main([client, server]).

main(Sides) ->
    ok = logger:set_primary_config(level, error),
    io:format("~B calls, median of ~B runs, nanoseconds per call~n", [?N, ?RUNS]),
    [row(Name, F) || {Side, Name, F} <- rows(), lists:member(Side, Sides)],
    erlang:halt(0).

rows() ->
    [{client, "client, erlang", fun() -> erl_client(?N) end},
     {client, "client, geng", fun() -> {ok, R} = geng_rt:run('app@Bench':calls({pid, self()}, ?N)), R end},
     {server, "server, erlang", fun() -> erl_server(?N, {erlang, 0}) end},
     {server, "server, geng", fun() -> geng_server(?N) end}].

erl_client(0) -> 1;
erl_client(N) ->
    R = erlang:monitor(process, self(), [{alias, demonitor}]),
    self() ! {[alias | R], 1},
    receive {[alias | R], _} -> ok end,
    erlang:demonitor(R, [flush]),
    erl_client(N - 1).

erl_server(0, S) -> {reply, _, _} = server_parts:handle_call(add, from, S), 1;
erl_server(N, S) ->
    {reply, _, S2} = server_parts:handle_call(add, from, S),
    erl_server(N - 1, S2).

geng_server(N) ->
    {ok, S} = geng_server:init({'app@Bench', #{}}),
    geng_server(N, S).

geng_server(0, _) -> 1;
geng_server(N, S) ->
    {reply, _, S2} = geng_server:handle_call(add, from, S),
    geng_server(N - 1, S2).

row(Name, F) ->
    Ts = lists:sort([fresh(fun() -> element(1, timer:tc(F)) end) || _ <- lists:seq(1, ?RUNS)]),
    Words = fresh(fun() -> allocated(F) end),
    io:format("  ~-16s ~7.1f ns  (~.1f-~.1f)  ~3B words~s~n",
              [Name, lists:nth((?RUNS + 1) div 2, Ts) * 1000 / ?N,
               hd(Ts) * 1000 / ?N, lists:last(Ts) * 1000 / ?N, Words div ?N,
               case os:getenv("ALL") of false -> ""; _ -> io_lib:format(" ~w", [[T * 1000 div ?N || T <- Ts]]) end]).

%% The words collected in one more run, which is what the calls allocated, near
%% enough, since a call keeps nothing. The count is the VM's, all processes,
%% and the others are idle.
allocated(F) ->
    {_, W0, _} = erlang:statistics(garbage_collection),
    _ = F(),
    {_, W1, _} = erlang:statistics(garbage_collection),
    W1 - W0.

%% MIN_HEAP=Words runs each in a process that starts with that heap, which
%% prices the collections (§TT16.3).
fresh(F) ->
    Opts = case os:getenv("MIN_HEAP") of
        false -> [];
        "" -> [];
        H -> [{min_heap_size, list_to_integer(H)}]
    end,
    {Pid, Ref} = spawn_opt(fun() -> exit({done, F()}) end, [monitor | Opts]),
    receive {'DOWN', Ref, process, Pid, {done, R}} -> R end.
