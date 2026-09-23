%% A Geng build as an OTP application: its start module (docs/m2-otp-app.md
%% D433, D434). Every Geng application's `.app` names it as `mod`, and what it
%% starts is the application's `geng_start` environment value, which the build
%% writes:
%%
%% | `geng_start` | what the application's supervisor runs |
%% |---|---|
%% | `library` | nothing: a library's roots are for Erlang to call |
%% | `{main, M}` | `main`, as a worker; when it ends, `init:stop/1` with its status |
%%
%% **A `main` stops the node with `init:stop(Status)`, not `erlang:halt/1`**
%% (D434). In a release the node is the release's: `init:stop/1` stops every
%% application in reverse order, supervisors' shutdowns and all, and then exits
%% with the status (`m2-otp-app.md` §OA3). The escript keeps `halt`, since
%% there the node is the program's. `main` runs with this supervisor as its
%% tree's parent, so a shutdown that reaches it cancels the tree and its
%% release handlers run, as a `Beam.Worker`'s do (D376, D404).
%%
%% **Stopping the application erases the values its modules kept** (D412's
%% `persistent_term` entries, `{Module, Name}`). A kept value can hold a fun of
%% the code that made it, and an upgrade that replaces the whole application
%% (D371, `restart_application`) purges that code: without this, the new
%% version's first reference to such a value finds the old term and calls a fun
%% that is gone, which is `badfun` (§OA9).

-module(geng_app).
-behaviour(application).
-behaviour(supervisor).
-export([start/2, stop/1, init/1, start_main/2]).

start(_Type, _Args) ->
    {ok, App} = application:get_application(),
    Start = application:get_env(App, geng_start, library),
    case supervisor:start_link(?MODULE, Start) of
        {ok, Pid} -> {ok, Pid, App};
        Other -> Other
    end.

stop(App) ->
    {ok, Modules} = application:get_key(App, modules),
    Kept = [Key || {Key = {Module, _}, _} <- persistent_term:get(),
                   is_atom(Module), lists:member(Module, Modules)],
    _ = [persistent_term:erase(Key) || Key <- Kept],
    ok.

init(library) ->
    {ok, {#{strategy => one_for_one}, []}};
init({main, Module}) ->
    {ok, {#{strategy => one_for_one, intensity => 0, period => 1},
          [#{id => main,
             start => {?MODULE, start_main, [Module, self()]},
             restart => temporary,
             shutdown => infinity,
             type => worker}]}}.

%% `main` in a process of its own, linked to the supervisor, which is its
%% tree's parent; its status is the node's. `Module` is the build's
%% `geng_main`, named by the environment rather than here so that a library,
%% which has none, has nothing in it to call.
start_main(Module, Parent) ->
    Pid = proc_lib:spawn_link(fun() ->
        persistent_term:put({geng_rt, in_release}, true),
        Status = Module:run(init:get_plain_arguments(), Parent),
        init:stop(Status)
    end),
    {ok, Pid}.
