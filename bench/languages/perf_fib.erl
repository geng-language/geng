%% m2-beam-toptier.md §TT10.3: what each speed fix is worth on fib, by hand-editing
%% the Erlang the backend emits for it, one fix a row. Run after run.sh has
%% built geng/lib.otp, with the same VM:
%%
%%     erlc -o driver-ebin perf_fib.erl
%%     erl -noshell -pa driver-ebin geng/lib.otp/ebin -s perf_fib main
-module(perf_fib).
-export([main/0, emitted/1, local/1, inline_prims/1, inline_all/1]).
-define(SIGN32, 16#80000000).
-define(WIDTH32, 16#100000000).
-define(W(N), (((N) + ?SIGN32) band (?WIDTH32 - 1)) - ?SIGN32).

%% as emitted: every operator through core@Basics, the recursion qualified
emitted(N) -> case core@Basics:'lt$s2'(N, 2) of true -> N; false -> core@Basics:'$i$Num$Int$add'(perf_fib:emitted(core@Basics:'$i$Num$Int$sub'(N, 1)), perf_fib:emitted(core@Basics:'$i$Num$Int$sub'(N, 2))) end.
%% fix 3: the recursion local
local(N) -> case core@Basics:'lt$s2'(N, 2) of true -> N; false -> core@Basics:'$i$Num$Int$add'(local(core@Basics:'$i$Num$Int$sub'(N, 1)), local(core@Basics:'$i$Num$Int$sub'(N, 2))) end.
%% fixes 1 and 2 for arithmetic: add and sub as the primitive's expression
inline_prims(N) -> case core@Basics:'lt$s2'(N, 2) of true -> N; false -> ?W(inline_prims(?W(N - 1)) + inline_prims(?W(N - 2))) end.
%% and the comparison as Erlang's operator
inline_all(N) -> case N < 2 of true -> N; false -> ?W(inline_all(?W(N - 1)) + inline_all(?W(N - 2))) end.

main() ->
    [io:format("~-13s ~6B us~n", [F, median(fun() -> perf_fib:F(27) end)]) || F <- [emitted, local, inline_prims, inline_all]],
    halt().
median(F) -> F(), lists:nth(3, lists:sort([element(1, timer:tc(F)) || _ <- lists:seq(1, 5)])).
