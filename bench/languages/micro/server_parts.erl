%% m2-beam-toptier.md §TT16: the server's side of one call, built up from an
%% Erlang gen_server one of geng_server's steps at a time. Every row is N
%% gen_server:call's from an Erlang client, so the client's side is the same
%% 0.9 µs in each, and each row's server does what the row above did and one
%% thing more:
%%
%%   erlang              handle_call answers from an integer state;
%%   + map state, trap   the state is geng_server's map and the process traps
%%                       exits, as geng_server's init sets it;
%%   + run succeed       a geng_rt:run of an already-built {succeed, _} per call;
%%   + Geng callback     the callback is Bench's, as geng_server gets it
%%                       (Module:handleCall(Request), then F(State)), run with
%%                       geng_rt:run/2, answer matched as geng_server does;
%%   + lookups           and the two function_exported's geng_server makes,
%%                       root's and out's: this row is geng_server's handle_call;
%%   geng_server         geng_server itself.
-module(server_parts).
-export([main/0, init/1, handle_call/3, handle_cast/2]).

-define(N, 100000).
-define(RUNS, 7).

main() ->
    ok = logger:set_primary_config(level, error),
    io:format("~B calls from Erlang, median of ~B runs, microseconds, and per call~n", [?N, ?RUNS]),
    [row(Name, fun() -> with(Kind, fun(P) -> calls(P, ?N) end) end)
     || {Name, Kind} <- [{"erlang", erlang}, {"+ map state, trap", map},
                         {"+ run succeed", run}, {"+ Geng callback", callback},
                         {"+ lookups", lookups}, {"geng_server", geng}]],
    erlang:halt(0).

with(geng, F) -> go(geng_server:start_link('app@Bench', #{}), F);
with(Kind, F) -> go(gen_server:start_link(?MODULE, Kind, []), F).

go({ok, P}, F) ->
    unlink(P),
    R = F(P),
    gen_server:stop(P),
    R.

init(erlang) -> {ok, {erlang, 0}};
init(Kind) ->
    process_flag(trap_exit, true),
    {ok, #{kind => Kind, module => 'app@Bench', parent => self(), state => 0}}.

handle_call(Req, _, {erlang, C}) ->
    R = case Req of add -> C + 1; get -> C end,
    {reply, R, {erlang, R}};
handle_call(Req, _, #{kind := map, state := C} = S) ->
    R = case Req of add -> C + 1; get -> C end,
    {reply, R, S#{state := R}};
handle_call(Req, _, #{kind := run, state := C} = S) ->
    R = case Req of add -> C + 1; get -> C end,
    {ok, R} = geng_rt:run({succeed, R}, undefined),
    {reply, R, S#{state := R}};
handle_call(Req, _, #{kind := callback, module := M, parent := Parent, state := C} = S) ->
    {call, F} = M:handleCall(Req),
    {ok, #{reply := R, next := {continue, C2}}} = geng_rt:run(F(C), Parent),
    {reply, R, S#{state := C2}};
handle_call(Req, _, #{kind := lookups, module := M, parent := Parent, state := C} = S) ->
    true = erlang:function_exported(M, handleCall, 1),
    {call, F} = M:handleCall(Req),
    {ok, #{reply := R, next := {continue, C2}}} = geng_rt:run(F(C), Parent),
    false = erlang:function_exported(M, 'handleCall$reply', 1),
    {reply, R, S#{state := C2}}.

handle_cast(_, S) -> {noreply, S}.

calls(P, 0) -> gen_server:call(P, get);
calls(P, N) -> gen_server:call(P, add), calls(P, N - 1).

row(Name, F) ->
    ?N = fresh(F),
    Ts = lists:sort([fresh(fun() -> element(1, timer:tc(F)) end) || _ <- lists:seq(1, ?RUNS)]),
    T = lists:nth((?RUNS + 1) div 2, Ts),
    io:format("  ~-24s ~9B  ~5.2f us~n", [Name, T, T / ?N]).

fresh(F) ->
    {Pid, Ref} = spawn_monitor(fun() -> exit({done, F()}) end),
    receive {'DOWN', Ref, process, Pid, {done, R}} -> R end.
