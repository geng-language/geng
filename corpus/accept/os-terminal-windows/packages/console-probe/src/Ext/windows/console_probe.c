/* What os-terminal-windows needs of the console that Os.Terminal does not
 * give (geng-lang m4-terminal.md §TU18): the console's modes as the names of
 * the flags raw mode changes, Ctrl-Break raised on it, and two endings Geng
 * has no call for. */

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <string.h>

#include "geng.h"

geng_cancel console_probe_modes(geng_wait *wait) {
    DWORD in = 0, out = 0;
    char text[128] = "";
    if (!GetConsoleMode(GetStdHandle(STD_INPUT_HANDLE), &in) || !GetConsoleMode(GetStdHandle(STD_OUTPUT_HANDLE), &out)) {
        strcpy(text, "no console");
    } else {
        strcat(text, "in");
        if (in & ENABLE_LINE_INPUT) strcat(text, " line");
        if (in & ENABLE_ECHO_INPUT) strcat(text, " echo");
        if (in & ENABLE_PROCESSED_INPUT) strcat(text, " processed");
        if (in & ENABLE_VIRTUAL_TERMINAL_INPUT) strcat(text, " vt");
        strcat(text, ", out");
        strcat(text, (out & DISABLE_NEWLINE_AUTO_RETURN) ? " no-auto-return" : " auto-return");
    }
    geng_succeed(wait, geng_slot_P(geng_string_from_utf8_trusted(text, strlen(text))));
    return (geng_cancel) {0};
}

geng_cancel console_probe_ctrl_break(int32_t ms, geng_wait *wait) {
    if (!GenerateConsoleCtrlEvent(CTRL_BREAK_EVENT, 0)) geng_crash("Ctrl-Break was not raised");
    if (ms > 0) Sleep((DWORD) ms);
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

geng_cancel console_probe_access_violation(geng_wait *wait) {
    *(volatile int *) 0 = 1;
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

geng_cancel console_probe_terminate_self(geng_wait *wait) {
    TerminateProcess(GetCurrentProcess(), 9);
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}
