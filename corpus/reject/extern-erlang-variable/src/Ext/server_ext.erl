-module(server_ext).
-export([call/4, any_term/1]).

call(_Server, _Request, Succeed, _Fail) -> Succeed(ok), none.

any_term(Which) -> Which.
