/* Ctrl-C raised on a console of the program's own (geng-lang m4-windows.md
 * §WN18, §WN20).
 *
 * `GenerateConsoleCtrlEvent` needs a console, and a program run with its
 * standard handles redirected may have none to raise one on: under Wine it is
 * attached to one that refuses it, and on Windows it shares its parent's, so
 * the event would reach the parent too. So `own` gives that up and makes a
 * console of its own, and keeps the standard handles the program was started
 * with, which `AllocConsole` replaces. On Windows the console opens a window.
 * The event goes to every process on the console, which is only this one.
 *
 * `own` comes before anything listens. On Windows `AllocConsole` drops the
 * control handlers the program had installed, so a listener's handler
 * installed before it is gone, and Ctrl-C ends the program by its default
 * (Wine keeps them). */

#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include "geng.h"

static int made;

geng_cancel console_event_own(geng_wait *wait) {
    if (!made) {
        HANDLE in = GetStdHandle(STD_INPUT_HANDLE);
        HANDLE out = GetStdHandle(STD_OUTPUT_HANDLE);
        HANDLE err = GetStdHandle(STD_ERROR_HANDLE);
        FreeConsole();
        if (!AllocConsole()) geng_crash("no console to raise Ctrl-C on");
        SetStdHandle(STD_INPUT_HANDLE, in);
        SetStdHandle(STD_OUTPUT_HANDLE, out);
        SetStdHandle(STD_ERROR_HANDLE, err);
        made = 1;
    }
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

geng_cancel console_event_ctrl_c(int32_t ms, geng_wait *wait) {
    if (!made) geng_crash("ConsoleEvent.ctrlC before ConsoleEvent.own");
    if (!GenerateConsoleCtrlEvent(CTRL_C_EVENT, 0)) geng_crash("Ctrl-C was not raised");
    if (ms > 0) Sleep((DWORD) ms);
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}
