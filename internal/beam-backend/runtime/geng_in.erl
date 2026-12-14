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
         uint64/2, bigint/2, float/2, float32/2, bool/2, char/2, string/2, bytes/2,
         unit/2, never/2, array/3, tuple/2, fn/4, fn_out/4, crash/3]).
-export([dict_out/3, set_out/2, array_out/1]).
-export([dict_in/5, set_in/4, cmp_plain/2, cmp_float/2, cmp_array/3, no_value/1]).
-export([dict_kept/5, set_kept/4, fun_kept/2, task_kept/2, string_kept/2, touches/2]).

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

%% Dgmk30's `BigInt`: any integer, as it is.
bigint(_, V) when erlang:is_integer(V) -> V;
bigint(W, V) -> crash(W, V, <<"BigInt">>).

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
-spec array(binary(), term(), fun((binary(), term()) -> term())) -> geng_prim:arr().
array(W, V, Element) when erlang:is_tuple(V) ->
    erlang:list_to_tuple([Element(W, X) || X <- erlang:tuple_to_list(V)]);
%% A tree (m3-pushlast.md §PL20), which only Geng's own state can hold: what an
%% upgrade migrates (D458). It may be past the largest tuple (D717).
array(W, [{N, _, _, _, _}] = V, Element) when erlang:is_integer(N) ->
    geng_prim:arr_from_list([Element(W, X) || X <- tree_list(W, V)]);
array(W, V, _) ->
    crash(W, V, <<"Array, which is a tuple">>).

%% An `Array` on its way out whose elements go out as they are: a tuple is what
%% Erlang gets already, and a tree (m3-pushlast.md §PL20) is made one.
-spec array_out(geng_prim:arr()) -> tuple().
array_out(V) when erlang:is_tuple(V) -> V;
array_out(V) -> erlang:list_to_tuple(geng_prim:arr_to_list(V)).

%% An `Array` whose element type is a type variable: its elements are believed
%% (D200), and only the tuple is checked.
-spec tuple(binary(), term()) -> geng_prim:arr().
tuple(_, V) when erlang:is_tuple(V) -> V;
tuple(W, [{N, _, _, _, _}] = V) when erlang:is_integer(N) -> geng_prim:arr_from_list(tree_list(W, V));
tuple(W, V) -> crash(W, V, <<"Array, which is a tuple">>).

%% A tree's elements. Anything shaped like one came in before as it was, and
%% a malformed one went wrong inside Geng later, wherever it was first read
%% (the review of 2026-11-21, its BEAM lows). Now it is read here, by the walk
%% Geng's own code reads with, and must give its count of elements; what fails
%% is refused at the boundary. What Geng gets is rebuilt from the elements, so
%% it is well formed whatever the tree's unused slots held.
-spec tree_list(binary(), term()) -> [term()].
tree_list(W, [{N, _, _, _, _}] = V) ->
    try geng_prim:arr_to_list(V) of
        L when N >= 0, erlang:length(L) =:= N -> L;
        _ -> crash(W, V, <<"Array, a tuple or a well-formed tree">>)
    catch
        _:_ -> crash(W, V, <<"Array, a tuple or a well-formed tree">>)
    end.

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
%% `Out` converts what the function answers on its way out (D420, D425), and
%% is the identity where nothing in the answer is a `Dict` or a `Set`.
-spec fn_out(binary(), fun((term()) -> term()), [fun((binary(), term()) -> term())],
             fun((term()) -> term())) -> term().
fn_out(_, F, [], Out) ->
    Out(F);
fn_out(W, F, [Arg], Out) ->
    fun(X) -> Out(F(Arg(W, X))) end;
fn_out(W, F, [Arg | Args], Out) ->
    fun(X) -> fn_out(W, F(Arg(W, X)), Args, Out) end.

%% A `Dict` going out to Erlang is a map from each key to its value, each
%% converted by `Key` and `Value` (D420).
-spec dict_out(term(), fun((term()) -> term()), fun((term()) -> term())) -> map().
dict_out(Tree, Key, Value) ->
    dict_out(Tree, Key, Value, #{}).

dict_out(rBEmpty_gren_builtin, _, _, Map) ->
    Map;
%% A node is D443's flat tuple, its record's fields in alphabetical order:
%% color, key, left, right, value.
dict_out({rBNode_gren_builtin, _Color, K, L, R, V}, Key, Value, Map) ->
    dict_out(R, Key, Value, dict_out(L, Key, Value, Map#{Key(K) => Value(V)})).

%% A `Set` going out is a map from each member to `[]`, which is what
%% `sets:from_list(Members, [{version, 2}])` builds (D420).
-spec set_out(term(), fun((term()) -> term())) -> map().
set_out({set_gren_builtin, Tree}, Member) ->
    dict_out(Tree, Member, fun(_) -> [] end).

%% A `Dict` coming in is an Erlang map (D420). Each key and value is checked,
%% and the tree is built from the entries in the order the key's comparison
%% gives, which is what `Ord` gives in Geng (D425): the comparison is
%% generated from the key's type by `Geng.Beam.Inbound`.
%%
%% Two keys the comparison calls equal are one entry, and the later of them
%% wins, as it would if `Dict.set` were folded over them.
-spec dict_in(binary(), term(), fun((binary(), term()) -> term()),
              fun((binary(), term()) -> term()), fun((term(), term()) -> integer())) -> term().
dict_in(W, V, Key, Value, Cmp) when erlang:is_map(V) ->
    Entries = [{Key(W, K), Value(W, Val)} || {K, Val} <- maps:to_list(V)],
    Sorted = one_per_key(lists:sort(fun({A, _}, {B, _}) -> Cmp(A, B) =< 0 end, Entries), Cmp),
    tree(Sorted);
dict_in(W, V, _, _, _) ->
    crash(W, V, <<"Dict, which is a map">>).

%% A `Set` coming in is a map whose keys are its members, whatever it maps
%% them to: `sets:from_list(L, [{version, 2}])` maps each to `[]`.
-spec set_in(binary(), term(), fun((binary(), term()) -> term()),
             fun((term(), term()) -> integer())) -> term().
set_in(W, V, Member, Cmp) when erlang:is_map(V) ->
    Members = [Member(W, K) || K <- maps:keys(V)],
    Sorted = one_per_key([{K, #{}} || K <- lists:sort(fun(A, B) -> Cmp(A, B) =< 0 end, Members)], Cmp),
    {set_gren_builtin, tree(Sorted)};
set_in(W, V, _, _) ->
    crash(W, V, <<"Set, which is a map">>).

%% D458 · What an upgrade reads a value of the build before with
%% (`Migrate`, m2-beam-toptier.md §TT28): a `Dict` or a `Set` as Geng holds it,
%% `core`'s red-black tree, each key and value checked and the tree built again
%% under this build's comparator, since a key type's order can have changed.
-spec dict_kept(binary(), term(), fun((binary(), term()) -> term()),
                fun((binary(), term()) -> term()), fun((term(), term()) -> integer())) -> term().
dict_kept(W, V, Key, Value, Cmp) ->
    Entries = [{Key(W, K), Value(W, Val)} || {K, Val} <- entries(W, V, V, [])],
    tree(one_per_key(lists:sort(fun({A, _}, {B, _}) -> Cmp(A, B) =< 0 end, Entries), Cmp)).

-spec set_kept(binary(), term(), fun((binary(), term()) -> term()),
               fun((term(), term()) -> integer())) -> term().
set_kept(W, {set_gren_builtin, Tree}, Member, Cmp) ->
    Members = [Member(W, K) || {K, _} <- entries(W, Tree, Tree, [])],
    {set_gren_builtin, tree(one_per_key([{K, #{}} || K <- lists:sort(fun(A, B) -> Cmp(A, B) =< 0 end, Members)], Cmp))};
set_kept(W, V, _, _) ->
    crash(W, V, <<"Set, which is Geng's tree">>).

%% A tree's entries in order: D443's flat node, its record's fields in
%% alphabetical order (color, key, left, right, value).
entries(_, rBEmpty_gren_builtin, _, Acc) ->
    Acc;
entries(W, {rBNode_gren_builtin, _, K, L, R, Val}, Whole, Acc) ->
    entries(W, L, Whole, [{K, Val} | entries(W, R, Whole, Acc)]);
entries(W, _, Whole, _) ->
    crash(W, Whole, <<"Dict, which is Geng's tree">>).

%% A `String` of the build before, as Geng holds it: one binary, or, from
%% `geng_limits:str_parts_from()` bytes on, two parts, `{gs, Rev, Back}`
%% (D608), which `string/2` refuses since no value from Erlang is one. A
%% server whose state held a long string built by prepending lost the state
%% at every upgrade (review-2026-11-21 E3). The two parts are made one binary
%% and checked as one from Erlang is, which a `String` of either form may be.
-spec string_kept(binary(), term()) -> binary().
string_kept(W, {gs, Rev, Back} = V) when erlang:is_binary(Rev), erlang:is_binary(Back) ->
    string(W, geng_prim:str_flat(V));
string_kept(W, V) ->
    string(W, V).

%% A function or a task of the build before is kept only when none of its
%% code is code the upgrade reloads, which `geng_upgrade` puts in the process
%% dictionary as `geng_reloaded` while the check runs: a reloaded module's old
%% code is purged once the upgrade is done, and a function of it is `badfun`
%% then (§TT25.4). Outside an upgrade nothing is reloaded.
-spec fun_kept(binary(), term()) -> term().
fun_kept(W, V) when erlang:is_function(V) ->
    kept_unless_reloaded(W, V, <<"a function whose code the upgrade reloads">>);
fun_kept(W, V) ->
    crash(W, V, <<"a function">>).

-spec task_kept(binary(), term()) -> term().
task_kept(W, V) ->
    kept_unless_reloaded(W, V, <<"a Task whose code the upgrade reloads">>).

kept_unless_reloaded(W, V, Says) ->
    Reloaded = case erlang:get(geng_reloaded) of
        undefined -> [];
        Modules -> Modules
    end,
    case touches(V, Reloaded) of
        true -> crash(W, V, Says);
        false -> V
    end.

%% Whether a term holds a function of one of the modules: a local fun's term
%% names the module whose code made it, and what it closed over is looked
%% through too.
-spec touches(term(), [module()]) -> boolean().
touches(_, []) ->
    false;
touches(Term, Modules) when erlang:is_function(Term) ->
    case erlang:fun_info(Term, type) of
        {type, local} ->
            {module, M} = erlang:fun_info(Term, module),
            {env, Env} = erlang:fun_info(Term, env),
            lists:member(M, Modules) orelse touches(Env, Modules);
        {type, external} ->
            false
    end;
touches(Term, Modules) when erlang:is_tuple(Term) ->
    touches(erlang:tuple_to_list(Term), Modules);
touches([H | T], Modules) ->
    touches(H, Modules) orelse touches(T, Modules);
touches(Term, Modules) when erlang:is_map(Term) ->
    touches(maps:to_list(Term), Modules);
touches(_, _) ->
    false.

one_per_key([{K1, _} = First, {K2, _} = Second | Rest], Cmp) ->
    case Cmp(K1, K2) of
        0 -> one_per_key([Second | Rest], Cmp);
        _ -> [First | one_per_key([Second | Rest], Cmp)]
    end;
one_per_key(Entries, _) ->
    Entries.

%% Sorted entries as the left-leaning red-black tree `core`'s `Dict` keeps,
%% which is a 2-3 tree: a 2-node is a black node, and a 3-node a black node
%% whose left child is red, so no red node is a right child and none has a
%% red child (review-2026-11-21 E1). `Dict.remove`'s `removeMin` and
%% `moveRedLeft` rely on both. A tree of black height H holds from 2^H - 1 to
%% 3^H - 1 entries; each subtree is given H's 2-node when its entries less one
%% fit two children of height H - 1, and a 3-node otherwise, the entries
%% spread as evenly as the children allow. It was built with the deepest
%% level red, more entries on the right, so a red node was a right child, or
%% one of two red children, and removing one key could lose another.
tree(Entries) ->
    N = erlang:length(Entries),
    {Tree, []} = subtree(Entries, N, levels(N)),
    Tree.

%% The largest H with 2^H - 1 =< N.
levels(N) -> levels(N + 1, 0).
levels(1, Found) -> Found;
levels(N, Found) -> levels(N bsr 1, Found + 1).

pow3(0) -> 1;
pow3(K) -> 3 * pow3(K - 1).

subtree(Entries, 0, 0) ->
    {rBEmpty_gren_builtin, Entries};
subtree(Entries, N, H) ->
    Most = pow3(H - 1) - 1,
    case N - 1 =< 2 * Most of
        true ->
            Left = N - 1 - (N - 1) div 2,
            {Before, [{K, V} | Rest]} = subtree(Entries, Left, H - 1),
            {After, Tail} = subtree(Rest, N - 1 - Left, H - 1),
            {{rBNode_gren_builtin, black, K, Before, After, V}, Tail};
        false ->
            M = N - 2,
            Q = M div 3,
            R = M rem 3,
            A = Q + erlang:min(R, 1),
            B = Q + erlang:max(R - 1, 0),
            {C1, [{K1, V1} | Rest1]} = subtree(Entries, A, H - 1),
            {C2, [{K2, V2} | Rest2]} = subtree(Rest1, B, H - 1),
            {C3, Tail} = subtree(Rest2, M - A - B, H - 1),
            Red = {rBNode_gren_builtin, red, K1, C1, C2, V1},
            {{rBNode_gren_builtin, black, K2, Red, C3, V2}, Tail}
    end.

%% `classes.md` §2.2's order for the key types whose `Ord` instance `core`
%% writes and Erlang's own order matches: an integer, a `String` (a binary,
%% and UTF-8's byte order is code point order), a `Char` and a `Bool`.
-spec cmp_plain(term(), term()) -> integer().
cmp_plain(A, B) when A < B -> -1;
cmp_plain(A, B) when A > B -> 1;
cmp_plain(_, _) -> 0.

%% `Ord Float`, which puts a NaN after every number and calls two NaNs equal.
-spec cmp_float(term(), term()) -> integer().
cmp_float(A, B) ->
    case {geng_prim:f64_isnan(A), geng_prim:f64_isnan(B)} of
        {true, true} -> 0;
        {true, false} -> 1;
        {false, true} -> -1;
        {false, false} ->
            case geng_prim:f64_lt(A, B) of
                true -> -1;
                false ->
                    case geng_prim:f64_lt(B, A) of
                        true -> 1;
                        false -> 0
                    end
            end
    end.

%% `Ord (Array a)`: element by element, and a prefix is before what it is a
%% prefix of.
-spec cmp_array(tuple(), tuple(), fun((term(), term()) -> integer())) -> integer().
cmp_array(A, B, Element) ->
    cmp_array(A, B, Element, 1, erlang:min(erlang:tuple_size(A), erlang:tuple_size(B))).

cmp_array(A, B, _, Index, Shared) when Index > Shared ->
    cmp_plain(erlang:tuple_size(A), erlang:tuple_size(B));
cmp_array(A, B, Element, Index, Shared) ->
    case Element(erlang:element(Index, A), erlang:element(Index, B)) of
        0 -> cmp_array(A, B, Element, Index + 1, Shared);
        Order -> Order
    end.

%% The continuation an implementation is handed where the type at it is a
%% variable nothing in the row supplies (D421's second kind): a `Task`'s
%% failure, or the value of a row that never answers. Calling it is a
%% boundary crash naming the extern, since no term could be right there.
-spec no_value(binary()) -> fun((term()) -> no_return()).
no_value(Where) ->
    fun(Given) -> crash(Where, Given, <<"a value, since the extern's type leaves this one a variable that nothing supplies">>) end.
