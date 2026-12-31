/* The C every program the Geng C backend emits is compiled against
 * (docs/m3-native.md §NA21–§NA25), which `geng make` writes beside the
 * program from `Geng.C.Runtime` (§NA25).
 *
 * The closure header and its `geng_info` (D502), the data layouts -- the
 * string and bytes struct, the array and its slices, the transient (§NA23) -- the two
 * allocators D488 names, the crash, the task slot and the scheduler's API
 * (D507, §NA24), and `main`'s entry. The primitives are `geng_prim.h`'s,
 * `geng.c` is Boehm and D489's thread, and `geng_rt.c` is §E18's scheduler.
 */

/* PROFILE KINDS (geng-lang m4-profile.md T2, D1004). `geng profile` charges
 * an instruction to the kind of the first of these functions (or macros) its
 * inline chain passes through, or whose lines in this file or `geng_prim.h`
 * one of its frames is on, since the line table drops some inline frames; it
 * reads this table from the build's own copy. A name ending in `*` is a
 * prefix. native.py holds every name to a function
 * of the runtime, so a rename fails a gate instead of moving a cost.
 *
 * geng-kind ownership: geng_transient_owns geng_transient_owns_slow geng_transient_writable
 * geng-kind ownership: geng_transient_run geng_transient_copy
 * geng-kind barrier: geng_young geng_write_barrier geng_remember geng_remember_object geng_array_written
 * geng-kind alloc: geng_alloc geng_alloc_atomic geng_alloc_slow geng_alloc_old GENG_ALLOC_INLINE
 * geng-kind alloc: geng_array_alloc geng_array_alloc_unset geng_array_shrink
 * geng-kind collect: minor minor_scan forward scan consider copy_alloc GC_*
 */

#ifndef GENG_H
#define GENG_H

#include <math.h>
#include <stddef.h>
#include <stdint.h>

/* C++ (ffi.md F9, Dgmk70): a package's C++ in `src/Ext` includes this header
 * and `geng_rows.h` as its C does, so both are C++ as well as C. What C has
 * and C++ spells otherwise is spelled by these two; every name is C's, and
 * the slot makers below, macros in C, are functions in C++. */
#ifdef __cplusplus
#define GENG_NORETURN [[noreturn]]
#define GENG_STATIC_ASSERT static_assert
extern "C" {
#else
#define GENG_NORETURN _Noreturn
#define GENG_STATIC_ASSERT _Static_assert
#endif

/* Every generated function is `static`, and a program links what it reaches
 * rather than what it calls, so some are not called: a trampolined member
 * nothing outside its group enters, a join nothing jumps to. */
#define GENG_UNUSED __attribute__((unused))

/* A function that runs once and is not worth optimizing for speed: a part of
 * a large literal's fill (Dgmk140). `cold` has clang and gcc optimize it for
 * size and put it out of the way, and 64,000 records each holding an array
 * took clang 11 s and 435 MB so, where they took 39 s and 919 MB without it
 * (docs/m4-test-gaps.md §TG6.16). */
#define GENG_COLD __attribute__((cold))

/* D14's tail calls between the members of a group (D989). Under clang, which
 * has had `musttail` since 13, a member's tail call to a sibling is one, and
 * `GENG_TR` takes nothing out of a step's parameters; elsewhere, or where
 * `GENG_NO_MUSTTAIL` is defined, the call goes through the trampoline, whose
 * struct is every step's first parameter. gcc 15 has the attribute, but 15.3
 * crashes at -O2 on puritty's parser with it (m4-puritty.md §VA18). */
#if !defined(GENG_NO_MUSTTAIL) && defined(__clang__) && defined(__has_attribute)
#if __has_attribute(musttail)
#define GENG_MUSTTAIL __attribute__((musttail))
#endif
#endif
#ifdef GENG_MUSTTAIL
#define GENG_TR(b)
#else
#define GENG_TR(b) b,
#endif

/* A top-level value's static slot of a pointer shape: in a section of its
 * own, which a minor collection forwards precisely and leaves out of the
 * statics it scans for words that pin (geng.c, D767). On Windows a linker
 * joins the sections named alike before a `$` in the order of what follows
 * it, which puts these between geng.c's two marks. */
#ifdef _WIN32
#define GENG_CAF __attribute__((section("geng_cafs$m"), used))
#else
#define GENG_CAF __attribute__((section("geng_cafs"), used))
#endif

/* `{}`: one value, so its contents are never read. */
typedef uint8_t geng_unit;

/* A code pointer, cast to its exact type at every call: every function's C
 * signature is a function of its shapes (`Geng.C.Low`'s calling convention). */
typedef void (*geng_code)(void);

/* What a closure takes: its arity, and for each number of arguments short of
 * it, the function that makes a partial application holding them. Only the
 * function knows the shapes of the arguments it has not been given yet, so it
 * is the one to say how they are stored (§NA19). */
typedef struct geng_info {
    int32_t arity;
    const geng_code *paps;
} geng_info;

/* Every closure starts with this; a closure that captures is a struct of its
 * own whose captures follow. */
typedef struct geng_closure {
    geng_code code;
    const geng_info *info;
} geng_closure;

/* MEMORY. Every allocation goes through one of these two (DESIGN.md 4.3c,
 * D488): the second for an object that holds no pointer.
 *
 * Every allocation is handed the object's header word (D555, D559;
 * m3-memory.md §MM11), which says what a copying collector needs: how big
 * the object is and which of its words are pointers. Boehm's objects do not
 * store it, which cost 10-60% natively (D560); the nursery does, for its
 * own. Its low three bits are its kind:
 *
 *   WORDS   a struct: bits 3-15 its size in words, and bit 16 + i set when
 *           its word i is a pointer. The emitted C builds one from `offsetof`.
 *   RAW     no pointer: bits 3-63 its size in bytes.
 *   ARRAY   a `geng_array`, whose own header says its size and whether its
 *           items are pointers or slots.
 *   BYTES   a `geng_bytes`, bits 3-63 its size in bytes with any bytes it
 *           holds inline: `data`, `buffer` and `block` are its pointers, and
 *           `data` may point into it, into another's block or at a literal.
 *   LAYOUT  a struct too large for WORDS' map, or one holding a slot: the
 *           rest of the word is the address of a static table, its size in
 *           bytes, the number of its pointers and their offsets, an offset
 *           with its low bit set being a `geng_slot`'s, a pointer when its
 *           shape is `GENG_P` (D565). An offset with bit 2 set is a pointer
 *           into the object the field before it points at, which a
 *           collection takes again from that object once it is forwarded:
 *           the transient's items (D1014).
 *   ANY     a row's whose words no header describes, any of which may be a
 *           pointer: bits 3-63 its size in bytes. Allocated old and scanned
 *           whole at every minor collection; nothing in the tree hands one in
 *           since D565 (m3-memory.md §MM14), and an `ANY` object and a young
 *           one that point at each other are never freed (§MM13).
 *
 * The nursery (D561, m3-memory.md §MM12) stores it before each object it
 * holds and reads it to copy one; `geng-c-gc`'s build also allocates Boehm's
 * objects by it, so that Boehm sees only the pointers it names. Two more kinds
 * are the nursery's own and are never handed in:
 *
 *   FILLER     space no object holds: bits 3-63 its size in bytes, past the
 *              header word.
 *   FORWARDED  an object copied out during a minor collection: the rest of
 *              the word is the copy's address, and the object's first word
 *              its size, so that the space stays walkable. */
typedef uint64_t geng_header;

#define GENG_KIND_WORDS 0
#define GENG_KIND_RAW 1
#define GENG_KIND_ARRAY 2
#define GENG_KIND_BYTES 3
#define GENG_KIND_LAYOUT 4
#define GENG_KIND_ANY 5
#define GENG_KIND_FILLER 6
#define GENG_KIND_FORWARDED 7
#define GENG_HEADER_KIND(h) ((int) ((h) & 7))

/* WORDS' map covers 48 words; the emitted C gives a struct of more members
 * than fit a table instead. */
#define GENG_HEADER_MAP 48
#define GENG_HEADER_WORDS(T) ((geng_header) ((sizeof(T) + 7) / 8) << 3)
#define GENG_HEADER_POINTER(T, member) ((geng_header) 1 << (16 + offsetof(T, member) / 8))
#define GENG_HEADER_RAW(bytes) (((geng_header) (bytes) << 3) | GENG_KIND_RAW)
#define GENG_HEADER_ARRAY ((geng_header) GENG_KIND_ARRAY)
#define GENG_HEADER_BYTES(bytes) (((geng_header) (bytes) << 3) | GENG_KIND_BYTES)
#define GENG_HEADER_LAYOUT(table) ((geng_header) (uintptr_t) (table) | GENG_KIND_LAYOUT)
#define GENG_HEADER_ANY(bytes) (((geng_header) (bytes) << 3) | GENG_KIND_ANY)

/* A LAYOUT table's entry for a slot member (D565). */
#define GENG_LAYOUT_SLOT(T, member) (offsetof(T, member) | 1)
/* And for a pointer into what the member before it points at, its items
 * (D1014): it must follow that member's entry. */
#define GENG_LAYOUT_INTERIOR(T, member) (offsetof(T, member) | 4)

/* THE NURSERY (D561, m3-memory.md §MM12). An allocation is a pointer bump
 * into the current chunk of the nursery, the header word stored before the
 * object, inline here; `geng_alloc_slow` takes the next chunk, collects the
 * nursery when its budget is spent, and allocates in Boehm, the old
 * generation, what is too large for a chunk or is `ANY`. A minor collection
 * copies what survives into Boehm, except what a stack, a static or an `ANY`
 * object points at, which stays where it is (geng.c).
 *
 * Geng's values are written only while they are built, but for a write
 * through an `Array` transient, whose buffer may be old; the scheduler's
 * objects and a row's are written for as long as they live (D565). Each such
 * write is followed by `geng_write_barrier`, or `geng_write_barrier_slot` for
 * a `geng_slot`, which remembers the place when it put a young pointer in an
 * old object (§MM7, §MM14).
 *
 * Built with -DGENG_NO_NURSERY, every allocation is Boehm's, as before D561;
 * `bench/memory` builds its variants that way. */
#ifdef GENG_NO_NURSERY
void *geng_alloc(size_t bytes, geng_header header);
void *geng_alloc_atomic(size_t bytes, geng_header header);
static inline int geng_young(const void *p) { (void) p; return 0; }
static inline void geng_write_barrier(void *object, void *slot, void *value) {
    (void) object, (void) slot, (void) value;
}
#define geng_write_barrier_slot(object, slot) ((void) (object), (void) (slot))
#else
extern char *geng_nursery_next;
extern char *geng_nursery_limit;
extern uintptr_t geng_nursery_base;
extern uintptr_t geng_nursery_span;
/* The minor collections so far, wrapping: what an array transient's handle
 * keeps to know whether one has seen it (D903). */
extern uint16_t geng_nursery_epoch;
void *geng_alloc_slow(size_t bytes, geng_header header, int atomic);
void geng_remember(void *object, void *slot);
void geng_remember_object(void *object, geng_header header);

/* What an object takes in the nursery past its header: at least a word, so
 * that a forwarded one has room for its size. */
#define GENG_BODY(bytes) (((bytes) < 8 ? (size_t) 8 : ((size_t) (bytes) + 7)) & ~(size_t) 7)

#ifdef GENG_GC_STRESS
extern unsigned long geng_stress_countdown;
#define GENG_STRESS_DUE() (--geng_stress_countdown == 0)
#else
#define GENG_STRESS_DUE() 0
#endif

#define GENG_ALLOC_INLINE(bytes, header, atomic)                                                              \
    do {                                                                                                      \
        size_t take = GENG_BODY(bytes) + 8;                                                                   \
        char *it = geng_nursery_next;                                                                         \
        if (__builtin_expect(GENG_HEADER_KIND(header) != GENG_KIND_ANY && !GENG_STRESS_DUE() &&               \
                                 take <= (size_t) (geng_nursery_limit - it),                                  \
                             1)) {                                                                            \
            geng_nursery_next = it + take;                                                                    \
            *(geng_header *) it = (header);                                                                   \
            return it + 8;                                                                                    \
        }                                                                                                     \
        return geng_alloc_slow((bytes), (header), (atomic));                                                  \
    } while (0)

static inline void *geng_alloc(size_t bytes, geng_header header) { GENG_ALLOC_INLINE(bytes, header, 0); }
static inline void *geng_alloc_atomic(size_t bytes, geng_header header) { GENG_ALLOC_INLINE(bytes, header, 1); }

static inline int geng_young(const void *p) { return (uintptr_t) p - geng_nursery_base < geng_nursery_span; }

/* After `*slot = value`, where `slot` is in `object`. */
static inline void geng_write_barrier(void *object, void *slot, void *value) {
    if (geng_young(value) && !geng_young(object)) geng_remember(object, slot);
}

/* After a `geng_slot` in `object` is written: remembered with its low bit
 * set, so that a collection reads it as a pointer only while its shape says
 * one, since the place may hold another shape by then. A macro, as `geng_slot`
 * is declared below. */
#define geng_write_barrier_slot(object, slot)                                                                 \
    do {                                                                                                      \
        if ((slot)->shape == GENG_P && geng_young((slot)->v.p) && !geng_young(object))                       \
            geng_remember((object), (char *) (slot) + 1);                                                     \
    } while (0)
#endif

/* An object allocated in Boehm, the old generation, whatever its size: for
 * the runtime's objects that a static or a C local holds while the program
 * allocates past a minor collection. One in the nursery would be pinned for
 * all that time, and every object promoted with a pointer to it remembered
 * and scanned again at each collection until it moved (m3-sweep.md §SW13). */
void *geng_alloc_old(size_t bytes, geng_header header);

/* The last owner `geng_prim_dict_owner` numbered: one count for the whole
 * program, however many parts its C is compiled in (m4-self-host.md §SH88). */
extern uint64_t geng_owners;

/* A crash: the message, and exit 1 (P8). */
GENG_NORETURN void geng_crash(const char *message);
GENG_NORETURN void geng_crash_todo(const char *where, void *message);

/* What a platform package runs when the program is ended at once, by
 * `geng_sys_die`, where no `atexit` handler runs: `os`'s terminal restore
 * (geng-lang m4-terminal.md §TU13, Dgmk116). NULL until one is set. It must
 * be async-signal-safe, since the stack's fault handler is one of its
 * callers. A crash or a return through `exit` runs `atexit`'s instead. */
extern void (*geng_dying)(void);

/* `job(arg)`, run so that a crash in it comes back here instead of ending the
 * program, for a test runner's row (m3-closeout.md D764): `NULL` when the job
 * returned, or the crash's message as a `String`. A crash is a `Debug.todo`,
 * an incomplete match, a boundary crash, out of memory, or in an executable
 * the stack exhausted; one inside the runtime's slow path, where a collection
 * may be half done, still ends the program, and in an executable so does
 * reaching the slow path with less than 256 KB of the stack left (D618's
 * reserve), so that a runaway recursion is caught before it can fault inside
 * a collection. In a library the stack exhausted ends the call, as before. */
void *geng_catch(void (*job)(void *arg), void *arg);

/* STRINGS AND BYTES (D8, §NA22). One struct for both: a length and a pointer
 * to the bytes, which for a `String` are UTF-8. So `str_to_utf8` and
 * `str_from_utf8` are the identity, as on the BEAM, and a slice is a view
 * into the same bytes -- O(1), and kept alive by the interior pointer Boehm
 * sees (D488). A literal is a static object the program emits. The bytes a
 * `String` points at are never written; a bytes transient's are, in place, as
 * JavaScript's `DataView` is. */
/* A growable buffer's bytes are `capacity` long and follow it; the bytes
 * written are those from `front` up to `used`, with room on both sides of
 * them (D607, m3-sweep.md §SW16). */
typedef struct geng_buffer {
    int32_t front;
    int32_t used;
    int32_t capacity;
    /* 1 when an `_u` or `_uu` append made the buffer, an accumulator's and
     * the only kind given back (geng-lang Dnene19); 0 for every other. */
    int32_t pad;
} geng_buffer;

typedef struct geng_bytes {
    int32_t length;
    int32_t pad;
    /* `data`, `buffer` and `block` are words 1-3, which a BYTES header says. */
    uint8_t *data;
    /* The growable buffer the bytes are in, or NULL for a literal or a view
     * that may not extend: `str_append` writes into the space past a
     * string's end, or before its start, when nothing else has, as the BEAM
     * appends to a binary (§NA24), so a run of appends to one accumulator is
     * amortized O(1) from either end (D607). */
    geng_buffer *buffer;
    /* For a view, the start of the block its bytes are in, or NULL where
     * `data` is in this struct, in `buffer` or in a literal. `data` may be
     * anywhere in that block, and with interior pointers off (D521) a pointer
     * in the heap more than 4 KB into an object does not keep it. The nursery
     * moves `data` with whichever of the three it is in (D561), so it is in
     * one of them or outside the nursery, and every struct sets all three. */
    void *block;
} geng_bytes;

/* The 128 strings of one ASCII character, each a literal of the runtime's
 * that every slice of one returns (D779, geng.c). */
extern geng_bytes geng_one_ascii[128];

static inline int geng_string_equal(void *a, void *b) {
    geng_bytes *x = (geng_bytes *) a;
    geng_bytes *y = (geng_bytes *) b;
    return x->length == y->length && (x->length == 0 || __builtin_memcmp(x->data, y->data, (size_t) x->length) == 0);
}

/* ARRAYS (R2, C7, §NA22; a slice since D703, m3-pushlast.md §PL13). The
 * header: the length, the size of an element, whether elements are pointers,
 * the form, and where the items are. `pointers` is 2 for the runtime's arrays
 * of `geng_slot` (D565), which no Geng value is. The element's size is in the
 * header because `arr_slice`, `arr_append` and `arr_remove` do not change with
 * the element's shape and so are not named by it (D505); `pointers` is what
 * an atomic block is allocated by.
 *
 * An `Array` is a Go slice with D607's high-water mark. Every array
 * `geng_array_alloc` makes is EXACT, its items inline after the header; a
 * literal, `map`, `set` and a transient's `toArray` make one, and a
 * transient's buffer is one, with `length` its capacity and, for pointers,
 * zeroed past what it holds, since the nursery's memory is not (D561). An
 * append or a slice answers a VIEW, `length` items of a block's from `data`.
 * A BUFFER is the block an append grows, never a Geng value: its `length` is
 * its capacity, and its written items run from `front` up to `used`. An
 * append writes in place past a view that ends at `used`, or before one that
 * starts at `front`, so the first append from a version claims the room and
 * every version made before still reads only its own items. */
typedef struct geng_array {
    int32_t length;
    uint16_t size;
    uint8_t pointers;
    uint8_t form;
    /* Where the items are: inline for an exact array or a buffer, in the
     * block for a view. Word 1. */
    char *data;
} geng_array;

#define GENG_ARRAY_EXACT 0
#define GENG_ARRAY_VIEW 1
#define GENG_ARRAY_BUFFER 2
/* A buffer an `_u` or `_uu` append made (geng-lang Dnene19,
 * m4-memory-proofs.md §MP19): an accumulator's, and the only kind given back.
 * Everywhere else it is a buffer like any other, so a buffer is tested with
 * GENG_IS_BUFFER. */
#define GENG_ARRAY_BUFFER_OWN 3
#define GENG_IS_BUFFER(f) ((f) >= GENG_ARRAY_BUFFER)

typedef struct geng_array_view {
    geng_array a;
    /* The exact array or buffer `data` points into. Word 2. */
    geng_array *block;
} geng_array_view;

typedef struct geng_array_buffer {
    geng_array a;
    int32_t front;
    int32_t used;
} geng_array_buffer;

#define GENG_ITEMS(a) (((geng_array *) (a))->data)
#define GENG_INLINE_ITEMS(a) ((char *) (a) + sizeof(geng_array))
#define GENG_BUFFER_ITEMS(b) ((char *) (b) + sizeof(geng_array_buffer))

/* Where an old array with no items' bytes, or an empty bytes view, points:
 * not its own end. With Boehm's end byte off (D521) that is the next
 * object's start, which a pointer there keeps, and a run of empty arrays
 * promoted side by side kept a chain of whatever followed (geng-lang
 * Dnene150, m3-remset.md §RS17, F1 of §RS16). `forward` points a copy here;
 * one allocated old has a word of its own past its end instead (`old_alloc`),
 * and a young one's end is the nursery's, which Boehm does not read as its
 * own. Nothing is read or written here. */
extern char geng_no_items[];
#define GENG_EXACT_ITEMS(a, bytes) ((bytes) > 0 ? GENG_INLINE_ITEMS(a) : geng_no_items)

/* An array whose items are zero, as Boehm's memory is and the nursery's is
 * not (D561), for a caller that fills them one at a time and may allocate
 * between; and one whose items are left as they are, for the primitives
 * that write all of them before anything else is allocated. A caller that
 * allocates between stores follows each pointer store with
 * `geng_write_barrier`: an array too large for a nursery chunk is allocated
 * old and remembered for the next minor collection only, so one in the
 * middle of the fill leaves the later stores unremembered
 * (review-2026-11-21 N1). */
void *geng_array_alloc(int32_t length, size_t size, int atomic);
void *geng_array_alloc_unset(int32_t length, size_t size, int atomic);

/* An array of `length` slots, each zero, which is no pointer (D565). */
void *geng_slots_alloc(int32_t length);

/* A transient's buffer handed on as an array of its live elements: its length
 * made `length`, and in the nursery the space it no longer holds a filler. */
void geng_array_shrink(geng_array *array, int32_t length);

static inline int32_t geng_array_length(void *array) { return ((geng_array *) array)->length; }
static inline void *geng_array_items(void *array) { return GENG_ITEMS(array); }

/* VALUES A ROW READS AND MAKES (geng-lang Dnene147). These, and the makers
 * and readers `geng_rows.h` has for records and custom types (Dnene146), are
 * what a package's C is promised; the structs above may change.
 *
 * A `String` and a `Bytes` are read alike: `geng_bytes_length` bytes from
 * `geng_bytes_data`, which are not NUL-terminated and may hold a NUL. A
 * `String`'s are valid UTF-8. A row may not write them, nor keep the pointer
 * past its return: the collector moves values. Within the row, a value it
 * holds in a variable is pinned where it is; a pointer into one is safe
 * across making another only while the value itself is used after it.
 *
 * Each maker copies, and answers NULL for more than 2^31 - 1 bytes, which no
 * Geng value holds; `geng_string_from_utf8` also for bytes that are not strict
 * UTF-8, as `Bytes.toString` does. `geng_string_from_utf8_trusted` does not
 * check: a row that answers a `String` it made of invalid UTF-8 breaks every
 * string function that reads it. */
static inline int32_t geng_bytes_length(void *b) { return ((geng_bytes *) b)->length; }
static inline const uint8_t *geng_bytes_data(void *b) { return ((geng_bytes *) b)->data; }

static inline void *geng_bytes_from(const void *data, size_t length) {
    if (length > INT32_MAX) return NULL;
    geng_bytes *b = (geng_bytes *) geng_alloc_atomic(sizeof *b + length, GENG_HEADER_BYTES(sizeof *b + length));
    b->length = (int32_t) length;
    /* A string's count of characters, 0 being not yet counted. */
    b->pad = 0;
    b->data = (uint8_t *) (b + 1);
    b->buffer = NULL;
    b->block = NULL;
    if (length > 0) __builtin_memcpy(b->data, data, length);
    return b;
}

/* Strict UTF-8, as `TextDecoder`'s `fatal` mode: no overlong form, no
 * surrogate, nothing past U+10FFFF, no truncated sequence (D209). */
static inline int geng_utf8_valid(const uint8_t *p, int32_t n) {
    for (int32_t k = 0; k < n;) {
        uint32_t c = p[k];
        int32_t len;
        uint32_t min;
        if (c < 0x80) { k++; continue; }
        else if (c >= 0xC2 && c <= 0xDF) { len = 2; min = 0x80; c &= 0x1F; }
        else if (c >= 0xE0 && c <= 0xEF) { len = 3; min = 0x800; c &= 0x0F; }
        else if (c >= 0xF0 && c <= 0xF4) { len = 4; min = 0x10000; c &= 0x07; }
        else return 0;
        if (k + len > n) return 0;
        for (int32_t j = 1; j < len; j++) {
            if ((p[k + j] & 0xC0) != 0x80) return 0;
            c = (c << 6) | (p[k + j] & 0x3F);
        }
        if (c < min || c > 0x10FFFF || (c >= 0xD800 && c <= 0xDFFF)) return 0;
        k += len;
    }
    return 1;
}

static inline void *geng_string_from_utf8_trusted(const void *data, size_t length) { return geng_bytes_from(data, length); }

static inline void *geng_string_from_utf8(const void *data, size_t length) {
    if (length > INT32_MAX || !geng_utf8_valid((const uint8_t *) data, (int32_t) length)) return NULL;
    return geng_bytes_from(data, length);
}

/* An `Array` is read as `geng_array_length` items from `geng_array_items`,
 * each the size of its element's C type: `int32_t` for an `Int`, `double` for
 * a `Float`, `void *` for a `String`, a record or any other pointer, as the
 * row's prototype has them.
 *
 * `geng_array_of_pointers` makes an array of `length` pointers, each NULL
 * until set; `geng_array_set_pointer` sets one, and is the only way to,
 * since an array whose items are written after other values are made needs
 * the collector told (the write barrier). Every item must be set before the
 * array is answered. `geng_array_of(length, size)` makes one of scalars of
 * `size` bytes each, zero, which a row writes through `geng_array_items`.
 * Each answers NULL for a negative length. */
static inline void *geng_array_of_pointers(int32_t length) {
    if (length < 0) return NULL;
    return geng_array_alloc(length, sizeof(void *), 0);
}

static inline void geng_array_set_pointer(void *array, int32_t i, void *value) {
    void **items = (void **) GENG_ITEMS(array);
    items[i] = value;
    geng_write_barrier(array, &items[i], value);
}

static inline void *geng_array_of(int32_t length, size_t size) {
    if (length < 0) return NULL;
    return geng_array_alloc(length, size, 1);
}

/* C7's transient, JavaScript's `_ArrayPrim_Transient`: one handle on a
 * buffer, for as long as the builder lives (geng-lang m4-own.md D976). The
 * ownership checker refuses a program that uses a builder after giving it up
 * (D963), so a write stores into the buffer and answers the same handle, with
 * no record of what it replaced. An `OWNER` handle writes its buffer; a
 * `FROZEN` one's buffer is written by nothing any more (an `Array`'s, or one
 * `toArray` handed out), and its first write copies it into a buffer of its
 * own, which it then owns.
 *
 * `epoch` is the nursery's when the handle's buffer was last made or copied.
 * A buffer of pointers a collection has seen, under 1 MiB, is copied young at
 * its next write, once a collection (D975, D903's rule): the barrier
 * remembers every young pointer written into an old object and does not
 * merge them, and a screen of rows written in place would otherwise be
 * remembered a slot a write (m4-unique.md §UQ5, m4-own.md §OW34.3).
 *
 * `state`'s low bit says `OWNER` or `FROZEN`, and an owner's other fifteen
 * bits are §N7.1's thread, the one that may write in place, by its number
 * (D1014): a write from another takes the copy path. On one thread the number
 * is always `GENG_TR_THREAD`'s, so the test always passes, and a thread that
 * has no number of its own would be 0, which no owner holds, and always
 * copy.
 *
 * `items` is `link`'s items, where a read or a set finds them in one load
 * rather than two (m4-puritty.md §VA34, D1014). It is written wherever
 * `link` is, and the nursery's collector takes it again when it moves the
 * buffer: the handle is a `LAYOUT` whose table marks it interior to `link`,
 * and an old handle given a young buffer is remembered whole, not by its
 * slot. */
#define GENG_TR_OWNER 0
#define GENG_TR_FROZEN 1
/* The running thread's number; one global, as the scheduler is one thread
 * (m3-inplace.md §IP7), until §N7.1 makes it each thread's. */
#define GENG_TR_THREAD 1
#define GENG_TR_MINE (GENG_TR_THREAD << 1 | GENG_TR_OWNER)
typedef struct geng_transient {
    int32_t live;
    uint16_t state;
    uint16_t epoch;
    /* the ownership test last passed, and the buffer's length then (D1000) */
    uint32_t key;
    int32_t room;
    void *link;
    char *items;
} geng_transient;

/* A handle's body is 32 bytes, which a promoted copy (stored without its
 * header) keeps in Boehm's 32-byte class, two to a cache line. 8 bytes more,
 * read by nothing, cost puritty's probe 6-15% of a scroll's cycles
 * (m4-puritty.md §VA34.2): a field added here has to answer for that. */
GENG_STATIC_ASSERT(sizeof(geng_transient) == 32, "geng_transient grew past 32 bytes (m4-puritty.md §VA34.2)");

extern const uint32_t geng_transient_layout[];

/* TASKS (§E18, D495, D507; docs/m3-native.md §NA24).
 *
 * A task's value is a slot: a 64-bit union and the shape it holds, which the
 * primitive that made it knows (D505), so the scheduler moves values of every
 * shape without knowing any. It calls a Geng closure only through an adapter
 * the program generates for the shapes at the call site, from its own
 * `geng_apply_` helpers: an adapter takes the closure and its arguments as
 * slots and answers a slot. */
typedef enum { GENG_I1, GENG_I2, GENG_I4, GENG_I8, GENG_F4, GENG_F8, GENG_U, GENG_P } geng_shape;

typedef struct geng_slot {
    union {
        int64_t i;
        double f8;
        float f4;
        void *p;
    } v;
    int32_t shape;
} geng_slot;

#ifdef __cplusplus
/* C++ has no compound literal with a nested designator: the same slots, made
 * by functions of the macros' names. */
#define GENG_SLOT_FN(S, field, T)                                                                             \
    static inline geng_slot geng_slot_##S(T x) {                                                              \
        geng_slot s;                                                                                          \
        s.v.i = 0;                                                                                            \
        s.v.field = x;                                                                                        \
        s.shape = GENG_##S;                                                                                   \
        return s;                                                                                             \
    }
GENG_SLOT_FN(I1, i, int64_t)
GENG_SLOT_FN(I2, i, int64_t)
GENG_SLOT_FN(I4, i, int64_t)
GENG_SLOT_FN(I8, i, int64_t)
GENG_SLOT_FN(F4, f4, float)
GENG_SLOT_FN(F8, f8, double)
GENG_SLOT_FN(U, i, int64_t)
GENG_SLOT_FN(P, p, void *)
#undef GENG_SLOT_FN
#else
#define GENG_SLOT(S, field, x) ((geng_slot) {.v.field = (x), .shape = GENG_##S})
#define geng_slot_I1(x) GENG_SLOT(I1, i, (int64_t) (x))
#define geng_slot_I2(x) GENG_SLOT(I2, i, (int64_t) (x))
#define geng_slot_I4(x) GENG_SLOT(I4, i, (int64_t) (x))
#define geng_slot_I8(x) GENG_SLOT(I8, i, (int64_t) (x))
#define geng_slot_F4(x) GENG_SLOT(F4, f4, (x))
#define geng_slot_F8(x) GENG_SLOT(F8, f8, (x))
#define geng_slot_U(x) GENG_SLOT(U, i, (int64_t) (x))
#define geng_slot_P(x) GENG_SLOT(P, p, (x))
#endif
#define geng_get_I1(s) ((int8_t) (s).v.i)
#define geng_get_I2(s) ((int16_t) (s).v.i)
#define geng_get_I4(s) ((int32_t) (s).v.i)
#define geng_get_I8(s) ((int64_t) (s).v.i)
#define geng_get_F4(s) ((s).v.f4)
#define geng_get_F8(s) ((s).v.f8)
#define geng_get_U(s) ((geng_unit) 0)
#define geng_get_P(s) ((s).v.p)

/* HANDLES (D515, D516). A `c` row whose declared type has a type variable is
 * handed a slot there, and answers one, so one row is one C function at every
 * type it is used at. A `Handle` that holds a Geng value -- what
 * `Outbound.out` makes and `Inbound.check` reads -- is a slot in the heap:
 * `geng_handle_box` makes one, as a row that hands a value out as a `Handle`
 * does, and the program opens one at the shape its type asks for, a boundary
 * crash naming the place when it holds another. A `Handle` a row made of
 * something else is the row's own, and is never opened. It may be a pointer
 * `malloc` made: the collectors copy and free only what they allocated, and
 * leave any other pointer as it is. Nothing runs when Geng drops one, so a
 * resource a row owns is closed by a row Geng calls, or leaked (geng-lang
 * Dnene147: `help/native.md` has the pattern). */
void *geng_handle_box(geng_slot value);

/* `Bool`'s tags, which `core`'s declaration fixes and the program defines, for
 * a row answering one: `geng_slot_I4(geng_true)`. */
extern const int32_t geng_true;
extern const int32_t geng_false;
geng_slot geng_handle_open_I1(void *place, void *handle);
geng_slot geng_handle_open_I2(void *place, void *handle);
geng_slot geng_handle_open_I4(void *place, void *handle);
geng_slot geng_handle_open_I8(void *place, void *handle);
geng_slot geng_handle_open_F4(void *place, void *handle);
geng_slot geng_handle_open_F8(void *place, void *handle);
geng_slot geng_handle_open_U(void *place, void *handle);
geng_slot geng_handle_open_P(void *place, void *handle);

typedef geng_slot (*geng_adapter_fn)(void *closure, geng_slot *args);

/* An adapter is passed as data, a pointer to one of these, since a function
 * pointer is not a `void *` in C. */
typedef struct geng_adapter {
    geng_adapter_fn call;
} geng_adapter;

typedef struct geng_task geng_task;
typedef struct geng_process geng_process;
typedef struct geng_wait geng_wait;

/* A wait: a process parked on a binding node, answered once. What cancels it
 * is its own, and may leave a task the canceller has to wait for. */
typedef struct geng_cancel {
    geng_task *(*fn)(void *env);
    void *env;
} geng_cancel;

typedef geng_cancel (*geng_run_fn)(void *env, geng_wait *wait);

geng_task *geng_task_succeed(geng_slot value);
geng_task *geng_task_fail(geng_slot error);
geng_task *geng_task_binding(geng_run_fn run, void *env);
geng_task *geng_task_and_then(void *closure, geng_adapter *adapter, geng_task *task);
geng_task *geng_task_on_error(void *closure, geng_adapter *adapter, geng_task *task);
geng_task *geng_task_map(void *closure, geng_adapter *adapter, geng_task *task);
geng_task *geng_task_map2(void *closure, geng_adapter *adapter, geng_task *a, geng_task *b);
geng_task *geng_task_bracket(geng_task *acquire, void *release, geng_adapter *release_adapter, void *use,
                             geng_adapter *use_adapter);
geng_task *geng_task_concurrent(void *tasks, geng_shape shape);
geng_task *geng_task_race(geng_task *first, void *rest);
geng_task *geng_task_spawn(geng_task *task);
geng_task *geng_task_kill(geng_process *process);
geng_task *geng_task_context(void);
geng_task *geng_task_with_context(void *context, geng_task *task);
geng_task *geng_source_new(geng_shape shape);
geng_task *geng_source_next(void *source);
geng_task *geng_source_close(void *source);

/* What a binding's run is handed: answering the wait, once. A second answer,
 * or one after the wait was cancelled, is dropped (D286, D447). */
void geng_answer(geng_wait *wait, geng_task *task);

/* A row's two answers (D193's `succeed` and `fail`, in C). A row is called
 * with its arguments and then the wait, and returns what cancels it, or
 * `(geng_cancel) {0}` for nothing. */
void geng_succeed(geng_wait *wait, geng_slot value);
void geng_fail(geng_wait *wait, geng_slot error);

/* `geng_succeed` for a row whose answer took something that cannot be taken
 * again, as a read takes bytes from the kernel (D1045, `m3-os.md` §OS27).
 * When two branches of a race answer in one drain, the one that steps first
 * wins and the other is killed with its answer unread; that answer is then
 * handed to `give_back(env, value)`, which keeps it for whoever asks next.
 * `env` is a Geng object or NULL. `give_back` runs on the program's thread,
 * inside the kill, and may allocate. */
void geng_succeed_giving_back(geng_wait *wait, geng_slot value, void (*give_back)(void *env, geng_slot value), void *env);

/* A Geng function a row is handed, called: each function parameter of a `c`
 * row is followed by the adapter for the shapes its use calls it at (D757),
 * every argument at once and the answer a slot, so a builder answering the
 * user's `msg` answers a `Float` as a `Float`. */
GENG_NORETURN void geng_crash(const char *message);

static inline geng_slot geng_call(void *f, void *adapter, geng_slot *args) {
    return ((geng_adapter *) adapter)->call(f, args);
}

/* A source, for a row that emits into one (ffi.md F4): whether it took it. A
 * value of another shape than the source's type gives its element is a crash
 * naming both, at the emit, as JavaScript's wrapper throws there and the BEAM
 * crashes the emitting implementation (m3-closeout.md §CL16). */
int geng_source_emit(void *source, geng_slot value);
/* D1100 · Geng's own emit: `Source.emit` drops what a closed source will not
 * take, and `Source.deliver` answers `yes` or `no`, `Bool`'s tags, which the
 * program defines and hands in. */
geng_task *geng_source_emit_task(void *source, geng_slot value);
geng_task *geng_source_deliver(void *source, geng_slot value, geng_slot yes, geng_slot no);

/* That crash, the runtime's. */
GENG_NORETURN void geng_crash_emitted(int32_t held, int32_t asked);

/* F4's other half: a row closes the source it was handed, as `Source.close`
 * does, and a reader parked on it is answered `Nothing`. Closing twice is not
 * an error (m3-closeout.md §CL11). */
void geng_source_shut(void *source);

/* A timer on the runtime's heap (D495): `fire` runs when `delay` ms have
 * passed, from the scheduler's loop; `geng_timer_cancel` stops one. */
typedef struct geng_timer geng_timer;
geng_timer *geng_timer_start(double delay, void (*fire)(void *env), void *env);
void geng_timer_cancel(geng_timer *timer);

/* A wait on a descriptor, beside the timers (D527): `ready` runs once from
 * the scheduler's loop, with poll(2)'s `revents`, when `fd` is ready for
 * `events` (`POLLIN`, `POLLOUT`) or has hung up or failed; `geng_io_cancel`
 * stops one that has not run. A row makes its descriptor non-blocking and
 * waits here on `EAGAIN`. While any wait is registered the program has not
 * stalled, except a quiet one: `geng_io_quiet` makes a wait one the stall
 * rule does not count, or counts it again, for a wait nothing in the program
 * is waiting on yet, as `Os.Process`'s on a child's exit (D774). */
typedef struct geng_io geng_io;
geng_io *geng_io_wait(int fd, short events, void (*ready)(void *env, short revents), void *env);
void geng_io_cancel(geng_io *io);
void geng_io_quiet(geng_io *io, int quiet);

/* A post (D897, m4-puritty.md §VA6): how a thread that is not the program's
 * hands something to the scheduler's loop. Every Geng value, every wait and
 * everything `geng_alloc` makes may move or die while the program allocates,
 * and only the program's thread may touch one, so a thread holds none of
 * them. It holds a post, which neither moves nor dies while it is held.
 *
 * The program's thread opens one, with what to run on that thread for each
 * message (`ready`), what frees a message `ready` will not see (`drop`, or
 * NULL), and the environment both are handed, which may be any Geng object.
 * Any thread may then send it messages: each a pointer the sender owns, and
 * once `geng_post_send` answers 1, the runtime's, handed to exactly one of
 * `ready` or `drop`, on the program's thread, in the order sent. A post that
 * is closed takes nothing: the send answers 0 and the message is the
 * sender's still. A post costs no thread and no descriptor of its own: one
 * eventfd wakes the loop for all of them.
 *
 * A post is held twice. The program's thread lets go with
 * `geng_post_close`, after which no `ready` runs and what is queued is
 * dropped; the senders let go with `geng_post_done`, once, after their last
 * send, after which no sender may touch it. A post is freed when both have
 * let go. A post its senders still hold, and that is not closed, is a wait:
 * the program is not stalled while one is (D263). One whose senders are done
 * without answering is not, so a thread that ends without sending what it
 * owed is reported as the stall it causes, not a hang.
 *
 * `geng_post_open` answers NULL when no eventfd can be made (`EMFILE`,
 * `ENFILE`, `ENOMEM`), with errno set; `geng_post_send` answers 0 too when it
 * cannot allocate. A row answers its wait from another thread so:
 *
 *     geng_post *post = geng_post_open(answered, free, wait);
 *     ...start the thread with `post`; it sends one malloc'd answer, then
 *        calls geng_post_done...
 *     return (geng_cancel) {cancel, post};    // cancel closes the post
 *
 * where `answered` builds the Geng value from the message, frees it, closes
 * the post and calls `geng_succeed(env, ...)`. */
typedef struct geng_post geng_post;
geng_post *geng_post_open(void (*ready)(void *env, void *message), void (*drop)(void *message), void *env);
int geng_post_send(geng_post *post, void *message);
void geng_post_done(geng_post *post);
void geng_post_close(geng_post *post);

/* WINDOWS: an overlapped operation (D1075, D1086, geng-lang docs/m4-windows.md
 * §WN17). Declared on every platform and defined only on Windows, as
 * `geng_io_wait` is only on Linux: a row of one platform's compiled for the
 * other fails to link rather than stalling.
 *
 * Windows answers a read or a write on a pipe when it completes, not when the
 * pipe is ready, so a row starts the operation and is called back. It binds a
 * handle opened for overlapped I/O to the loop's completion port once
 * (`geng_overlapped_bind`, which answers 0 with the system's error set when it
 * cannot). For each operation it takes a `geng_overlapped` with a buffer of
 * `size` bytes (`geng_overlapped_new`), and hands its `OVERLAPPED`
 * (`geng_overlapped_os`) and its buffer (`geng_overlapped_buffer`) to
 * `ReadFile` or `WriteFile`. Both are malloc's and never move, so the system
 * and other threads may hold them; `env` is a Geng object, which the runtime
 * keeps for the row.
 *
 * Unless the call failed at once, `done(env, buffer, bytes, error)` then runs
 * exactly once, on the program's thread from the loop, when the system is
 * finished with the operation: `error` is 0, or the system's code, which is
 * `ERROR_OPERATION_ABORTED` for one `CancelIoEx` stopped before it took
 * anything. Both blocks are freed when `done` returns. A call that failed at
 * once, with any error but `ERROR_IO_PENDING`, queues nothing, and the row
 * hands the operation back with `geng_overlapped_drop` instead.
 *
 * `geng_overlapped_post` completes an operation from any thread, for work
 * that is not I/O on a bound handle: a thread's blocking read of a console or
 * an inherited pipe, which cannot be overlapped, or a wait on a process's
 * handle. It may be called once, and never for one the system will complete.
 *
 * While an operation is outstanding the program has not stalled, unless it is
 * quiet (`geng_overlapped_quiet`, D774): a read that lost a race and whose
 * bytes will only be kept, or a child's exit nothing waits for yet. */
typedef struct geng_overlapped geng_overlapped;
typedef void (*geng_overlapped_done)(void *env, uint8_t *buffer, uint32_t bytes, uint32_t error);
int geng_overlapped_bind(void *handle);
geng_overlapped *geng_overlapped_new(size_t size, geng_overlapped_done done, void *env);
void *geng_overlapped_os(geng_overlapped *o);
uint8_t *geng_overlapped_buffer(geng_overlapped *o);
void geng_overlapped_drop(geng_overlapped *o);
void geng_overlapped_quiet(geng_overlapped *o, int quiet);
void geng_overlapped_post(geng_overlapped *o, uint32_t bytes, uint32_t error);

/* Writes every byte to standard output (`which` 1) or error (2), unbuffered,
 * as `Console` writes them, and answers 0 or the system's error (D1090). On
 * Windows a console is handed the bytes as UTF-16, so that it shows UTF-8 as
 * written whatever its code page (geng-lang docs/m4-windows.md §WN20). */
int geng_std_write(int which, const void *data, size_t length);

/* A thread for a row's blocking work (D897): detached, and blocking every
 * signal a process is sent but the faults a thread raises in itself, so that
 * a signal the program listens for is never handed to it (D895, §VA5.4).
 * The collector does not know it, so it must hold no Geng object: what it
 * has for the program goes through a post. Answers 0, or `pthread_create`'s
 * error. */
int geng_thread_start(void *(*run)(void *arg), void *arg);

/* The program's arguments, as `main` was handed them: `geng_argv()[0]` is
 * the program's name. */
int geng_argc(void);
char **geng_argv(void);

/* The monotonic clock and the wall clock, in milliseconds. */
double geng_now_monotonic(void);
int64_t geng_now_wall(void);

/* `Debug.log`: the tag and the value's text, on standard error. */
void geng_debug_log(void *line);

/* The program's `main`: Boehm started, and `entry` run on D489's thread,
 * whose status is the process's. */
int geng_main(int argc, char **argv, int (*entry)(int argc, char **argv));

/* ENTRIES. A program rooted at a value prints it; one rooted at `main` hands
 * the task to the runtime (§NA16 step 6). */
void geng_print_i32(int32_t value);
void geng_print_f64(double value);
void geng_print_string(void *value);
int geng_run_main(int argc, char **argv, void *task);

/* The status `geng_run_main` answers when `main` completes: 0 unless a row set
 * it (the `os` package's `Os.Env.setExitCode`, §NA27). The last one set wins. */
void geng_set_exit_status(int32_t status);

/* End the program now with `status`, from a row (`Os.Env.exitWithCode`,
 * m3-os.md §OS18): what stdio holds is written through, as when `main`
 * completes, and nothing still running is waited for. */
GENG_NORETURN void geng_exit(int32_t status);

#ifdef __cplusplus
}
#endif

#endif
