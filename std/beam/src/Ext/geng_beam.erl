%% The `beam` package's externs (geng-lang m2-interop.md D406, §EI15): the
%% program's arguments, environment and exit status, and whether its standard
%% output and standard error are terminals.
%%
%% Each is a `Task` extern, so each takes its arguments and then a `Succeed`
%% and a `Fail` (D387) and answers `none`, having nothing to cancel. What they
%% hand back is checked by D401's normalizer on the way in. The operating
%% system's strings are handed back as `Bytes`, which they are, and `Beam`
%% makes the text of them (D546, D547).

-module(geng_beam).
-export([args/2, environment_variables/3, exit_with_code/3, set_exit_code/3,
         standard_output_terminal/2, standard_error_terminal/2]).

%% D476 · these rows answer before they return in a tree of one, so it runs
%% them in place (geng-lang m2-beam-toptier.md §TT46).
-geng_direct([{args, 2}, {environment_variables, 3}, {set_exit_code, 3},
              {standard_output_terminal, 2}, {standard_error_terminal, 2}]).

%% `geng_rt:run_main/2` keeps the arguments `geng_main` was started with.
args(Succeed, _Fail) ->
    Succeed(erlang:list_to_tuple([bytes(A) || A <- geng_rt:args()])),
    none.

environment_variables(With, Succeed, _Fail) ->
    Pairs = [split(V) || V <- os:getenv()],
    %% A Geng function crosses as a plain function of all its arguments (D194).
    Succeed(With(erlang:list_to_tuple([K || {K, _} <- Pairs]), erlang:list_to_tuple([V || {_, V} <- Pairs]))),
    none.

%% `io:put_chars` is synchronous, so what the program wrote has reached the
%% port by now, and `halt/1` flushes the port.
%%
%% In a release the node is the release's, and `main` is an application's
%% (geng-lang m2-otp-app.md D434): the program ends with `init:stop/1`, which
%% stops every application in order and then exits with the status. The task
%% never answers, so nothing after it runs, as with `halt`.
exit_with_code(Code, _Succeed, _Fail) ->
    %% What the program registered to run as it ends, `Beam.Terminal`'s
    %% restore (Dgmk117), before the node goes.
    geng_rt:ending(),
    case persistent_term:get({geng_rt, in_release}, false) of
        true ->
            init:stop(Code),
            none;
        false ->
            erlang:halt(Code)
    end.

set_exit_code(Code, Succeed, _Fail) ->
    geng_rt:set_exit_code(Code),
    Succeed(#{}),
    none.

%% Whether standard output (standard error) is a terminal, and its size: -1
%% for no terminal, and otherwise its columns times 65536 and its rows, as
%% `Os.Env`'s C answers. Since OTP 26, `io:getopts/1` on `standard_io` says of
%% each of stdin, stdout and stderr whether it is a terminal; where it says
%% nothing, an io server of a host's own, it is taken as not one.
%% `io:columns/1` and `io:rows/1` answer `enotsup` for a terminal that has not
%% been given a size, which is 0 here, as it is on `os` (geng-lang
%% releasing.md §RL22.24).
standard_output_terminal(Succeed, _Fail) ->
    Succeed(terminal(stdout, standard_io)),
    none.

standard_error_terminal(Succeed, _Fail) ->
    Succeed(terminal(stderr, standard_error)),
    none.

terminal(Stream, Device) ->
    Options = try io:getopts(standard_io) catch _:_ -> [] end,
    case erlang:is_list(Options) andalso proplists:get_value(Stream, Options, false) =:= true of
        false -> -1;
        true -> dimension(catch io:columns(Device)) * 65536 + dimension(catch io:rows(Device))
    end.

dimension({ok, N}) when erlang:is_integer(N), N > 0, N < 65536 -> N;
dimension(_) -> 0.

%% `NAME=value`, split at the first `=`. A name may not hold one, and a value
%% may.
split(Var) ->
    case string:split(Var, "=") of
        [K, V] -> {bytes(K), bytes(V)};
        [K] -> {bytes(K), <<>>}
    end.

%% An operating-system string as the bytes it was, in each shape the emulator
%% hands one over, which is decided by its file-name encoding (`+fnu`, or a
%% UTF-8 locale, against neither):
%%
%%   utf8, and it decodes      a list of code points
%%   utf8, an argument that does not     `{error, Decoded, RestBytes}`
%%   latin1                    a list of bytes, whatever they are
%%
%% `Beam` repairs them to text with `Bytes.toStringLossy` (D547), the rule
%% every platform shares. One case cannot be told apart: under `utf8`,
%% `os:getenv` answers a value that does not decode as its bytes, and a list
%% of bytes looks like a list of code points, so it is read as code points,
%% which is right for every value that is well-formed and gives the UTF-8 of
%% each byte for one that is not (geng-lang m2-interop.md §EI15.3).
bytes({error, Decoded, Rest}) ->
    <<(bytes(Decoded))/binary, Rest/binary>>;
bytes(Bytes) when erlang:is_binary(Bytes) ->
    Bytes;
bytes(Chars) ->
    case file:native_name_encoding() of
        latin1 ->
            erlang:list_to_binary(Chars);
        utf8 ->
            case unicode:characters_to_binary(Chars) of
                Bin when erlang:is_binary(Bin) -> Bin;
                _ -> erlang:list_to_binary([C band 16#FF || C <- Chars])
            end
    end.
