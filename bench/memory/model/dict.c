/* D525's three arms over one data structure, by hand (docs/m3-memory.md).
 *
 * core's Dict (a red-black tree, Dict.geng's setHelp and balance, node for
 * node) laid out as the C backend lays it out (§NA37: a tag, the key, the
 * value and the colour, then the two children, 32 bytes), under five ways of
 * managing its memory:
 *
 *   persistent  every node new, from Boehm as geng.c configures it: what the
 *               emitted C does today, to hold the model to the program
 *   bump        every node new, from an arena never collected: the ceiling
 *   transient   D518: a node stamped with the loop's owner is written in
 *               place, any other copied once and stamped (Clojure's edit)
 *   rc          reference counts in the tag word, Perceus's reuse of a cell
 *               whose count is one, a freed node on a free list
 *   nursery     a copying nursery of NURSERY bytes in front of Boehm, as
 *               §NA38.2 draws it; minor collections run between two updates,
 *               where the roots are exactly the program's
 *
 * and three programs, which answer what bench/memory's Geng programs answer:
 *
 *   map_sum  20 rounds: 200,000 keys set into an empty Dict, then summed
 *   cache    500,000 keys, then 3,000,000 updates at keys spread over them
 *   undo     1,000,000 edits to up to 100,000 keys, every version kept
 *
 *     dict PROGRAM WAY
 *
 * prints the program's answer and, on stderr, the milliseconds the work took.
 */

#define _GNU_SOURCE
#define GC_THREADS
#include <gc.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>

enum { RED = 0, BLACK = 1 };
enum { NODE = 0, EMPTY_TAG = 1, FORWARDED = 2 };

typedef struct node {
    /* The constructor in the low two bits; the owner (transient) or the
     * count (rc) above them, where the emitted C has 30 bits it never uses. */
    uint32_t tag;
    int32_t key;
    int32_t value;
    int32_t color;
    struct node *left;
    struct node *right;
} node;

static node empty_node = {EMPTY_TAG, 0, 0, 0, NULL, NULL};
#define EMPTY (&empty_node)
#define IS_NODE(n) (((n)->tag & 3) == NODE)

static enum { PERSISTENT, BUMP, TRANSIENT, RC, NURSERY } way;
static unsigned long long allocated;

/* ALLOCATION */

static char *arena_next, *arena_end;
static node *free_list;
static uint32_t owner = 1;

#define NURSERY_BYTES ((size_t) 4 << 20)
static char *nursery, *nursery_next, *nursery_end;

static node *raw(void) {
    allocated += sizeof(node);
    switch (way) {
    case BUMP:
    case NURSERY: {
        char **next = way == BUMP ? &arena_next : &nursery_next;
        char *end = way == BUMP ? arena_end : nursery_end;
        if (*next + sizeof(node) > end) {
            fprintf(stderr, "out of space\n");
            exit(2);
        }
        node *it = (node *) *next;
        *next += sizeof(node);
        return it;
    }
    case RC:
        if (free_list != NULL) {
            node *it = free_list;
            free_list = it->left;
            return it;
        }
        /* Fresh cells from slabs, 32 bytes apart with no header between
         * them, as a size-segregated allocator (mimalloc, Koka's) gives. */
        if (arena_next == arena_end) {
            size_t slab = (size_t) 64 << 20;
            arena_next = mmap(NULL, slab, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
            madvise(arena_next, slab, MADV_HUGEPAGE);
            arena_end = arena_next + slab;
        }
        arena_next += sizeof(node);
        return (node *) (arena_next - sizeof(node));
    default:
        return GC_MALLOC(sizeof(node));
    }
}

/* A node, written into `cell` when the way may reuse it. */
static node *mk(node *cell, int32_t color, int32_t key, int32_t value, node *left, node *right) {
    node *it = cell != NULL ? cell : raw();
    if (way == RC) it->tag = (1u << 2) | NODE;
    else if (way == TRANSIENT) it->tag = (owner << 2) | NODE;
    else it->tag = NODE;
    it->key = key;
    it->value = value;
    it->color = color;
    it->left = left;
    it->right = right;
    return it;
}

/* REFERENCE COUNTS (rc only) */

static inline void rc_dup(node *n) {
    if (IS_NODE(n)) n->tag += 1u << 2;
}

static void rc_drop(node *n) {
    while (IS_NODE(n)) {
        n->tag -= 1u << 2;
        if ((n->tag >> 2) != 0) return;
        node *right = n->right;
        rc_drop(n->left);
        n->left = free_list;
        free_list = n;
        n = right;
    }
}

/* Take apart a node the caller owns one reference to: its fields become the
 * caller's, and the answer is its cell to reuse, or NULL.
 *   rc:        reuse when the count is one; otherwise dup the children and
 *              drop the node.
 *   transient: reuse when the node carries this loop's owner.
 *   otherwise: never. */
static node *open_cell(node *n) {
    switch (way) {
    case RC:
        if ((n->tag >> 2) == 1) return n;
        rc_dup(n->left);
        rc_dup(n->right);
        n->tag -= 1u << 2;
        return NULL;
    case TRANSIENT:
        return (n->tag >> 2) == owner ? n : NULL;
    default:
        return NULL;
    }
}

/* DICT: setHelp, balance and set, as Dict.geng has them */

static node *balance(node *cell, int32_t color, int32_t key, int32_t value, node *left, node *right) {
    if (IS_NODE(right) && right->color == RED) {
        int32_t rK = right->key, rV = right->value;
        node *rLeft = right->left, *rRight = right->right;
        if (IS_NODE(left) && left->color == RED) {
            node *rCell = open_cell(right);
            node *lCell = open_cell(left);
            int32_t lK = left->key, lV = left->value;
            node *lLeft = left->left, *lRight = left->right;
            return mk(cell, RED, key, value, mk(lCell, BLACK, lK, lV, lLeft, lRight), mk(rCell, BLACK, rK, rV, rLeft, rRight));
        }
        node *rCell = open_cell(right);
        return mk(rCell, color, rK, rV, mk(cell, RED, key, value, left, rLeft), rRight);
    }
    if (IS_NODE(left) && left->color == RED && IS_NODE(left->left) && left->left->color == RED) {
        node *ll = left->left;
        node *lCell = open_cell(left);
        node *llCell = open_cell(ll);
        int32_t lK = left->key, lV = left->value;
        node *lRight = left->right;
        node *built = mk(llCell, BLACK, ll->key, ll->value, ll->left, ll->right);
        return mk(lCell, RED, lK, lV, built, mk(cell, BLACK, key, value, lRight, right));
    }
    return mk(cell, color, key, value, left, right);
}

static node *set_help(int32_t key, int32_t value, node *dict) {
    if (!IS_NODE(dict)) return mk(NULL, RED, key, value, EMPTY, EMPTY);
    int32_t nColor = dict->color, nKey = dict->key, nValue = dict->value;
    node *nLeft = dict->left, *nRight = dict->right;
    node *cell = open_cell(dict);
    if (key < nKey) return balance(cell, nColor, nKey, nValue, set_help(key, value, nLeft), nRight);
    if (key > nKey) return balance(cell, nColor, nKey, nValue, nLeft, set_help(key, value, nRight));
    return mk(cell, nColor, nKey, value, nLeft, nRight);
}

static node *set(int32_t key, int32_t value, node *dict) {
    node *it = set_help(key, value, dict);
    if (IS_NODE(it) && it->color == RED) {
        node *cell = open_cell(it);
        node *black = mk(cell, BLACK, it->key, it->value, it->left, it->right);
        return black;
    }
    return it;
}

/* Borrowed: no counts move. */
static int get(node *dict, int32_t key, int32_t *value) {
    while (IS_NODE(dict)) {
        if (key < dict->key) dict = dict->left;
        else if (key > dict->key) dict = dict->right;
        else {
            *value = dict->value;
            return 1;
        }
    }
    return 0;
}

/* THE NURSERY: Cheney's copy of what the roots reach, into Boehm. Nothing
 * old points at anything young, since a node is written only as it is
 * built, so the roots are the program's own and nothing else. */

static node **queue;
static size_t queue_capacity;
static unsigned long long promoted, minors;

static inline int young(node *n) {
    return (char *) n >= nursery && (char *) n < nursery_end;
}

static size_t queue_tail;

static void enqueue(node *n) {
    if (queue_tail == queue_capacity) {
        queue_capacity = queue_capacity ? 2 * queue_capacity : 1 << 16;
        queue = realloc(queue, queue_capacity * sizeof *queue);
    }
    queue[queue_tail++] = n;
}

/* The old copy of a young node, made and queued on the first visit. */
static node *forward(node *n) {
    if (!young(n)) return n;
    if ((n->tag & 3) == FORWARDED) return n->left;
    node *copy = GC_MALLOC(sizeof(node));
    *copy = *n;
    n->tag = FORWARDED;
    n->left = copy;
    promoted += sizeof(node);
    enqueue(copy);
    return copy;
}

static void minor(node ***roots, size_t count) {
    queue_tail = 0;
    for (size_t i = 0; i < count; i++) *roots[i] = forward(*roots[i]);
    for (size_t head = 0; head < queue_tail; head++) {
        node *n = queue[head];
        n->left = forward(n->left);
        n->right = forward(n->right);
    }
    nursery_next = nursery;
    minors++;
}

/* Between two updates, a minor collection if the next could fill the
 * nursery: an update builds at most a path, 64 nodes being well over one. */
static void safepoint(node ***roots, size_t count) {
    if (way == NURSERY && nursery_next + 64 * sizeof(node) > nursery_end) minor(roots, count);
}

/* THE PROGRAMS */

static int64_t fold_sum(node *n, int modulus) {
    int64_t s = 0;
    while (IS_NODE(n)) {
        s += fold_sum(n->left, modulus);
        s += modulus ? n->value % modulus : n->value;
        n = n->right;
    }
    return s;
}

static int32_t next(int32_t x) { return (x * 1103 + 12345) % 1000003; }

/* What a round leaves on the stack, cleared, so that a conservative scan
 * does not keep the last round's tree for the next one, which the emitted
 * program is not seen to do. */
__attribute__((noinline)) static void scrub(void) {
    volatile char stack[1 << 16];
    memset((char *) stack, 0, sizeof stack);
}

__attribute__((noinline)) static int64_t map_sum_round(void) {
    owner++;
    node *d = EMPTY;
    node **roots[] = {&d};
    for (int32_t i = 1; i <= 200000; i++) {
        safepoint(roots, 1);
        d = set(i, i % 1000, d);
    }
    int64_t sum = fold_sum(d, 0);
    if (way == RC) rc_drop(d);
    return sum;
}

static int64_t map_sum(void) {
    int64_t total = 0;
    for (int round = 0; round < 20; round++) {
        total += map_sum_round();
        scrub();
    }
    return total;
}

static int64_t cache(void) {
    owner++;
    node *d = EMPTY;
    node **roots[] = {&d};
    for (int32_t i = 0; i < 500000; i++) {
        safepoint(roots, 1);
        d = set(i, i, d);
    }
    owner++;
    int32_t x = 1;
    for (int k = 0; k < 3000000; k++) {
        safepoint(roots, 1);
        int32_t key = x % 500000, v;
        if (get(d, key, &v)) d = set(key, v + 1, d);
        x = next(x);
    }
    int64_t answer = fold_sum(d, 7);
    if (way == RC) rc_drop(d);
    return answer;
}

/* The history is an array of versions here, where Undo.geng keeps a list:
 * the array is outside every heap and is one of the nursery's roots. */
static int64_t undo(void) {
    enum { EDITS = 1000000 };
    /* In Boehm's heap, where it and the nursery's minors both see it. */
    node **history = GC_MALLOC(EDITS * sizeof *history);
    node *d = EMPTY;
    int32_t x = 1;
    for (int k = EDITS; k > 0; k--) {
        if (way == NURSERY && nursery_next + 64 * sizeof(node) > nursery_end) {
            size_t n = (size_t) (EDITS - k);
            node ***roots = malloc((n + 1) * sizeof *roots);
            roots[0] = &d;
            for (size_t i = 0; i < n; i++) roots[i + 1] = &history[i];
            minor(roots, n + 1);
            free(roots);
        }
        if (way == RC) rc_dup(d); /* the version kept, and the one edited */
        d = set(x % 100000, k, d);
        history[EDITS - k] = d;
        x = next(x);
    }
    /* Undo.geng asks the newest version first. */
    int64_t total = 0;
    for (int i = 0; i < EDITS; i++) {
        int32_t v;
        if (i % 1000 == 0 && get(history[EDITS - 1 - i], (i * 7) % 100000, &v)) total += v;
    }
    if (way == RC) {
        for (int i = 0; i < EDITS; i++) rc_drop(history[i]);
    }
    return total;
}

int main(int argc, char **argv) {
    if (argc != 3) {
        fprintf(stderr, "dict map_sum|cache|undo persistent|bump|transient|rc|nursery\n");
        return 2;
    }
    const char *ways[] = {"persistent", "bump", "transient", "rc", "nursery"};
    for (int i = 0; i < 5; i++)
        if (strcmp(argv[2], ways[i]) == 0) way = i;
    GC_set_markers_count(1);
    GC_set_free_space_divisor(1);
    GC_set_all_interior_pointers(0);
    GC_INIT();
    if (way == BUMP) {
        size_t size = (size_t) 32 << 30;
        arena_next = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
        madvise(arena_next, size, MADV_HUGEPAGE);
        arena_end = arena_next + size;
    }
    if (way == NURSERY) {
        nursery = mmap(NULL, NURSERY_BYTES, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        nursery_next = nursery;
        nursery_end = nursery + NURSERY_BYTES;
        GC_add_roots(nursery, nursery_end);
    }
    struct timespec a, b;
    clock_gettime(CLOCK_MONOTONIC, &a);
    int64_t answer = strcmp(argv[1], "map_sum") == 0 ? map_sum() : strcmp(argv[1], "cache") == 0 ? cache() : undo();
    clock_gettime(CLOCK_MONOTONIC, &b);
    printf("%lld\n", (long long) answer);
    fprintf(stderr, "%.0f ms, %llu MB allocated, %llu MB promoted in %llu minors, %lu collections\n",
            (b.tv_sec - a.tv_sec) * 1e3 + (b.tv_nsec - a.tv_nsec) / 1e6, allocated >> 20, promoted >> 20, minors,
            (unsigned long) GC_get_gc_no());
    return 0;
}
