%% m2-beam-toptier.md §TT13: what one Geng server call costs, part by part.
%% Every row makes N synchronous calls to a counter server and reads its count;
%% each differs from the one above in one place:
%%
%%   erlang -> erlang        bench_erl's own: gen_server:call to a gen_server;
%%   erlang -> geng server   the same calls to Bench's geng_server, so the
%%                           server's side (geng_rt:run per callback, the
%%                           callback lookup, the reply's out check) is added;
%%   waiter -> erlang        the client spawns a linked process per call to
%%                           make it, as geng_client does (D375), and that
%%                           process sends the reply back, no scheduler;
%%   geng -> erlang          Bench.calls, a Geng task, against an Erlang
%%                           counter: the whole client side;
%%   geng -> geng            the benchmark's row.
-module(server_micro).
-export([main/0, main/1, init/1, handle_call/3, handle_cast/2]).

-define(N, 100000).
-define(RUNS, 7).

main() -> main(all).

%% `-s server_micro main erlang server client` runs only the kinds of row
%% named: `erlang`, `server` (Erlang to a Geng server), `waiter` (the next
%% three) and `client` (a Geng client).
main(Only) ->
    ok = logger:set_primary_config(level, error),
    io:format("~B calls, median of ~B runs, microseconds, and per call~n", [?N, ?RUNS]),
    Rows = [
        {erlang, "erlang -> erlang", fun() -> with(erlang, fun(P) -> erl_calls(P, ?N) end) end},
        {server, "erlang -> geng server", fun() -> with(geng, fun(P) -> erl_calls(P, ?N) end) end},
        {waiter, "waiter -> erlang", fun() -> with(erlang, fun(P) -> waiter_calls(P, ?N) end) end},
        {waiter, "send_request -> erlang", fun() -> with(erlang, fun(P) -> req_calls(P, ?N) end) end},
        {waiter, "geng_rt:run x N, trivial", fun() -> runs(?N) end},
        {client, "geng -> erlang", fun() -> with(erlang, fun(P) -> geng_calls(P, ?N) end) end},
        {client, "geng -> geng", fun() -> with(geng, fun(P) -> geng_calls(P, ?N) end) end}],
    [row(Name, F) || {Kind, Name, F} <- Rows, Only =:= all orelse lists:member(Kind, Only)],
    erlang:halt(0).

%% MIN_HEAP=Words starts each run's process with that heap, as call_loops'
%% does, to take collection out of the comparison (m2-beam-toptier.md §TT18).
fresh(F) ->
    Opts = case os:getenv("MIN_HEAP") of
        false -> [];
        "" -> [];
        H -> [{min_heap_size, list_to_integer(H)}]
    end,
    {Pid, Ref} = spawn_opt(fun() -> exit({done, F()}) end, [monitor | Opts]),
    receive {'DOWN', Ref, process, Pid, {done, R}} -> R end.

row(Name, F) ->
    ?N = fresh(F),
    Ts = lists:sort([fresh(fun() -> element(1, timer:tc(F)) end) || _ <- lists:seq(1, ?RUNS)]),
    T = lists:nth((?RUNS + 1) div 2, Ts),
    io:format("  ~-24s ~9B  ~5.2f us~n", [Name, T, T / ?N]).

with(Kind, F) ->
    {ok, P} = case Kind of
        erlang -> gen_server:start(?MODULE, 0, []);
        geng -> geng_server:start_link('app@Bench', #{})
    end,
    unlink(P),
    R = F(P),
    gen_server:stop(P),
    R.

%% A counter that answers Bench's requests as Bench's does: add is the new
%% count, get the count.
init(C) -> {ok, C}.
handle_call(add, _, C) -> {reply, C + 1, C + 1};
handle_call(get, _, C) -> {reply, C, C}.
handle_cast(_, C) -> {noreply, C}.

erl_calls(P, 0) -> gen_server:call(P, get);
erl_calls(P, N) -> gen_server:call(P, add), erl_calls(P, N - 1).

waiter_calls(P, 0) -> waited(P, get);
waiter_calls(P, N) -> waited(P, add), waiter_calls(P, N - 1).

waited(P, Req) ->
    Me = self(),
    W = spawn_link(fun() -> Me ! {answer, self(), gen_server:call(P, Req, 5000)} end),
    receive {answer, W, R} -> R end.

%% OTP's asynchronous half of gen_server:call: the request goes from the
%% caller itself and the reply comes back as a message, which a scheduler
%% could receive among its others without a waiter process.
req_calls(P, 0) -> req(P, get);
req_calls(P, N) -> req(P, add), req_calls(P, N - 1).

req(P, Req) ->
    Id = gen_server:send_request(P, Req),
    {reply, R} = gen_server:receive_response(Id, 5000),
    R.

%% What one geng_rt:run costs before any work: a server runs one per callback.
runs(0) -> ?N;
runs(N) -> {ok, _} = geng_rt:run({succeed, N}), runs(N - 1).

geng_calls(P, N) ->
    {ok, R} = geng_rt:run('app@Bench':calls({pid, P}, N)),
    R.
