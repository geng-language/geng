/* `Os.Process`'s rows on Windows (geng-lang docs/m4-windows.md §WN17): D193's
 * convention in C, failing with `GetLastError`'s code.
 *
 * A child starts with `CreateProcessW`, handed a command line quoted by the C
 * runtime's rules, which `Os.Env`'s split on the other side reads back
 * (§WN16), and inheriting only the three handles it is given
 * (`PROC_THREAD_ATTRIBUTE_HANDLE_LIST`), so a second child does not hold the
 * first one's pipes open. A pipe is a named pipe: the program's end is
 * overlapped and bound to the loop's completion port (`geng_os_file.c`), the
 * child's an ordinary handle.
 *
 * The child is named by its process handle, which the system never gives to
 * another process while it is open. Its end is a wait in the system's thread
 * pool, which posts to the port (D1075), and it is reaped when it ends,
 * waited for or not, as on Linux (D774): the wait is quiet until a
 * `waitForExit` parks on the child.
 *
 * The program is looked up as Rust's `Command` looks it up on Windows: a name
 * holding a separator or a drive is used as it is, and any other is looked
 * for in the `PATH` the options give the child, then the system directory,
 * the Windows directory and the program's own `PATH`, with `.exe` added when
 * it has no extension. A batch file is refused: `CreateProcessW` would run it
 * through `cmd.exe`, which quotes by other rules than the C runtime's, so an
 * argument could become a command.
 *
 * `kill` is `TerminateProcess`, which ends the child at once: Windows has no
 * request to end that any program can catch. A child it ended answers -1, as
 * one a signal ended does on Linux.
 *
 * A child on a terminal (§OS25) is on a pseudo console (§WN18): two named
 * pipes, what is typed and what the console writes, the program's ends
 * overlapped as a child's pipes are, and the child started with
 * `PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE` and no handles of its own, so that
 * the console's are its standard ones. A pseudo console does not end when
 * its programs do, so the child's end closes it, and the console then
 * writes what it holds and ends, which the read answers as the end. A
 * program the child left on it ends with it. */

/* for rand_s, which names the pipes */
#define _CRT_RAND_S
#include <stdlib.h>
#include <wchar.h>

#include "geng_os.h"

#include <tlhelp32.h>
#include <winternl.h>

/* `Os.Process.Connection`'s constructors, and `run`'s own: standard input
 * from the null device and the two outputs piped; `TERMINAL` is `Terminal`. */
enum { INTEGRATED, EXTERNAL, IGNORED, CAPTURED, TERMINAL };

/* The status `kill` ends a child with. A child that ends with it after a
 * `kill` ended by the kill, and `geng_os_process_ending` says so. */
#define KILLED_STATUS 1

/* How a child ended, as the Linux file numbers it (Dnene138): Windows has
 * no signals, so a child exits, or `kill` ended it. */
enum { ENDED_EXITED = 0, ENDED_UNKNOWN = 2, ENDED_BY_KILL = 3 };

/* A parked `waitForExit`, in its child's list. */
typedef struct exit_wait {
    struct geng_os_child *child;
    geng_wait *wait;
    struct exit_wait *next;
} exit_wait;

#define EXIT_WAIT_HEADER                                                                                      \
    (GENG_HEADER_WORDS(exit_wait) | GENG_HEADER_POINTER(exit_wait, child) | GENG_HEADER_POINTER(exit_wait, wait) | \
     GENG_HEADER_POINTER(exit_wait, next))

/* A child: its process handle and the system's wait on it until it is
 * reaped, the operation that wait completes (malloc's, not the collector's),
 * and then its exit code; and the `waitForExit`s parked on it. */
typedef struct geng_os_child {
    exit_wait *waiters;
    geng_os_handle *terminal;
    HANDLE process;
    HANDLE wait_handle;
    geng_overlapped *op;
    int32_t exited;
    int32_t code;
    int32_t killed;
    int32_t kind;
} geng_os_child;

#define CHILD_HEADER                                                                                       \
    (GENG_HEADER_WORDS(geng_os_child) | GENG_HEADER_POINTER(geng_os_child, waiters) |                        \
     GENG_HEADER_POINTER(geng_os_child, terminal))

/* TEXT */

static wchar_t *wide_or_null(geng_bytes *b) {
    int code = 0;
    return geng_os_wide(b, &code);
}

/* A growing UTF-16 buffer, malloc's. */
typedef struct {
    wchar_t *s;
    size_t n, cap;
} wbuf;

static void put(wbuf *b, wchar_t c) {
    if (b->n + 1 >= b->cap) {
        b->cap = b->cap ? b->cap * 2 : 256;
        b->s = realloc(b->s, b->cap * sizeof *b->s);
        if (b->s == NULL) geng_crash("out of memory starting a process");
    }
    b->s[b->n++] = c;
    b->s[b->n] = 0;
}

static void put_all(wbuf *b, const wchar_t *s) {
    for (; *s; s++) put(b, *s);
}

/* One argument quoted as the C runtime splits it: in quotes when it is empty
 * or holds a space, a tab or a quote, each quote escaped, and the backslashes
 * before a quote or the closing quote doubled. */
static void put_argument(wbuf *b, const wchar_t *arg) {
    int quote = arg[0] == 0 || wcspbrk(arg, L" \t\"") != NULL;
    if (!quote) {
        put_all(b, arg);
        return;
    }
    put(b, L'"');
    size_t slashes = 0;
    for (const wchar_t *c = arg; *c; c++) {
        if (*c == L'\\') {
            slashes++;
            continue;
        }
        if (*c == L'"') slashes = slashes * 2 + 1;
        for (; slashes > 0; slashes--) put(b, L'\\');
        put(b, *c);
    }
    for (slashes *= 2; slashes > 0; slashes--) put(b, L'\\');
    put(b, L'"');
}

/* LOOKING A PROGRAM UP */

static int is_separator(wchar_t c) { return c == L'\\' || c == L'/'; }

static int has_extension(const wchar_t *name) {
    const wchar_t *dot = NULL;
    for (const wchar_t *c = name; *c; c++) {
        if (is_separator(*c)) dot = NULL;
        else if (*c == L'.') dot = c;
    }
    return dot != NULL && dot[1] != 0;
}

static int is_file(const wchar_t *path) {
    DWORD a = GetFileAttributesW(path);
    return a != INVALID_FILE_ATTRIBUTES && !(a & FILE_ATTRIBUTE_DIRECTORY);
}

/* `dir` and `name` joined, with `.exe` added when `exe`; malloc's. */
static wchar_t *joined(const wchar_t *dir, size_t d, const wchar_t *name, int exe) {
    size_t n = wcslen(name);
    wchar_t *p = malloc((d + n + 6) * sizeof *p);
    if (p == NULL) geng_crash("out of memory starting a process");
    memcpy(p, dir, d * sizeof *p);
    size_t at = d;
    if (d > 0 && !is_separator(dir[d - 1])) p[at++] = L'\\';
    memcpy(p + at, name, n * sizeof *p);
    at += n;
    if (exe) {
        memcpy(p + at, L".exe", 4 * sizeof *p);
        at += 4;
    }
    p[at] = 0;
    return p;
}

/* The first file `name` is in the `;`-separated directories of `path`, or
 * NULL; malloc's. */
static wchar_t *in_path(const wchar_t *path, const wchar_t *name, int exe) {
    if (path == NULL) return NULL;
    for (const wchar_t *dir = path;;) {
        const wchar_t *end = wcschr(dir, L';');
        size_t d = end ? (size_t) (end - dir) : wcslen(dir);
        if (d > 0) {
            wchar_t *candidate = joined(dir, d, name, exe);
            if (is_file(candidate)) return candidate;
            free(candidate);
        }
        if (end == NULL) return NULL;
        dir = end + 1;
    }
}

/* The program's own `PATH`; malloc's, or NULL. */
static wchar_t *own_path(void) {
    DWORD size = GetEnvironmentVariableW(L"PATH", NULL, 0);
    if (size == 0) return NULL;
    wchar_t *p = malloc(size * sizeof *p);
    if (p == NULL) return NULL;
    if (GetEnvironmentVariableW(L"PATH", p, size) == 0) {
        free(p);
        return NULL;
    }
    return p;
}

/* The file `program` names, malloc's, or NULL with `ERROR_FILE_NOT_FOUND`.
 * `child_path` is the `PATH` the options give the child, or NULL. */
static wchar_t *look_up(const wchar_t *program, const wchar_t *child_path, DWORD *code) {
    *code = ERROR_FILE_NOT_FOUND;
    if (program[0] == 0) return NULL;
    int exe = !has_extension(program);
    if (wcspbrk(program, L"\\/:") != NULL) {
        if (is_file(program)) return _wcsdup(program);
        if (exe) {
            wchar_t *with = joined(L"", 0, program, 1);
            if (is_file(with)) return with;
            free(with);
        }
        return NULL;
    }
    wchar_t *found = in_path(child_path, program, exe);
    if (found) return found;
    wchar_t system[MAX_PATH + 1];
    UINT n = GetSystemDirectoryW(system, MAX_PATH);
    if (n > 0 && n < MAX_PATH && (found = in_path(system, program, exe)) != NULL) return found;
    n = GetWindowsDirectoryW(system, MAX_PATH);
    if (n > 0 && n < MAX_PATH && (found = in_path(system, program, exe)) != NULL) return found;
    wchar_t *own = own_path();
    found = in_path(own, program, exe);
    free(own);
    return found;
}

/* Whether `file` is a batch file, which `CreateProcessW` runs through
 * `cmd.exe` with its own reading of the command line, and which is
 * refused. Win32 takes trailing dots and spaces off a name's last part, so
 * `run.bat.` and `run.cmd ` are batch files too, and are tested without
 * them, as Rust does after CVE-2024-43402 (m3-os.md §OS48). */
static int is_batch(const wchar_t *file) {
    size_t n = wcslen(file);
    while (n > 0 && (file[n - 1] == L'.' || file[n - 1] == L' ')) n--;
    return n >= 4 && (_wcsnicmp(file + n - 4, L".bat", 4) == 0 || _wcsnicmp(file + n - 4, L".cmd", 4) == 0);
}

/* THE ENVIRONMENT */

typedef struct {
    wchar_t *entry;
    size_t name;
} variable;

static size_t name_length(const wchar_t *entry) {
    const wchar_t *equals = entry[0] == 0 ? NULL : wcschr(entry + 1, L'=');
    return equals == NULL ? wcslen(entry) : (size_t) (equals - entry);
}

/* By name, case ignored, as `CreateProcessW` wants the block sorted. */
static int by_name(const void *a, const void *b) {
    const variable *x = a, *y = b;
    int c = CompareStringOrdinal(x->entry, (int) x->name, y->entry, (int) y->name, TRUE);
    return c - CSTR_EQUAL;
}

/* The child's environment block, malloc's, or NULL for the program's own
 * (`mode` 0). `mode` 1 is the program's with the given ones added or
 * replacing, a name matched with its case ignored, as Windows matches one; 2
 * is only the given ones. Sets `*bad` when a name or a value holds a NUL or a
 * name an `=`. `*child_path` is the block's `PATH`, inside it, or NULL. */
static wchar_t *environment(int32_t mode, geng_array *names_array, geng_array *values_array, int *bad,
                            const wchar_t **child_path) {
    *bad = 0;
    *child_path = NULL;
    if (mode == 0) return NULL;
    int32_t count = geng_array_length(names_array);
    geng_bytes **names = geng_array_items(names_array);
    geng_bytes **values = geng_array_items(values_array);
    size_t cap = (size_t) count + 1, used = 0;
    wchar_t *own = NULL;
    if (mode == 1) {
        own = GetEnvironmentStringsW();
        for (wchar_t *e = own; e && *e; e += wcslen(e) + 1) cap++;
    }
    variable *vars = malloc(cap * sizeof *vars);
    if (vars == NULL) geng_crash("out of memory starting a process");
    for (int32_t k = 0; k < count; k++) {
        geng_bytes *name = names[k], *value = values[k];
        if (name->length == 0 || memchr(name->data + 1, '=', (size_t) name->length - 1) != NULL) {
            *bad = 1;
            break;
        }
        wchar_t *n = wide_or_null(name), *v = wide_or_null(value);
        if (n == NULL || v == NULL) {
            *bad = 1;
            break;
        }
        size_t nl = wcslen(n), vl = wcslen(v);
        wchar_t *entry = malloc((nl + vl + 2) * sizeof *entry);
        if (entry == NULL) geng_crash("out of memory starting a process");
        memcpy(entry, n, nl * sizeof *entry);
        entry[nl] = L'=';
        memcpy(entry + nl + 1, v, (vl + 1) * sizeof *entry);
        vars[used++] = (variable) {entry, nl};
    }
    size_t given = used;
    if (!*bad && own != NULL)
        for (wchar_t *e = own; *e; e += wcslen(e) + 1) {
            size_t nl = name_length(e);
            int replaced = 0;
            for (size_t k = 0; k < given && !replaced; k++)
                replaced = CompareStringOrdinal(e, (int) nl, vars[k].entry, (int) vars[k].name, TRUE) == CSTR_EQUAL;
            if (!replaced) vars[used++] = (variable) {_wcsdup(e), nl};
        }
    if (own != NULL) FreeEnvironmentStringsW(own);
    if (*bad) {
        for (size_t k = 0; k < used; k++) free(vars[k].entry);
        free(vars);
        return NULL;
    }
    qsort(vars, used, sizeof *vars, by_name);
    wbuf block = {0};
    size_t path_at = (size_t) -1;
    for (size_t k = 0; k < used; k++) {
        if (vars[k].name == 4 && CompareStringOrdinal(vars[k].entry, 4, L"PATH", 4, TRUE) == CSTR_EQUAL)
            path_at = block.n + 5;
        put_all(&block, vars[k].entry);
        put(&block, 0);
        free(vars[k].entry);
    }
    free(vars);
    /* The block ends with an empty entry, so an empty block is two NULs. */
    if (used == 0) put(&block, 0);
    put(&block, 0);
    if (path_at != (size_t) -1) *child_path = block.s + path_at;
    return block.s;
}

/* PIPES */

static SECURITY_ATTRIBUTES inherited = {sizeof(SECURITY_ATTRIBUTES), NULL, TRUE};

/* A named pipe: the program's end overlapped and bound to the port, the
 * child's inheritable. `child_reads` is 1 for the child's standard input.
 * A failure closes what it made and leaves both ends
 * `INVALID_HANDLE_VALUE`, so that the spawn's cleanup does not close a
 * value a thread may have been given since (m3-os.md §OS53). */
static int make_pipe(int child_reads, HANDLE *ours, HANDLE *theirs) {
    static LONG counter;
    /* 64 random bits in the name, so that another user, whose pipe names
     * share the machine's namespace, can neither make it first nor connect
     * to the child's end before this program does (a security review's N8);
     * FILE_FLAG_FIRST_PIPE_INSTANCE refuses a name made first all the same */
    unsigned int random[2] = {0, 0};
    if (rand_s(&random[0]) != 0 || rand_s(&random[1]) != 0) return 0;
    wchar_t name[128];
    swprintf(name, 128, L"\\\\.\\pipe\\geng-%lu-%ld-%08x%08x", (unsigned long) GetCurrentProcessId(),
             (long) InterlockedIncrement(&counter), random[0], random[1]);
    *ours = CreateNamedPipeW(name,
                             (child_reads ? PIPE_ACCESS_OUTBOUND : PIPE_ACCESS_INBOUND) | FILE_FLAG_OVERLAPPED |
                                 FILE_FLAG_FIRST_PIPE_INSTANCE,
                             PIPE_TYPE_BYTE | PIPE_READMODE_BYTE | PIPE_WAIT | PIPE_REJECT_REMOTE_CLIENTS, 1, 65536,
                             65536, 0, NULL);
    *theirs = INVALID_HANDLE_VALUE;
    if (*ours == INVALID_HANDLE_VALUE) return 0;
    *theirs = CreateFileW(name, child_reads ? GENERIC_READ : GENERIC_WRITE, 0, &inherited, OPEN_EXISTING, 0, NULL);
    if (*theirs == INVALID_HANDLE_VALUE) {
        DWORD e = GetLastError();
        CloseHandle(*ours);
        *ours = INVALID_HANDLE_VALUE;
        SetLastError(e);
        return 0;
    }
    if (!geng_overlapped_bind(*ours)) {
        DWORD e = GetLastError();
        CloseHandle(*ours);
        CloseHandle(*theirs);
        *ours = *theirs = INVALID_HANDLE_VALUE;
        SetLastError(e);
        return 0;
    }
    return 1;
}

static void close_all(HANDLE *hs, int count) {
    for (int k = 0; k < count; k++)
        if (hs[k] != INVALID_HANDLE_VALUE && hs[k] != NULL) CloseHandle(hs[k]);
}

/* An inheritable copy of one of the program's standard handles, or
 * INVALID_HANDLE_VALUE when it has none. */
static HANDLE inheritable(DWORD which) {
    HANDLE h = GetStdHandle(which), copy = INVALID_HANDLE_VALUE;
    if (h == NULL || h == INVALID_HANDLE_VALUE) return INVALID_HANDLE_VALUE;
    if (!DuplicateHandle(GetCurrentProcess(), h, GetCurrentProcess(), &copy, 0, TRUE, DUPLICATE_SAME_ACCESS))
        return INVALID_HANDLE_VALUE;
    return copy;
}

/* TERMINAL */

/* A pseudo console call's HRESULT as a Win32 code. */
static DWORD hresult_error(HRESULT r) {
    if (HRESULT_FACILITY(r) == FACILITY_WIN32) return (DWORD) HRESULT_CODE(r);
    if (r == E_NOTIMPL) return ERROR_CALL_NOT_IMPLEMENTED;
    if (r == E_OUTOFMEMORY) return ERROR_OUTOFMEMORY;
    if (r == E_INVALIDARG) return ERROR_INVALID_PARAMETER;
    return ERROR_GEN_FAILURE;
}

static DWORD WINAPI console_closing(void *console) {
    ClosePseudoConsole((HPCON) console);
    return 0;
}

void geng_os_console_close(geng_os_handle *h) {
    void *console = h->console;
    if (console == NULL) return;
    h->console = NULL;
    if (!QueueUserWorkItem(console_closing, console, WT_EXECUTEDEFAULT)) ClosePseudoConsole((HPCON) console);
}

/* A pseudo console `columns` by `rows`, and the program's ends of its pipes:
 * 0, or the system's error. */
static DWORD make_console(int32_t columns, int32_t rows, HPCON *console, HANDLE *typed, HANDLE *written) {
    HANDLE typed_theirs, written_theirs;
    if (!make_pipe(1, typed, &typed_theirs)) return GetLastError();
    if (!make_pipe(0, written, &written_theirs)) {
        DWORD e = GetLastError();
        close_all((HANDLE[]) {*typed, typed_theirs}, 2);
        return e;
    }
    HRESULT made = CreatePseudoConsole((COORD) {(SHORT) columns, (SHORT) rows}, typed_theirs, written_theirs, 0, console);
    /* The console holds its own copies. */
    close_all((HANDLE[]) {typed_theirs, written_theirs}, 2);
    if (FAILED(made)) {
        close_all((HANDLE[]) {*typed, *written}, 2);
        return hresult_error(made);
    }
    return 0;
}

/* EXIT */

static void watch_done(void *env, uint8_t *buffer, uint32_t bytes, uint32_t error);

/* The thread pool's callback: the child has ended. */
static VOID CALLBACK on_exit(PVOID context, BOOLEAN timed_out) {
    (void) timed_out;
    geng_overlapped_post(context, 0, 0);
}

static int watch(geng_os_child *child) {
    child->op = geng_overlapped_new(0, watch_done, child);
    geng_overlapped_quiet(child->op, 1);
    if (!RegisterWaitForSingleObject(&child->wait_handle, child->process, on_exit, child->op, INFINITE,
                                     WT_EXECUTEONLYONCE)) {
        geng_overlapped_drop(child->op);
        child->op = NULL;
        return 0;
    }
    return 1;
}

static void watch_done(void *env, uint8_t *buffer, uint32_t bytes, uint32_t error) {
    (void) buffer;
    (void) bytes;
    (void) error;
    geng_os_child *child = env;
    child->op = NULL;
    DWORD status = 0;
    GetExitCodeProcess(child->process, &status);
    UnregisterWaitEx(child->wait_handle, NULL);
    CloseHandle(child->process);
    child->process = NULL;
    child->exited = 1;
    child->code = (int32_t) status;
    child->kind = child->killed && status == KILLED_STATUS ? ENDED_BY_KILL : ENDED_EXITED;
    if (child->terminal != NULL) geng_os_console_close(child->terminal);
    for (exit_wait *w = child->waiters; w != NULL; w = w->next) geng_succeed(w->wait, geng_slot_I4(child->code));
    child->waiters = NULL;
}

/* SPAWN */

/* Start `program` with `args`, and answer an array: the child, and for
 * `EXTERNAL` and `CAPTURED` the handles of its standard input (none for
 * `CAPTURED`), output and error. `cwd` is the working directory's bytes when
 * `has_cwd` is 1. `mode`, `names` and `values` are `environment`'s. */
geng_cancel geng_os_process_spawn(void *program, void *args, int32_t has_cwd, void *cwd, int32_t mode, void *names,
                                  void *values, int32_t connection, int32_t columns, int32_t rows, int32_t width,
                                  int32_t height, int32_t utf8, geng_wait *wait) {
    (void) utf8;
    /* a pseudo console has no size in pixels */
    (void) width;
    (void) height;
    /* A console's size is a `COORD`'s, two `SHORT`s. */
    if (connection == TERMINAL && (columns > 32767 || rows > 32767)) return geng_os_fail(wait, ERROR_INVALID_PARAMETER);
    GENG_OS_WPATH(name, program, wait);
    int32_t argc = geng_array_length(args);
    geng_bytes **arg = geng_array_items(args);
    wbuf line = {0};
    if (wcschr(name, L'"') != NULL) return geng_os_fail(wait, ERROR_INVALID_PARAMETER);
    put(&line, L'"');
    put_all(&line, name);
    put(&line, L'"');
    for (int32_t k = 0; k < argc; k++) {
        wchar_t *a = wide_or_null(arg[k]);
        if (a == NULL) {
            free(line.s);
            return geng_os_fail(wait, ERROR_INVALID_PARAMETER);
        }
        put(&line, L' ');
        put_argument(&line, a);
    }
    if (line.n >= 32767) {
        free(line.s);
        return geng_os_fail(wait, ERROR_FILENAME_EXCED_RANGE);
    }
    int bad = 0;
    const wchar_t *child_path = NULL;
    wchar_t *env = environment(mode, names, values, &bad, &child_path);
    if (bad) {
        free(line.s);
        return geng_os_fail(wait, ERROR_INVALID_PARAMETER);
    }
    DWORD code = 0;
    wchar_t *file = look_up(name, child_path, &code);
    if (file == NULL || is_batch(file)) {
        free(line.s);
        free(env);
        free(file);
        return geng_os_fail(wait, file == NULL ? (int) code : ERROR_BAD_EXE_FORMAT);
    }
    wchar_t *dir = NULL;
    if (has_cwd) {
        int dir_code = 0;
        dir = geng_os_wide(cwd, &dir_code);
        DWORD a = dir == NULL ? INVALID_FILE_ATTRIBUTES : GetFileAttributesW(dir);
        int failed = dir == NULL ? dir_code
                     : a == INVALID_FILE_ATTRIBUTES ? geng_os_file_code(dir, GetLastError())
                     : !(a & FILE_ATTRIBUTE_DIRECTORY) ? ERROR_DIRECTORY
                                                       : 0;
        if (failed) {
            free(line.s);
            free(env);
            free(file);
            return geng_os_fail(wait, failed + GENG_OS_SECOND);
        }
    }

    /* The three handles the child is given, and the program's ends. */
    HANDLE theirs[3] = {INVALID_HANDLE_VALUE, INVALID_HANDLE_VALUE, INVALID_HANDLE_VALUE};
    HANDLE ours[3] = {INVALID_HANDLE_VALUE, INVALID_HANDLE_VALUE, INVALID_HANDLE_VALUE};
    HANDLE null_device = INVALID_HANDLE_VALUE;
    int piped = connection == EXTERNAL || connection == CAPTURED;
    DWORD error = 0;
    if (connection == INTEGRATED) {
        theirs[0] = inheritable(STD_INPUT_HANDLE);
        theirs[1] = inheritable(STD_OUTPUT_HANDLE);
        theirs[2] = inheritable(STD_ERROR_HANDLE);
    }
    if (connection == IGNORED || connection == CAPTURED) {
        null_device = CreateFileW(L"NUL", GENERIC_READ | GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, &inherited,
                                  OPEN_EXISTING, 0, NULL);
        if (null_device == INVALID_HANDLE_VALUE) error = GetLastError();
        theirs[0] = null_device;
        if (connection == IGNORED) theirs[1] = theirs[2] = null_device;
    }
    HPCON console = NULL;
    HANDLE typed = INVALID_HANDLE_VALUE, written = INVALID_HANDLE_VALUE;
    if (connection == TERMINAL) error = make_console(columns, rows, &console, &typed, &written);
    if (error == 0 && piped) {
        if (connection == EXTERNAL && !make_pipe(1, &ours[0], &theirs[0])) error = GetLastError();
        if (error == 0 && !make_pipe(0, &ours[1], &theirs[1])) error = GetLastError();
        if (error == 0 && !make_pipe(0, &ours[2], &theirs[2])) error = GetLastError();
    }

    HANDLE list[3];
    int listed = 0;
    for (int k = 0; k < 3; k++) {
        int seen = theirs[k] == INVALID_HANDLE_VALUE;
        for (int j = 0; j < listed && !seen; j++) seen = list[j] == theirs[k];
        if (!seen) list[listed++] = theirs[k];
    }
    SIZE_T size = 0;
    LPPROC_THREAD_ATTRIBUTE_LIST attributes = NULL;
    if (error == 0) {
        InitializeProcThreadAttributeList(NULL, 1, 0, &size);
        attributes = malloc(size);
        if (attributes == NULL || !InitializeProcThreadAttributeList(attributes, 1, 0, &size)) error = GetLastError();
        else if (console != NULL) {
            if (!UpdateProcThreadAttribute(attributes, 0, PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE, console, sizeof console,
                                           NULL, NULL))
                error = GetLastError();
        } else if (listed > 0 && !UpdateProcThreadAttribute(attributes, 0, PROC_THREAD_ATTRIBUTE_HANDLE_LIST, list,
                                                            (SIZE_T) listed * sizeof(HANDLE), NULL, NULL))
            error = GetLastError();
    }
    PROCESS_INFORMATION info = {0};
    if (error == 0) {
        STARTUPINFOEXW start = {0};
        start.StartupInfo.cb = sizeof start;
        start.StartupInfo.dwFlags = STARTF_USESTDHANDLES;
        /* On a console, none: a child handed the program's own redirected
         * ones would write there and not to the console. */
        start.StartupInfo.hStdInput = console != NULL ? NULL : theirs[0];
        start.StartupInfo.hStdOutput = console != NULL ? NULL : theirs[1];
        start.StartupInfo.hStdError = console != NULL ? NULL : theirs[2];
        start.lpAttributeList = attributes;
        /* A child whose streams are pipes or the null device is given no
         * console window: from a program with no console of its own, a GUI
         * one, the system would open a visible one for each (m3-os.md §OS42,
         * node's windowsHide). `INTEGRATED` shares this program's console
         * and `TERMINAL` has its pseudo console, so neither is changed. */
        DWORD flags = EXTENDED_STARTUPINFO_PRESENT | CREATE_UNICODE_ENVIRONMENT;
        if (connection == IGNORED || connection == EXTERNAL || connection == CAPTURED) flags |= CREATE_NO_WINDOW;
        if (!CreateProcessW(file, line.s, NULL, NULL, listed > 0, flags, env, dir, &start.StartupInfo, &info))
            error = GetLastError();
    }
    if (attributes != NULL) {
        DeleteProcThreadAttributeList(attributes);
        free(attributes);
    }
    free(line.s);
    free(env);
    free(file);
    /* The child's ends are its own now, or nobody's. */
    if (null_device != INVALID_HANDLE_VALUE) CloseHandle(null_device);
    for (int k = 0; k < 3; k++)
        if (theirs[k] != null_device) close_all(&theirs[k], 1);
    if (error != 0) {
        close_all(ours, 3);
        if (console != NULL) {
            close_all((HANDLE[]) {typed, written}, 2);
            ClosePseudoConsole(console);
        }
        return geng_os_fail(wait, (int) error);
    }
    CloseHandle(info.hThread);

    geng_os_child *child = geng_alloc(sizeof *child, CHILD_HEADER);
    *child = (geng_os_child) {.process = info.hProcess};
    if (!watch(child)) geng_crash("Os.Process: the system would not wait on a child");
    geng_array *answer = geng_array_alloc(piped ? 4 : console != NULL ? 2 : 1, sizeof(void *), 0);
    void **items = geng_array_items(answer);
    items[0] = child;
    geng_write_barrier(answer, &items[0], child);
    if (console != NULL) {
        geng_os_handle *h = geng_os_handle_new(written, 1);
        h->input = typed;
        h->console = console;
        h->terminal = 1;
        h->pid = (int) info.dwProcessId;
        child->terminal = h;
        geng_write_barrier(child, &child->terminal, h);
        items[1] = h;
        geng_write_barrier(answer, &items[1], h);
    }
    if (piped)
        for (int k = 0; k < 3; k++) {
            geng_os_handle *h = geng_os_handle_new(ours[k] == INVALID_HANDLE_VALUE ? NULL : ours[k], 1);
            items[k + 1] = h;
            geng_write_barrier(answer, &items[k + 1], h);
        }
    return geng_os_succeed(wait, geng_slot_P(answer));
}

/* The pseudo console made `columns` by `rows`. One that was closed, because
 * its program ended or its handle was, is left as it is. */
geng_cancel geng_os_process_resize(void *handle, int32_t columns, int32_t rows, int32_t width, int32_t height,
                                   geng_wait *wait) {
    geng_os_handle *h = handle;
    /* a pseudo console has no size in pixels */
    (void) width;
    (void) height;
    if (columns > 32767 || rows > 32767) return geng_os_fail(wait, ERROR_INVALID_PARAMETER);
    if (h->console == NULL) return geng_os_succeed(wait, geng_slot_U(0));
    HRESULT done = ResizePseudoConsole((HPCON) h->console, (COORD) {(SHORT) columns, (SHORT) rows});
    if (FAILED(done))
        return geng_os_fail(wait, (int) hresult_error(done));
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* A FILETIME as one number, for comparing two. */
static ULONGLONG filetime(FILETIME t) { return ((ULONGLONG) t.dwHighDateTime << 32) | t.dwLowDateTime; }

/* When the process `pid` was created, or 0 when it cannot be opened. */
static ULONGLONG created(DWORD pid) {
    HANDLE p = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pid);
    if (p == NULL) return 0;
    FILETIME creation, exit, kernel, user;
    ULONGLONG answer = GetProcessTimes(p, &creation, &exit, &kernel, &user) ? filetime(creation) : 0;
    CloseHandle(p);
    return answer;
}

/* What runs in the foreground of the pseudo console `handle` (m3-os.md
 * OS32): none, while the program started on it has no program of its own
 * running, else the name of the newest it started (its executable's,
 * UTF-8). Windows has no foreground process group; a child of the started
 * program stands for one. A process whose parent id is the program's but
 * which was created before it had a parent of that id that ended, and is
 * not counted. A console closed, or whose program ended, has none. */
geng_cancel geng_os_process_foreground(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    if (h->handle == NULL && h->console == NULL) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    geng_array *none = geng_array_alloc(0, sizeof(void *), 0);
    if (h->console == NULL || h->pid == 0) return geng_os_succeed(wait, geng_slot_P(none));
    ULONGLONG started = created((DWORD) h->pid);
    if (started == 0) return geng_os_succeed(wait, geng_slot_P(none));
    HANDLE snapshot = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (snapshot == INVALID_HANDLE_VALUE) return geng_os_fail_last(wait);
    PROCESSENTRY32W entry = {.dwSize = sizeof entry};
    ULONGLONG newest = 0;
    wchar_t name[MAX_PATH] = {0};
    for (BOOL more = Process32FirstW(snapshot, &entry); more; more = Process32NextW(snapshot, &entry)) {
        if (entry.th32ParentProcessID != (DWORD) h->pid) continue;
        ULONGLONG when = created(entry.th32ProcessID);
        if (when < started || when < newest) continue;
        newest = when;
        wcsncpy(name, entry.szExeFile, MAX_PATH - 1);
    }
    CloseHandle(snapshot);
    if (newest == 0) return geng_os_succeed(wait, geng_slot_P(none));
    char utf8[MAX_PATH * 3];
    int n = WideCharToMultiByte(CP_UTF8, 0, name, -1, utf8, (int) sizeof utf8, NULL, NULL);
    geng_bytes *b = geng_os_bytes(utf8, n > 0 ? (size_t) n - 1 : 0);
    geng_array *one = geng_array_alloc(1, sizeof(void *), 0);
    void **items = geng_array_items(one);
    items[0] = b;
    geng_write_barrier(one, &items[0], b);
    return geng_os_succeed(wait, geng_slot_P(one));
}

/* The working directory of the program started on the pseudo console
 * `handle` (m3-os.md OS33): its process parameters' current directory, read
 * from its memory, which `SetCurrentDirectory` moves (cmd's `cd` does,
 * PowerShell's `Set-Location` does not). The layout read is 64-bit
 * Windows': the parameters at 0x20 in the PEB, the directory's
 * UNICODE_STRING at 0x38 in them. None once the console is closed or the
 * process is gone, and on a 32-bit build. */
geng_cancel geng_os_process_directory(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    if (h->handle == NULL && h->console == NULL) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    geng_array *none = geng_array_alloc(0, sizeof(void *), 0);
#if defined(_WIN64)
    if (h->console == NULL || h->pid == 0) return geng_os_succeed(wait, geng_slot_P(none));
    typedef NTSTATUS(NTAPI * query_fn)(HANDLE, PROCESSINFOCLASS, PVOID, ULONG, PULONG);
    query_fn query = (query_fn) (void *) GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "NtQueryInformationProcess");
    if (query == NULL) return geng_os_fail_last(wait);
    HANDLE p = OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, FALSE, (DWORD) h->pid);
    if (p == NULL) {
        DWORD code = GetLastError();
        if (code == ERROR_INVALID_PARAMETER) return geng_os_succeed(wait, geng_slot_P(none));
        return geng_os_fail(wait, (int) code);
    }
    PROCESS_BASIC_INFORMATION basic;
    ULONG got = 0;
    void *params = NULL;
    UNICODE_STRING dir = {0};
    DWORD error = 0;
    if (query(p, ProcessBasicInformation, &basic, sizeof basic, &got) != 0)
        error = ERROR_ACCESS_DENIED;
    else if (!ReadProcessMemory(p, (char *) basic.PebBaseAddress + 0x20, &params, sizeof params, NULL) ||
             !ReadProcessMemory(p, (char *) params + 0x38, &dir, sizeof dir, NULL))
        error = GetLastError();
    wchar_t *text = NULL;
    size_t length = dir.Length / sizeof(wchar_t);
    if (error == 0 && (length == 0 || length > 32767)) error = ERROR_INVALID_DATA;
    if (error == 0) {
        text = geng_alloc_atomic(length * sizeof *text + 2, GENG_HEADER_RAW(length * sizeof *text + 2));
        if (!ReadProcessMemory(p, dir.Buffer, text, length * sizeof *text, NULL)) error = GetLastError();
    }
    CloseHandle(p);
    if (error != 0) return geng_os_fail(wait, (int) error);
    /* "C:\dir\" as "C:\dir"; a drive's root keeps its separator */
    if (length > 3 && text[length - 1] == L'\\') length--;
    geng_bytes *b = geng_os_wtf8(text, (ptrdiff_t) length);
    geng_array *one = geng_array_alloc(1, sizeof(void *), 0);
    void **items = geng_array_items(one);
    items[0] = b;
    geng_write_barrier(one, &items[0], b);
    return geng_os_succeed(wait, geng_slot_P(one));
#else
    return geng_os_succeed(wait, geng_slot_P(none));
#endif
}

static geng_task *exit_stop(void *env) {
    exit_wait *w = env;
    geng_os_child *child = w->child;
    if (child->waiters == w) {
        child->waiters = w->next;
        geng_write_barrier(child, &child->waiters, w->next);
    } else {
        for (exit_wait *before = child->waiters; before != NULL; before = before->next)
            if (before->next == w) {
                before->next = w->next;
                geng_write_barrier(before, &before->next, w->next);
                break;
            }
    }
    if (child->waiters == NULL && child->op != NULL) geng_overlapped_quiet(child->op, 1);
    return NULL;
}

/* The child's exit code, once it has exited: at once when it has, and the
 * same code however many times it is asked. */
geng_cancel geng_os_process_wait(void *handle, geng_wait *wait) {
    geng_os_child *child = handle;
    if (child->exited) return geng_os_succeed(wait, geng_slot_I4(child->code));
    exit_wait *w = geng_alloc(sizeof *w, EXIT_WAIT_HEADER);
    *w = (exit_wait) {.child = child, .wait = wait, .next = child->waiters};
    child->waiters = w;
    geng_write_barrier(child, &child->waiters, w);
    if (child->op != NULL) geng_overlapped_quiet(child->op, 0);
    return (geng_cancel) {exit_stop, w};
}

/* `TerminateProcess`. A child that has ended is left alone, reaped or not. */
geng_cancel geng_os_process_kill(void *handle, geng_wait *wait) {
    geng_os_child *child = handle;
    if (!child->exited && child->process != NULL) {
        child->killed = 1;
        TerminateProcess(child->process, KILLED_STATUS);
    }
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* Windows has one way to end a process, and `kill` takes it (m3-os.md
 * §OS43). */
geng_cancel geng_os_process_killForcibly(void *handle, geng_wait *wait) {
    return geng_os_process_kill(handle, wait);
}


/* This process's id (Os.Process.currentId). */
geng_cancel geng_os_process_current_id(geng_wait *wait) {
    return geng_os_succeed(wait, geng_slot_I4((int32_t) GetCurrentProcessId()));
}

/* Whether the status `geng_os_process_wait` answered for an ended child is
 * its own, or `kill` ended it (Dnene138). */
geng_cancel geng_os_process_ending(void *handle, geng_wait *wait) {
    geng_os_child *child = handle;
    return geng_os_succeed(wait, geng_slot_I4(child->exited ? child->kind : ENDED_UNKNOWN));
}

/* Whether a process with this id runs (Os.Process.isRunning): opened, and
 * no exit code yet. */
geng_cancel geng_os_process_running(int32_t pid, geng_wait *wait) {
    int running = 0;
    if (pid > 0) {
        HANDLE h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, (DWORD) pid);
        if (h != NULL) {
            DWORD code = 0;
            running = GetExitCodeProcess(h, &code) && code == STILL_ACTIVE;
            CloseHandle(h);
        }
    }
    return geng_os_succeed(wait, geng_slot_I4(running ? 1 : 0));
}
