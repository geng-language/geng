%% Core's primitives on the BEAM (docs/core.md C13, geng-lang m2-beam.md
%% §BM19.4).
%%
%% `Core.Prim` is 179 operations on the types a backend owns, and this module is
%% one exported function per operation, named exactly as `Core.Prim.primName`
%% names it -- so the BEAM backend's emission for an `EPrim` is a call to
%% `geng_prim` with the primitive's own name on it, and nothing here needs a
%% table.
%%
%% **Nothing is inlined into emitted code**, which is the prototype's rule for a
%% first implementation and the reason it gives is the one that matters: the
%% inlined fast path and the fallback have to agree, or there is no fast path.
%% `i32_div` is where that bites -- Geng truncates toward zero and answers on a
%% precondition of a non-zero divisor, while Erlang's `div` raises `badarith` --
%% and it is where the JavaScript backend's own inlining went wrong first.
%%
%% **A primitive is the raw operation.** A2's totalized `Eq Float`, A3's
%% zero-divisor rule, A4's shift clamping and A6's `checked*` family are Geng
%% source over these, so a precondition here is a precondition: an in-range
%% index, a non-zero divisor, a shift count in `[0, width)`. `core`'s wrappers
%% guard every one and user code cannot name a primitive, so a violation is
%% unreachable and this module may treat it as such.
%%
%% The representations are §BM17.3's: an `Int` is an integer masked to 32 bits
%% after every operation, a `String` is a UTF-8 binary, an `Array` is a flat
%% tuple, a `Bool` is Erlang's own `true`/`false`, and a `Task` is the
%% scheduler's node, which is why the `task_` group is `geng_rt`'s with the
%% `Array`/list conversions its list-shaped arguments need.
%%
%% Every BIF is written fully qualified, because `no_auto_import` in the emitted
%% modules is a blanket one and the same discipline here costs nothing.

-module(geng_prim).
-compile([no_auto_import]).

%% IntOp I32 -- what `accept/console-write` reaches. The other 58 rows of the
%% group are §BM17.8's fifth commit.
-export([i32_add/2, i32_div/2, i32_eq/2, i32_lt/2, i32_and/2, i32_ushr/2]).

%% StrOp, ArrOp.
-export([str_append/2, arr_length/1, arr_get/2, arr_slice/3, arr_append/2]).

%% TaskOp: the scheduler's, adapted where Geng's `Array` meets Erlang's list.
-export([task_succeed/1, task_and_then/2]).

-define(WIDTH32, 16#100000000).
-define(SIGN32, 16#80000000).

%% -- IntOp I32 ---------------------------------------------------------------
%%
%% A6: arithmetic wraps. Erlang integers are arbitrary precision, so every
%% result is brought back into two's-complement 32 bits by hand, which is what
%% JavaScript's `| 0` does for the same primitives.

i32_add(A, B) -> wrap32(A + B).

%% Truncating divide with a non-zero divisor as a precondition. Erlang's `div`
%% truncates toward zero, as JavaScript's `(a / b) | 0` does, so only the
%% zero case differs and Geng's `//` has already handled it (A3). The wrap is
%% not decoration: `-2147483648 div -1` is 2147483648 and does not fit.
i32_div(A, B) -> wrap32(A div B).

i32_eq(A, B) -> A =:= B.

i32_lt(A, B) -> A < B.

%% `band` on two 32-bit two's-complement integers is already the 32-bit answer,
%% because Erlang's bitwise operators work on an infinite sign extension; the
%% wrap is there so that the claim is the type's and not the argument's.
i32_and(A, B) -> wrap32(A band B).

%% JavaScript's `>>>`: the value read as unsigned, shifted, and read back as
%% signed. `arithmetic.md` A11 binds both right shifts on an unsigned type to
%% this one, and A4 clamps the count in Geng, so the count is in `[0, 32)`.
i32_ushr(A, B) -> wrap32((A band 16#FFFFFFFF) bsr B).

wrap32(N) -> ((N + ?SIGN32) band (?WIDTH32 - 1)) - ?SIGN32.

%% -- StrOp -------------------------------------------------------------------

str_append(A, B) -> <<A/binary, B/binary>>.

%% -- ArrOp -------------------------------------------------------------------
%%
%% `core.md` publishes the JavaScript cost model for `Array`, and an Erlang
%% tuple reproduces it: `element/2` is O(1), building a new one is O(n).

arr_length(A) -> erlang:tuple_size(A).

%% Precondition: `0 =< I < length`.
arr_get(A, I) -> erlang:element(I + 1, A).

%% Precondition: `0 =< From =< To =< length`.
arr_slice(A, From, To) ->
    erlang:list_to_tuple(lists:sublist(erlang:tuple_to_list(A), From + 1, To - From)).

arr_append(A, B) ->
    erlang:list_to_tuple(erlang:tuple_to_list(A) ++ erlang:tuple_to_list(B)).

%% -- TaskOp ------------------------------------------------------------------
%%
%% The scheduler owns these nodes (§E18), so each is `geng_rt`'s under the same
%% name. They are routed through here rather than emitted as `geng_rt:` calls so
%% that one rule covers every primitive there is, and because the group's
%% list-shaped members -- `task_concurrent` and `task_race` -- take and answer
%% Erlang lists where Geng has an `Array`, and that conversion is a primitive's
%% job and not the scheduler's.

task_succeed(V) -> geng_rt:task_succeed(V).

task_and_then(K, T) -> geng_rt:task_and_then(K, T).
