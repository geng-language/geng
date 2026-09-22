%% The prototype Inbound class's rows (geng-lang m2-interop.md §EI22).
-module(geng_inproto).
-export([id/2, tagged/1, elements/1, pairs/1, field/3, crash/3]).

id(_Where, V) -> V.

tagged(A) when is_atom(A) -> {bare, atom_to_binary(A)};
tagged(T) when is_tuple(T), tuple_size(T) > 0, is_atom(element(1, T)) ->
    [Tag | Rest] = tuple_to_list(T),
    {tagged, #{tag => atom_to_binary(Tag), fields => list_to_tuple(Rest)}};
tagged(_) -> untagged.

elements(T) when is_tuple(T) -> {just, T};
elements(_) -> nothing.

pairs(M) when is_map(M) -> {just, list_to_tuple([#{key => K, value => V} || {K, V} <- maps:to_list(M)])};
pairs(_) -> nothing.

%% A record's field by name, or a boundary crash naming it.
field(Where, Name, M) ->
    K = binary_to_existing_atom(Name),
    case M of
        #{K := V} -> V;
        _ -> geng_in:crash(Where, M, <<"a record with the field ", Name/binary>>)
    end.

crash(Where, Given, Says) -> geng_in:crash(Where, Given, Says).
