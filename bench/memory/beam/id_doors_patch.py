#!/usr/bin/env python3
"""docs/m3-memory.md §MM23: the two doors for a `Process.Id`, as patches to a
built program's copy of the runtime, so that they can be timed end to end.
Nothing in `packages/` is changed. `id_doors.sh` applies them.

  id_doors_patch.py counted geng_rt.erl    B: a counted Id
  id_doors_patch.py walk geng_table.erl    A: the walk at `Table.set`'s door
"""

import sys


def sub(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, f"not found once: {old[:60]!r}"
    return text.replace(old, new)


def counted(s: str) -> str:
    # An Id is {geng_id, Gid, Tag}, Tag a 66-byte binary of its own that the
    # entry keeps, so the BEAM counts every reference to it on this node.
    s = sub(s, "-define(SOURCE_TAG_BYTES, 65).",
            "-define(SOURCE_TAG_BYTES, 65).\n-define(ID_TAG, <<0:528>>).\n-define(ID_TAG_BYTES, 66).")
    s = sub(s, """task_spawn(Task) ->
    {binding, fun(Answer) -> Answer({succeed, new_proc(Task)}), none end}.""",
            """task_spawn(Task) ->
    {binding, fun(Answer) ->
        Gid = new_proc(Task),
        Tag = binary:copy(?ID_TAG),
        put({gp, Gid}, (get({gp, Gid}))#{id_tag => Tag}),
        Answer({succeed, {geng_id, Gid, Tag}}),
        none
    end}.""")
    s = sub(s, "task_kill(Gid) ->", "task_kill({geng_id, Gid, _}) -> task_kill(Gid);\ntask_kill(Gid) ->")
    # A bracketed reader with a tag that has not escaped is a candidate: parked
    # like any other reader, and kept only if its tag is held elsewhere.
    s = sub(s, """    case is_map_key(Pid, Sources) andalso not lists:keymember(release, 1, Stack) of""",
            """    case is_map_key(Pid, Sources) andalso
         (not lists:keymember(release, 1, Stack) orelse
          (is_map_key(id_tag, P) andalso not is_map_key(id_escaped, P))) of""")
    s = sub(s, """            Escaped = [Pid || Pid <- Unreached, escaped(Pid, maps:get(Pid, Sources), Here)],""",
            """            Escaped = [Pid || Pid <- Unreached, escaped(Pid, maps:get(Pid, Sources), Here)]
                ++ ids_escaped([{Gid, P} || {Gid, #{id_tag := _} = P} <- maps:to_list(Parked),
                                            not is_map_key(Gid, Reached1),
                                            lists:keymember(release, 1, maps:get(stack, P))]),""")
    # The edge (D572) finds Ids as it finds sources, and marks them.
    s = sub(s, """sources_in({geng_source, Pid, Tag} = S, Found)""",
            """sources_in({geng_id, Gid, Tag}, Found) when is_reference(Gid), is_binary(Tag) ->
    case get({gp, Gid}) of
        #{} = P -> put({gp, Gid}, P#{id_escaped => true});
        _ -> ok
    end,
    Found;
sources_in({geng_source, Pid, Tag} = S, Found)""")
    s += r'''
%% §MM23 B · Which of these unreached bracketed readers' tags are held
%% somewhere but this heap: in a table, another process, a queue. A helper
%% that holds nothing else is sent each tag, to learn its binary's address and
%% count; this heap's references to those addresses are counted once. An
%% escaped one is marked for good and is a root from then on.
ids_escaped([]) ->
    [];
ids_escaped(Cands) ->
    H = spawn(fun id_helper/0),
    Asked = [{Gid, P, id_address(H, maps:get(id_tag, P))} || {Gid, P} <- Cands],
    exit(H, kill),
    {binary, Here} = process_info(self(), binary),
    Want = maps:from_list([{A, 0} || {_, _, {A, _}} <- Asked]),
    Counts = lists:foldl(fun({A, ?ID_TAG_BYTES, _}, M) when is_map_key(A, M) -> M#{A := map_get(A, M) + 1};
                            (_, M) -> M end, Want, Here),
    [begin put({gp, Gid}, P#{id_escaped => true}), Gid end
     || {Gid, P, {A, Refc}} <- Asked, Refc > 1 + map_get(A, Counts)].

id_address(H, Tag) ->
    H ! {ask, self(), Tag},
    receive {id_answer, [{A, ?ID_TAG_BYTES, Refc}]} -> {A, Refc} end.

id_helper() ->
    receive
        {ask, From, Tag} ->
            {binary, Bins} = process_info(self(), binary),
            From ! {id_answer, [B || {_, ?ID_TAG_BYTES, _} = B <- Bins]},
            _ = byte_size(Tag),
            id_helper_clear()
    end.
id_helper_clear() ->
    garbage_collect(),
    id_helper().
'''
    return s


def walk(s: str) -> str:
    # Every key and value walked for references naming a Geng process of this
    # tree, closures included, and each found marked escaped, before the insert.
    s = sub(s, """set(Key, Value, {table, T}, Succeed, _Fail) ->
""", """set(Key, Value, {table, T}, Succeed, _Fail) ->
    ids_leaving({Key, Value}),
""")
    s += r'''
%% §MM23 A · the walk at the door.
ids_leaving(Term) ->
    [put({gp, R}, P#{id_escaped => true}) || {R, P} <- maps:to_list(refs_in(Term, #{}))],
    ok.
refs_in(R, Found) when is_reference(R) ->
    case get({gp, R}) of
        #{} = P -> Found#{R => P};
        _ -> Found
    end;
refs_in(T, Found) when is_tuple(T) -> refs_tup(T, tuple_size(T), Found);
refs_in([H | Tl], Found) -> refs_in(Tl, refs_in(H, Found));
refs_in(T, Found) when is_map(T) -> maps:fold(fun(K, V, F) -> refs_in(V, refs_in(K, F)) end, Found, T);
refs_in(T, Found) when is_function(T) -> {env, Env} = erlang:fun_info(T, env), refs_in(Env, Found);
refs_in(_, Found) -> Found.
refs_tup(_, 0, F) -> F;
refs_tup(T, I, F) -> refs_tup(T, I - 1, refs_in(element(I, T), F)).
'''
    return s


if __name__ == "__main__":
    mode, path = sys.argv[1], sys.argv[2]
    text = open(path).read()
    open(path, "w").write({"counted": counted, "walk": walk}[mode](text))
