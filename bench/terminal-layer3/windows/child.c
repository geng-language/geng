#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static FILE *logf;
static void say(const char *fmt, ...) {
    va_list a; va_start(a, fmt); vfprintf(logf, fmt, a); va_end(a); fflush(logf);
}
static BOOL WINAPI ctrl(DWORD ev) {
    say("ctrl-event %lu\n", ev);
    if (ev == CTRL_CLOSE_EVENT) { Sleep(10000); }
    return TRUE;
}
int main(int argc, char **argv) {
    logf = fopen(getenv("PROBE_LOG"), "a");
    const char *how = argc > 1 ? argv[1] : "restore";
    HANDLE in = GetStdHandle(STD_INPUT_HANDLE), out = GetStdHandle(STD_OUTPUT_HANDLE);
    DWORD mi = 0, mo = 0;
    GetConsoleMode(in, &mi); GetConsoleMode(out, &mo);
    say("child %s: before in=%04lx out=%04lx\n", how, mi, mo);
    SetConsoleCtrlHandler(ctrl, TRUE);
    BOOL ok = SetConsoleMode(in, ENABLE_WINDOW_INPUT | ENABLE_VIRTUAL_TERMINAL_INPUT);
    BOOL ok2 = SetConsoleMode(out, mo | ENABLE_VIRTUAL_TERMINAL_PROCESSING | DISABLE_NEWLINE_AUTO_RETURN);
    DWORD ri = 0, ro = 0; GetConsoleMode(in, &ri); GetConsoleMode(out, &ro);
    say("raw set %d %d: in=%04lx out=%04lx\n", ok, ok2, ri, ro);
    printf("ready\n"); fflush(stdout);
    DWORD start = GetTickCount();
    while (GetTickCount() - start < 3000) {
        if (WaitForSingleObject(in, 100) != WAIT_OBJECT_0) continue;
        INPUT_RECORD r[64]; DWORD n = 0;
        if (!ReadConsoleInputW(in, r, 64, &n)) { say("read failed %lu\n", GetLastError()); break; }
        for (DWORD i = 0; i < n; i++) {
            if (r[i].EventType == KEY_EVENT && r[i].Event.KeyEvent.bKeyDown)
                say("key u%04x vk%02x\n", r[i].Event.KeyEvent.uChar.UnicodeChar, r[i].Event.KeyEvent.wVirtualKeyCode);
            else if (r[i].EventType == WINDOW_BUFFER_SIZE_EVENT) {
                CONSOLE_SCREEN_BUFFER_INFO b; GetConsoleScreenBufferInfo(out, &b);
                say("size event %dx%d, window %dx%d\n", r[i].Event.WindowBufferSizeEvent.dwSize.X,
                    r[i].Event.WindowBufferSizeEvent.dwSize.Y, b.srWindow.Right - b.srWindow.Left + 1,
                    b.srWindow.Bottom - b.srWindow.Top + 1);
            } else if (r[i].EventType != KEY_EVENT) say("event %d\n", r[i].EventType);
        }
    }
    say("ending %s\n", how);
    if (!strcmp(how, "restore")) { SetConsoleMode(in, mi); SetConsoleMode(out, mo); return 0; }
    if (!strcmp(how, "crash")) { *(volatile int *)0 = 1; }
    if (!strcmp(how, "terminate")) TerminateProcess(GetCurrentProcess(), 7);
    return 0;  /* norestore */
}
