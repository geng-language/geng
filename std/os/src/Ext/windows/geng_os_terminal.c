/* `Os.Terminal`'s rows on Windows (geng-lang docs/m4-terminal.md §TU18,
 * Dgmk117): the program's console, standard input and output, made raw and
 * put back, as the libraries §TU16.4 read do it and as §TU16.5 measured.
 *
 * Raw is input `ENABLE_WINDOW_INPUT | ENABLE_VIRTUAL_TERMINAL_INPUT` and
 * nothing else, so a key is read as the bytes a Unix terminal sends (Ctrl-C
 * the byte 03, Up `ESC [ A`) and a size change is an input record; and on
 * output, `ENABLE_VIRTUAL_TERMINAL_PROCESSING` and
 * `DISABLE_NEWLINE_AUTO_RETURN` added to what was there, so a new line is
 * `"\r\n"` as on Linux. While raw, standard input is read by
 * `ReadConsoleInputW` (`geng_os_file.c`), which hands the size records to
 * `geng_os_signal_resized`.
 *
 * The console's modes belong to the console, which the shell shares, and
 * nothing puts them back when the program ends: a crash or `TerminateProcess`
 * left output's `DISABLE_NEWLINE_AUTO_RETURN` set, and under PowerShell 5.1
 * input raw too (§TU16.5). So `restore_now`, which writes the restore bytes
 * and puts back the modes found, is called
 *
 *   - from `atexit`, for a return from `main`, `exit`, `exitWithCode` and a
 *     crash of Geng's, which end through exit(3);
 *   - from `geng_dying`, for an exhausted stack;
 *   - from an unhandled-exception filter, for an access violation and the
 *     like, before the filter that was there;
 *   - and from a console control handler, for Ctrl-Break, Ctrl-C raised by
 *     `GenerateConsoleCtrlEvent`, and the console closing, unless `Os.Signal`
 *     listens for the event; the handler then answers FALSE, and the next
 *     handler, in the end the system's, ends the program as it would have.
 *
 * The first of these to run puts back, and the rest do nothing, since the
 * system's handler may end the program through `ExitProcess` after the
 * control handler did.
 *
 * `TerminateProcess` ends the program with nothing run: no program can
 * restore then. Windows has no job control, so `suspend` does nothing.
 *
 * The bytes are copied into memory of this file's own, outside the heap, and
 * swapped under `lock`, since the control handler runs on a thread of the
 * system's. */

#include <stdlib.h>
#include <string.h>

#include "geng_os.h"

static DWORD found_in, found_out;
static int have_found;
static volatile LONG is_raw;

static SRWLOCK lock = SRWLOCK_INIT;
static uint8_t *restore_bytes;
static size_t restore_length;

static int registered;
static volatile LONG ended;
static LPTOP_LEVEL_EXCEPTION_FILTER filter_before;

static void restore_now(void) {
    AcquireSRWLockExclusive(&lock);
    HANDLE out = GetStdHandle(STD_OUTPUT_HANDLE);
    if (restore_bytes != NULL && restore_length > 0 && out != NULL && out != INVALID_HANDLE_VALUE) {
        const uint8_t *data = restore_bytes;
        size_t n = restore_length;
        while (n > 0) {
            DWORD written = 0;
            if (!WriteFile(out, data, (DWORD) (n > 65536 ? 65536 : n), &written, NULL) || written == 0) break;
            data += written;
            n -= written;
        }
    }
    if (is_raw && have_found) {
        SetConsoleMode(GetStdHandle(STD_INPUT_HANDLE), found_in);
        SetConsoleMode(out, found_out);
    }
    ReleaseSRWLockExclusive(&lock);
}

/* An ending's: the first one puts back. */
static void end_now(void) {
    if (InterlockedExchange(&ended, 1) == 0) restore_now();
}

static void at_exit(void) { end_now(); }

static LONG WINAPI on_exception(EXCEPTION_POINTERS *info) {
    end_now();
    return filter_before != NULL ? filter_before(info) : EXCEPTION_CONTINUE_SEARCH;
}

static BOOL WINAPI on_event(DWORD event) {
    if (!geng_os_signal_takes(event)) end_now();
    return FALSE;
}

static void register_endings(void) {
    if (registered) return;
    registered = 1;
    atexit(at_exit);
    geng_dying = end_now;
    filter_before = SetUnhandledExceptionFilter(on_exception);
    SetConsoleCtrlHandler(on_event, TRUE);
}

int32_t geng_os_terminal_packed_size(void) {
    CONSOLE_SCREEN_BUFFER_INFO info;
    if (!GetConsoleScreenBufferInfo(GetStdHandle(STD_OUTPUT_HANDLE), &info)) return 0;
    int32_t columns = info.srWindow.Right - info.srWindow.Left + 1;
    int32_t rows = info.srWindow.Bottom - info.srWindow.Top + 1;
    if (columns < 0) columns = 0;
    if (rows < 0) rows = 0;
    return columns * 65536 + rows;
}

int geng_os_terminal_raw(void) { return is_raw != 0; }

geng_cancel geng_os_terminal_is(geng_wait *wait) {
    DWORD mode;
    int is = GetConsoleMode(GetStdHandle(STD_INPUT_HANDLE), &mode) && GetConsoleMode(GetStdHandle(STD_OUTPUT_HANDLE), &mode);
    return geng_os_succeed(wait, geng_slot_I4(is ? 1 : 0));
}

geng_cancel geng_os_terminal_size(geng_wait *wait) {
    return geng_os_succeed(wait, geng_slot_I4(geng_os_terminal_packed_size()));
}

geng_cancel geng_os_terminal_make_raw(geng_wait *wait) {
    HANDLE in = GetStdHandle(STD_INPUT_HANDLE), out = GetStdHandle(STD_OUTPUT_HANDLE);
    if (!have_found) {
        if (!GetConsoleMode(in, &found_in) || !GetConsoleMode(out, &found_out)) return geng_os_fail(wait, GetLastError());
        have_found = 1;
    }
    AcquireSRWLockExclusive(&lock);
    int error = 0;
    if (!SetConsoleMode(in, ENABLE_WINDOW_INPUT | ENABLE_VIRTUAL_TERMINAL_INPUT)) error = (int) GetLastError();
    else if (!SetConsoleMode(out, found_out | ENABLE_VIRTUAL_TERMINAL_PROCESSING | DISABLE_NEWLINE_AUTO_RETURN)) {
        error = (int) GetLastError();
        SetConsoleMode(in, found_in);
    } else is_raw = 1;
    ReleaseSRWLockExclusive(&lock);
    if (error != 0) return geng_os_fail(wait, error);
    register_endings();
    return geng_os_succeed(wait, geng_slot_U(0));
}

geng_cancel geng_os_terminal_restore(geng_wait *wait) {
    AcquireSRWLockExclusive(&lock);
    if (is_raw && have_found) {
        SetConsoleMode(GetStdHandle(STD_INPUT_HANDLE), found_in);
        SetConsoleMode(GetStdHandle(STD_OUTPUT_HANDLE), found_out);
    }
    is_raw = 0;
    ReleaseSRWLockExclusive(&lock);
    return geng_os_succeed(wait, geng_slot_U(0));
}

geng_cancel geng_os_terminal_set_restore_bytes(void *bytes, geng_wait *wait) {
    geng_bytes *b = bytes;
    size_t n = b->length > 0 ? (size_t) b->length : 0;
    uint8_t *copy = NULL;
    if (n > 0) {
        copy = malloc(n);
        if (copy == NULL) geng_crash("out of memory for the terminal's restore bytes");
        memcpy(copy, b->data, n);
    }
    AcquireSRWLockExclusive(&lock);
    uint8_t *old = restore_bytes;
    restore_bytes = copy;
    restore_length = n;
    ReleaseSRWLockExclusive(&lock);
    free(old);
    register_endings();
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* No job control on Windows (§TU16.4): there is nothing to stop for. */
geng_cancel geng_os_terminal_suspend(geng_wait *wait) { return geng_os_succeed(wait, geng_slot_U(0)); }
