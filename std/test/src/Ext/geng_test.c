/* `Test.Runner.runThunkWith` natively (geng-lang `m3-closeout.md` D764): the
 * thunk runs inside the runtime's `geng_catch`, so a crash in it -- a
 * `Debug.todo`, an incomplete match, the stack exhausted -- is answered as the
 * error, which the runner makes the test's failure, instead of ending the
 * run. The two callbacks build the `Result`, as on the other targets. */

#include "geng.h"

typedef struct {
    void *thunk;
    void *adapter;
    geng_slot arg;
    geng_slot result;
} thunk_call;

static void call_thunk(void *env) {
    thunk_call *c = env;
    c->result = geng_call(c->thunk, c->adapter, &c->arg);
}

geng_slot geng_test_run_thunk_with(void *ok, void *ok_adapter, void *err, void *err_adapter, void *thunk,
                                   void *thunk_adapter, geng_slot arg) {
    thunk_call c = {thunk, thunk_adapter, arg, {{0}, GENG_U}};
    void *message = geng_catch(call_thunk, &c);
    return message == NULL ? geng_call(ok, ok_adapter, &c.result)
                           : geng_call(err, err_adapter, (geng_slot[]) {geng_slot_P(message)});
}
