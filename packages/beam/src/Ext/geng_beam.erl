%% The `beam` package's externs (geng-lang m2-interop.md D406, §EI15): the
%% program's arguments, environment and exit status.
%%
%% Each is a `Task` extern, so each takes its arguments and then a `Succeed`
%% and a `Fail` (D387) and answers `none`, having nothing to cancel. What they
%% hand back is checked by D401's normalizer on the way in, so a `String` here
%% has to be UTF-8: the operating system's strings are repaired to it first.

-module(geng_beam).
-export([args/2, environment_variables/3, exit_with_code/3, set_exit_code/3]).

%% D476 · these rows answer before they return in a tree of one, so it runs
%% them in place (geng-lang m2-beam-toptier.md §TT46).
-geng_direct([{args, 2}, {environment_variables, 3}, {set_exit_code, 3}]).

%% `geng_rt:run_main/2` keeps the arguments `geng_main` was started with.
args(Succeed, _Fail) ->
    Succeed(erlang:list_to_tuple([text(A) || A <- geng_rt:args()])),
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

%% `NAME=value`, split at the first `=`. A name may not hold one, and a value
%% may.
split(Var) ->
    case string:split(Var, "=") of
        [K, V] -> {text(K), text(V)};
        [K] -> {text(K), <<>>}
    end.

%% An operating-system string as a `String`, in each shape the emulator hands
%% one over, which is decided by its file-name encoding (`+fnu`, or a UTF-8
%% locale, against neither):
%%
%%   utf8, and it decodes      a list of code points
%%   utf8, an argument that does not     `{error, Decoded, RestBytes}`
%%   latin1                    a list of bytes, whatever they are
%%
%% A byte that is not part of a UTF-8 character becomes U+FFFD. One case
%% cannot be told apart: under `utf8`, `os:getenv` answers a value that does
%% not decode as its bytes, and a list of bytes looks like a list of code
%% points, so it is read as code points, which is right for every value that
%% is well-formed.
text({error, Decoded, Rest}) ->
    <<(text(Decoded))/binary, (repair(Rest, <<>>))/binary>>;
text(Bytes) when erlang:is_binary(Bytes) ->
    repair(Bytes, <<>>);
text(Chars) ->
    case file:native_name_encoding() of
        latin1 ->
            repair(erlang:list_to_binary(Chars), <<>>);
        utf8 ->
            case unicode:characters_to_binary(Chars) of
                Bin when erlang:is_binary(Bin) -> Bin;
                _ -> repair(erlang:list_to_binary([C band 16#FF || C <- Chars]), <<>>)
            end
    end.

repair(<<>>, Acc) -> Acc;
repair(<<C/utf8, Rest/binary>>, Acc) -> repair(Rest, <<Acc/binary, C/utf8>>);
repair(<<_, Rest/binary>>, Acc) -> repair(Rest, <<Acc/binary, 16#FFFD/utf8>>).
