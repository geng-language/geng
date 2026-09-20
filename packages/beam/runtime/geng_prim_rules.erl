%% `geng_prim` held to `docs/core.md` C13 and `docs/arithmetic.md`, primitive by
%% primitive.
%%
%% A primitive is the raw operation and its preconditions are the frontend's, so
%% what a row here states is the *edge*: what wrapping does at the width's
%% boundary, which way a truncating divide rounds a negative, what a zero-fill
%% right shift does to a negative, and that an `Array` primitive is a tuple
%% operation with the index base Core uses. Those are the answers a corpus
%% program reaches only by accident and a backend gets wrong on purpose-built
%% inputs, which is why they are written down rather than left to
%% `accept/console-write`.
%%
%% Every row names the JavaScript the JS backend emits for the same primitive,
%% because agreeing with it is the claim: `harness/run.py` compares the two
%% targets' observable output, and a primitive that differs at an edge is a
%% divergence that shows up in one corpus case a year from now.
%%
%% `harness/beam.py` compiles and runs this. `main/0` halts 0 when every row
%% holds and 1 otherwise. §BM17.8's fifth commit brings the other 166
%% primitives, a group at a time, and each group arrives with its rows.

-module(geng_prim_rules).
-export([main/0]).

-define(ROWS, geng_prim_rules_rows).

start() -> put(?ROWS, {0, 0}), ok.

row(Name, Expected, Fun) ->
    Got = (catch Fun()),
    {Ok, Bad} = get(?ROWS),
    case Got of
        Expected ->
            put(?ROWS, {Ok + 1, Bad}),
            io:format("ok   ~s~n", [Name]);
        _ ->
            put(?ROWS, {Ok, Bad + 1}),
            io:format("FAIL ~s~n     wanted ~p~n     got    ~p~n", [Name, Expected, Got])
    end.

%% ---- IntOp I32 ---------------------------------------------------------------
%%
%% A6: every operation wraps to 32 bits two's complement, which is what
%% JavaScript's `| 0` does after each of these.

int_rows() ->
    row("i32_add: ordinary", 7, fun() -> geng_prim:i32_add(3, 4) end),
    %% `(2147483647 + 1) | 0` is -2147483648 in JavaScript. An Erlang integer
    %% would have been 2147483648, which is the whole reason `wrap32` exists.
    row("i32_add: wraps at the top", -2147483648,
        fun() -> geng_prim:i32_add(2147483647, 1) end),
    row("i32_add: wraps at the bottom", 2147483647,
        fun() -> geng_prim:i32_add(-2147483648, -1) end),

    %% Truncating divide: toward zero on both signs, as `(a / b) | 0` is.
    row("i32_div: truncates toward zero, positive", 3, fun() -> geng_prim:i32_div(7, 2) end),
    row("i32_div: truncates toward zero, negative", -3, fun() -> geng_prim:i32_div(-7, 2) end),
    row("i32_div: negative divisor", -3, fun() -> geng_prim:i32_div(7, -2) end),
    %% The one division that does not fit: `-2147483648 / -1` is 2147483648,
    %% and `| 0` brings it back to where it started.
    row("i32_div: the overflowing quotient wraps", -2147483648,
        fun() -> geng_prim:i32_div(-2147483648, -1) end),

    %% A2/A3 are Geng's: a zero divisor never reaches here, and this states that
    %% this module is allowed to treat it as unreachable rather than that it
    %% answers something.
    row("i32_div: a zero divisor is a precondition, not an answer", true,
        fun() ->
            case (catch geng_prim:i32_div(1, 0)) of
                {'EXIT', {badarith, _}} -> true;
                _ -> false
            end
        end),

    row("i32_eq: is Erlang's =:= and not ==", false, fun() -> geng_prim:i32_eq(1, 2) end),
    row("i32_eq: equal", true, fun() -> geng_prim:i32_eq(-5, -5) end),
    row("i32_lt: signed", true, fun() -> geng_prim:i32_lt(-1, 0) end),
    row("i32_lt: not equal-or-less", false, fun() -> geng_prim:i32_lt(0, 0) end),

    row("i32_and: ordinary", 4, fun() -> geng_prim:i32_and(12, 5) end),
    %% Erlang's `band` sign-extends both operands forever, so a negative left
    %% operand is already the 32-bit answer; `-1 & 255` is 255 on both runtimes.
    row("i32_and: a negative operand", 255, fun() -> geng_prim:i32_and(-1, 255) end),
    row("i32_and: two negatives stay negative", -2,
        fun() -> geng_prim:i32_and(-1, -2) end),

    %% A11: `>>>`. The value is read as unsigned before the shift and as signed
    %% after it, so a shift of nought is not the identity on a negative.
    row("i32_ushr: fills with zeroes", 2147483647,
        fun() -> geng_prim:i32_ushr(-1, 1) end),
    row("i32_ushr: of nought is the unsigned reading", -1,
        fun() -> geng_prim:i32_ushr(-1, 0) end),
    row("i32_ushr: positive", 3, fun() -> geng_prim:i32_ushr(7, 1) end),
    row("i32_ushr: the whole width but one", 1,
        fun() -> geng_prim:i32_ushr(-2147483648, 31) end),
    ok.

%% ---- StrOp -------------------------------------------------------------------
%%
%% §Z2: a `String` is a UTF-8 binary, so appending is appending bytes -- which
%% is the operation JavaScript cannot do, since its strings are UTF-16 and it
%% appends code units.

str_rows() ->
    row("str_append: two binaries", <<"abcdef">>,
        fun() -> geng_prim:str_append(<<"abc">>, <<"def">>) end),
    row("str_append: the empty string on either side", <<"abc">>,
        fun() -> geng_prim:str_append(geng_prim:str_append(<<>>, <<"abc">>), <<>>) end),
    %% A codepoint's bytes are not split by an append, and an append does not
    %% normalize: `e` + U+0301 stays two codepoints.
    row("str_append: does not normalize or re-encode", <<"e", 16#CC, 16#81>>,
        fun() -> geng_prim:str_append(<<"e">>, <<16#CC, 16#81>>) end),
    ok.

%% ---- ArrOp -------------------------------------------------------------------
%%
%% C7: an `Array` is a flat Erlang tuple, so `arr_get` is `element/2` and the
%% index Core uses is 0-based where Erlang's is 1-based.

arr_rows() ->
    row("arr_length: counts elements", 3, fun() -> geng_prim:arr_length({1, 2, 3}) end),
    row("arr_length: the empty array", 0, fun() -> geng_prim:arr_length({}) end),
    row("arr_get: is 0-based", 10, fun() -> geng_prim:arr_get({10, 20, 30}, 0) end),
    row("arr_get: the last element", 30, fun() -> geng_prim:arr_get({10, 20, 30}, 2) end),

    row("arr_slice: a middle run", {20, 30},
        fun() -> geng_prim:arr_slice({10, 20, 30, 40}, 1, 3) end),
    row("arr_slice: the whole array", {10, 20},
        fun() -> geng_prim:arr_slice({10, 20}, 0, 2) end),
    row("arr_slice: an empty run", {},
        fun() -> geng_prim:arr_slice({10, 20}, 1, 1) end),

    row("arr_append: in order", {1, 2, 3, 4},
        fun() -> geng_prim:arr_append({1, 2}, {3, 4}) end),
    row("arr_append: with an empty side", {1, 2},
        fun() -> geng_prim:arr_append({1, 2}, {}) end),
    %% An `Array` of one and a one-field constructor are the same term, which
    %% §3.3 of the prototype accepts and `Debug.toString` is where it is paid.
    %% This row is here so that the cost is stated rather than discovered.
    row("arr_append: a one-element array is a one-element tuple", {7},
        fun() -> geng_prim:arr_append({}, {7}) end),
    ok.

%% ---- TaskOp ------------------------------------------------------------------
%%
%% The scheduler owns the node; what this states is that the primitive's name is
%% the door to it, so that an emitted `EPrim` needs no table.

task_rows() ->
    row("task_succeed: is the scheduler's node", {succeed, 1},
        fun() -> geng_prim:task_succeed(1) end),
    row("task_and_then: continuation first, task second", {and_then, k, {succeed, 1}},
        fun() -> geng_prim:task_and_then(k, geng_prim:task_succeed(1)) end),
    %% And it runs: `Task.andThen` on the JavaScript side is the same order, and
    %% a continuation is a Geng function value applied to one argument (C3).
    row("task_and_then: runs", {ok, 2},
        fun() ->
            geng_rt:run(
                geng_prim:task_and_then(
                    fun(V) -> geng_prim:task_succeed(V + 1) end,
                    geng_prim:task_succeed(1)))
        end),
    ok.

main() ->
    io:format("geng_prim against core.md C13, on OTP ~s~n",
              [erlang:system_info(otp_release)]),
    start(),
    int_rows(),
    str_rows(),
    arr_rows(),
    task_rows(),
    {Ok, Bad} = get(?ROWS),
    io:format("~n~p rows: ~p held, ~p failed~n", [Ok + Bad, Ok, Bad]),
    halt(case Bad of 0 -> 0; _ -> 1 end).
