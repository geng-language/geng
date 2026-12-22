%% beam-terminal's rows: a program run through a port, the escript's path,
%% the OS pid, and the terminal's modes read through /proc, since a child of
%% os:cmd has no controlling terminal (m4-terminal.md §TU16.2).
-module(beam_pty).
-export([run/4, script_name/2, os_pid/2, modes/2]).

run(Program, Args, Succeed, _Fail) ->
    Path = case os:find_executable(binary_to_list(Program)) of
        false -> binary_to_list(Program);
        Found -> Found
    end,
    Port = open_port({spawn_executable, Path},
                     [{args, [binary_to_list(A) || A <- tuple_to_list(Args)]}, binary, exit_status, use_stdio]),
    Succeed(collect(Port, [])),
    none.

collect(Port, Acc) ->
    receive
        {Port, {data, Data}} -> collect(Port, [Data | Acc]);
        {Port, {exit_status, _}} -> iolist_to_binary(lists:reverse(Acc))
    end.

script_name(Succeed, _Fail) ->
    Succeed(unicode:characters_to_binary(escript:script_name())),
    none.

os_pid(Succeed, _Fail) ->
    Succeed(list_to_binary(os:getpid())),
    none.

modes(Succeed, _Fail) ->
    Out = os:cmd("stty -a -F /proc/" ++ os:getpid() ++ "/fd/0 2>/dev/null"),
    Words = string:lexemes(Out, " ;\n"),
    Pick = fun(Name) ->
        case lists:member(Name, Words) of
            true -> Name;
            false -> "-" ++ Name
        end
    end,
    Succeed(list_to_binary(Pick("icanon") ++ " " ++ Pick("echo") ++ " " ++ Pick("isig") ++ " " ++ Pick("iexten"))),
    none.
