%% `gen.js`'s rows through `geng_prim` (`harness/beam-prim-diff/README.md`,
%% `docs/m2-beam.md` §BM19.5).
%%
%% Reads the table `gen.js` wrote, applies the named primitive to the decoded
%% arguments, and compares. Halts 0 when every row agrees and 1 otherwise,
%% printing the first twenty disagreements with the primitive and its
%% arguments, because a wrong coercion is wrong on thousands of rows at once
%% and a full listing would bury the second defect under the first.

-module(check).
-export([main/1]).

-define(SHOWN, 20).

main([File]) ->
    {ok, Bin} = file:read_file(File),
    Lines = binary:split(Bin, <<"\n">>, [global, trim_all]),
    {Bad, Names} = lists:foldl(fun check/2, {[], #{}}, Lines),
    Grown = get_or_zero(shaped_rows),
    io:format("~p rows over ~p primitives: ~p disagreed; ~p run again grown~n",
              [length(Lines), maps:size(Names), length(Bad), Grown]),
    %% Holding the grown shapes is the point of the long values; a run that
    %% grew none has stopped testing them.
    Grown > 0 orelse begin io:format("  no row was run again grown~n"), halt(1) end,
    lists:foreach(
      fun({Name, Args, Want, Got}) ->
              io:format("  ~s(~s): the JavaScript answers ~s, geng_prim ~s~n",
                        [Name, Args, Want, Got])
      end,
      lists:sublist(lists:reverse(Bad), ?SHOWN)),
    halt(case Bad of [] -> 0; _ -> 1 end).

check(Line, {Bad, Names}) ->
    [Name, Args, Want] = binary:split(Line, <<"\t">>, [global]),
    Fun = binary_to_atom(Name, utf8),
    Decoded = [decode(A) || A <- binary:split(Args, <<"|">>, [global])],
    Got = encode(apply_prim(Fun, Decoded)),
    Seen = Names#{Name => true},
    %% A long argument again in the shape the BEAM gives it once it has grown:
    %% an array as a tree and a string as two parts (review-2026-11-21 E6).
    %% The JavaScript has one shape, so both answers are held to its one.
    Shaped = [shaped(Fun, A) || A <- Decoded],
    GotShaped =
        case Shaped =:= Decoded of
            true -> Got;
            false ->
                put(shaped_rows, get_or_zero(shaped_rows) + 1),
                encode(apply_prim(Fun, Shaped))
        end,
    case Got =:= Want andalso GotShaped =:= Want of
        true -> {Bad, Seen};
        false when Got =/= Want -> {[{Name, Args, Want, Got} | Bad], Seen};
        false -> {[{Name, Args, Want, <<"(grown) ", GotShaped/binary>>} | Bad], Seen}
    end.

get_or_zero(K) -> case get(K) of undefined -> 0; V -> V end.

%% An array argument past `arr_tree_from()` made a tree by a short append, and
%% a string argument past `str_parts_from()` made two parts by appending all
%% but its first character to it; only for the primitives that take one, since
%% bytes travel as binaries too.
shaped(Fun, A) when erlang:is_tuple(A) ->
    N = erlang:tuple_size(A),
    case is_prefix(<<"arr_">>, Fun) andalso N >= geng_limits:arr_tree_from() of
        true ->
            [_ | _] = geng_prim:arr_append(erlang:list_to_tuple(lists:droplast(erlang:tuple_to_list(A))), {erlang:element(N, A)});
        false -> A
    end;
shaped(Fun, A) when erlang:is_binary(A) ->
    Takes = lists:member(Fun, [str_length, str_to_utf8, str_append, str_eq, str_cmp, str_foldl, str_foldr]),
    case Takes andalso erlang:byte_size(A) >= geng_limits:str_parts_from() of
        true ->
            <<C/utf8, Rest/binary>> = A,
            {gs, _, _} = geng_prim:str_append(<<C/utf8>>, Rest);
        false -> A
    end;
shaped(_, A) -> A.

is_prefix(P, Fun) -> binary:longest_common_prefix([P, atom_to_binary(Fun)]) =:= byte_size(P).

%% The two folds take a Geng function, which a table of text cannot carry, so
%% the differential fixes one: `acc * 1000003 + codepoint` in `Int`
%% arithmetic, which no reordering of the characters can answer twice. What is
%% compared is then the order they arrive in and the codepoint each one is,
%% which is the whole of what the primitive decides.

%% `bt_build` and `tr_build`/`tr_reverse` are compositions and not primitives,
%% because a transient is a `DataView` on one backend and a tagged tuple on the
%% other and neither travels as a row. What travels is the pipeline each one
%% exists for.

apply_prim(bt_build, [Size | Writes]) ->
    geng_prim:bt_to_bytes(
      lists:foldl(fun({At, Chunk}, T) -> geng_prim:bt_set_bytes(T, At, Chunk) end,
                  geng_prim:bt_new(Size), Writes));
apply_prim(bt_build_u8, [Size | Writes]) ->
    geng_prim:bt_to_bytes(
      lists:foldl(fun({At, V}, T) -> geng_prim:bt_set_u8(T, At, V) end,
                  geng_prim:bt_new(Size), Writes));
apply_prim(bt_length_run, [Size | Writes]) ->
    geng_prim:bt_length(
      lists:foldl(fun({At, Chunk}, T) -> geng_prim:bt_set_bytes(T, At, Chunk) end,
                  geng_prim:bt_new(Size), Writes));
apply_prim(tr_build, [A]) ->
    geng_prim:tr_to_array(
      lists:foldl(fun(V, T) -> geng_prim:tr_push(T, V) end,
                  geng_prim:tr_new(erlang:tuple_size(A)),
                  erlang:tuple_to_list(A)));
apply_prim(tr_reverse, [A]) ->
    N = erlang:tuple_size(A),
    T = geng_prim:tr_from_array(A),
    geng_prim:tr_to_array(
      lists:foldl(fun(I, Acc) -> geng_prim:tr_set(Acc, I, erlang:element(N - I, A)) end,
                  T, lists:seq(0, N - 1)));
apply_prim(tr_fill_run, [A, I, N]) ->
    run(A, fun(T) -> geng_prim:tr_fill(T, I, N, 99) end);
apply_prim(tr_set_array_run, [A, I, C]) ->
    run(A, fun(T) -> geng_prim:tr_set_array(T, I, C) end);
apply_prim(tr_copy_within_run, [A, To, From]) ->
    N = erlang:tuple_size(A) - erlang:max(To, From),
    run(A, fun(T) -> geng_prim:tr_copy_within(T, To, From, N) end);
apply_prim(tr_rotate_run, [A, From, By]) ->
    run(A, fun(T) -> geng_prim:tr_rotate(T, From, erlang:tuple_size(A) - From, By) end);
apply_prim(tr_slice_run, [A, From, To]) ->
    T = lists:foldl(fun(V, Acc) -> geng_prim:tr_push(Acc, V) end, geng_prim:tr_new(0), erlang:tuple_to_list(A)),
    geng_prim:tr_slice(T, From, To);
apply_prim(tr_slice_frozen, [A, From, To]) ->
    geng_prim:tr_slice(geng_prim:tr_from_array(A), From, To);
apply_prim(tr_append_slice_run, [A, From, To]) ->
    run(A, fun(T) -> geng_prim:tr_append_slice(T, geng_prim:tr_from_array(A), From, To) end);
apply_prim(tr_append_slice_frozen, [A, From, To]) ->
    S = lists:foldl(fun(V, Acc) -> geng_prim:tr_push(Acc, V) end, geng_prim:tr_new(0), erlang:tuple_to_list(A)),
    geng_prim:tr_to_array(geng_prim:tr_append_slice(geng_prim:tr_from_array(A), S, From, To));
apply_prim(tr_generate_run, [A, First, N]) ->
    run(A, fun(T) ->
               geng_prim:tr_generate(T, First, N,
                                     fun(X) -> geng_prim:i32_add(geng_prim:i32_mul(X, 3), 1) end)
           end);
apply_prim(bo_length_run, [B]) -> geng_prim:bo_length(owned(B));
apply_prim(bo_get_u8_run, [B, I]) -> geng_prim:bo_get_u8(owned(B), I);
apply_prim(bo_take_first_run, [B, K]) -> geng_prim:bo_to_bytes(geng_prim:bo_take_first(owned(B), K));
apply_prim(bo_append_to_run, [B, From, To]) ->
    Prefix = geng_prim:tr_push(geng_prim:tr_push(geng_prim:tr_new(0), 9), 8),
    geng_prim:bo_to_bytes(geng_prim:bo_from_builder(geng_prim:bo_append_to(Prefix, owned(B), From, To)));
apply_prim(bo_from_builder_frozen, [B]) ->
    geng_prim:bo_to_bytes(geng_prim:bo_from_builder(geng_prim:tr_from_array(erlang:list_to_tuple(erlang:binary_to_list(B)))));
apply_prim(tr_span_masked_run, [A, Mask, Want, From, Stop]) ->
    geng_prim:tr_span_masked(pushed(A), Mask, Want, From, Stop);
apply_prim(tr_push_utf8_run, [A, Cp]) -> run(A, fun(T) -> geng_prim:tr_push_utf8(T, Cp) end);
apply_prim(tr_append_narrowed_run, [A, S, From, Stop]) ->
    run(A, fun(T) -> geng_prim:tr_append_narrowed(T, pushed(S), From, Stop) end);
apply_prim(tr_length_run, [A]) -> geng_prim:tr_length(pushed(A));
apply_prim(tr_length_frozen, [A]) -> geng_prim:tr_length(geng_prim:tr_from_array(A));
apply_prim(tr_get_run, [A, I]) -> geng_prim:tr_get(pushed(A), I);
apply_prim(tr_get_frozen, [A, I]) -> geng_prim:tr_get(geng_prim:tr_from_array(A), I);
apply_prim(tr_build_or_crash, [A]) ->
    geng_prim:tr_to_array(
      lists:foldl(fun(V, T) -> geng_prim:tr_push(T, V) end,
                  geng_prim:tr_new_or_crash(erlang:tuple_size(A)),
                  erlang:tuple_to_list(A)));
apply_prim(tr_drop_run, [A, V]) -> geng_prim:tr_drop(pushed(A), V);
apply_prim(bo_drop_run, [B, V]) -> geng_prim:bo_drop(owned(B), V);
apply_prim(dict_node_fields, [C, K, V, L, R]) ->
    fields(geng_prim:dict_node(geng_prim:dict_owner({}), C, K, V, L, R));
apply_prim(dict_edit_fields, [C, K, V, L, R, C2, L2, R2]) ->
    O = geng_prim:dict_owner({}),
    fields(geng_prim:dict_edit(O, geng_prim:dict_node(O, C, K, V, L, R), C2, L2, R2));
apply_prim(dict_edit_value_fields, [C, K, V, L, R, V2]) ->
    O = geng_prim:dict_owner({}),
    fields(geng_prim:dict_edit_value(O, geng_prim:dict_node(O, C, K, V, L, R), V2));
apply_prim(str_foldl, [S]) -> geng_prim:str_foldl(S, 0, mix());
apply_prim(str_foldr, [S]) -> geng_prim:str_foldr(S, 0, mix());
apply_prim(Fun, Args) -> erlang:apply(geng_prim, Fun, Args).

%% A transient pushed from empty, `Op` applied, and the array it answers
%% (geng-lang D976: nothing reads the older transient).
run(A, Op) ->
    T = lists:foldl(fun(V, Acc) -> geng_prim:tr_push(Acc, V) end, geng_prim:tr_new(0), erlang:tuple_to_list(A)),
    geng_prim:tr_to_array(Op(T)).

%% A transient pushed from empty.
pushed(A) ->
    lists:foldl(fun(V, Acc) -> geng_prim:tr_push(Acc, V) end, geng_prim:tr_new(0), erlang:tuple_to_list(A)).

%% A `Dict` node's color, key, value, left and right (D443's flat
%% constructor, `{rBNode_gren_builtin, Color, Key, Left, Right, Value}`).
fields({rBNode_gren_builtin, C, K, L, R, V}) -> {C, K, V, L, R}.

%% D1031: owned bytes made from a builder the bytes are pushed onto from empty.
owned(B) ->
    geng_prim:bo_from_builder(lists:foldl(fun(V, Acc) -> geng_prim:tr_push(Acc, V) end, geng_prim:tr_new(0), erlang:binary_to_list(B))).

mix() -> fun(C) -> fun(Acc) -> geng_prim:i32_add(geng_prim:i32_mul(Acc, 1000003), C) end end.

%% The README's tags. A value is tagged so that the two sides cannot disagree
%% about how a number is printed, which is the one way a differential like this
%% fails silently.

decode(<<"i", N/binary>>) -> binary_to_integer(N);
decode(<<"b1">>) -> true;
decode(<<"b0">>) -> false;
decode(<<"f", H:16/binary>>) -> from_bits(binary_to_integer(H, 16));
decode(<<"s", H/binary>>) -> unhex(H);
decode(<<"A">>) -> {};
decode(<<"A", Elems/binary>>) ->
    erlang:list_to_tuple([decode(E) || E <- binary:split(Elems, <<";">>, [global])]).

encode(N) when is_integer(N) -> <<"i", (integer_to_binary(N))/binary>>;
encode(true) -> <<"b1">>;
encode(false) -> <<"b0">>;
encode(B) when is_binary(B) -> <<"s", (hex(B))/binary>>;
encode({gs, _, _} = S) -> encode(geng_prim:str_flat(S));
encode([{_, _, _, _, _}] = G) -> encode(erlang:list_to_tuple(geng_prim:arr_to_list(G)));
encode(T) when is_tuple(T) ->
    <<"A", (iolist_to_binary(lists:join(<<";">>, [encode(E) || E <- tuple_to_list(T)])))/binary>>;
encode(F) -> <<"f", (bits16(to_bits(F)))/binary>>.

%% A1's union, as the 64 bits the other side sent. NaN is the one quiet
%% pattern, because Geng has one NaN and `nan` carries no payload.

from_bits(16#7FF8000000000000) -> nan;
from_bits(16#7FF0000000000000) -> infinity;
from_bits(16#FFF0000000000000) -> neg_infinity;
from_bits(B) -> <<F:64/float>> = <<B:64>>, F.

to_bits(nan) -> 16#7FF8000000000000;
to_bits(infinity) -> 16#7FF0000000000000;
to_bits(neg_infinity) -> 16#FFF0000000000000;
to_bits(F) -> <<B:64>> = <<F:64/float>>, B.

unhex(H) -> binary:decode_hex(H).

hex(B) -> string:lowercase(binary:encode_hex(B)).

bits16(B) ->
    H = integer_to_binary(B, 16),
    Lower = string:lowercase(H),
    <<(binary:copy(<<"0">>, 16 - byte_size(Lower)))/binary, Lower/binary>>.
