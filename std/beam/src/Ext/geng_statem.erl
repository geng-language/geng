%% `Beam.StateMachine`'s `gen_statem` (geng-lang m2-beam-toptier.md D450,
%% §TT22): a `gen_statem` whose callbacks are a Geng `StateMachine.Spec`, which
%% a `Beam.Supervisor` tree starts as it starts a `Server.Spec` (D436).
%%
%% The machine runs in `handle_event_function` mode, one Geng function over
%% every state, since a Geng state is a value rather than an atom naming a
%% function, and always with `state_enter`, since the callback mode is the
%% module's and not the spec's: a spec without `withEnter` answers its enter
%% calls with `keep_state_and_data`. The state `gen_statem` compares is the
%% Geng state itself, so a change of state is a different term; the data is
%% `#{data, id, parent, spec}`, and only `data` is Geng's.
%%
%% A `Spec` is D443's flat tuple, its record's fields in alphabetical order:
%% `{spec, Enter, Handle, Init, Keep, Migration, Release}`. `Handle` takes one record, `#{data, event,
%% place, state}`, whose `event` is the unchecked `Raw` event this builds
%% (`{rawCall, Term}`, `rawStateTimeout`, ...) and the Geng side checks
%% through `Inbound`. It answers `#{actions, next}`: `actions` a tuple of
%% `Action`s whose replies are already outbound, `next` a `Next`. `GoTo` and
%% `TimeoutAfter` carry a record, so they are flat too: `{goTo, Data, State}`,
%% `{timeoutAfter, Milliseconds, Name}`.
%%
%% Each task runs to its answer with `geng_rt:run/2` in the machine's own
%% process, with the machine's parent as the tree's parent, as `geng_server`'s
%% do (D375, §BM4), so a supervisor's `shutdown` during a callback cancels it
%% and its release handlers run.

-module(geng_statem).
-behaviour(gen_statem).
-export([start_spec/2]).
-export([callback_mode/0, init/1, handle_event/4, terminate/3, code_change/4]).

%% A machine a `Beam.Supervisor` tree declares, registered under its id.
start_spec({local, Id} = Name, Spec) ->
    gen_statem:start_link(Name, ?MODULE, {Id, Spec}, []);
%% Or in a registry, under its string id (Dgmk2).
start_spec({via, geng_registry, {_, Id}} = Name, Spec) ->
    gen_statem:start_link(Name, ?MODULE, {Id, Spec}, []).

callback_mode() ->
    [handle_event_function, state_enter].

init({Id, {spec, _Enter, _Handle, Init, _Keep, _Migration, _Release} = Spec}) ->
    %% Trapping exits is how the parent's exit reaches a running tree as a
    %% message rather than killing the process under it (D376).
    process_flag(trap_exit, true),
    proc_lib:set_label({geng_statem, Id}),
    Parent = parent(),
    {ok, #{data := Data, state := State}} = geng_rt:run(Init, Parent),
    {ok, State, #{data => Data, id => Id, parent => Parent, spec => Spec}}.

%% D452, D458 · An upgrade that keeps state, as `geng_server`'s
%% `code_change` does it: the machine's state and data, as the record `#{data,
%% state}` its spec's `keep` and `withMigration` read, kept, migrated or
%% restarted; and outside one of `geng release`'s upgrades, refused (D457).
code_change(_OldVsn, State, D, _Extra) ->
    case geng_upgrade:active() of
        true -> upgraded(State, D);
        false -> {error, {geng_upgrade, geng_server:upgrade_refused()}}
    end.

upgraded(State, #{id := Id, parent := Parent, data := Data} = D) ->
    case geng_upgrade:spec(startStateMachine, Id) of
        {ok, {spec, _, _, _, Keep, Migration, _} = New} ->
            Place = <<"the state machine ", (id_text(Id))/binary, "'s state and data, after an upgrade">>,
            case geng_upgrade:state(Keep, Migration, Place, #{data => Data, state => State}, Parent) of
                {restart, Why} ->
                    geng_upgrade:restart(state_machine, Id, Parent, Why),
                    {ok, State, D};
                {Outcome, #{data := Data2, state := State2}} ->
                    geng_upgrade:outcome(state_machine, Id, Outcome),
                    {ok, State2, D#{data := Data2, spec := New}}
            end;
        none ->
            %% A dynamic child: `geng_upgrade:finish/0` decides (D455).
            {ok, State, D}
    end.

%% A state entered, the first one included, with the state left as `Old`.
handle_event(enter, Old, State, #{spec := {spec, Enter, _, _, _, _, _}} = D) ->
    case Enter of
        nothing ->
            keep_state_and_data;
        {just, F} ->
            #{data := Data} = D,
            {ok, #{actions := Actions, data := Data2}} =
                geng_rt:run(F(#{data => Data, from => Old, to => State}), maps:get(parent, D)),
            {keep_state, D#{data := Data2}, actions(Actions, entering)}
    end;
%% The machine traps exits only so that its parent's reaches a running tree,
%% and `gen_statem` takes the parent's between callbacks itself, so every other
%% link behaves as if it did not trap, as a `geng_server`'s does.
handle_event(info, {'EXIT', _, normal}, _State, _D) ->
    keep_state_and_data;
handle_event(info, {'EXIT', _, Reason}, _State, D) ->
    {stop, Reason, D};
%% A `'DOWN'` for a watch `Beam.Process.monitorMessage` made is the Geng
%% message it stands for (D429).
handle_event(info, {'DOWN', _, process, _, _} = Down, State, D) ->
    case geng_process:down(Down) of
        {message, Message} -> step({rawInfo, Message}, none, State, D);
        none -> step({rawInfo, Down}, none, State, D)
    end;
handle_event({call, From}, Request, State, D) ->
    step({rawCall, Request}, From, State, D);
handle_event(cast, Request, State, D) ->
    step({rawCast, Request}, none, State, D);
handle_event(info, Message, State, D) ->
    step({rawInfo, Message}, none, State, D);
handle_event(state_timeout, _, State, D) ->
    step(rawStateTimeout, none, State, D);
handle_event(timeout, _, State, D) ->
    step(rawEventTimeout, none, State, D);
handle_event({timeout, Name}, _, State, D) ->
    step({rawTimeout, erlang:atom_to_binary(Name, utf8)}, none, State, D).

%% One event, handed to Geng's `handle`. `From` is the call's, or `none`.
step(Raw, From, State, #{data := Data, id := Id, parent := Parent, spec := {spec, _, Handle, _, _, _, _}} = D) ->
    Place = <<"the state machine ", (id_text(Id))/binary>>,
    {ok, #{actions := Actions, next := Next}} =
        geng_rt:run(Handle(#{data => Data, event => Raw, place => Place, state => State}), Parent),
    case Next of
        {stay, Data2} ->
            {keep_state, D#{data := Data2}, actions(Actions, From)};
        {goTo, Data2, State2} ->
            {next_state, State2, D#{data := Data2}, actions(Actions, From)};
        stop ->
            %% Only the reply goes out before the machine stops.
            {stop_and_reply, normal, [A || {reply, _, _} = A <- actions(Actions, From)], D}
    end.

%% D464 · The machine's release, `withRelease`'s function, handed its state
%% and data at every stop but a kill, as `geng_server:terminate/2` is: a
%% `Stop`, a crash, a link's abnormal exit, and the parent's exit, between
%% callbacks or, cancelling one, in the middle of it.
terminate(_Reason, State, #{data := Data, parent := Parent, spec := {spec, _, _, _, _, _, Release}}) ->
    case Release of
        nothing -> ok;
        {just, F} -> {ok, _} = geng_rt:run(F(#{data => Data, state => State}), Parent), ok
    end.

%% A tuple of Geng `Action`s as `gen_statem`'s, in order. `From` is the call
%% being handled, `none` when no call is, or `entering` for an enter call,
%% where a `Reply` cannot be written and a `Postpone` is not allowed.
actions(Actions, From) ->
    actions(erlang:tuple_to_list(Actions), From, false).

actions([], _From, _Replied) ->
    [];
actions([{reply, Reply} | Rest], From, Replied) ->
    case From of
        _ when Replied -> refuse(<<"a second Reply to one call">>);
        none -> refuse(<<"a Reply where no call is being handled">>);
        entering -> refuse(<<"a Reply where no call is being handled">>);
        _ -> [{reply, From, Reply} | actions(Rest, From, true)]
    end;
actions([postpone | _], entering, _Replied) ->
    refuse(<<"a Postpone when a state is entered">>);
actions([postpone | Rest], From, Replied) ->
    [postpone | actions(Rest, From, Replied)];
actions([{stateTimeoutAfter, Ms} | Rest], From, Replied) ->
    [{state_timeout, time(Ms), none} | actions(Rest, From, Replied)];
actions([{eventTimeoutAfter, Ms} | Rest], From, Replied) ->
    [{timeout, time(Ms), none} | actions(Rest, From, Replied)];
actions([{timeoutAfter, Ms, Name} | Rest], From, Replied) ->
    [{{timeout, name(Name)}, time(Ms), none} | actions(Rest, From, Replied)];
actions([{cancelTimeout, Name} | Rest], From, Replied) ->
    [{{timeout, name(Name)}, cancel} | actions(Rest, From, Replied)].

%% A time of nought or less fires as soon as nothing else is waiting.
time(Ms) when Ms > 0 -> Ms;
time(_) -> 0.

%% A named timeout's name is an atom, so names are fixed ones (D450).
name(Name) -> erlang:binary_to_atom(Name, utf8).

-spec refuse(binary()) -> no_return().
refuse(What) ->
    erlang:error({geng_state_machine, What}).

%% `gen_statem`'s parent, as `gen` finds it: the process that started this
%% one, which `proc_lib` records by name when it has one.
parent() ->
    case get('$ancestors') of
        [P | _] when is_pid(P) -> P;
        [Name | _] when is_atom(Name) -> whereis(Name);
        _ -> undefined
    end.

%% An id is its tree's atom, or a string in a registry (Dgmk2).
id_text(Id) when erlang:is_atom(Id) -> erlang:atom_to_binary(Id, utf8);
id_text(Id) -> Id.
