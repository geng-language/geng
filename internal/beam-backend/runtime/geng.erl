%% The Erlang shell's view of a Geng build (geng-lang m2-beam-toptier.md §TT8,
%% D440): a Geng module's Erlang name is its package's, escaped, then its
%% module's, joined with `@` (`m2-beam.md` §BM17.3), which is right for the
%% code server and hard to read at a console. There is no Geng REPL (D410), so
%% this is what a person at `remote` or `erl` has:
%%
%%     1> geng:name('app@Grid@Store').
%%     <<"Grid.Store">>
%%     2> geng:name('github_dcom@geng_hlanguage@beam@Beam@Server').
%%     <<"github.com/geng-language/beam Beam.Server">>
%%     3> geng:module("Grid.Store").
%%     'app@Grid@Store'
%%     4> geng:modules().
%%     [{'app@Grid@Store', <<"Grid.Store">>}, ...]
%%
%% A process a `Beam.Supervisor` tree started is labelled with its id
%% (`{geng_server, Id}`, `{geng_worker, Id}`, `{geng_supervisor, Id}`), which
%% observer and `sys:get_status/1` show.

-module(geng).
-export([name/1, module/1, module/2, modules/0]).

%% The Geng name of an Erlang module, or `undefined` for one that is not
%% Geng's. The application's own modules are named without their package.
name(Module) when is_atom(Module) ->
    Segments = string:split(atom_to_list(Module), "@", all),
    case lists:splitwith(fun(S) -> not upper(S) end, Segments) of
        {[_ | _] = Package, [_ | _] = Names} ->
            case lists:all(fun upper/1, Names) of
                true ->
                    Geng = lists:join(".", Names),
                    case Package of
                        ["app"] -> unicode:characters_to_binary(Geng);
                        ["core"] -> unicode:characters_to_binary(["core ", Geng]);
                        _ -> unicode:characters_to_binary([lists:join("/", [unescape(P) || P <- Package]), " ", Geng])
                    end;
                false ->
                    undefined
            end;
        _ ->
            undefined
    end.

%% The Erlang module of one of the application's Geng modules.
module(Name) ->
    list_to_atom(lists:flatten(["app@", string:replace(to_list(Name), ".", "@", all)])).

%% The Erlang module of a package's Geng module: `core`, or a package such as
%% "github.com/geng-language/beam".
module(Package, Name) ->
    Escaped = lists:join("@", [escape(P) || P <- string:split(to_list(Package), "/", all)]),
    list_to_atom(lists:flatten([Escaped, "@", string:replace(to_list(Name), ".", "@", all)])).

%% Every loaded Geng module, with its Geng name.
modules() ->
    lists:sort([{M, N} || {M, _} <- code:all_loaded(), N <- [name(M)], N =/= undefined]).

upper([C | _]) -> C >= $A andalso C =< $Z;
upper(_) -> false.

unescape([$_, $d | Rest]) -> [$. | unescape(Rest)];
unescape([$_, $h | Rest]) -> [$- | unescape(Rest)];
unescape([$_, $u | Rest]) -> [$_ | unescape(Rest)];
unescape([$_, $t | Rest]) -> [$~ | unescape(Rest)];
unescape([C | Rest]) -> [C | unescape(Rest)];
unescape([]) -> [].

escape([$_ | Rest]) -> "_u" ++ escape(Rest);
escape([$. | Rest]) -> "_d" ++ escape(Rest);
escape([$- | Rest]) -> "_h" ++ escape(Rest);
escape([$~ | Rest]) -> "_t" ++ escape(Rest);
escape([C | Rest]) -> [C | escape(Rest)];
escape([]) -> [].

to_list(B) when is_binary(B) -> unicode:characters_to_list(B);
to_list(L) when is_list(L) -> L.
