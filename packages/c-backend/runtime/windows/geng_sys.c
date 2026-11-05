/* What the runtime asks of Windows (`geng_sys.h`, geng-lang docs/m4-windows.md
 * §WN14): the nursery's reservation and its commits, the statics from the
 * image's section headers, the program's thread with its 1 GiB stack (D489)
 * and the stack exhausted caught by a vectored handler, the standard streams
 * in binary, and the loop's wait on an I/O completion port (D1075), which
 * the posts wake (D897).
 *
 * Boehm's threads are Win32's (§WN13). The program's thread is made with
 * `GC_CreateThread`, so the collector scans its stack; a row's thread is made
 * with `_beginthreadex`, unknown to the collector, as a row's thread on Linux
 * is (D897): it holds no Geng value. */

#define WIN32_LEAN_AND_MEAN
#define GC_THREADS
#define GC_NO_THREAD_REDIRECTS

#include "geng.h"
#include "geng_sys.h"

#include <windows.h>

#include <errno.h>
#include <stddef.h>
#include <fcntl.h>
#include <gc.h>
#include <io.h>
#include <math.h>
#include <process.h>
#include <stdio.h>
#include <stdlib.h>

/* ---- MEMORY ---------------------------------------------------------------- */

void *geng_sys_reserve(size_t bytes, int commit) {
    return VirtualAlloc(NULL, bytes, MEM_RESERVE | (commit ? MEM_COMMIT : 0), PAGE_READWRITE);
}

/* A chunk committed as the nursery first takes it, never given back. A
 * commit the machine refuses is out of memory, which is a crash, as it is on
 * Linux when the kernel cannot back a page (D1028's rule for pure code). */
void geng_sys_commit(void *at, size_t bytes) {
    if (VirtualAlloc(at, bytes, MEM_COMMIT, PAGE_READWRITE) == NULL) {
        static const char message[] = "out of memory: the nursery could not commit a chunk\n";
        geng_sys_die(message, sizeof message - 1);
    }
}

/* Every writable section of the image holding `inside`: `.data`, `.bss` and
 * the rest the linker made writable, read from the image's own headers. */
void geng_sys_statics(const void *inside, void (*each)(uintptr_t low, uintptr_t high)) {
    HMODULE module;
    if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                            (LPCWSTR) inside, &module))
        geng_crash("could not find the program's image");
    uintptr_t base = (uintptr_t) module;
    IMAGE_DOS_HEADER *dos = (IMAGE_DOS_HEADER *) base;
    IMAGE_NT_HEADERS *nt = (IMAGE_NT_HEADERS *) (base + (uintptr_t) dos->e_lfanew);
    IMAGE_SECTION_HEADER *section = IMAGE_FIRST_SECTION(nt);
    for (WORD k = 0; k < nt->FileHeader.NumberOfSections; k++, section++) {
        if (!(section->Characteristics & IMAGE_SCN_MEM_WRITE)) continue;
        uintptr_t low = base + section->VirtualAddress;
        each(low, low + section->Misc.VirtualSize);
    }
}

/* ---- CLOCKS ---------------------------------------------------------------- */

static LARGE_INTEGER frequency;

/* The performance counter, split so that a long run does not overflow. */
static void counter(uint64_t *seconds, uint64_t *rest, uint64_t *per_second) {
    if (frequency.QuadPart == 0) QueryPerformanceFrequency(&frequency);
    LARGE_INTEGER now;
    QueryPerformanceCounter(&now);
    *per_second = (uint64_t) frequency.QuadPart;
    *seconds = (uint64_t) now.QuadPart / *per_second;
    *rest = (uint64_t) now.QuadPart % *per_second;
}

uint64_t geng_sys_clock_ns(void) {
    uint64_t seconds, rest, per_second;
    counter(&seconds, &rest, &per_second);
    return seconds * 1000000000u + rest * 1000000000u / per_second;
}

double geng_now_monotonic(void) {
    uint64_t seconds, rest, per_second;
    counter(&seconds, &rest, &per_second);
    return (double) seconds * 1000.0 + (double) rest * 1000.0 / (double) per_second;
}

/* 100 ns intervals since 1601, made milliseconds since 1970. */
int64_t geng_now_wall(void) {
    FILETIME t;
    GetSystemTimePreciseAsFileTime(&t);
    int64_t ticks = (int64_t) (((uint64_t) t.dwHighDateTime << 32) | t.dwLowDateTime);
    return (ticks - 116444736000000000LL) / 10000;
}

/* ---- CRASHES --------------------------------------------------------------- */

/* Ended at once, other threads and all, as `_exit` ends a Linux process: no
 * exit handler runs, and no lock another thread holds is waited for. */
_Noreturn void geng_sys_die(const char *message, size_t length) {
    DWORD written;
    WriteFile(GetStdHandle(STD_ERROR_HANDLE), message, (DWORD) length, &written, NULL);
    TerminateProcess(GetCurrentProcess(), 1);
    for (;;) {
    }
}

static void place_guard(void);

/* The pages the recursion committed stay committed: decommitting them under
 * the stack would leave the thread's recorded stack limit below memory that
 * is no longer there, which a stack probe compiled by another compiler
 * trusts (D1084). The guard the overflow used up is put back, so the next
 * one is caught too. */
void geng_sys_stack_recovered(char *low, char *below) {
    (void) low;
    (void) below;
    place_guard();
}

/* ---- THE PROGRAM'S THREAD (D489) ------------------------------------------- */

#define GENG_STACK ((size_t) 1 << 30)
/* What the handler and a catch's jump have to run on once the stack is
 * exhausted (`SetThreadStackGuarantee`). */
#define GENG_GUARANTEE ((ULONG) 64 << 10)

static DWORD program_thread_id;
/* The program thread's stack: its reservation's base and its top. */
static char *stack_base, *stack_high;

/* A guard page of the runtime's own, at the top of the guaranteed space
 * (D1084). A guard page there is the stack overflow: the system's stack
 * growth meets it inside the guarantee, commits the guarantee for the
 * exception and raises it, with the guarantee to run on. On Windows the
 * system's own moving guard would raise it at the same place. Wine commits a
 * thread's whole stack before it runs, with one guard page at the bottom, so
 * that its overflow was raised on the last page, with too little left to
 * raise it on, and Wine ended the thread (§WN14); this page is where Wine
 * raises it instead. A catch puts it back, as `_resetstkoflw` would put back
 * the system's. */
static void place_guard(void) {
    VirtualAlloc(stack_base + GENG_GUARANTEE, 4096, MEM_COMMIT, PAGE_READWRITE | PAGE_GUARD);
}

typedef struct {
    int (*entry)(int argc, char **argv);
    int argc;
    char **argv;
    int status;
    int finished;
} geng_program;

/* How far below a catch's frame, or the stack's top, the exhausted program
 * goes on: room for the catch's own locals above it, and for what
 * `geng_stack_exhausted` calls below it. */
#define RESUME_GAP ((uintptr_t) 64 << 10)

/* The stack exhausted on the program's thread: it goes on in
 * `geng_stack_exhausted`, as if the instruction that faulted had called it,
 * but on a stack that has room. What is left below the fault is what the
 * guarantee gave, which Wine does not give (§WN14): the message a catch
 * formats there faulted again, with no room to raise the fault, and Wine
 * ended the thread. So it goes on below the innermost catch's frame, where
 * every frame is the job's and is done with; or, with no catch, below the
 * stack's top, since the program is ending (D1084). Leaving the handler
 * normally, rather than jumping out of it, leaves the system's exception
 * dispatch as it expects to be left. Any other exception, and this one on
 * another thread, is not the runtime's. */
static LONG CALLBACK on_exception(EXCEPTION_POINTERS *e) {
    if (e->ExceptionRecord->ExceptionCode != EXCEPTION_STACK_OVERFLOW || GetCurrentThreadId() != program_thread_id)
        return EXCEPTION_CONTINUE_SEARCH;
    CONTEXT *c = e->ContextRecord;
    char *above = geng_catch_frame();
    uintptr_t resume = (uintptr_t) (above != NULL ? above : stack_high) - RESUME_GAP;
    if (resume < c->Rsp) resume = c->Rsp - 64;
    c->Rsp = (DWORD64) ((resume & ~(uintptr_t) 15) - 8);
    *(DWORD64 *) c->Rsp = c->Rip;
    c->Rip = (DWORD64) (uintptr_t) geng_stack_exhausted;
    return EXCEPTION_CONTINUE_EXECUTION;
}

static DWORD WINAPI program_thread(LPVOID arg) {
    geng_program *p = arg;
    ULONG guarantee = GENG_GUARANTEE;
    SetThreadStackGuarantee(&guarantee);
    ULONG_PTR low, high;
    GetCurrentThreadStackLimits(&low, &high);
    /* Above the reservation's last page, the guard and the guarantee, which
     * is where the overflow is raised. */
    stack_base = (char *) low;
    stack_high = (char *) high;
    place_guard();
    geng_program_stack((char *) low + GENG_GUARANTEE + 3 * 4096, (char *) high);
    p->status = p->entry(p->argc, p->argv);
    fflush(stdout);
    fflush(stderr);
    p->finished = 1;
    return 0;
}

int geng_sys_program(int (*entry)(int argc, char **argv), int argc, char **argv) {
    /* A Geng program's output is bytes (D546): no `\n` becomes `\r\n` on the
     * way out, and no `\r\n` becomes `\n` on the way in (§WN4.2). */
    _setmode(_fileno(stdin), _O_BINARY);
    _setmode(_fileno(stdout), _O_BINARY);
    _setmode(_fileno(stderr), _O_BINARY);
    if (AddVectoredExceptionHandler(1, on_exception) == NULL) {
        fprintf(stderr, "could not start the program's thread\n");
        return 1;
    }
    geng_program program = {.entry = entry, .argc = argc, .argv = argv};
    HANDLE thread = GC_CreateThread(NULL, GENG_STACK, program_thread, &program,
                                    CREATE_SUSPENDED | STACK_SIZE_PARAM_IS_A_RESERVATION, &program_thread_id);
    if (thread == NULL) {
        fprintf(stderr, "could not start the program's thread\n");
        return 1;
    }
    ResumeThread(thread);
    WaitForSingleObject(thread, INFINITE);
    CloseHandle(thread);
    /* A thread the system ended, as Wine ends one whose fault it has no
     * room to raise, is a crash, never the status 0 it would otherwise
     * answer. */
    if (!program.finished) {
        static const char message[] = "the program's thread ended without finishing\n";
        geng_sys_die(message, sizeof message - 1);
    }
    return program.status;
}

/* ---- THE LOOP (D1075) ------------------------------------------------------ */

/* The completion port every wait goes through, made with the first thing
 * that needs it. A post's wake is a packet with its own key. */
static HANDLE port;
#define POST_KEY ((ULONG_PTR) 1)

static int loop_port(void) {
    if (port == NULL) port = CreateIoCompletionPort(INVALID_HANDLE_VALUE, NULL, 0, 1);
    return port != NULL;
}

static int posts_any, posts_loud;

/* ---- OVERLAPPED OPERATIONS (geng.h, §WN17) --------------------------------- */

/* The part the system and other threads hold: malloc's, so it never moves.
 * `slot` is where its environment is kept in `envs`, which the collectors see
 * through the static. A packet for it carries `COMPLETION_KEY`. */
struct geng_overlapped {
    OVERLAPPED os;
    geng_overlapped_done done;
    uint8_t *buffer;
    int32_t slot;
    int32_t quiet;
};

#define COMPLETION_KEY ((ULONG_PTR) 2)

/* A completion's status is an NTSTATUS, and a row reads Win32's codes:
 * ntdll's own mapping, looked up once, so that the link needs nothing more. */
typedef ULONG(WINAPI *nt_status_to_error_fn)(LONG status);

static uint32_t status_error(ULONG_PTR status) {
    static nt_status_to_error_fn map;
    if ((LONG) status >= 0) return 0;
    if (map == NULL) map = (nt_status_to_error_fn) (void (*)(void)) GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "RtlNtStatusToDosError");
    return map != NULL ? (uint32_t) map((LONG) status) : ERROR_GEN_FAILURE;
}

static geng_array *envs;
static int32_t *free_slots;
static int32_t free_count, slot_count, loud_count;

static int32_t slot_take(void *env) {
    if (free_count == 0) {
        int32_t grown = envs == NULL ? 16 : envs->length * 2;
        geng_array *bigger = geng_array_alloc(grown, sizeof(void *), 0);
        if (envs != NULL) memcpy(GENG_ITEMS(bigger), GENG_ITEMS(envs), (size_t) envs->length * sizeof(void *));
        int32_t *more = realloc(free_slots, (size_t) grown * sizeof *more);
        if (more == NULL) geng_crash("out of memory for an overlapped operation");
        free_slots = more;
        for (int32_t k = grown - 1; k >= slot_count; k--) free_slots[free_count++] = k;
        slot_count = grown;
        envs = bigger;
    }
    int32_t slot = free_slots[--free_count];
    void **item = (void **) GENG_ITEMS(envs) + slot;
    *item = env;
    geng_write_barrier(envs, item, env);
    return slot;
}

static void slot_give(int32_t slot) {
    ((void **) GENG_ITEMS(envs))[slot] = NULL;
    free_slots[free_count++] = slot;
}

int geng_overlapped_bind(void *handle) {
    if (!loop_port()) return 0;
    return CreateIoCompletionPort((HANDLE) handle, port, COMPLETION_KEY, 0) != NULL;
}

geng_overlapped *geng_overlapped_new(size_t size, geng_overlapped_done done, void *env) {
    if (!loop_port()) geng_crash("no completion port for an overlapped operation");
    geng_overlapped *o = calloc(1, sizeof *o);
    uint8_t *buffer = size > 0 ? malloc(size) : NULL;
    if (o == NULL || (size > 0 && buffer == NULL)) geng_crash("out of memory for an overlapped operation");
    o->done = done;
    o->buffer = buffer;
    o->slot = slot_take(env);
    loud_count++;
    return o;
}

void *geng_overlapped_os(geng_overlapped *o) { return &o->os; }
uint8_t *geng_overlapped_buffer(geng_overlapped *o) { return o->buffer; }

static void overlapped_free(geng_overlapped *o) {
    if (!o->quiet) loud_count--;
    slot_give(o->slot);
    free(o->buffer);
    free(o);
}

void geng_overlapped_drop(geng_overlapped *o) { overlapped_free(o); }

void geng_overlapped_quiet(geng_overlapped *o, int quiet) {
    quiet = quiet != 0;
    if (quiet == o->quiet) return;
    loud_count += quiet ? -1 : 1;
    o->quiet = quiet;
}

void geng_overlapped_post(geng_overlapped *o, uint32_t bytes, uint32_t error) {
    /* The packet's own fields carry what the operation answered, as a
     * completion's do: the count in the transfer, the error in `Internal`,
     * where the system keeps an NTSTATUS, read back below for a post. */
    o->os.Internal = (ULONG_PTR) error;
    PostQueuedCompletionStatus(port, bytes, COMPLETION_KEY + 1, &o->os);
}

/* One packet for an operation: its environment is read before the slot is
 * given back, `done` is run, and both blocks are freed. */
static void overlapped_completed(OVERLAPPED_ENTRY *entry) {
    /* Not `CONTAINING_RECORD`: mingw's takes the field's offset through a
     * null pointer, which UBSan traps on, and the compiler then drops the
     * whole function for the trap. */
    geng_overlapped *o = (geng_overlapped *) (void *) ((char *) entry->lpOverlapped - offsetof(geng_overlapped, os));
    uint32_t error = 0;
    if (entry->lpCompletionKey == COMPLETION_KEY + 1) error = (uint32_t) o->os.Internal;
    else error = status_error(o->os.Internal);
    void *env = ((void **) GENG_ITEMS(envs))[o->slot];
    o->done(env, o->buffer, entry->dwNumberOfBytesTransferred, error);
    overlapped_free(o);
}

/* ---- THE LOOP'S WAIT ------------------------------------------------------- */

int geng_sys_loop_prune(void) { return (posts_any && posts_loud) || loud_count > 0; }

/* At most `wait` ms, rounded up: the wait's unit is the millisecond, and one
 * rounded down would wake before the timer is due and wait again. Each
 * operation's packet runs its `done`, in the order the port gave them. */
void geng_sys_loop_wait(double wait) {
    DWORD ms = wait < 0 ? INFINITE : wait >= 4294967294.0 ? 4294967294u : (DWORD) ceil(wait);
    if (port == NULL) {
        if (wait > 0) Sleep(ms);
        return;
    }
    OVERLAPPED_ENTRY got[16];
    ULONG n = 0;
    if (!GetQueuedCompletionStatusEx(port, got, 16, &n, ms, FALSE)) return;
    int woken = 0;
    for (ULONG k = 0; k < n; k++) {
        if (got[k].lpCompletionKey == POST_KEY) woken = 1;
        else overlapped_completed(&got[k]);
    }
    /* The packet is taken before the queue is: a message sent between the
     * two is taken now, and one sent after finds the queue empty and wakes
     * the loop again. */
    if (woken) geng_posts_ready();
}

/* ---- POSTS (D897) ---------------------------------------------------------- */

static SRWLOCK post_lock = SRWLOCK_INIT;

void geng_sys_post_lock(void) { AcquireSRWLockExclusive(&post_lock); }
void geng_sys_post_unlock(void) { ReleaseSRWLockExclusive(&post_lock); }

void geng_sys_post_wake(void) { PostQueuedCompletionStatus(port, 0, POST_KEY, NULL); }

int geng_sys_posts_open(void) {
    if (loop_port()) return 1;
    errno = ENOMEM;
    return 0;
}

void geng_sys_posts_arm(int any, int loud) {
    posts_any = any;
    posts_loud = loud;
}

void geng_sys_posts_quiet(int quiet) {
    if (posts_any) posts_loud = !quiet;
}

/* ---- THREADS --------------------------------------------------------------- */

typedef struct {
    void *(*run)(void *arg);
    void *arg;
} thread_start;

static unsigned __stdcall thread_main(void *start) {
    thread_start s = *(thread_start *) start;
    free(start);
    s.run(s.arg);
    return 0;
}

/* Detached: its handle is closed at once. */
int geng_thread_start(void *(*run)(void *arg), void *arg) {
    thread_start *s = malloc(sizeof *s);
    if (s == NULL) return ENOMEM;
    s->run = run;
    s->arg = arg;
    uintptr_t thread = _beginthreadex(NULL, 0, thread_main, s, 0, NULL);
    if (thread == 0) {
        int error = errno;
        free(s);
        return error ? error : EAGAIN;
    }
    CloseHandle((HANDLE) thread);
    return 0;
}
