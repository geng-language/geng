%% F3's inbound normalization on the BEAM (docs/ffi.md F3, geng-lang
%% m2-interop.md D401, §EI14).
%%
%% A value Erlang hands to Geng is checked against its declared type before any
%% Geng code sees it: the arguments of a root an Erlang program calls (D399),
%% and what an `erlang` extern answers, whether as a pure result, through
%% `Succeed` or `Fail`, as the argument of a Geng function it calls back, or as
%% an event it emits into a `Source`. The rows here are F3's table for the
%% scalars. The emitter composes them for everything else, from the declared
%% type, because a record's fields and a custom type's constructors are the
%% program's and not this module's.
%%
%% Two outcomes, and F3 says which is which. A value of the right kind that is
%% out of range is **masked** the way D2 wraps an operation that overflows: an
%% `Int` of 2^40 is the `Int` 0, as `2^40 |> wrap` would be in Geng. A value of
%% the wrong kind, or one no Geng value can be (a `String` that is not UTF-8, a
%% `Char` that is a surrogate), is a **boundary crash**, raised as
%%
%%     {geng_boundary, Where, Given, Says}
%%
%% where `Where` names the call and the argument or result, `Given` is the term
%% itself, and `Says` is what the declared type admits. It is raised where the
%% value comes in, so the report names the boundary rather than whichever
%% primitive first tripped over the value.
%%
%% An `Int` is an Erlang integer. A float is not one, even a whole one, and is
%% a crash: JavaScript's wrapper truncates a `number` with `| 0` because a
%% JavaScript number is both, and Erlang keeps them apart.

-module(geng_in).
-compile([no_auto_import]).

-export([int/2, uint32/2, int8/2, uint8/2, int16/2, uint16/2, int64/2,
         uint64/2, float/2, float32/2, bool/2, char/2, string/2, bytes/2,
         unit/2, never/2, array/3, tuple/2, fn/4, fn_out/3, crash/3]).

-define(SIGN32, 16#80000000).
-define(SIGN64, 16#8000000000000000).

-spec crash(binary(), term(), binary()) -> no_return().
crash(Where, Given, Says) ->
    erlang:error({geng_boundary, Where, Given, Says}).

-spec int(binary(), term()) -> integer().
int(_, V) when erlang:is_integer(V), V >= -?SIGN32, V < ?SIGN32 -> V;
int(_, V) when erlang:is_integer(V) -> ((V + ?SIGN32) band 16#FFFFFFFF) - ?SIGN32;
int(W, V) -> crash(W, V, <<"Int">>).

-spec uint32(binary(), term()) -> non_neg_integer().
uint32(_, V) when erlang:is_integer(V) -> V band 16#FFFFFFFF;
uint32(W, V) -> crash(W, V, <<"UInt32">>).

-spec int8(binary(), term()) -> integer().
int8(_, V) when erlang:is_integer(V) -> ((V + 16#80) band 16#FF) - 16#80;
int8(W, V) -> crash(W, V, <<"Int8">>).

-spec uint8(binary(), term()) -> non_neg_integer().
uint8(_, V) when erlang:is_integer(V) -> V band 16#FF;
uint8(W, V) -> crash(W, V, <<"UInt8">>).

-spec int16(binary(), term()) -> integer().
int16(_, V) when erlang:is_integer(V) -> ((V + 16#8000) band 16#FFFF) - 16#8000;
int16(W, V) -> crash(W, V, <<"Int16">>).

-spec uint16(binary(), term()) -> non_neg_integer().
uint16(_, V) when erlang:is_integer(V) -> V band 16#FFFF;
uint16(W, V) -> crash(W, V, <<"UInt16">>).

-spec int64(binary(), term()) -> integer().
int64(_, V) when erlang:is_integer(V), V >= -?SIGN64, V < ?SIGN64 -> V;
int64(_, V) when erlang:is_integer(V) -> ((V + ?SIGN64) band 16#FFFFFFFFFFFFFFFF) - ?SIGN64;
int64(W, V) -> crash(W, V, <<"Int64">>).

-spec uint64(binary(), term()) -> non_neg_integer().
uint64(_, V) when erlang:is_integer(V) -> V band 16#FFFFFFFFFFFFFFFF;
uint64(W, V) -> crash(W, V, <<"UInt64">>).

%% A1's four values: a float, or one of the three atoms Erlang's floats cannot
%% hold. Anything else, an integer included, is a crash (F3's `Float on BEAM`).
-spec float(binary(), term()) -> float() | nan | infinity | neg_infinity.
float(_, V) when erlang:is_float(V) -> V;
float(_, nan) -> nan;
float(_, infinity) -> infinity;
float(_, neg_infinity) -> neg_infinity;
float(W, V) -> crash(W, V, <<"Float, which is a float or nan, infinity or neg_infinity">>).

%% A `Float`, rounded to single precision as A8 rounds one (`geng_prim`'s
%% `f64_to_f32`).
-spec float32(binary(), term()) -> float() | nan | infinity | neg_infinity.
float32(W, V) ->
    try float(W, V) of
        F -> geng_prim:f64_to_f32(F)
    catch
        error:{geng_boundary, _, _, _} ->
            crash(W, V, <<"Float32, which is a float or nan, infinity or neg_infinity">>)
    end.

-spec bool(binary(), term()) -> boolean().
bool(_, true) -> true;
bool(_, false) -> false;
bool(W, V) -> crash(W, V, <<"Bool, which is true or false">>).

-spec char(binary(), term()) -> char().
char(_, V) when erlang:is_integer(V), V >= 0, V < 16#D800 -> V;
char(_, V) when erlang:is_integer(V), V > 16#DFFF, V =< 16#10FFFF -> V;
char(W, V) -> crash(W, V, <<"Char, a code point that is not a surrogate">>).

%% A `String` is a UTF-8 binary, and one that is not well-formed is a crash:
%% no Geng expression makes one, and `String`'s operations assume none exists.
%% `unicode:characters_to_binary/1` is the check, because it is a BIF that
%% walks the binary in C and answers the same binary when it is well-formed
%% (it refuses surrogates and overlong forms, as the UTF-8 in a Geng `String`
%% never has them).
-spec string(binary(), term()) -> binary().
string(W, V) when erlang:is_binary(V) ->
    case unicode:characters_to_binary(V) of
        V -> V;
        _ -> crash(W, V, <<"String, which is well-formed UTF-8">>)
    end;
string(W, V) ->
    crash(W, V, <<"String, which is a UTF-8 binary">>).

-spec bytes(binary(), term()) -> binary().
bytes(_, V) when erlang:is_binary(V) -> V;
bytes(W, V) -> crash(W, V, <<"Bytes, which is a binary">>).

%% `{}`, which D203 ignores wherever it is a result: the implementation had to
%% answer something, and what Geng gets is the value the type says.
-spec unit(binary(), term()) -> #{}.
unit(_, _) -> #{}.

-spec never(binary(), term()) -> no_return().
never(W, V) ->
    crash(W, V, <<"Never, so nothing may be handed in">>).

%% An `Array` is a flat tuple, and each element is checked by `Element`.
-spec array(binary(), term(), fun((binary(), term()) -> term())) -> tuple().
array(W, V, Element) when erlang:is_tuple(V) ->
    erlang:list_to_tuple([Element(W, X) || X <- erlang:tuple_to_list(V)]);
array(W, V, _) ->
    crash(W, V, <<"Array, which is a tuple">>).

%% An `Array` whose element type is a type variable: its elements are believed
%% (D200), and only the tuple is checked.
-spec tuple(binary(), term()) -> tuple().
tuple(_, V) when erlang:is_tuple(V) -> V;
tuple(W, V) -> crash(W, V, <<"Array, which is a tuple">>).

%% A function Erlang hands in where the type says one of `Arity` arguments.
%% A Geng function value is a curried chain of `fun/1`s (C3), so that is what
%% it has to be, and every step of the chain is checked as it is applied, since
%% an Erlang `fun/1` that answers something other than the next `fun/1` is
%% only found out then. What the last step answers comes into Geng, and is
%% checked by `Result`.
-spec fn(binary(), term(), pos_integer(), fun((binary(), term()) -> term())) -> fun((term()) -> term()).
fn(W, V, Arity, Result) when erlang:is_function(V, 1) ->
    chain(W, V, Arity, Result);
fn(W, V, _, _) ->
    crash(W, V, <<"a function, which is a fun of one argument">>).

chain(W, F, 1, Result) ->
    fun(X) -> Result(W, F(X)) end;
chain(W, F, N, Result) ->
    fun(X) ->
        case F(X) of
            G when erlang:is_function(G, 1) -> chain(W, G, N - 1, Result);
            Other -> crash(W, Other, <<"a function, which is a fun of one argument">>)
        end
    end.

%% A Geng function on its way *out* to Erlang, whose arguments will come back
%% in: a root's value entry, or what a root answers when its type has more
%% arrows than its body has parameters (a point-free `total = Array.foldl (+)
%% 0` is `total/0` and answers a function). `Args` is one normalizer per
%% argument, in order, and the chain it answers is curried as the Geng value
%% is (C3), checking each argument as it is applied.
-spec fn_out(binary(), fun((term()) -> term()), [fun((binary(), term()) -> term())]) -> term().
fn_out(_, F, []) ->
    F;
fn_out(W, F, [Arg | Args]) ->
    fun(X) -> fn_out(W, F(Arg(W, X)), Args) end.
