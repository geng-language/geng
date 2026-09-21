-module(boundary_ext).
-export([give/1, call_with/1, succeed_with/3, fail_with/3, emit/4]).

%% Terms an Erlang implementation could hand back, by name.
term(<<"2^40">>) -> 1 bsl 40;
term(<<"7">>) -> 7;
term(<<"1.5">>) -> 1.5;
term(<<"a binary">>) -> <<"7">>;
term(<<"latin-1">>) -> <<255, 254, 65>>.

give(Which) -> term(Which).

%% Calls the Geng function it was handed with a term that is not an Int.
call_with(F) -> integer_to_binary(F(<<"x">>)).

succeed_with(Which, Succeed, _Fail) -> Succeed(term(Which)), none.

fail_with(Which, _Succeed, Fail) -> Fail(term(Which)), none.

emit(#{emit := Emit}, Which, Succeed, _Fail) -> Emit(term(Which)), Succeed(ok), none.
