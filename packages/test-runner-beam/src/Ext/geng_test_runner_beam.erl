%% `Test.Runner.Beam`'s extern (geng-lang `m2-beam-toptier.md` D460): the heap
%% limit, in megabytes, that `gren-lang/test`'s `runThunkWith` gives each
%% test's process, kept where its row reads it.
-module(geng_test_runner_beam).
-export([set_heap_limit/3]).

set_heap_limit(Mb, Succeed, _Fail) ->
    persistent_term:put(geng_test_heap_limit, Mb),
    Succeed(#{}),
    none.
