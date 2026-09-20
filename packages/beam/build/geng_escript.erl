%% The escript half of D384's build output (`docs/m2-beam.md` §BM22).
%%
%% `erlc` writes the emitted modules into a directory; this writes the escript
%% beside it. An escript is a two-line header and then a zip archive, so the
%% escript this makes is **self-contained**: it carries every module the
%% program needs, including the runtime, and runs from anywhere with nothing
%% else on the code path. That is what makes it the artifact a user is handed,
%% and it is why D384 wants both it and the directory -- the directory is what
%% a release, `erl -pa` and a `gen_server` host load modules out of, and an
%% archive is not that.
%%
%% Entry: `-escript main geng_main` in the emulator arguments, because the
%% module escript enters is otherwise named after the escript *file*, and the
%% file is named by whoever is building. `geng_main:main/1` is emitted beside
%% the `main/0` that `erl -s` enters (`Geng.Beam.Emit.mainFile`).
%%
%% It is Erlang and not Geng because `escript:create/2` is what writes the
%% format, and it is in the package rather than the harness because the build
%% that calls it is the harness's today and `geng make`'s tomorrow (D382).
%%
%%     escript geng_escript.erl OUT DIR...      the source, run directly
%%     escript geng_escript.beam OUT DIR...     compiled, which is run.py's
%%
%% Every `.beam` in every `DIR` goes in, except the `*_rules` modules: those
%% are the gate's, one `main/0` each over §E18's rules and D387's calling
%% convention (`harness/beam.py`), and no program calls them. `geng_rt_server`
%% is not one of those and does go in, although only the rules call it today:
%% it is §BM4's `gen_server` glue and becomes runtime the moment interop
%% lands, and a second exception to unwind is worse than its 1.5 KB.

-module(geng_escript).
-export([main/1]).

-include_lib("kernel/include/file.hrl").

main([Out | Dirs]) when Dirs =/= [] ->
    Modules = collect(Dirs),
    ok = must_enter(Modules),
    {ok, {_, Archive}} = zip:create("geng.zip", Modules, [memory]),
    ok = escript:create(Out, [shebang,
                              {emu_args, "-escript main geng_main"},
                              {archive, Archive}]),
    ok = make_executable(Out),
    halt(0);
main(_) ->
    die("usage: geng_escript OUT DIR...").

%% Sorted, and with a fixed modification time on every entry, so that the same
%% modules make the same escript byte for byte: a build output that changes
%% when nothing did is a determinism wart, and this one costs nothing to avoid.
collect(Dirs) ->
    Found = lists:sort([{filename:basename(Path), Path}
                        || Dir <- Dirs,
                           Path <- filelib:wildcard(filename:join(Dir, "*.beam")),
                           not is_rules(filename:basename(Path))]),
    ok = no_duplicates(Found),
    [entry(Name, Path) || {Name, Path} <- Found].

entry(Name, Path) ->
    case file:read_file(Path) of
        {ok, Bin} -> {Name, Bin, #file_info{type = regular, mode = 8#644,
                                            size = byte_size(Bin),
                                            mtime = {{1980, 1, 1}, {0, 0, 0}}}};
        {error, Reason} -> die(io_lib:format("~s: ~p", [Path, Reason]))
    end.

is_rules(Name) ->
    lists:suffix("_rules.beam", Name).

%% Two directories offering the same module is a build that would silently
%% ship one of them, so it is an error and names both.
no_duplicates([{Name, First}, {Name, Second} | _]) ->
    die(io_lib:format("~s is in two directories: ~s and ~s", [Name, First, Second]));
no_duplicates([_ | Rest]) ->
    no_duplicates(Rest);
no_duplicates([]) ->
    ok.

must_enter(Modules) ->
    case lists:keymember("geng_main.beam", 1, Modules) of
        true -> ok;
        false -> die("no geng_main.beam: this is not a program")
    end.

make_executable(Out) ->
    {ok, Info} = file:read_file_info(Out),
    file:write_file_info(Out, Info#file_info{mode = Info#file_info.mode bor 8#111}).

die(Message) ->
    io:format(standard_error, "geng_escript: ~s~n", [Message]),
    halt(2).
