%% m2-beam-toptier.md §TT10: Erlang, Elixir, Gleam and Geng, the same four
%% workloads, in one VM, timed by one clock. Each is run once to warm up and
%% then five times, and the median is reported in microseconds; every
%% language's answer is checked against Erlang's before its time counts.
-module(driver).
-export([main/0, call/3, text/1]).
%% call/3 and text/1 are profile.erl's too (m2-beam-toptier.md §TT13), so a
%% profile runs exactly the code the benchmark times.

-define(RUNS, 5).

main() ->
    ok = logger:set_primary_config(level, error),
    Text = text(200000),
    Workloads = [
        {"fib 27", fib, [27]},
        {"map_sum 200000", map_sum, [200000]},
        {"word_count 200000 words", word_count, [Text]},
        {"server_calls 100000", server_calls, [100000]}
    ],
    io:format("OTP ~s, ~B schedulers; median of ~B runs, microseconds, and against Erlang~n",
              [erlang:system_info(otp_release), erlang:system_info(schedulers_online), ?RUNS]),
    io:format("~-26s ~12s ~20s ~20s ~20s~n", ["", "erlang", "elixir", "gleam", "geng"]),
    [row(W) || W <- Workloads],
    erlang:halt(0).

row({Name, Workload, Args}) ->
    {Base, Answer} = time(fun() -> call(erlang, Workload, Args) end),
    Others = [begin
                  {T, A} = time(fun() -> call(L, Workload, Args) end),
                  A =:= Answer orelse error({L, Workload, answered, A, not_, Answer}),
                  io_lib:format("~10B  ~6.2fx", [T, T / Base])
              end || L <- [elixir, gleam, geng]],
    io:format("~-26s ~12B ~20s ~20s ~20s~n", [Name, Base | Others]).

call(erlang, W, Args) -> apply(bench_erl, W, Args);
call(elixir, W, Args) -> apply('Elixir.BenchEx', W, Args);
call(gleam, W, Args) -> apply(bench_gleam, W, Args);
call(geng, fib, [N]) -> 'app@Bench':fib(N);
call(geng, map_sum, [N]) -> 'app@Bench':mapSum(N);
call(geng, word_count, [T]) -> 'app@Bench':wordCount(T);
call(geng, server_calls, [N]) ->
    {ok, P} = geng_server:start_link('app@Bench', #{}),
    unlink(P),
    {ok, Final} = geng_rt:run('app@Bench':calls({pid, P}, N)),
    gen_server:stop(P),
    Final.

time(F) ->
    _ = F(),
    Runs = [timer:tc(F) || _ <- lists:seq(1, ?RUNS)],
    {T, A} = lists:nth((?RUNS + 1) div 2, lists:keysort(1, Runs)),
    {T, A}.

%% 200,000 words from a vocabulary of 5,000, joined by single spaces.
text(N) ->
    rand:seed(exsss, {1, 2, 3}),
    iolist_to_binary(lists:join(<<" ">>, [["w", integer_to_list(rand:uniform(5000))] || _ <- lists:seq(1, N)])).
