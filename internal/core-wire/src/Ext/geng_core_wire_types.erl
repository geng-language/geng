%% Core types' table on the BEAM (geng-lang m4-self-host.md §SH26, §SH27,
%% §SH43, Dnene195; the binary's D743 and D744): a node, its constructor's
%% tag, its names and its children's ids, to the one id it has for as long as
%% the node runs. Never emptied: its size is the distinct types built.
%% Geng.Core's internNode, for tVar, tCon, tFun, tRecord and tForall, is the
%% only caller. The key is the term `{Tag, Names, Ids}`: an `Array` is a flat
%% tuple and a `String` a binary, so two equal nodes are one term.
%%
%% The table is a public, named ETS table, and its owner is a process of its
%% own that does nothing else, so the table outlives whichever process first
%% asked. Any process may intern: an id is claimed with `insert_new`, so two
%% processes that intern one key at once agree on whichever claimed it first,
%% and the other's number is left unused. Ids only decide equality, so a gap
%% means nothing.

-module(geng_core_wire_types).
-export([intern_node/3]).

-define(TABLE, geng_core_wire_types).

intern_node(Tag, Names, Ids) ->
    intern({Tag, Names, Ids}).

intern(Key) ->
    case lookup(Key) of
        {ok, Id} -> Id;
        none -> claim(Key)
    end.

lookup(Key) ->
    try ets:lookup(?TABLE, {key, Key}) of
        [{_, Id}] -> {ok, Id};
        [] -> none
    catch
        error:badarg ->
            start(),
            lookup(Key)
    end.

claim(Key) ->
    Id = ets:update_counter(?TABLE, next, 1),
    case ets:insert_new(?TABLE, {{key, Key}, Id}) of
        true -> Id;
        false -> [{_, Won}] = ets:lookup(?TABLE, {key, Key}), Won
    end.

%% The holder makes the table and then waits forever; a second holder, made by
%% a process that lost the race, finds the name taken and exits.
start() ->
    Self = self(),
    Ref = make_ref(),
    spawn(fun() ->
        try ets:new(?TABLE, [named_table, public, set, {read_concurrency, true}, {write_concurrency, true}]) of
            _ ->
                ets:insert(?TABLE, {next, 0}),
                Self ! Ref,
                hold()
        catch
            error:badarg -> Self ! Ref
        end
    end),
    receive
        Ref -> ok
    end.

hold() ->
    receive
        _ -> hold()
    end.
