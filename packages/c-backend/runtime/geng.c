/* The runtime's memory, its crash and its entry (docs/m3-native.md §NA24).
 *
 * D488: Boehm behind `geng_alloc` and its atomic twin, marking serial, each
 * handed D559's header word; D521:
 * interior pointers off, with every displacement below 4 KB registered. D520: a free-space divisor of 1, so the
 * heap grows to about twice the live data before it collects, where Boehm's
 * default of 3 collected MapSum 327 times (§NA32.4); GC_FREE_SPACE_DIVISOR in
 * the environment still sets it.
 *
 * D489: the program runs on one thread `GC_pthread_create` makes, with a 1 GiB
 * stack and a 1 MiB guard page, which `main` waits for. The thread has its own
 * `sigaltstack` and a `SIGSEGV`/`SIGBUS` handler: a fault inside the guard is
 * the stack exhausted, a crash like any other, its message written with
 * `write(2)` and exit 1; any other fault takes its default action. §E18's
 * scheduler is `geng_rt.c`, run on the same thread.
 */

#define _GNU_SOURCE
#define GC_THREADS

#include "geng.h"

#include <gc.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

/* MEMORY
 *
 * Built with -DGENG_GC_STRESS=N, every Nth allocation collects the heap first,
 * so an object that only a pointer Boehm does not recognise holds is freed and
 * its memory given to a later allocation, which run.py's geng-c-gc holds the
 * corpus to at N = 1000 (D521).
 *
 * Every allocation is handed its header word (geng.h, D559), and Boehm's
 * objects do not keep it: stored, it cost 10-60% natively, since it moves a
 * 32-byte `Dict` node into Boehm's 48-byte class (m3-memory.md §MM11). A
 * nursery will store it for its own objects, and an object it promotes into
 * Boehm will not need it. Under GENG_GC_STRESS the object is allocated by
 * its header: Boehm's typed allocation, with the header's map as its
 * descriptor, so the collector scans only the words the header says are
 * pointers. A header that leaves one out has its object's referent freed
 * under the corpus, which is how a header nothing else reads yet is held to
 * the truth; one that names a word that is not a pointer is the emitted C's
 * shape, which only a `P` member is. Elsewhere Boehm scans every object
 * conservatively, which finds a superset of what the typed scan does. */

#ifdef GENG_GC_STRESS
#include <gc/gc_typed.h>

static unsigned long geng_allocations;
#define GENG_STRESS() do { if (++geng_allocations % (GENG_GC_STRESS) == 0) GC_gcollect(); } while (0)

/* A LAYOUT table's descriptor, made once per table, since Boehm's descriptors
 * for maps longer than a word are a finite resource. */
static struct {
    const uint32_t *table;
    GC_descr descr;
} layouts[256];

static GC_descr descr_of(const uint32_t *table, GC_word *map, size_t words) {
    size_t at = ((uintptr_t) table >> 3) % 256;
    for (size_t n = 0; n < 256; n++, at = (at + 1) % 256) {
        if (layouts[at].table == table) return layouts[at].descr;
        if (layouts[at].table == NULL) {
            layouts[at].table = table;
            layouts[at].descr = GC_make_descriptor(map, words);
            return layouts[at].descr;
        }
    }
    geng_crash("geng-c-gc: more than 256 LAYOUT tables");
}

static void *geng_typed(size_t bytes, geng_header header, int atomic) {
    size_t words = (bytes + sizeof(GC_word) - 1) / sizeof(GC_word);
    GC_word map[(words + GC_WORDSZ - 1) / GC_WORDSZ];
    memset(map, 0, sizeof map);
    const uint32_t *table = NULL;
    switch (GENG_HEADER_KIND(header)) {
    case GENG_KIND_WORDS:
        for (int i = 0; i < GENG_HEADER_MAP; i++)
            if (header >> (16 + i) & 1) GC_set_bit(map, i);
        break;
    case GENG_KIND_BYTES:
        GC_set_bit(map, 1);
        GC_set_bit(map, 2);
        GC_set_bit(map, 3);
        break;
    case GENG_KIND_LAYOUT:
        table = (const uint32_t *) (uintptr_t) (header & ~(geng_header) 7);
        for (uint32_t i = 0; i < table[1]; i++) GC_set_bit(map, table[2 + i] / 8);
        break;
    case GENG_KIND_RAW:
        return GC_MALLOC_ATOMIC(bytes);
    default:
        /* ARRAY and ANY: every word. */
        return atomic ? GC_MALLOC_ATOMIC(bytes) : GC_MALLOC(bytes);
    }
    GC_descr descr = table ? descr_of(table, map, words) : GC_make_descriptor(map, words);
    return GC_malloc_explicitly_typed(words * sizeof(GC_word), descr);
}

#define GENG_MALLOC(bytes, header) geng_typed((bytes), (header), 0)
#define GENG_MALLOC_ATOMIC(bytes, header) geng_typed((bytes), (header), 1)
#else
#define GENG_STRESS() ((void) 0)
#define GENG_MALLOC(bytes, header) ((void) (header), GC_MALLOC(bytes))
#define GENG_MALLOC_ATOMIC(bytes, header) ((void) (header), GC_MALLOC_ATOMIC(bytes))
#endif

void *geng_alloc(size_t bytes, geng_header header) {
    GENG_STRESS();
    void *it = GENG_MALLOC(bytes, header);
    if (it == NULL) geng_crash("out of memory");
    return it;
}

void *geng_alloc_atomic(size_t bytes, geng_header header) {
    GENG_STRESS();
    void *it = GENG_MALLOC_ATOMIC(bytes, header);
    if (it == NULL) geng_crash("out of memory");
    return it;
}

/* D521: with interior pointers off, a pointer in the heap keeps an object only
 * where it points into the object's first 4 KB, and Boehm adds no byte to the
 * end of every object for a pointer one past it. A pointer on a stack or in a
 * register keeps any object it points into, which Boehm always allows. */
#define GENG_DISPLACEMENTS 4096

/* THE PROGRAM'S THREAD (D489) */

#define GENG_STACK ((size_t) 1 << 30)
#define GENG_GUARD ((size_t) 1 << 20)

static char *guard_low, *guard_high;

static void on_fault(int sig, siginfo_t *info, void *context) {
    (void) context;
    char *at = info->si_addr;
    if (at >= guard_low && at < guard_high) {
        static const char message[] = "stack exhausted: the program recursed deeper than its 1 GiB stack\n";
        ssize_t ignored = write(2, message, sizeof message - 1);
        (void) ignored;
        _exit(1);
    }
    signal(sig, SIG_DFL);
}

typedef struct {
    int (*entry)(int argc, char **argv);
    int argc;
    char **argv;
    int status;
} geng_program;

static void *program_thread(void *arg) {
    geng_program *p = arg;
    pthread_attr_t attr;
    void *low;
    size_t size;
    if (pthread_getattr_np(pthread_self(), &attr) == 0) {
        pthread_attr_getstack(&attr, &low, &size);
        pthread_attr_destroy(&attr);
        guard_low = (char *) low - GENG_GUARD;
        guard_high = (char *) low + 4096;
    }
    stack_t alt;
    alt.ss_sp = malloc(SIGSTKSZ * 4);
    alt.ss_size = SIGSTKSZ * 4;
    alt.ss_flags = 0;
    sigaltstack(&alt, NULL);
    struct sigaction on;
    memset(&on, 0, sizeof on);
    on.sa_sigaction = on_fault;
    on.sa_flags = SA_SIGINFO | SA_ONSTACK;
    sigemptyset(&on.sa_mask);
    sigaction(SIGSEGV, &on, NULL);
    sigaction(SIGBUS, &on, NULL);
    p->status = p->entry(p->argc, p->argv);
    fflush(stdout);
    fflush(stderr);
    return NULL;
}

int geng_main(int argc, char **argv, int (*entry)(int argc, char **argv)) {
    GC_set_markers_count(1);
    /* Before GC_INIT, which reads GC_FREE_SPACE_DIVISOR over it. */
    GC_set_free_space_divisor(1);
    GC_set_all_interior_pointers(0);
    GC_INIT();
    for (size_t n = 1; n < GENG_DISPLACEMENTS; n++) GC_register_displacement(n);
    geng_program program = {entry, argc, argv, 0};
    pthread_attr_t attr;
    pthread_attr_init(&attr);
    pthread_attr_setstacksize(&attr, GENG_STACK);
    pthread_attr_setguardsize(&attr, GENG_GUARD);
    pthread_t thread;
    if (GC_pthread_create(&thread, &attr, program_thread, &program) != 0) {
        fprintf(stderr, "could not start the program's thread\n");
        return 1;
    }
    GC_pthread_join(thread, NULL);
    return program.status;
}

/* CRASHES */

_Noreturn void geng_crash(const char *message) {
    fflush(stdout);
    fprintf(stderr, "%s\n", message);
    exit(1);
}

_Noreturn void geng_crash_todo(const char *where, void *message) {
    geng_bytes *text = message;
    fflush(stdout);
    fprintf(stderr, "Error: %s\n\n%.*s\n", where, (int) text->length, text->data);
    exit(1);
}

/* HANDLES (D516) */

void *geng_handle_box(geng_slot value) {
    geng_slot *box = value.shape == GENG_P ? geng_alloc(sizeof *box, GENG_HEADER_WORDS(geng_slot) | GENG_HEADER_POINTER(geng_slot, v.p))
                                           : geng_alloc_atomic(sizeof *box, GENG_HEADER_RAW(sizeof *box));
    *box = value;
    return box;
}

static const char *const shape_names[] = {
    "an Int8 or a UInt8", "an Int16 or a UInt16", "an Int, a UInt32, a Char or an enum", "an Int64 or a UInt64",
    "a Float32", "a Float", "{}", "a value in the heap",
};

static geng_slot handle_open(void *place, void *handle, int32_t shape) {
    geng_slot *box = handle;
    if (box == NULL || box->shape != shape) {
        geng_bytes *where = place;
        const char *held = box == NULL ? "nothing" : box->shape >= 0 && box->shape <= GENG_P ? shape_names[box->shape] : "no Geng value";
        fflush(stdout);
        fprintf(stderr, "Error: the Handle at %.*s holds %s where its type asks for %s\n", (int) where->length, where->data, held,
                shape_names[shape]);
        exit(1);
    }
    return *box;
}

#define GENG_HANDLE_OPEN(S) \
    geng_slot geng_handle_open_##S(void *place, void *handle) { return handle_open(place, handle, GENG_##S); }
GENG_HANDLE_OPEN(I1)
GENG_HANDLE_OPEN(I2)
GENG_HANDLE_OPEN(I4)
GENG_HANDLE_OPEN(I8)
GENG_HANDLE_OPEN(F4)
GENG_HANDLE_OPEN(F8)
GENG_HANDLE_OPEN(U)
GENG_HANDLE_OPEN(P)

/* ARRAYS */

char geng_main_thread;

void *geng_array_alloc(int32_t length, size_t size, int atomic) {
    size_t bytes = sizeof(geng_array) + (size_t) length * size;
    geng_array *it = atomic ? geng_alloc_atomic(bytes, GENG_HEADER_ARRAY) : geng_alloc(bytes, GENG_HEADER_ARRAY);
    it->length = length;
    it->size = (uint16_t) size;
    it->pointers = (uint16_t) !atomic;
    return it;
}

/* ENTRIES */

void geng_print_i32(int32_t value) {
    printf("%d\n", (int) value);
}

/* R5's layout -- a digit either side of the point -- and not yet its digits,
 * which are Ryu's (§NA16 step 5). `%.17g` round-trips and is not shortest. */
void geng_print_f64(double value) {
    char buffer[32];
    snprintf(buffer, sizeof buffer, "%.17g", value);
    if (strpbrk(buffer, ".eEn") == NULL) {
        printf("%s.0\n", buffer);
    } else {
        printf("%s\n", buffer);
    }
}

void geng_print_string(void *value) {
    geng_bytes *text = value;
    fwrite(text->data, 1, (size_t) text->length, stdout);
    fputc('\n', stdout);
}

