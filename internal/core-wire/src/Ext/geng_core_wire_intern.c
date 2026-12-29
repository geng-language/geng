/* Core types' table natively (geng-lang m4-self-host.md §SH26, §SH43,
 * Dnene195; the binary's D743 and D744): a node, its constructor's tag, its
 * names and its children's ids, to the one id it has for the life of the
 * process. Never emptied: its size is the build's distinct types.
 * Geng.Core's internNode, for tVar, tCon, tFun, tRecord and tForall, is the
 * only caller.
 *
 * Open addressing on FNV-1a, a word at a time. A node is written into a scratch buffer of the
 * table's own, the tag, each name's length and bytes, and the ids, each
 * part counted so that no two nodes are one key, and that is hashed and
 * looked up; it is copied out only the first time, so a look-up makes
 * nothing the collector sees. (It took strings Geng built before, and
 * building them was 9 s of puritty's `Main`'s native solve, §SH42.)
 * No lock: Geng runs on one thread, the scheduler's (m3-inplace.md §IP7);
 * when §N7.1 gives each thread its own, this table takes one. */

#include <stdlib.h>
#include <string.h>

#include "geng.h"

typedef struct {
    uint8_t *data;
    int32_t length;
    int32_t id;
} geng_core_wire_entry;

static geng_core_wire_entry *slots;
static size_t capacity;
static int32_t used;

/* FNV-1a over eight bytes a step, the tail a byte at a time, each step
 * folded so that the high bits reach the slot's: a record node's key is its
 * hundreds of field names, and a byte a step was a tenth of puritty's
 * `Main`'s native solve (§SH43). */
static uint64_t hash_of(const uint8_t *data, int32_t length) {
    uint64_t hash = 14695981039346656037u;
    int32_t k = 0;
    for (; k + 8 <= length; k += 8) {
        uint64_t word;
        memcpy(&word, data + k, sizeof word);
        hash = (hash ^ word) * 1099511628211u;
        hash ^= hash >> 29;
    }
    for (; k < length; k++) hash = (hash ^ data[k]) * 1099511628211u;
    return hash ^ (hash >> 32);
}

static void grow(void) {
    size_t old = capacity;
    geng_core_wire_entry *was = slots;
    capacity = capacity ? capacity * 2 : 4096;
    slots = calloc(capacity, sizeof *slots);
    if (slots == NULL) geng_crash("out of memory");
    for (size_t i = 0; i < old; i++) {
        if (was[i].data == NULL) continue;
        size_t at = (size_t) hash_of(was[i].data, was[i].length) & (capacity - 1);
        while (slots[at].data != NULL) at = (at + 1) & (capacity - 1);
        slots[at] = was[i];
    }
    free(was);
}

static int32_t intern_key(const uint8_t *data, int32_t length) {
    if (((size_t) used + 1) * 2 > capacity) grow();
    size_t at = (size_t) hash_of(data, length) & (capacity - 1);
    for (;; at = (at + 1) & (capacity - 1)) {
        geng_core_wire_entry *e = &slots[at];
        if (e->data == NULL) {
            e->data = malloc(length > 0 ? (size_t) length : 1);
            if (e->data == NULL) geng_crash("out of memory");
            memcpy(e->data, data, (size_t) length);
            e->length = length;
            e->id = ++used;
            return e->id;
        }
        if (e->length == length && memcmp(e->data, data, (size_t) length) == 0) return e->id;
    }
}

static uint8_t *scratch;
static size_t scratch_capacity;

static void reserve(size_t length) {
    if (length <= scratch_capacity) return;
    size_t next = scratch_capacity ? scratch_capacity : 256;
    while (next < length) next *= 2;
    scratch = realloc(scratch, next);
    if (scratch == NULL) geng_crash("out of memory");
    scratch_capacity = next;
}

static size_t put_int(size_t at, int32_t value) {
    memcpy(scratch + at, &value, sizeof value);
    return at + sizeof value;
}

int32_t geng_core_wire_intern_node(int32_t tag, void *names_array, void *ids_array) {
    int32_t names = geng_array_length(names_array);
    int32_t ids = geng_array_length(ids_array);
    geng_bytes **name = geng_array_items(names_array);
    const int32_t *id = geng_array_items(ids_array);
    size_t length = (size_t) (3 + names + ids) * sizeof(int32_t);
    for (int32_t k = 0; k < names; k++) length += (size_t) name[k]->length;
    if (length > INT32_MAX) geng_crash("a Core type too large to intern");
    reserve(length);
    size_t at = put_int(0, tag);
    at = put_int(at, names);
    for (int32_t k = 0; k < names; k++) {
        at = put_int(at, name[k]->length);
        if (name[k]->length > 0) memcpy(scratch + at, name[k]->data, (size_t) name[k]->length);
        at += (size_t) name[k]->length;
    }
    at = put_int(at, ids);
    if (ids > 0) memcpy(scratch + at, id, (size_t) ids * sizeof(int32_t));
    return intern_key(scratch, (int32_t) length);
}
