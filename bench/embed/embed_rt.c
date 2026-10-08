/* The embedding prototypes' runtime (docs/m3-embed.md), included into a copy
 * of geng.c ahead of its own code by bench/embed/embed.py.
 *
 * Every call into the library runs on a stack the library owns: 1 GiB with a
 * 1 MiB guard, as D489's program thread has, so that D19 carries over. Two
 * ways of getting there are measured one against the other:
 *
 *   EMBED_MODE_THREAD  a thread the library starts at init, which waits for
 *                      a call, runs it and wakes the caller (§EM4). It is the
 *                      only thread Boehm knows.
 *   EMBED_MODE_SWITCH  the caller's own thread, switched onto the library's
 *                      stack for the call and registered with Boehm for as
 *                      long as it is there (§EM4).
 *
 * D20: one call at a time, behind a lock. D21: a crash, a `Debug.todo`, an
 * incomplete match or the stack exhausted, goes back to the boundary with
 * `siglongjmp` and is the call's status. */

#include <gc/gc_mark.h>
#include <setjmp.h>
#include <stdatomic.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <linux/futex.h>
#include <ucontext.h>

#include "geng_embed.h"

/* GENG_EMBED_STACK in the environment sets it, for the crash tests: a
 * recursion that allocates on every frame takes minutes to fill 1 GiB, since
 * each minor collection scans the whole stack (§EM6). */
static size_t embed_stack_size(void) {
    static size_t size;
    if (size == 0) {
        const char *set = getenv("GENG_EMBED_STACK");
        size = set ? (size_t) strtoull(set, NULL, 10) : (size_t) 1 << 30;
    }
    return size;
}
#define EMBED_STACK embed_stack_size()
#define EMBED_GUARD ((size_t) 1 << 20)
/* What is kept back for a collection, which is not begun with less (§EM6). */
#define EMBED_RESERVE ((size_t) 256 << 10)

static void *forward(void *p);
static void minor(void);
static void nursery_start(void);
static void nursery_thread(char *stack_high);

/* The library's stack: [stack_low, stack_high), its guard below. */
static char *embed_stack_low, *embed_stack_high;
static sigjmp_buf boundary;
/* Geng code is running, on the library's stack. */
static volatile sig_atomic_t embed_inside;
/* Inside the runtime's slow path: a crash there has left the heap half done. */
static volatile int embed_in_runtime;
/* A crash left the runtime in a state no later call can trust (§EM6). */
static int embed_poisoned;
static int embed_initialized;
static char last_error[1024];
static size_t last_error_length;
static uint64_t embed_minors, embed_handles_live;
static pthread_mutex_t entry_lock = PTHREAD_MUTEX_INITIALIZER;
/* The thread is inside a call: the lock is its own, or it is the library's
 * thread running a host's callback. A call from it is reentrant (D20). */
static __thread int embed_holding;

static void set_error(const char *where, const char *message, int length) {
    int n = snprintf(last_error, sizeof last_error, "%s%s%.*s", where, *where ? ": " : "", length, message);
    last_error_length = n < 0 ? 0 : (size_t) n < sizeof last_error ? (size_t) n : sizeof last_error - 1;
}

/* geng_crash's first line: back to the boundary when a call is running. */
void embed_crash(const char *where, const char *message, int length) {
    if (!embed_inside) return;
    set_error(where, message, length);
    if (embed_in_runtime) embed_poisoned = 1;
    siglongjmp(boundary, 1);
}

static void embed_reserve_check(void) {
#ifndef EMBED_NORESERVE
    if (embed_inside && embed_stack_low && !embed_in_runtime && (char *) __builtin_frame_address(0) - embed_stack_low < (ptrdiff_t) EMBED_RESERVE)
        embed_crash("", "stack exhausted: the call recursed deeper than its 1 GiB stack", 62);
#endif
}

/* THE FAULT HANDLER, the process's: a fault in the guard while a call runs is
 * the stack exhausted; any other is the host's, handed to the handler that
 * was there before (§EM7). */

static struct sigaction previous_segv, previous_bus;

static void embed_fault(int sig, siginfo_t *info, void *context) {
    char *at = info->si_addr;
    if (embed_inside && embed_stack_low && at >= embed_stack_low - EMBED_GUARD && at < embed_stack_low + 4096) {
        set_error("", "stack exhausted: the call recursed deeper than its 1 GiB stack", 62);
        if (embed_in_runtime) embed_poisoned = 1;
        siglongjmp(boundary, 2);
    }
    struct sigaction *before = sig == SIGSEGV ? &previous_segv : &previous_bus;
    if (before->sa_flags & SA_SIGINFO) {
        before->sa_sigaction(sig, info, context);
    } else if (before->sa_handler == SIG_DFL || before->sa_handler == SIG_IGN) {
        /* Returning re-runs the faulting instruction, which faults again
         * under the default action. */
        sigaction(sig, before, NULL);
    } else {
        before->sa_handler(sig);
    }
}

static void install_fault_handler(void) {
    struct sigaction on;
    memset(&on, 0, sizeof on);
    on.sa_sigaction = embed_fault;
    on.sa_flags = SA_SIGINFO | SA_ONSTACK;
    sigemptyset(&on.sa_mask);
    sigaction(SIGSEGV, &on, &previous_segv);
    sigaction(SIGBUS, &on, &previous_bus);
}

/* A signal stack for the thread that runs Geng code, unless it has one,
 * which a Go thread has. A fault on an exhausted stack needs one. */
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
    sigaltstack(&alt, NULL);
}

/* HANDLES (ffi.md F4): an index and a generation, never a pointer. The table
 * is malloc's, and a root of both collections. */

typedef struct {
    void *value;
    uint32_t generation;
    uint32_t type;
} embed_entry;

static embed_entry *handles;
static size_t handles_count, handles_capacity;
static uint32_t *handles_free;
static size_t handles_free_count;

geng_handle embed_handle_new(void *value, uint32_t type) {
    size_t i;
    if (handles_free_count > 0) {
        i = handles_free[--handles_free_count];
    } else {
        if (handles_count == handles_capacity) {
            handles_capacity = handles_capacity ? 2 * handles_capacity : 256;
            handles = realloc(handles, handles_capacity * sizeof *handles);
            handles_free = realloc(handles_free, handles_capacity * sizeof *handles_free);
            if (handles == NULL || handles_free == NULL) geng_crash("out of memory");
        }
        i = handles_count++;
        handles[i].generation = 1;
    }
    handles[i].value = value;
    handles[i].type = type;
    embed_handles_live++;
    return ((geng_handle) handles[i].generation << 32) | (geng_handle) (i + 1);
}

geng_status embed_handle_get(geng_handle h, uint32_t type, void **out) {
    size_t i = (size_t) (h & 0xffffffffu);
    if (i == 0 || i > handles_count) return GENG_INVALID_HANDLE;
    embed_entry *e = &handles[i - 1];
    if (e->value == NULL || e->generation != (uint32_t) (h >> 32)) return GENG_INVALID_HANDLE;
    if (e->type != type) return GENG_TYPE_ERROR;
    *out = e->value;
    return GENG_OK;
}

static void embed_minor_roots(void) {
    embed_minors++;
    for (size_t i = 0; i < handles_count; i++)
        if (handles[i].value != NULL) handles[i].value = forward(handles[i].value);
}

static void embed_push_roots(void) {
    if (handles_count) GC_push_all(handles, handles + handles_count);
}

/* THE BOUNDARY */

typedef void (*embed_job)(void *);

/* On the library's stack: the job, or its crash. */
static geng_status run_job(embed_job job, void *arg) {
    geng_status status;
    embed_inside = 1;
    int crashed = sigsetjmp(boundary, 0);
    if (crashed == 0) {
        job(arg);
        status = GENG_OK;
    } else {
        /* A fault's handler leaves its signal blocked, which a jump out of it
         * keeps, since the mask is not saved: unblocked, or the next stack
         * exhausted would be the kernel's to end. */
        if (crashed == 2) {
            sigset_t faults;
            sigemptyset(&faults);
            sigaddset(&faults, SIGSEGV);
            sigaddset(&faults, SIGBUS);
            pthread_sigmask(SIG_UNBLOCK, &faults, NULL);
        }
        embed_in_runtime = 0;
        status = GENG_CRASH;
    }
    embed_inside = 0;
    return status;
}

static void boehm_start(void) {
#ifndef EMBED_PRIVATEGC
    GC_set_markers_count(1);
#endif
    GC_set_free_space_divisor(1);
    GC_set_all_interior_pointers(0);
    GC_INIT();
    for (size_t n = 1; n < 4096; n++) GC_register_displacement(n);
#ifndef EMBED_PRIVATEGC
    GC_allow_register_threads();
#endif
}

#if defined(EMBED_MODE_THREAD)

static pthread_t library_thread;
/* 0 idle, 1 a call handed over, 2 its answer back. */
static _Atomic int handoff;
static embed_job pending_job;
static void *pending_arg;
static geng_status pending_status;

static void futex_wait(_Atomic int *at, int seen) { syscall(SYS_futex, at, FUTEX_WAIT_PRIVATE, seen, NULL, NULL, 0); }
static void futex_wake(_Atomic int *at) { syscall(SYS_futex, at, FUTEX_WAKE_PRIVATE, 1, NULL, NULL, 0); }

static void wait_for(int want) {
#ifdef EMBED_SPIN
    for (int i = 0; i < 20000; i++) {
        if (atomic_load_explicit(&handoff, memory_order_acquire) == want) return;
        __builtin_ia32_pause();
    }
#endif
    int seen;
    while ((seen = atomic_load_explicit(&handoff, memory_order_acquire)) != want) futex_wait(&handoff, seen);
}

static void *library_main(void *ready) {
    pthread_attr_t attr;
    void *low;
    size_t size;
    pthread_getattr_np(pthread_self(), &attr);
    pthread_attr_getstack(&attr, &low, &size);
    pthread_attr_destroy(&attr);
    embed_stack_low = low;
    embed_stack_high = (char *) low + size;
    nursery_thread(embed_stack_high);
    ensure_altstack();
    embed_holding = 1;
    atomic_store_explicit((_Atomic int *) ready, 1, memory_order_release);
    futex_wake((_Atomic int *) ready);
    for (;;) {
        wait_for(1);
        pending_status = run_job(pending_job, pending_arg);
        atomic_store_explicit(&handoff, 2, memory_order_release);
        futex_wake(&handoff);
    }
    return NULL;
}

static void mode_start(void) {
    pthread_attr_t attr;
    pthread_attr_init(&attr);
    pthread_attr_setstacksize(&attr, EMBED_STACK);
    pthread_attr_setguardsize(&attr, EMBED_GUARD);
    _Atomic int ready = 0;
    if (GC_pthread_create(&library_thread, &attr, library_main, (void *) &ready) != 0) geng_crash("could not start the library's thread");
    int seen;
    while ((seen = atomic_load(&ready)) == 0) futex_wait(&ready, seen);
    /* Boehm's main thread is this one, the host's: once unregistered, a
     * collection stops no thread but the library's (§EM4). */
    if (GC_thread_is_registered()) GC_unregister_my_thread();
}

void embed_on_host(void (*job)(void *), void *arg) { job(arg); }

static geng_status mode_call(embed_job job, void *arg) {
    pending_job = job;
    pending_arg = arg;
    atomic_store_explicit(&handoff, 1, memory_order_release);
    futex_wake(&handoff);
    wait_for(2);
    atomic_store_explicit(&handoff, 0, memory_order_relaxed);
    return pending_status;
}

#elif defined(EMBED_MODE_SWITCH) && defined(EMBED_ASM)

/* The switch by hand, x86-64 only: the callee-saved registers pushed, the
 * stack pointer saved and the other loaded, the registers popped. No system
 * call, where ucontext's saves and restores the signal mask with one. */
__asm__(".text\n"
        ".type embed_switch,@function\n"
        "embed_switch:\n"
        "  pushq %rbp\n  pushq %rbx\n  pushq %r12\n  pushq %r13\n  pushq %r14\n  pushq %r15\n"
        "  movq %rsp, (%rdi)\n"
        "  movq %rsi, %rsp\n"
        "  popq %r15\n  popq %r14\n  popq %r13\n  popq %r12\n  popq %rbx\n  popq %rbp\n"
        "  ret\n");
void embed_switch(void **save, void *to) __asm__("embed_switch");

static void *host_sp, *library_sp;
static embed_job switch_job;
static void *switch_arg;
static geng_status switch_status;

static void library_entry(void) {
#ifdef EMBED_PRIVATEGC
    /* Boehm knows one stack, the library's, whichever thread is on it. */
    switch_status = run_job(switch_job, switch_arg);
#else
    struct GC_stack_base base = {embed_stack_high};
    GC_register_my_thread(&base);
    switch_status = run_job(switch_job, switch_arg);
    GC_unregister_my_thread();
#endif
    embed_switch(&library_sp, host_sp);
    __builtin_unreachable();
}

static void mode_start(void) {
    char *mapped = mmap(NULL, EMBED_STACK + EMBED_GUARD, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE | MAP_STACK, -1, 0);
    if (mapped == MAP_FAILED) geng_crash("could not map the library's stack");
    mprotect(mapped, EMBED_GUARD, PROT_NONE);
    embed_stack_low = mapped + EMBED_GUARD;
    embed_stack_high = embed_stack_low + EMBED_STACK;
    nursery_thread(embed_stack_high);
#ifdef EMBED_PRIVATEGC
    struct GC_stack_base base = {embed_stack_high};
    GC_set_stackbottom(NULL, &base);
#else
    if (GC_thread_is_registered()) GC_unregister_my_thread();
#endif
}

/* A host function called back runs on the host's stack, below where the call
 * left it, since a host may check that its code runs on its own stack: Go's
 * does, and a callback on the library's is "morestack on g0" (§EM4). */
static void (*hop_job)(void *);
static void *hop_arg, *hop_back;

static void on_host_stack(void) {
    hop_job(hop_arg);
    void *ignored;
    embed_switch(&ignored, hop_back);
    __builtin_unreachable();
}

void embed_on_host(void (*job)(void *), void *arg) {
    hop_job = job;
    hop_arg = arg;
    /* Below the host's red zone, and aligned as library_entry's is. */
    void **sp = (void **) (((uintptr_t) host_sp - 512) & ~(uintptr_t) 15);
    for (int i = 0; i < 6; i++) sp[i] = NULL;
    sp[6] = (void *) on_host_stack;
    embed_inside = 0;
    embed_switch(&hop_back, sp);
    embed_inside = 1;
}

static geng_status mode_call(embed_job job, void *arg) {
    ensure_altstack();
    switch_job = job;
    switch_arg = arg;
    /* Six registers' worth of zeros and library_entry to return to, so that
     * it starts with the stack aligned as a call leaves it. */
    void **sp = (void **) (((uintptr_t) embed_stack_high - 128) & ~(uintptr_t) 15);
    for (int i = 0; i < 6; i++) sp[i] = NULL;
    sp[6] = (void *) library_entry;
    library_sp = sp;
    embed_switch(&host_sp, library_sp);
    return switch_status;
}

#elif defined(EMBED_MODE_SWITCH)

void embed_on_host(void (*job)(void *), void *arg) { job(arg); }

static ucontext_t host_context, library_context;
static embed_job switch_job;
static void *switch_arg;
static geng_status switch_status;

static void on_library_stack(void) {
    struct GC_stack_base base = {embed_stack_high};
    GC_register_my_thread(&base);
    switch_status = run_job(switch_job, switch_arg);
    GC_unregister_my_thread();
    /* uc_link: back to swapcontext's caller. */
}

static void mode_start(void) {
    char *mapped = mmap(NULL, EMBED_STACK + EMBED_GUARD, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE | MAP_STACK, -1, 0);
    if (mapped == MAP_FAILED) geng_crash("could not map the library's stack");
    mprotect(mapped, EMBED_GUARD, PROT_NONE);
    embed_stack_low = mapped + EMBED_GUARD;
    embed_stack_high = embed_stack_low + EMBED_STACK;
    nursery_thread(embed_stack_high);
    /* Registered only while a call runs: a collection then never stops a
     * host thread, since the one registered is the one collecting. */
    if (GC_thread_is_registered()) GC_unregister_my_thread();
}

static geng_status mode_call(embed_job job, void *arg) {
    ensure_altstack();
    switch_job = job;
    switch_arg = arg;
    getcontext(&library_context);
    library_context.uc_stack.ss_sp = embed_stack_low;
    library_context.uc_stack.ss_size = EMBED_STACK;
    library_context.uc_link = &host_context;
    makecontext(&library_context, on_library_stack, 0);
    swapcontext(&host_context, &library_context);
    return switch_status;
}

#elif defined(EMBED_MODE_DIRECT)

/* No boundary but the lock and the jump: the call on the caller's thread and
 * stack, which must be the one that called init. The cost floor, and no
 * more: no D19, and only the one thread may call. */

static void mode_start(void) { embed_stack_low = NULL; }

void embed_on_host(void (*job)(void *), void *arg) { job(arg); }

static geng_status mode_call(embed_job job, void *arg) {
    nursery_thread(__builtin_frame_address(0));
    return run_job(job, arg);
}

#else
#error "EMBED_MODE_THREAD, EMBED_MODE_SWITCH or EMBED_MODE_DIRECT"
#endif

geng_status embed_enter(embed_job job, void *arg) {
    if (embed_holding) return GENG_REENTRANT;
    pthread_mutex_lock(&entry_lock);
    geng_status status;
    if (!embed_initialized || embed_poisoned) {
        status = GENG_NOT_INITIALIZED;
    } else {
        embed_holding = 1;
        status = mode_call(job, arg);
        embed_holding = 0;
    }
    pthread_mutex_unlock(&entry_lock);
    return status;
}

/* LAYERS 0 AND 2 */

geng_status EMBED(init)(void) {
    pthread_mutex_lock(&entry_lock);
    if (!embed_initialized) {
        boehm_start();
        nursery_start();
        install_fault_handler();
        mode_start();
        embed_initialized = 1;
    }
    pthread_mutex_unlock(&entry_lock);
    return GENG_OK;
}

geng_status EMBED(last_error)(const char **message, size_t *length) {
    *message = last_error;
    *length = last_error_length;
    return GENG_OK;
}

typedef struct {
    geng_handle h;
    geng_status status;
} release_args;

static void release_job(void *arg) {
    release_args *a = arg;
    size_t i = (size_t) (a->h & 0xffffffffu);
    if (i == 0 || i > handles_count || handles[i - 1].value == NULL || handles[i - 1].generation != (uint32_t) (a->h >> 32)) {
        a->status = GENG_INVALID_HANDLE;
        return;
    }
    embed_entry *e = &handles[i - 1];
    e->value = NULL;
    e->generation++;
    handles_free[handles_free_count++] = (uint32_t) (i - 1);
    embed_handles_live--;
    a->status = GENG_OK;
}

/* On the library's side, where the table is written. */
geng_status EMBED(release)(geng_handle h) {
    release_args a = {h, GENG_OK};
    geng_status status = embed_enter(release_job, &a);
    return status == GENG_OK ? a.status : status;
}

static void collect_job(void *arg) {
    (void) arg;
    minor();
    GC_gcollect();
}

geng_status EMBED(collect)(void) { return embed_enter(collect_job, NULL); }

void EMBED(stats)(uint64_t *minors, uint64_t *majors, uint64_t *live) {
    *minors = embed_minors;
    *majors = GC_get_gc_no();
    *live = embed_handles_live;
}
