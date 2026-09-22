-module(checked_ext).
-export([call/3, fail_now/3, never_answers/3]).

%% A server that answers whatever it was handed.
call(Reply, Succeed, _Fail) -> Succeed(Reply), none.

%% D421's second kind: each calls the continuation it was handed with the term
%% it was given, and the continuation is the one the backend built for a
%% variable no value can be.
fail_now(Term, _Succeed, Fail) -> Fail(Term), none.

never_answers(Term, Succeed, _Fail) -> Succeed(Term), none.
