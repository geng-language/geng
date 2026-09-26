%% m2-beam-toptier.md §TT44: what D2's 32-bit wrap costs, written five ways, on
%% `fib` as the backend emits it and on a counting loop. Each variant is the
%% emitted `fib$geng` with only the wrap changed, as §TT10.3's perf_fib.erl
%% hand-edited it.
%%
%%   band      as emitted: ((X + 16#80000000) band 16#FFFFFFFF) - 16#80000000
%%   check     the result kept when it is in range, and wrapped when not:
%%             a guard of two comparisons, the arithmetic only past it
%%   call      `check` as a function the emitted code calls
%%   none      no wrap: what leaving every one out would give
%%   proved    `check` on the sum, none on `n - 1` and `n - 2`, which a range
%%             analysis proves (n >= 2 there)
-module(wrap_micro).
-export([main/0, rfib_band/1, rfib_check/1, rfib_proved/1, rfib_none/1, rfib_bor/1, rfib_guard/1]).

-define(MIN, -2147483648).
-define(MAX, 2147483647).
-define(BAND(X), ((((X) + 16#80000000) band 16#FFFFFFFF) - 16#80000000)).
%% `V` is a name of the use's own, as the backend would give each a fresh one.
-define(CHECK(X, V), (case (X) of V when V >= ?MIN, V =< ?MAX -> V; V -> ?BAND(V) end)).

-define(RUNS, 9).

main() ->
    io:format("median of ~B runs, microseconds~n", [?RUNS]),
    [row(Name, F) || {Name, F} <- rows()],
    erlang:halt(0).

rows() ->
    [{"fib 30, band", fun() -> fib_band(30) end},
     {"fib 30, check", fun() -> fib_check(30) end},
     {"fib 30, call", fun() -> fib_call(30) end},
     {"fib 30, proved", fun() -> fib_proved(30) end},
     {"fib 30, none", fun() -> fib_none(30) end},
     {"fib 30, band, remote", fun() -> rfib_band(30) end},
     {"fib 30, check, remote", fun() -> rfib_check(30) end},
     {"fib 30, proved, remote", fun() -> rfib_proved(30) end},
     {"fib 30, none, remote", fun() -> rfib_none(30) end},
     {"fib 30, bor 0, remote", fun() -> rfib_bor(30) end},
     {"fib 30, head guard, remote", fun() -> rfib_guard(30) end},
     {"count 30M, band", fun() -> count_band(0, 30000000, 0) end},
     {"count 30M, check", fun() -> count_check(0, 30000000, 0) end},
     {"count 30M, proved", fun() -> count_proved(0, 30000000, 0) end},
     {"count 30M, none", fun() -> count_none(0, 30000000, 0) end}].

%% fib, as `app@Bench':'fib$geng'/1 is emitted, with the wrap varied.
fib_band(N) ->
    case N < 2 of
        true -> N;
        false -> ?BAND(fib_band(?BAND(N - 1)) + fib_band(?BAND(N - 2)))
    end.

fib_check(N) ->
    case N < 2 of
        true -> N;
        false -> ?CHECK(fib_check(?CHECK(N - 1, A)) + fib_check(?CHECK(N - 2, B)), C)
    end.

fib_call(N) ->
    case N < 2 of
        true -> N;
        false -> wrap32(fib_call(wrap32(N - 1)) + fib_call(wrap32(N - 2)))
    end.

fib_proved(N) ->
    case N < 2 of
        true -> N;
        false -> ?CHECK(fib_proved(N - 1) + fib_proved(N - 2), C)
    end.

fib_none(N) ->
    case N < 2 of
        true -> N;
        false -> fib_none(N - 1) + fib_none(N - 2)
    end.

%% As the backend emits a self call: qualified, so a remote call.
rfib_band(N) ->
    case N < 2 of
        true -> N;
        false -> ?BAND(?MODULE:rfib_band(?BAND(N - 1)) + ?MODULE:rfib_band(?BAND(N - 2)))
    end.

rfib_check(N) ->
    case N < 2 of
        true -> N;
        false -> ?CHECK(?MODULE:rfib_check(?CHECK(N - 1, A)) + ?MODULE:rfib_check(?CHECK(N - 2, B)), C)
    end.

rfib_proved(N) ->
    case N < 2 of
        true -> N;
        false -> ?CHECK(?MODULE:rfib_proved(N - 1) + ?MODULE:rfib_proved(N - 2), C)
    end.

%% The proved wraps written `(X) bor 0`, which says to dialyzer that the value
%% is an integer where a bare `-` on a value only compared says `number()`.
rfib_bor(N) ->
    case N < 2 of
        true -> N;
        false -> ?CHECK(?MODULE:rfib_bor((N - 1) bor 0) + ?MODULE:rfib_bor((N - 2) bor 0), C)
    end.

%% The proved wraps left out, and the parameter's integer type said once, in
%% the head, where dialyzer reads it for every operation on it.
rfib_guard(N) when erlang:is_integer(N) ->
    case N < 2 of
        true -> N;
        false -> ?CHECK(?MODULE:rfib_guard(N - 1) + ?MODULE:rfib_guard(N - 2), C)
    end.

rfib_none(N) ->
    case N < 2 of
        true -> N;
        false -> ?MODULE:rfib_none(N - 1) + ?MODULE:rfib_none(N - 2)
    end.

wrap32(X) when X >= ?MIN, X =< ?MAX -> X;
wrap32(X) -> ?BAND(X).

%% A loop whose counter's `+ 1` is proved (i < n) and whose sum is not.
count_band(I, N, Acc) when I < N -> count_band(?BAND(I + 1), N, ?BAND(Acc + I));
count_band(_, _, Acc) -> Acc.

count_check(I, N, Acc) when I < N -> count_check(?CHECK(I + 1, A), N, ?CHECK(Acc + I, B));
count_check(_, _, Acc) -> Acc.

count_proved(I, N, Acc) when I < N -> count_proved(I + 1, N, ?CHECK(Acc + I, B));
count_proved(_, _, Acc) -> Acc.

count_none(I, N, Acc) when I < N -> count_none(I + 1, N, Acc + I);
count_none(_, _, Acc) -> Acc.

row(Name, F) ->
    Answer = F(),
    Ts = lists:sort([fresh(fun() -> element(1, timer:tc(F)) end) || _ <- lists:seq(1, ?RUNS)]),
    io:format("~-22s ~10B   (answer ~B)~n", [Name, lists:nth((?RUNS + 1) div 2, Ts), Answer]).

fresh(F) ->
    {Pid, Ref} = spawn_monitor(fun() -> exit({done, F()}) end),
    receive {'DOWN', Ref, process, Pid, {done, R}} -> R end.
