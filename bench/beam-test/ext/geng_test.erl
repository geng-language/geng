-module(geng_test).
-export([run_thunk_with/4]).

%% `Test.Runner.runThunkWith`'s row on the BEAM (m2-beam-toptier.md §TT30): a
%% test's thunk, run so that what it raises is answered rather than ending the
%% runner.
%%
%% With GENG_TEST_MAX_MB set to a number of megabytes, the thunk runs in a
%% process of its own whose heap, stack included, is bounded by it, so that a
%% recursion the BEAM would let grow until the machine has no memory is a
%% failure instead. With it unset or 0, the thunk runs in the runner's process.

run_thunk_with(Ok, Err, Thunk, Arg) ->
    case max_words() of
        0 -> answer(Ok, Err, run(Thunk, Arg));
        Words -> isolated(Ok, Err, Thunk, Arg, Words)
    end.

isolated(Ok, Err, Thunk, Arg, Words) ->
    {Pid, Ref} = spawn_opt(fun() -> exit({geng_test_done, run(Thunk, Arg)}) end,
                           [monitor, {max_heap_size, #{size => Words, kill => true, error_logger => false}}]),
    receive
        {'DOWN', Ref, process, Pid, {geng_test_done, Answer}} ->
            answer(Ok, Err, Answer);
        {'DOWN', Ref, process, Pid, killed} ->
            Mb = Words * erlang:system_info(wordsize) div (1024 * 1024),
            Err(<<"the test's process passed its heap limit of ", (integer_to_binary(Mb))/binary, " MB">>);
        {'DOWN', Ref, process, Pid, Other} ->
            Err(unicode:characters_to_binary(io_lib:format("~p", [Other])))
    end.

answer(Ok, _, {ok, Value}) -> Ok(Value);
answer(_, Err, {err, Message}) -> Err(Message).

run(Thunk, Arg) ->
    try Thunk(Arg) of
        Value -> {ok, Value}
    catch
        error:{geng_todo, Place, Message} when is_binary(Place), is_binary(Message) ->
            {err, <<"Error: ", Place/binary, "\n\n", Message/binary>>};
        Class:Reason ->
            {err, unicode:characters_to_binary(io_lib:format("~p:~p", [Class, Reason]))}
    end.

max_words() ->
    case os:getenv("GENG_TEST_MAX_MB") of
        false -> 0;
        Mb -> list_to_integer(Mb) * 1024 * 1024 div erlang:system_info(wordsize)
    end.
