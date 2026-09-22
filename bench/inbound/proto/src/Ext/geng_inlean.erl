%% The leaner leaves of the prototype Lean class (geng-lang m2-interop.md §EI22).
-module(geng_inlean).
-export([id/2, ctor_of/1, arg/2, elements/2, pairs/2, field/3, crash/3]).

id(_Where, V) -> V.

ctor_of(A) when is_atom(A) -> atom_to_binary(A);
ctor_of(T) when is_tuple(T), tuple_size(T) > 0, is_atom(element(1, T)) -> atom_to_binary(element(1, T));
ctor_of(_) -> <<>>.

arg(N, T) -> element(N + 1, T).

elements(_, T) when is_tuple(T) -> T;
elements(W, T) -> geng_in:crash(W, T, <<"Array, which is a tuple">>).

pairs(_, M) when is_map(M) -> list_to_tuple(maps:to_list(M));
pairs(W, M) -> geng_in:crash(W, M, <<"Dict, which is a map">>).

field(Where, Name, M) ->
    K = binary_to_existing_atom(Name),
    case M of
        #{K := V} -> V;
        _ -> geng_in:crash(Where, M, <<"a record with the field ", Name/binary>>)
    end.

crash(Where, Given, Says) -> geng_in:crash(Where, Given, Says).
