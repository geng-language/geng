%% D437, D438 · `geng release`: a build's OTP application as a release, with
%% OTP's own tools and nothing else (`docs/m2-otp-app.md` §OA12).
%%
%%     escript geng_release.erl OTP NAME VSN DIR
%%
%% `OTP` is the build's `<output>.otp/`, the application `NAME` at `VSN`
%% (D432, D433). `DIR` is the release directory, which this makes a target
%% system: `erts-*/`, `lib/<app>-<vsn>/` for the application and every OTP
%% application it needs, `releases/<VSN>/` with the `.rel`, `start.boot`,
%% `sys.config` and `vm.args`, `releases/RELEASES` and `start_erl.data`, the
%% tarball `releases/<NAME>-<VSN>.tar.gz`, and `bin/<NAME>`, the start script
%% (`bin/<NAME>.cmd` on Windows, whose ERTS a release made there carries).
%% The script's helper nodes boot the toolchain's own `start_clean.boot`,
%% copied beside it.
%%
%% **A directory that already holds earlier versions of the release is
%% upgraded, not replaced** (D438): the application's `.appup` says how to go
%% from each of them to this one, `systools:make_relup/4` writes the `relup`, and
%% the tarball carries both, so `bin/<NAME> upgrade <VSN>` on a node running an
%% earlier version installs this one without stopping it. The earlier
%% versions' `lib/` and `releases/` directories are kept for that; the
%% directory boots the newest.
%%
%% **An upgrade keeps state** (D452, `docs/m2-beam-toptier.md` §TT28) when the
%% application has the `beam` package's `geng_upgrade`: the appup loads every
%% module whose code changed, with every Geng process suspended, and each
%% server and state machine reads its state into the new build or is started
%% again on it. Without it, and to go back down, the appup is
%% `restart_application`, D371's whole-build replacement in OTP's terms.
%%
%% Problems go to standard error and the status is 1.

-module(geng_release).
-export([main/1]).

main([Otp, Name, Vsn, Dir]) ->
    StartClean = filename:join([code:root_dir(), "bin", "start_clean.boot"]),
    try
        release(filename:absname(Otp), list_to_atom(Name), Vsn, filename:absname(Dir), StartClean),
        halt(0)
    catch
        throw:{geng_release, Message} ->
            io:put_chars(standard_error, [Message, "\n"]),
            halt(1)
    end.

release(Otp, App, Vsn, Root, StartClean) ->
    Rel = filename:join([Root, "releases", Vsn]),
    AppDir = filename:join([Root, "lib", atom_to_list(App) ++ "-" ++ Vsn]),
    ok = filelib:ensure_path(Rel),
    copy_application(Otp, AppDir),
    Apps = needed(App, AppDir),
    Earlier = earlier(Root, App, Vsn),
    RelBase = filename:join(Rel, atom_to_list(App)),
    ok = file:write_file(RelBase ++ ".rel", term(rel_term(App, Vsn, Apps))),
    keep_or_write(filename:join(Rel, "sys.config"), "[].\n"),
    keep_or_write(filename:join(Rel, "vm.args"),
        "## Written by geng release once; edit it, and a later release keeps it.\n"
        "-sname " ++ atom_to_list(App) ++ "\n"),
    Path = [filename:join(D, "ebin") || D <- filelib:wildcard(filename:join([Root, "lib", "*"]))]
        ++ [filename:join(code:lib_dir(A), "ebin") || {A, _} <- Apps, A =/= App],
    Options = [{path, Path}, {outdir, Rel}, silent],
    appup(AppDir, App, Vsn, [V || {V, _} <- Earlier]),
    [relup(RelBase, Earlier, Options) || Earlier =/= []],
    must(systools:make_script(RelBase, Options), "the boot script"),
    {ok, _} = file:copy(RelBase ++ ".boot", filename:join(Rel, "start.boot")),
    %% systools packs `sys.config` and the `relup` beside the `.rel`, and not
    %% `vm.args`, which the start script reads the node's name from once an
    %% upgrade has made this version the one that boots.
    VmArgs = {filename:join(Rel, "vm.args"), filename:join(["releases", Vsn, "vm.args"])},
    must(systools:make_tar(RelBase, [{erts, code:root_dir()}, {extra_files, [VmArgs]} | Options]), "the tarball"),
    Tar = filename:join([Root, "releases", atom_to_list(App) ++ "-" ++ Vsn ++ ".tar.gz"]),
    ok = file:rename(RelBase ++ ".tar.gz", Tar),
    %% The directory is the release's target system: ERTS and every
    %% application from the tarball, then the files a running node's
    %% `release_handler` keeps, naming this version as the one that boots.
    unpack(Tar, Root),
    Erts = erlang:system_info(version),
    ok = file:write_file(filename:join([Root, "releases", "start_erl.data"]), [Erts, " ", Vsn, "\n"]),
    Releases = filename:join([Root, "releases", "RELEASES"]),
    _ = file:delete(Releases),
    ok = release_handler:create_RELEASES(Root, filename:join(Root, "releases"), RelBase ++ ".rel", []),
    ok = filelib:ensure_path(filename:join(Root, "bin")),
    {ok, _} = file:copy(StartClean, filename:join([Root, "bin", "start_clean.boot"])),
    write_start_script(os:type(), filename:join([Root, "bin", atom_to_list(App)]), App),
    io:format("~s ~s: ~s, ~s~n",
              [App, Vsn, Tar,
               case Earlier of
                   [] -> "the first version in this directory";
                   _ -> ["an upgrade from ", lists:join(", ", [V || {V, _} <- Earlier])]
               end]).

%% The tarball's ERTS, applications and release directory, each moved in only
%% when the directory does not have it yet: what an earlier build unpacked is
%% the same, and ERTS copied out of a read-only store stays read-only, so
%% unpacking over it would be refused.
unpack(Tar, Root) ->
    Tmp = filename:join(Root, "geng-unpack"),
    remove(Tmp),
    ok = erl_tar:extract(Tar, [{cwd, Tmp}, compressed]),
    Entries = filelib:wildcard(filename:join(Tmp, "erts-*"))
        ++ filelib:wildcard(filename:join([Tmp, "lib", "*"]))
        ++ filelib:wildcard(filename:join([Tmp, "releases", "*"])),
    [begin
         To = filename:join(Root, string:prefix(From, Tmp ++ "/")),
         case filelib:is_file(To) of
             true -> ok;
             false -> ok = filelib:ensure_dir(To), ok = file:rename(From, To)
         end
     end || From <- Entries],
    remove(Tmp).

remove(Dir) ->
    _ = os:cmd("chmod -R u+w '" ++ Dir ++ "' 2>/dev/null"),
    _ = file:del_dir_r(Dir),
    ok.

%% The build's application, as a release lays one out: its `ebin` and its
%% `src`. A second build of one version replaces the first.
copy_application(Otp, AppDir) ->
    remove(AppDir),
    [copy_tree(filename:join(Otp, Sub), filename:join(AppDir, Sub)) || Sub <- ["ebin", "src"]],
    ok.

copy_tree(From, To) ->
    ok = filelib:ensure_path(To),
    [case filelib:is_dir(F) of
         true -> copy_tree(F, filename:join(To, filename:basename(F)));
         false -> {ok, _} = file:copy(F, filename:join(To, filename:basename(F)))
     end || F <- filelib:wildcard(filename:join(From, "*"))],
    ok.

%% Every application the release needs, each at the version this node has:
%% the application's own `applications`, closed over theirs, and `sasl`, whose
%% `release_handler` an upgrade uses.
needed(App, AppDir) ->
    {ok, [{application, App, Keys}]} = file:consult(filename:join([AppDir, "ebin", atom_to_list(App) ++ ".app"])),
    Direct = proplists:get_value(applications, Keys, []) ++ [sasl],
    Otp = close(Direct, []),
    [{A, vsn(A)} || A <- [kernel, stdlib | Otp -- [kernel, stdlib]]]
        ++ [{App, proplists:get_value(vsn, Keys)}].

close([], Seen) ->
    lists:reverse(Seen);
close([A | Rest], Seen) ->
    case lists:member(A, Seen) of
        true ->
            close(Rest, Seen);
        false ->
            case application:load(A) of
                ok -> ok;
                {error, {already_loaded, A}} -> ok;
                {error, Why} ->
                    throw({geng_release, io_lib:format(
                        "The application needs ~s, and this node cannot load it: ~0tp", [A, Why])})
            end,
            {ok, Deps} = application:get_key(A, applications),
            close(Rest ++ Deps, [A | Seen])
    end.

vsn(A) ->
    {ok, V} = application:get_key(A, vsn),
    V.

rel_term(App, Vsn, Apps) ->
    {release, {atom_to_list(App), Vsn}, {erts, erlang:system_info(version)},
     [{A, V} || {A, V} <- Apps, A =/= App] ++ [{App, Vsn}]}.

%% Every earlier version of this release the directory holds, with its `.rel`.
earlier(Root, App, Vsn) ->
    Rels = filelib:wildcard(filename:join([Root, "releases", "*", atom_to_list(App) ++ ".rel"])),
    lists:sort([{V, filename:rootname(R)} || R <- Rels,
                V <- [filename:basename(filename:dirname(R))], V =/= Vsn]).

%% The appup: up from each earlier version by D452's script when the
%% application can keep state, and by D438's `restart_application` when it
%% cannot; down to each by `restart_application`.
appup(_, _, _, []) ->
    ok;
appup(AppDir, App, Vsn, Earlier) ->
    Root = filename:dirname(filename:dirname(AppDir)),
    Ebin = filename:join(AppDir, "ebin"),
    Keeps = filelib:is_regular(filename:join(Ebin, "geng_upgrade.beam")),
    Up = [{V, case Keeps of
                  true -> keeping(App, Vsn, filename:join([Root, "lib", atom_to_list(App) ++ "-" ++ V, "ebin"]), Ebin);
                  false -> [{restart_application, App}]
              end} || V <- Earlier],
    Down = [{V, [{restart_application, App}]} || V <- Earlier],
    ok = file:write_file(filename:join(Ebin, atom_to_list(App) ++ ".appup"), term({Vsn, Up, Down})).

%% D452 · An upgrade that keeps state, in low-level instructions so that every
%% Geng process that holds callbacks is suspended before the first module is
%% loaded, and none runs the old build's code against the new one's
%% (§TT25.3). `geng_upgrade` is loaded first, since the steps call it.
keeping(App, Vsn, OldEbin, NewEbin) ->
    Old = digests(OldEbin),
    New = digests(NewEbin),
    Changed = lists:sort([M || {M, D} <- New, lists:keyfind(M, 1, Old) =/= {M, D}]),
    Removed = lists:sort([M || {M, _} <- Old, not lists:keymember(M, 1, New)]),
    Held = [geng_supervisor, geng_server, geng_statem],
    First = [{load, {geng_upgrade, brutal_purge, brutal_purge}} || lists:member(geng_upgrade, Changed)],
    [{load_object_code, {App, Vsn, Changed}},
     point_of_no_return]
    ++ First ++
    [{apply, {geng_upgrade, prepare, [Changed]}},
     {suspend, Held}]
    ++ [{load, {M, brutal_purge, brutal_purge}} || M <- Changed, M =/= geng_upgrade]
    ++ [{remove, {M, brutal_purge, brutal_purge}} || M <- Removed] ++
    [{apply, {geng_upgrade, forget, []}},
     {code_change, up, [{geng_supervisor, []}]},
     {code_change, up, [{geng_server, []}, {geng_statem, []}]},
     {resume, Held},
     {apply, {geng_upgrade, finish, []}}].

%% Each module's code, not its bytes: a `.beam` records the path its source
%% was compiled from, which is not the code (§TT25.1, §TT9).
digests(Ebin) ->
    [{M, D} || F <- filelib:wildcard(filename:join(Ebin, "*.beam")),
               {ok, {M, D}} <- [beam_lib:md5(F)]].

relup(RelBase, Earlier, Options) ->
    Bases = [Base || {_, Base} <- Earlier],
    must(systools:make_relup(RelBase, Bases, Bases, Options), "the relup").

must(ok, _) -> ok;
must({ok, _, _}, _) -> ok;
must({ok, _, _, _}, _) -> ok;
must(error, What) -> throw({geng_release, ["systools could not make ", What]});
must({error, Module, Why}, What) ->
    throw({geng_release, ["systools could not make ", What, ": ", Module:format_error(Why)]}).

keep_or_write(Path, Text) ->
    case filelib:is_regular(Path) of
        true -> ok;
        false -> ok = file:write_file(Path, Text)
    end.

term(Term) -> io_lib:format("~p.~n", [Term]).

write_start_script({win32, _}, Script, App) ->
    ok = file:write_file(Script ++ ".cmd", windows_start_script(App));
write_start_script(_, Script, App) ->
    ok = file:write_file(Script, start_script(App)),
    ok = file:change_mode(Script, 8#755).

%% The start script, in relx's shape: `foreground`, `daemon`, `stop`, `ping`,
%% `eval`, `remote`, `upgrade`. A helper node boots `start_clean`, so that
%% running a command never starts the application a second time.
start_script(App) ->
    Name = atom_to_list(App),
    ["#!/bin/sh\n"
     "# Written by geng release (m2-otp-app.md D437): the release ", Name, ".\n"
     "set -e\n"
     "NAME=", Name, "\n"
     "ROOTDIR=\"$(cd \"$(dirname \"$0\")/..\" && pwd)\"\n"
     "# release_handler rewrites this file on an upgrade, with no newline at the end.\n"
     "read ERTS_VSN REL_VSN < \"$ROOTDIR/releases/start_erl.data\" || [ -n \"$REL_VSN\" ]\n"
     "BINDIR=\"$ROOTDIR/erts-$ERTS_VSN/bin\"\n"
     "REL_DIR=\"$ROOTDIR/releases/$REL_VSN\"\n"
     "EMU=beam\n"
     "PROGNAME=erl\n"
     "export ROOTDIR BINDIR EMU PROGNAME\n"
     "NODE=$(sed -n 's/^-s\\{0,1\\}name[[:space:]][[:space:]]*\\([^[:space:]]*\\).*/\\1/p' \"$REL_DIR/vm.args\" | head -n 1)\n"
     "\n"
     "# One expression evaluated on the running node, printed. The expression and\n"
     "# the node go by the environment, so no quoting of either reaches the shell.\n"
     "rpc() {\n"
     "  GENG_EXPR=\"$1\" GENG_NODE=\"$NODE\" \"$BINDIR/erlexec\" -boot \"$ROOTDIR/bin/start_clean\" -noshell -hidden \\\n"
     "    -sname \"${NAME}_rpc_$$\" -eval '[_, H] = string:split(atom_to_list(node()), \"@\"), T = list_to_atom(os:getenv(\"GENG_NODE\") ++ \"@\" ++ H), {ok, Ts, _} = erl_scan:string(os:getenv(\"GENG_EXPR\")), {ok, Es} = erl_parse:parse_exprs(Ts), case rpc:call(T, erl_eval, exprs, [Es, []]) of {value, V, _} -> io:format(\"~p~n\", [V]), halt(0); {badrpc, R} -> io:format(standard_error, \"~p~n\", [R]), halt(1) end.'\n"
     "}\n"
     "\n"
     "case \"${1:-}\" in\n"
     "  foreground)\n"
     "    shift\n"
     "    exec \"$BINDIR/erlexec\" -boot \"$REL_DIR/start\" -config \"$REL_DIR/sys\" \\\n"
     "      -args_file \"$REL_DIR/vm.args\" -mode embedded -noinput -extra \"$@\" ;;\n"
     "  daemon)\n"
     "    mkdir -p \"$ROOTDIR/log\" \"$ROOTDIR/tmp\"\n"
     "    \"$BINDIR/run_erl\" -daemon \"$ROOTDIR/tmp/\" \"$ROOTDIR/log\" \"exec \\\"$0\\\" foreground\" ;;\n"
     "  stop) rpc \"init:stop().\" > /dev/null ;;\n"
     "  ping) rpc \"pong.\" ;;\n"
     "  eval) rpc \"$2\" ;;\n"
     "  remote)\n"
     "    exec \"$BINDIR/erlexec\" -boot \"$ROOTDIR/bin/start_clean\" -hidden -sname \"${NAME}_remsh_$$\" \\\n"
     "      -remsh \"$NODE@$(hostname -s)\" ;;\n"
     "  upgrade)\n"
     "    # The tarball geng release wrote, copied into releases/, goes where\n"
     "    # release_handler looks for it: releases/VSN/NAME.tar.gz, unpacked as VSN/NAME.\n"
     "    if [ -f \"$ROOTDIR/releases/$NAME-$2.tar.gz\" ]; then\n"
     "      mkdir -p \"$ROOTDIR/releases/$2\"\n"
     "      mv \"$ROOTDIR/releases/$NAME-$2.tar.gz\" \"$ROOTDIR/releases/$2/$NAME.tar.gz\"\n"
     "    fi\n"
     "    rpc \"{ok, V} = release_handler:unpack_release(\\\"$2/$NAME\\\"), {ok, _, _} = release_handler:install_release(V), ok = release_handler:make_permanent(V), V.\" ;;\n"
     "  *)\n"
     "    echo \"usage: $0 foreground [ARGS] | daemon | stop | ping | eval EXPR | remote | upgrade VSN\" >&2\n"
     "    exit 1 ;;\n"
     "esac\n"].

%% The same script for Windows' cmd.exe, with its line ends. There is no
%% `daemon`: `run_erl` is Unix's.
windows_start_script(App) ->
    Name = atom_to_list(App),
    [
     "@echo off\r\n"
     "rem Written by geng release (m2-otp-app.md D437): the release ", Name, ", on Windows.\r\n"
     "setlocal DisableDelayedExpansion\r\n"
     "set \"NAME=", Name, "\"\r\n"
     "for %%d in (\"%~dp0..\") do set \"ROOTDIR=%%~fd\"\r\n"
     "rem release_handler rewrites this file on an upgrade, with no newline at the end.\r\n"
     "for /f \"usebackq tokens=1,2\" %%a in (\"%ROOTDIR%\\releases\\start_erl.data\") do (\r\n"
     "  set \"ERTS_VSN=%%a\"\r\n"
     "  set \"REL_VSN=%%b\"\r\n"
     ")\r\n"
     "set \"BINDIR=%ROOTDIR%\\erts-%ERTS_VSN%\\bin\"\r\n"
     "set \"REL_DIR=%ROOTDIR%\\releases\\%REL_VSN%\"\r\n"
     "set \"EMU=beam\"\r\n"
     "set \"PROGNAME=erl\"\r\n"
     "set \"NODE=\"\r\n"
     "for /f \"usebackq tokens=1,2\" %%a in (\"%REL_DIR%\\vm.args\") do (\r\n"
     "  if \"%%a\"==\"-sname\" if not defined NODE set \"NODE=%%b\"\r\n"
     "  if \"%%a\"==\"-name\" if not defined NODE set \"NODE=%%b\"\r\n"
     ")\r\n"
     "if \"%~1\"==\"foreground\" goto foreground\r\n"
     "if \"%~1\"==\"stop\" goto stop\r\n"
     "if \"%~1\"==\"ping\" goto ping\r\n"
     "if \"%~1\"==\"eval\" goto eval\r\n"
     "if \"%~1\"==\"remote\" goto remote\r\n"
     "if \"%~1\"==\"upgrade\" goto upgrade\r\n"
     "echo usage: %~nx0 foreground [ARGS] ^| stop ^| ping ^| eval EXPR ^| remote ^| upgrade VSN 1>&2\r\n"
     "exit /b 1\r\n"
     "\r\n"
     ":foreground\r\n"
     "set \"ARGS=\"\r\n"
     ":more\r\n"
     "shift\r\n"
     "if [%1]==[] goto start\r\n"
     "set ARGS=%ARGS% %1\r\n"
     "goto more\r\n"
     ":start\r\n"
     "\"%BINDIR%\\erl.exe\" -boot \"%REL_DIR%\\start\" -config \"%REL_DIR%\\sys\" -args_file \"%REL_DIR%\\vm.args\" -mode embedded -noinput -extra%ARGS%\r\n"
     "exit /b %ERRORLEVEL%\r\n"
     "\r\n"
     ":stop\r\n"
     "set \"GENG_EXPR=init:stop().\"\r\n"
     "call :rpc >nul\r\n"
     "exit /b %ERRORLEVEL%\r\n"
     "\r\n"
     ":ping\r\n"
     "set \"GENG_EXPR=pong.\"\r\n"
     "goto rpc\r\n"
     "\r\n"
     ":eval\r\n"
     "set \"GENG_EXPR=%~2\"\r\n"
     "goto rpc\r\n"
     "\r\n"
     ":remote\r\n"
     "\"%BINDIR%\\erl.exe\" -boot \"%ROOTDIR%\\bin\\start_clean\" -hidden -sname \"%NAME%_remsh_%RANDOM%\" -remsh \"%NODE%@%COMPUTERNAME%\"\r\n"
     "exit /b %ERRORLEVEL%\r\n"
     "\r\n"
     ":upgrade\r\n"
     "rem The tarball geng release wrote, copied into releases\\, goes where\r\n"
     "rem release_handler looks for it: releases\\VSN\\NAME.tar.gz, unpacked as VSN/NAME.\r\n"
     "if exist \"%ROOTDIR%\\releases\\%NAME%-%~2.tar.gz\" (\r\n"
     "  if not exist \"%ROOTDIR%\\releases\\%~2\" mkdir \"%ROOTDIR%\\releases\\%~2\"\r\n"
     "  move /y \"%ROOTDIR%\\releases\\%NAME%-%~2.tar.gz\" \"%ROOTDIR%\\releases\\%~2\\%NAME%.tar.gz\" >nul\r\n"
     ")\r\n"
     "rem On Windows make_permanent ends by renaming the node's Windows service. This\r\n"
     "rem script starts no service, so it answers service_name_missmatch once the new\r\n"
     "rem version is saved as the one that boots, and leaves init:make_permanent undone.\r\n"
     "set GENG_EXPR={ok, V} = release_handler:unpack_release(\"%~2/%NAME%\"), {ok, _, _} = release_handler:install_release(V), true = lists:member(release_handler:make_permanent(V), [ok, {error, {service_update_failed, service_name_missmatch}}]), ok = init:make_permanent(filename:join([code:root_dir(), releases, V, start]), filename:join([code:root_dir(), releases, V, sys])), V.\r\n"
     "goto rpc\r\n"
     "\r\n"
     "rem One expression evaluated on the running node, printed. The expression and the\r\n"
     "rem node go by the environment, and the code here has no double quote in it.\r\n"
     ":rpc\r\n"
     "set \"GENG_NODE=%NODE%\"\r\n"
     "\"%BINDIR%\\erl.exe\" -boot \"%ROOTDIR%\\bin\\start_clean\" -noshell -hidden -sname \"%NAME%_rpc_%RANDOM%\" -eval \"[_, H] = string:split(atom_to_list(node()), [64]), T = list_to_atom(os:getenv(atom_to_list('GENG_NODE')) ++ [64] ++ H), {ok, Ts, _} = erl_scan:string(os:getenv(atom_to_list('GENG_EXPR'))), {ok, Es} = erl_parse:parse_exprs(Ts), case rpc:call(T, erl_eval, exprs, [Es, []]) of {value, V, _} -> io:format('~p~n', [V]), halt(0); {badrpc, R} -> io:format(standard_error, '~p~n', [R]), halt(1) end.\"\r\n"
     "exit /b %ERRORLEVEL%\r\n"].
