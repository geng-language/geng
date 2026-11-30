/* The embedding runtime: the boundary a library's every call crosses
 * (docs/m3-embed.md §EM16, D615–D618), compiled into a library only.
 *
 * D615: every call runs on a stack the library owns, 1 GiB with a 1 MiB guard
 * as D489's program thread has, on the caller's own thread, switched onto it
 * and back by fifteen instructions written for x86-64 (`geng_embed_switch`).
 * A host's function called back runs on the caller's stack, below where the
 * call left it, since a host may hold that its code runs on its own stack:
 * Go's does, and a callback on the library's is "morestack on g0" (§EM4).
 *
 * D616: Boehm is the library's own, single-threaded and hidden, with the
 * library's stack its only stack, whichever thread is on it. D20: one call at
 * a time, behind a lock. D21: a crash, a `Debug.todo`, an incomplete match or
 * the stack exhausted, goes back to the boundary by `siglongjmp` and is the
 * call's status, with `last_error` saying why.
 *
 * D618: a crash inside the runtime's slow path, where both collections start,
 * leaves the heap half done, and the library answers GENG_UNUSABLE from then
 * on. The slow path is not begun with less than 256 KB of the stack left, so a
 * recursion that allocates on every frame finds that limit before it finds the
 * guard inside a collection, and is an ordinary crash (§EM6).
 *
 * D636: a fork waits for a call whose Geng code is running, so that a child
 * is not handed D20's lock held by a thread it has not got (FORK, below). */

#define _GNU_SOURCE

#include "geng.h"
/* Bool's tags are the program's, which is compiled apart from this, as a
 * row's C is: its constants stand for them (geng.h). */
#define GENG_TRUE geng_true
#define GENG_FALSE geng_false
#include "geng_prim.h"
#include "geng_embed.h"

#include <gc.h>
#include <gc/gc_mark.h>
#include <pthread.h>
#include <sched.h>
#include <setjmp.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>

#if !defined(__x86_64__)
#error "a library's stack switch is written for x86-64 only (m3-embed.md D615)"
#endif

/* GENG_EMBED_STACK in the environment sets it, for a harness's crash tests: a
 * recursion that allocates on every frame takes minutes to fill 1 GiB, since
 * each minor collection scans the whole stack (§EM6). */
static size_t stack_size(void) {
#if defined(__GLIBC__)
    /* not for a library a setuid or setcap host loads, as geng.c's settings */
    const char *set = secure_getenv("GENG_EMBED_STACK");
#else
    const char *set = getenv("GENG_EMBED_STACK");
#endif
    size_t size = set ? (size_t) strtoull(set, NULL, 10) : 0;
    return size >= ((size_t) 1 << 20) ? size : (size_t) 1 << 30;
}
#define GUARD ((size_t) 1 << 20)
/* What is kept back for the runtime's slow path, which is not begun with less
 * (D618). A harness builds with it 0 to reach the unusable status. */
#ifndef GENG_EMBED_RESERVE
#define GENG_EMBED_RESERVE (256 << 10)
#endif
#define RESERVE ((size_t) (GENG_EMBED_RESERVE))

/* The library's stack: [stack_low, stack_high), its guard below. */
static char *stack_low, *stack_high;
static sigjmp_buf boundary;
/* Geng code is running, on the library's stack. */
static volatile sig_atomic_t inside;
/* Inside the runtime's slow path: a crash there has left the heap half done. */
static volatile int in_runtime;
static int initialized, unusable;
static char last_error[1024];
static size_t last_error_length;
static pthread_mutex_t entry_lock = PTHREAD_MUTEX_INITIALIZER;
/* This thread is inside a call: a call from it, from a host's function the
 * call called back, is reentrant (D20). */
static __thread int holding;
/* The call holding the lock is suspended in a host's function, its Geng code
 * stopped behind it (D636). */
static int in_host;

static void set_error(const char *before, const char *where, const char *message, int length) {
    int n = snprintf(last_error, sizeof last_error, "%s%s%s%.*s", before, where, *where ? ": " : "", length, message);
    last_error_length = n < 0 ? 0 : (size_t) n < sizeof last_error ? (size_t) n : sizeof last_error - 1;
}

static _Noreturn void crashed(int how, const char *where, const char *message, int length) {
    if (in_runtime) {
        unusable = 1;
        set_error("the library is unusable, since this crash came inside its runtime and left its heap half done: ", where, message, length);
    } else {
        set_error("", where, message, length);
    }
    siglongjmp(boundary, how);
}

/* geng_crash's first line: back to the boundary when a call is running, and
 * otherwise on to the executable's behaviour, which is to print and exit. */
void geng_embed_crash(const char *where, const char *message, int length) {
    if (inside) crashed(1, where, message, length);
}

static const char exhausted[] = "stack exhausted: the call recursed deeper than its stack";

void geng_embed_slow_enter(void) {
    if (inside && in_runtime == 0 && (char *) __builtin_frame_address(0) - stack_low < (ptrdiff_t) RESERVE)
        crashed(1, "", exhausted, (int) sizeof exhausted - 1);
    in_runtime++;
}

void geng_embed_slow_leave(void) { in_runtime--; }

/* THE FAULT HANDLER, the process's: a fault in the guard while a call runs is
 * the stack exhausted; any other is the host's, handed to the handler that was
 * there before (§EM7). */

static struct sigaction previous_segv, previous_bus;

static void on_fault(int sig, siginfo_t *info, void *context) {
    char *at = info->si_addr;
    if (inside && at >= stack_low - GUARD && at < stack_low + 4096) crashed(2, "", exhausted, (int) sizeof exhausted - 1);
    struct sigaction *before = sig == SIGSEGV ? &previous_segv : &previous_bus;
    if (before->sa_flags & SA_SIGINFO) {
        before->sa_sigaction(sig, info, context);
    } else if (before->sa_handler == SIG_DFL || before->sa_handler == SIG_IGN) {
        /* Returning runs the faulting instruction again, which faults again
         * under the default action. */
        sigaction(sig, before, NULL);
    } else {
        before->sa_handler(sig);
    }
}

static void install_fault_handler(void) {
    struct sigaction on;
    memset(&on, 0, sizeof on);
    on.sa_sigaction = on_fault;
    on.sa_flags = SA_SIGINFO | SA_ONSTACK;
    sigemptyset(&on.sa_mask);
    sigaction(SIGSEGV, &on, &previous_segv);
    sigaction(SIGBUS, &on, &previous_bus);
}

/* A signal stack for the thread that runs Geng code, unless it has one, which
 * a Go thread has: a fault on an exhausted stack cannot be handled on it. */
static __thread int altstack_known;

static void ensure_altstack(void) {
    if (altstack_known) return;
    altstack_known = 1;
    stack_t now;
    if (sigaltstack(NULL, &now) == 0 && !(now.ss_flags & SS_DISABLE)) return;
    stack_t alt;
    alt.ss_sp = malloc(SIGSTKSZ * 4);
    alt.ss_size = SIGSTKSZ * 4;
    alt.ss_flags = 0;
    if (alt.ss_sp != NULL) sigaltstack(&alt, NULL);
}

/* HANDLES (ffi.md F4): an index and a generation. The table is malloc's, and a
 * root of both collections. */

typedef struct {
    void *value;
    uint32_t generation;
    uint32_t type;
    /* A young String's bytes, copied when they were first lent (D639). */
    uint8_t *lent;
} entry;

static entry *handles;
static size_t handles_count, handles_capacity;
static uint32_t *handles_free;
static size_t handles_free_count;
static uint64_t handles_live;

geng_handle geng_embed_handle_new(void *value, uint32_t type) {
    size_t i;
    if (handles_free_count > 0) {
        i = handles_free[--handles_free_count];
    } else {
        if (handles_count == handles_capacity) {
            size_t capacity = handles_capacity ? 2 * handles_capacity : 256;
            entry *grown = realloc(handles, capacity * sizeof *grown);
            if (grown == NULL) geng_crash("out of memory: the handle table");
            handles = grown;
            uint32_t *free_grown = realloc(handles_free, capacity * sizeof *free_grown);
            if (free_grown == NULL) geng_crash("out of memory: the handle table");
            handles_free = free_grown;
            handles_capacity = capacity;
        }
        i = handles_count++;
        handles[i].generation = 1;
    }
    handles[i].value = value;
    handles[i].type = type;
    handles[i].lent = NULL;
    handles_live++;
    return ((geng_handle) handles[i].generation << 32) | (geng_handle) (i + 1);
}

static entry *handle_entry(geng_handle h) {
    size_t i = (size_t) (h & 0xffffffffu);
    if (i == 0 || i > handles_count) return NULL;
    entry *e = &handles[i - 1];
    return e->value == NULL || e->generation != (uint32_t) (h >> 32) ? NULL : e;
}

geng_status geng_embed_handle_get(geng_handle h, uint32_t type, void **out) {
    entry *e = handle_entry(h);
    if (e == NULL) return GENG_INVALID_HANDLE;
    if (e->type != type) return GENG_TYPE_ERROR;
    *out = e->value;
    return GENG_OK;
}

void geng_embed_minor_roots(void *(*forward)(void *)) {
    for (size_t i = 0; i < handles_count; i++)
        if (handles[i].value != NULL) handles[i].value = forward(handles[i].value);
}

/* Pushed as the nursery is, since this runs after Boehm has scanned the
 * stacks and may find the mark stack full (D787). */
extern void geng_gc_push_range(void *bottom, void *top);

void geng_embed_push_roots(void) {
    if (handles_count) geng_gc_push_range(handles, handles + handles_count);
}

/* THE SWITCH (D615): the callee-saved registers pushed, the stack pointer
 * saved and the other loaded, the registers popped. No system call, where
 * ucontext's saves and restores the signal mask with one. */
__asm__(".text\n"
        ".type geng_embed_switch,@function\n"
        "geng_embed_switch:\n"
        "  pushq %rbp\n  pushq %rbx\n  pushq %r12\n  pushq %r13\n  pushq %r14\n  pushq %r15\n"
        "  movq %rsp, (%rdi)\n"
        "  movq %rsi, %rsp\n"
        "  popq %r15\n  popq %r14\n  popq %r13\n  popq %r12\n  popq %rbx\n  popq %rbp\n"
        "  ret\n"
        ".size geng_embed_switch, .-geng_embed_switch\n");
void geng_embed_switch(void **save, void *to) __asm__("geng_embed_switch");

static void *host_sp, *library_sp;
static geng_embed_job pending_job;
static void *pending_arg;
static geng_status pending_status;

/* On the library's stack: the job, or its crash. */
static geng_status run_job(geng_embed_job job, void *arg) {
    geng_status status;
    inside = 1;
    int how = sigsetjmp(boundary, 0);
    if (how == 0) {
        job(arg);
        status = GENG_OK;
    } else {
        /* A fault's handler leaves its signal blocked, and the jump out of it
         * keeps it so, since the mask is not saved (that would cost a system
         * call on every call): unblocked here, or the next stack exhausted
         * would be the kernel's to end. */
        if (how == 2) {
            sigset_t faults;
            sigemptyset(&faults);
            sigaddset(&faults, SIGSEGV);
            sigaddset(&faults, SIGBUS);
            pthread_sigmask(SIG_UNBLOCK, &faults, NULL);
        }
        in_runtime = 0;
        geng_library_crashed();
        status = unusable ? GENG_UNUSABLE : GENG_CRASH;
    }
    inside = 0;
    return status;
}

static void library_entry(void) {
    pending_status = run_job(pending_job, pending_arg);
    geng_embed_switch(&library_sp, host_sp);
    __builtin_unreachable();
}

/* Six registers' worth of zeros and `to` to return to, at `top`, so that `to`
 * starts with the stack aligned as a call leaves it. */
static void *frame_at(char *top, void (*to)(void)) {
    void **sp = (void **) (((uintptr_t) top) & ~(uintptr_t) 15);
    for (int i = 0; i < 6; i++) sp[i] = NULL;
    sp[6] = (void *) to;
    return sp;
}

static geng_status on_library_stack(geng_embed_job job, void *arg) {
    ensure_altstack();
    pending_job = job;
    pending_arg = arg;
    library_sp = frame_at(stack_high - 128, library_entry);
    geng_embed_switch(&host_sp, library_sp);
    return pending_status;
}

static geng_embed_job hop_job;
static void *hop_arg, *hop_back;

static void on_host_stack(void) {
    hop_job(hop_arg);
    void *ignored;
    geng_embed_switch(&ignored, hop_back);
    __builtin_unreachable();
}

void geng_embed_on_host(geng_embed_job job, void *arg) {
    hop_job = job;
    hop_arg = arg;
    /* Below the host's red zone. A crash in the host's function is the
     * host's: Geng is not running while it runs. */
    inside = 0;
    __atomic_store_n(&in_host, 1, __ATOMIC_RELEASE);
    geng_embed_switch(&hop_back, frame_at((char *) host_sp - 512, on_host_stack));
    __atomic_store_n(&in_host, 0, __ATOMIC_RELAXED);
    inside = 1;
}

geng_status geng_embed_enter(geng_embed_job job, void *arg) {
    if (holding) return GENG_REENTRANT;
    pthread_mutex_lock(&entry_lock);
    geng_status status;
    if (!initialized) {
        status = GENG_NOT_INITIALIZED;
    } else if (unusable) {
        status = GENG_UNUSABLE;
    } else {
        holding = 1;
        status = on_library_stack(job, arg);
        holding = 0;
    }
    pthread_mutex_unlock(&entry_lock);
    return status;
}

/* D633: this thread holds the lock only while a call runs, and while a call
 * runs its code runs here only inside a host function, with Geng suspended
 * behind it. A read there touches the handle table, which is malloc's, and
 * the heap, which nothing is moving. */
/* So a read job must not crash: there is no boundary on the host's stack,
 * and a crash there ends the host's process. It reports in its arguments. */
geng_status geng_embed_read(geng_embed_job job, void *arg) {
    if (holding && !inside) {
        job(arg);
        return GENG_OK;
    }
    return geng_embed_enter(job, arg);
}

/* FORK (D636). A child has only the thread that forked, so a lock another
 * thread held at the fork is never released in it. Before a fork this waits
 * for the lock, which a call whose Geng code is running gives up when it ends:
 * Geng code waits on nothing. It does not wait on a call suspended in a host's
 * function, which may be waiting on the forking thread itself (Python's GIL,
 * which os.fork holds, or another library's lock): that call is lost to the
 * child, whose library is then GENG_UNUSABLE, since its heap may hold what
 * the call left half built. A fork from inside a host's function is the
 * holder's own, and its child goes on with the call. */

enum { FORK_NONE, FORK_LOCKED, FORK_LOST };
static __thread int fork_state;

static void before_fork(void) {
    fork_state = FORK_NONE;
    if (holding) return;
    for (;;) {
        if (pthread_mutex_trylock(&entry_lock) == 0) {
            fork_state = FORK_LOCKED;
            return;
        }
        if (__atomic_load_n(&in_host, __ATOMIC_ACQUIRE)) {
            fork_state = FORK_LOST;
            return;
        }
        sched_yield();
    }
}

static void after_fork_parent(void) {
    if (fork_state == FORK_LOCKED) pthread_mutex_unlock(&entry_lock);
}

static void after_fork_child(void) {
    if (fork_state == FORK_LOCKED) {
        pthread_mutex_unlock(&entry_lock);
    } else if (fork_state == FORK_LOST) {
        pthread_mutex_init(&entry_lock, NULL);
        in_host = 0;
        if (initialized && !unusable) {
            unusable = 1;
            static const char why[] = "the process was forked while another thread's call was suspended in a host function, and the call did not come with it";
            set_error("the library is unusable in this process: ", "", why, (int) sizeof why - 1);
        }
    }
}

/* LAYER 0 */

/* Boehm's warnings would be the host's stderr, which is not the library's to
 * write: they go nowhere (§EM7). */
static void no_warning(char *message, GC_word arg) { (void) message, (void) arg; }

static void start(void *arg) {
    (void) arg;
    GC_set_warn_proc(no_warning);
    geng_library_start(stack_high);
}

/* Init's own work runs on the library's stack, so that a failure in it, out
 * of memory or no reservation for the nursery, is a status and a reason. */
GENG_API geng_status GENG_EXPORT(init)(void) {
    pthread_mutex_lock(&entry_lock);
    geng_status status = GENG_OK;
    if (!initialized && !unusable) {
        size_t size = stack_size();
        char *mapped = mmap(NULL, size + GUARD, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE | MAP_STACK, -1, 0);
        if (mapped == MAP_FAILED || mprotect(mapped, GUARD, PROT_NONE) != 0) {
            static const char why[] = "could not map the library's stack";
            set_error("", "", why, (int) sizeof why - 1);
            status = GENG_CRASH;
        } else {
            stack_low = mapped + GUARD;
            stack_high = stack_low + size;
            install_fault_handler();
            /* The library is linked -z nodelete, for the fault handler's sake,
             * so the handlers are never left pointing at unmapped code. */
            pthread_atfork(before_fork, after_fork_parent, after_fork_child);
            holding = 1;
            status = on_library_stack(start, NULL);
            holding = 0;
            /* A failure in Boehm's or the nursery's start leaves either half
             * made. */
            if (status != GENG_OK) unusable = 1;
            else initialized = 1;
        }
    } else if (unusable) {
        status = GENG_UNUSABLE;
    }
    pthread_mutex_unlock(&entry_lock);
    return status;
}

GENG_API geng_status GENG_EXPORT(last_error)(const char **message, size_t *length) {
    *message = last_error;
    *length = last_error_length;
    return GENG_OK;
}

typedef struct {
    geng_handle h;
    geng_status status;
} release_args;

/* On the library's side, since only code under the lock writes the table. */
static void release_job(void *arg) {
    release_args *a = arg;
    entry *e = handle_entry(a->h);
    if (e == NULL) {
        a->status = GENG_INVALID_HANDLE;
        return;
    }
    free(e->lent);
    e->value = NULL;
    e->generation++;
    handles_free[handles_free_count++] = (uint32_t) (e - handles);
    handles_live--;
}

GENG_API geng_status GENG_EXPORT(release)(geng_handle h) {
    release_args a = {h, GENG_OK};
    geng_status status = geng_embed_read(release_job, &a);
    return status == GENG_OK ? a.status : status;
}

/* STRINGS: copied in and checked as D209's strict decoder checks, or
 * GENG_BAD_UTF8; and lent out, as the String's own bytes. */

typedef struct {
    const uint8_t *bytes;
    size_t length;
    geng_handle out;
    geng_status status;
} from_utf8_args;

static void from_utf8_job(void *arg) {
    from_utf8_args *a = arg;
    geng_bytes *s = geng_bytes_new((int32_t) a->length);
    /* (NULL, 0) is an empty string, and memcpy may not be given NULL. */
    if (a->length) memcpy(s->data, a->bytes, a->length);
    if (geng_prim_str_utf8_valid(s) != GENG_TRUE) {
        a->status = GENG_BAD_UTF8;
        return;
    }
    a->out = geng_embed_handle_new(s, GENG_HANDLE_STRING);
}

GENG_API geng_status GENG_EXPORT(string_from_utf8)(const uint8_t *bytes, size_t length, geng_handle *out) {
    if (length > INT32_MAX) return GENG_BAD_UTF8;
    from_utf8_args a = {bytes, length, 0, GENG_OK};
    geng_status status = geng_embed_enter(from_utf8_job, &a);
    if (status != GENG_OK) return status;
    if (a.status == GENG_OK) *out = a.out;
    return a.status;
}

/* BYTES: copied in as they are (ffi.md F5's `bytes_from`). A Bytes and a
 * String are the same struct; only the handle's type tells them apart. */

typedef struct {
    const uint8_t *bytes;
    size_t length;
    geng_handle out;
} bytes_from_args;

static void bytes_from_job(void *arg) {
    bytes_from_args *a = arg;
    geng_bytes *b = geng_bytes_new((int32_t) a->length);
    if (a->length) memcpy(b->data, a->bytes, a->length);
    a->out = geng_embed_handle_new(b, GENG_HANDLE_BYTES);
}

GENG_API geng_status GENG_EXPORT(bytes_from)(const uint8_t *bytes, size_t length, geng_handle *out) {
    if (length > INT32_MAX) return GENG_TYPE_ERROR;
    bytes_from_args a = {bytes, length, 0};
    geng_status status = geng_embed_enter(bytes_from_job, &a);
    if (status == GENG_OK) *out = a.out;
    return status;
}

/* The bytes lent stay good until the handle's release whatever another thread
 * calls meanwhile (ffi.md F5). An old String's are lent in place, since no
 * collection moves them. A String in the nursery, or over bytes there, would
 * move at the next minor collection, so its bytes are copied once into memory
 * of malloc's that the handle owns, and freed at its release (D639). That
 * needs no collection's memory, so it works the same on the host's stack,
 * from inside a host function. D635 pinned the young String at every minor
 * collection instead, which a host keeping many lent paid for at each one
 * (m3-embed.md §EM20). */

typedef struct {
    geng_handle s;
    const uint8_t *bytes;
    size_t length;
    geng_status status;
} to_utf8_args;

static void to_utf8_job(void *arg) {
    to_utf8_args *a = arg;
    void *s;
    if ((a->status = geng_embed_handle_get(a->s, GENG_HANDLE_STRING, &s)) != GENG_OK) return;
    geng_bytes *b = s;
    entry *e = handle_entry(a->s);
    a->length = (size_t) b->length;
    if (e->lent != NULL) {
        a->bytes = e->lent;
    } else if (geng_young(b) || geng_young(b->data)) {
        e->lent = malloc(a->length ? a->length : 1);
        if (e->lent == NULL) {
            /* A status, not geng_crash: from inside a host function this runs
             * on the host's stack, with no boundary to go back to, and
             * geng_crash would end the host's process. Nothing is half done:
             * the handle still has no bytes lent. */
            static const char why[] = "out of memory: a String's bytes lent";
            set_error("", "", why, (int) sizeof why - 1);
            a->status = GENG_CRASH;
            return;
        }
        memcpy(e->lent, b->data, a->length);
        a->bytes = e->lent;
    } else {
        a->bytes = b->data;
    }
}

GENG_API geng_status GENG_EXPORT(string_to_utf8)(geng_handle s, const uint8_t **bytes, size_t *length) {
    to_utf8_args a = {s, NULL, 0, GENG_OK};
    geng_status status = geng_embed_read(to_utf8_job, &a);
    if (status != GENG_OK) return status;
    if (a.status == GENG_OK) {
        *bytes = a.bytes;
        *length = a.length;
    }
    return a.status;
}

#ifdef GENG_EMBED_PROBES

static void collect_job(void *arg) {
    (void) arg;
    geng_library_collect();
}

GENG_API geng_status GENG_EXPORT(collect)(void) { return geng_embed_enter(collect_job, NULL); }

GENG_API void GENG_EXPORT(stats)(uint64_t *minors, uint64_t *majors, uint64_t *live) {
    *minors = geng_nursery_minors();
    *majors = GC_get_gc_no();
    *live = handles_live;
}

static void crash_in_runtime_job(void *arg) {
    (void) arg;
    geng_embed_slow_enter();
    geng_crash("a crash the harness made inside the runtime");
}

GENG_API geng_status GENG_EXPORT(crash_in_runtime)(void) { return geng_embed_enter(crash_in_runtime_job, NULL); }

#endif
