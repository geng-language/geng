%% `Beam.Table`'s externs (geng-lang m2-beam-toptier.md D451, §TT23): an ETS
%% `set` table whose rows are `{Key, Value}`, each the Erlang shape of its Geng
%% value (D367), put there by `Outbound` and checked by `Inbound` on the Geng
%% side, so nothing here looks inside a key or a value.
%%
%% A `Table` is `{table, T}`, `T` a table identifier or a named table's atom.
%% Each `Task` extern takes its arguments and then a `Succeed` and a `Fail`
%% (D387), and runs in the process hosting the tree, which is so the owner of
%% the tables it makes.

-module(geng_table).
-export([new/3, new_named/4, named/3]).
-export([get/4, member/4, count/3, rows/3, set/5, set_if_absent/5, remove/4]).

%% D476 · these rows answer before they return in a tree of one, so it runs
%% them in place (geng-lang m2-beam-toptier.md §TT46).
-geng_direct([{new, 3}, {new_named, 4}, {named, 3}, {get, 4}, {member, 4}, {count, 3}, {rows, 3}, {set, 5}, {set_if_absent, 5}, {remove, 4}]).

new(Options, Succeed, _Fail) ->
    Succeed(ets:new(geng_table, options(Options))),
    none.

%% A name is made an atom only to name a table, and one that cannot be an atom
%% is `NotAName` rather than a `badarg`.
new_named(Name, Options, Succeed, Fail) ->
    try erlang:binary_to_atom(Name, utf8) of
        Atom ->
            case ets:whereis(Atom) of
                undefined -> Succeed(ets:new(Atom, [named_table | options(Options)]));
                _ -> Fail(nameTaken)
            end
    catch
        error:_ -> Fail(notAName)
    end,
    none.

%% Only looks the name up, so a lookup never grows the atom table.
named(Name, Succeed, _Fail) ->
    Succeed(try erlang:binary_to_existing_atom(Name, utf8) of
        Atom ->
            case ets:whereis(Atom) of
                undefined -> nothing;
                _ -> {just, Atom}
            end
    catch
        error:_ -> nothing
    end),
    none.

options(#{access := Access, readConcurrency := Read, writeConcurrency := Write}) ->
    [set, access(Access), {read_concurrency, Read}, {write_concurrency, Write}].

access(private) -> private;
access(protected) -> protected;
access(public) -> public.

get(Key, {table, T}, Succeed, _Fail) ->
    Succeed(case try ets:lookup(T, Key) catch error:badarg:St -> misuse(T, <<"get">>, St) end of
        [{_, Value}] -> {just, Value};
        [] -> nothing;
        [Row] -> not_a_row(<<"get">>, Row)
    end),
    none.

member(Key, {table, T}, Succeed, _Fail) ->
    Succeed(try ets:member(T, Key) catch error:badarg:St -> misuse(T, <<"member">>, St) end),
    none.

count({table, T}, Succeed, _Fail) ->
    Succeed(case ets:info(T, size) of
        undefined -> misuse(T, <<"count">>, []);
        Size -> Size
    end),
    none.

%% Every row as `#{key, value}`, in an `Array`, which is a tuple, or past the
%% largest tuple a tree (D717); the fold's own order, so nothing a program may
%% rely on.
rows({table, T}, Succeed, _Fail) ->
    Rows = try
        ets:foldl(
            fun({Key, Value}, Acc) -> [#{key => Key, value => Value} | Acc];
               (Row, _) -> not_a_row(<<"foldl">>, Row)
            end,
            [],
            T)
    catch
        error:badarg:St -> misuse(T, <<"foldl">>, St)
    end,
    Succeed(geng_prim:arr_from_list(Rows)),
    none.

set(Key, Value, {table, T}, Succeed, _Fail) ->
    true = try ets:insert(T, {Key, Value}) catch error:badarg:St -> misuse(T, <<"set">>, St) end,
    Succeed(#{}),
    none.

set_if_absent(Key, Value, {table, T}, Succeed, _Fail) ->
    Succeed(try ets:insert_new(T, {Key, Value}) catch error:badarg:St -> misuse(T, <<"setIfAbsent">>, St) end),
    none.

remove(Key, {table, T}, Succeed, _Fail) ->
    true = try ets:delete(T, Key) catch error:badarg:St -> misuse(T, <<"remove">>, St) end,
    Succeed(#{}),
    none.

%% ETS answers every misuse with `badarg`, and that is said in Geng's words: a
%% table whose owner has ended, a `Private` one used by another process, or a
%% `Protected` one written by another process. A key is any term, so nothing a
%% Geng program passes is a `badarg` of its own. Each operation catches the
%% `badarg` where it calls ETS, since a closure to wrap the call in would be
%% made on every call.
misuse(T, Op, Stack) ->
    Why = case ets:info(T, protection) of
        undefined when erlang:is_atom(T) ->
            [<<"there is no table named ">>, erlang:atom_to_binary(T, utf8)];
        undefined ->
            <<"the table has ended, with the process that owned it">>;
        private ->
            <<"a Private table is used only by the process that owns it">>;
        protected ->
            <<"a Protected table is written only by the process that owns it">>;
        public ->
            <<"ETS refused it">>
    end,
    erlang:raise(error, {geng_table, erlang:iolist_to_binary([<<"Beam.Table.">>, Op, <<": ">>, Why])}, Stack).

%% A `Public` table is Erlang's to write too, and a row of another shape holds
%% no Geng value.
not_a_row(Op, Row) ->
    erlang:error({geng_table, erlang:iolist_to_binary([<<"Beam.Table.">>, Op, <<": a row that is not {Key, Value}">>]), Row}).
