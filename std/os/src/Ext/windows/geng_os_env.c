/* `Os.Env`'s rows on Windows (geng-lang docs/m4-windows.md §WN16): D193's
 * convention in C, answering at once with nothing to cancel. Text is the
 * system's UTF-16 as WTF-8 (D1076), and `Os.Env` repairs it to `String`s as on
 * Linux (D528). */

#include "geng_os.h"

/* The arguments after the program's name, from the command line as the
 * system gave it, split by the C runtime's rules (Rust's `args` on Windows
 * splits it so too): the program's name runs to the next space or tab, or
 * between quotes without escapes; then whitespace outside quotes separates
 * arguments, a `"` toggles quoting, `""` inside quotes is a `"`, and
 * backslashes are literal unless they come before a `"`, where each two are
 * one and an odd one makes the `"` literal. `main`'s `argv` would have been
 * through the ANSI code page, which loses what it cannot spell. */
geng_cancel geng_os_env_args(geng_wait *wait) {
    const wchar_t *line = GetCommandLineW();
    size_t n = wcslen(line);
    /* Every argument's units go into one buffer, NUL after each; no argument
     * is longer than the line. */
    wchar_t *buffer = geng_alloc_atomic((n + 1) * sizeof *buffer * 2, GENG_HEADER_RAW((n + 1) * sizeof *buffer * 2));
    size_t at = 0;
    if (line[0] == L'"') {
        at = 1;
        while (at < n && line[at] != L'"') at++;
        if (at < n) at++;
    } else {
        while (at < n && line[at] != L' ' && line[at] != L'\t') at++;
    }
    size_t used = 0;
    int32_t count = 0;
    for (;;) {
        while (at < n && (line[at] == L' ' || line[at] == L'\t')) at++;
        if (at >= n) break;
        int quoted = 0;
        for (;;) {
            if (at >= n) break;
            wchar_t c = line[at];
            if (c == L'\\') {
                size_t slashes = 0;
                while (at < n && line[at] == L'\\') at++, slashes++;
                if (at < n && line[at] == L'"') {
                    for (size_t k = 0; k < slashes / 2; k++) buffer[used++] = L'\\';
                    if (slashes % 2 == 1) {
                        buffer[used++] = L'"';
                        at++;
                    }
                } else {
                    for (size_t k = 0; k < slashes; k++) buffer[used++] = L'\\';
                }
            } else if (c == L'"') {
                if (quoted && at + 1 < n && line[at + 1] == L'"') {
                    buffer[used++] = L'"';
                    at += 2;
                } else {
                    quoted = !quoted;
                    at++;
                }
            } else if (!quoted && (c == L' ' || c == L'\t')) {
                break;
            } else {
                buffer[used++] = c;
                at++;
            }
        }
        buffer[used++] = 0;
        count++;
    }
    geng_array *args = geng_array_alloc(count, sizeof(void *), 0);
    void **items = geng_array_items(args);
    const wchar_t *arg = buffer;
    for (int32_t k = 0; k < count; k++) {
        size_t length = wcslen(arg);
        items[k] = geng_os_wtf8(arg, (ptrdiff_t) length);
        geng_write_barrier(args, &items[k], items[k]);
        arg += length + 1;
    }
    return geng_os_succeed(wait, geng_slot_P(args));
}

/* Every variable in the block's order, each a two-element array of its name
 * and its value, split at the first `=` after the name's first byte, as on
 * Linux: the system's own `=C:=C:\x` entries, which say each drive's working
 * directory, are named `=C:`. */
geng_cancel geng_os_env_variables(geng_wait *wait) {
    wchar_t *block = GetEnvironmentStringsW();
    if (block == NULL) return geng_os_succeed(wait, geng_slot_P(geng_array_alloc(0, sizeof(void *), 0)));
    int32_t count = 0;
    for (wchar_t *e = block; *e != 0; e += wcslen(e) + 1)
        if (wcschr(e + 1, L'=') != NULL) count++;
    geng_array *variables = geng_array_alloc(count, sizeof(void *), 0);
    int32_t k = 0;
    for (wchar_t *e = block; *e != 0 && k < count; e += wcslen(e) + 1) {
        wchar_t *equals = wcschr(e + 1, L'=');
        if (equals == NULL) continue;
        geng_array *pair = geng_array_alloc(2, sizeof(void *), 0);
        geng_bytes *name = geng_os_wtf8(e, equals - e);
        geng_bytes *value = geng_os_wtf8(equals + 1, -1);
        void **two = geng_array_items(pair);
        two[0] = name;
        geng_write_barrier(pair, &two[0], name);
        two[1] = value;
        geng_write_barrier(pair, &two[1], value);
        void **item = (void **) geng_array_items(variables) + k++;
        *item = pair;
        geng_write_barrier(variables, item, pair);
    }
    FreeEnvironmentStringsW(block);
    return geng_os_succeed(wait, geng_slot_P(variables));
}

geng_cancel geng_os_env_setExitCode(int32_t code, geng_wait *wait) {
    geng_set_exit_status(code);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* Never answers: the program ends here. */
geng_cancel geng_os_env_exitWithCode(int32_t code, geng_wait *wait) {
    (void) wait;
    geng_exit(code);
}

/* GetCurrentDirectoryW, with a buffer as long as it asks for. */
geng_cancel geng_os_env_workingDirectory(geng_wait *wait) {
    for (;;) {
        DWORD size = GetCurrentDirectoryW(0, NULL);
        if (size == 0) return geng_os_fail_last(wait);
        wchar_t *buffer = geng_alloc_atomic(size * sizeof *buffer, GENG_HEADER_RAW(size * sizeof *buffer));
        DWORD n = GetCurrentDirectoryW(size, buffer);
        if (n == 0) return geng_os_fail_last(wait);
        if (n < size) return geng_os_succeed(wait, geng_slot_P(geng_os_wtf8(buffer, (ptrdiff_t) n)));
    }
}

/* `USERPROFILE` when it is set and not empty, as Rust's `env::home_dir`
 * answers on Windows. Fails with `ERROR_FILE_NOT_FOUND` when it is not. */
geng_cancel geng_os_env_homeDirectory(geng_wait *wait) {
    DWORD size = GetEnvironmentVariableW(L"USERPROFILE", NULL, 0);
    if (size <= 1) return geng_os_fail(wait, ERROR_FILE_NOT_FOUND);
    wchar_t *buffer = geng_alloc_atomic(size * sizeof *buffer, GENG_HEADER_RAW(size * sizeof *buffer));
    DWORD n = GetEnvironmentVariableW(L"USERPROFILE", buffer, size);
    if (n == 0 || n >= size) return geng_os_fail(wait, ERROR_FILE_NOT_FOUND);
    return geng_os_succeed(wait, geng_slot_P(geng_os_wtf8(buffer, (ptrdiff_t) n)));
}

/* The console standard output is: its window's columns times 65536 and its
 * rows, or -1 when standard output is not a console. */
static int32_t geng_os_env_console(DWORD which) {
    CONSOLE_SCREEN_BUFFER_INFO info;
    if (!GetConsoleScreenBufferInfo(GetStdHandle(which), &info)) return -1;
    int32_t columns = info.srWindow.Right - info.srWindow.Left + 1;
    int32_t rows = info.srWindow.Bottom - info.srWindow.Top + 1;
    /* held to 1 to 32,767 each, so the packing cannot pass INT32_MAX */
    columns = columns < 1 ? 1 : columns > 32767 ? 32767 : columns;
    rows = rows < 1 ? 1 : rows > 32767 ? 32767 : rows;
    return columns * 65536 + rows;
}

geng_cancel geng_os_env_standardOutputTerminal(geng_wait *wait) {
    return geng_os_succeed(wait, geng_slot_I4(geng_os_env_console(STD_OUTPUT_HANDLE)));
}

/* The same for standard error. */
geng_cancel geng_os_env_standardErrorTerminal(geng_wait *wait) {
    return geng_os_succeed(wait, geng_slot_I4(geng_os_env_console(STD_ERROR_HANDLE)));
}

/* GetModuleFileNameW of the program itself, with a buffer that grows
 * until the path fits (Dnene40): a long path is cut to the buffer and
 * answered with ERROR_INSUFFICIENT_BUFFER. */
geng_cancel geng_os_env_executable(geng_wait *wait) {
    for (DWORD size = 260;; size *= 2) {
        wchar_t *buffer = geng_alloc_atomic(size * sizeof *buffer, GENG_HEADER_RAW(size * sizeof *buffer));
        DWORD n = GetModuleFileNameW(NULL, buffer, size);
        if (n == 0) return geng_os_fail_last(wait);
        if (n < size) return geng_os_succeed(wait, geng_slot_P(geng_os_wtf8(buffer, (ptrdiff_t) n)));
    }
}
