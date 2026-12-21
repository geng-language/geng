/* Core types' table natively (geng-lang m4-self-host.md §SH26, Dnene195; the
 * binary's D743 and D744): a node's key, its shape with its children's ids,
 * to the one id it has for the life of the process. Never emptied: its size
 * is the build's distinct types. Geng.Core's tVar, tCon, tFun, tRecord and
 * tForall are the only callers.
 *
 * Open addressing on FNV-1a, the keys copied out of the collector's heap.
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

static uint64_t hash_of(const uint8_t *data, int32_t length) {
    uint64_t hash = 14695981039346656037u;
    for (int32_t k = 0; k < length; k++) hash = (hash ^ data[k]) * 1099511628211u;
    return hash;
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

int32_t geng_core_wire_intern(void *given) {
    const geng_bytes *key = given;
    if (((size_t) used + 1) * 2 > capacity) grow();
    size_t at = (size_t) hash_of(key->data, key->length) & (capacity - 1);
    for (;; at = (at + 1) & (capacity - 1)) {
        geng_core_wire_entry *e = &slots[at];
        if (e->data == NULL) {
            e->data = malloc(key->length > 0 ? (size_t) key->length : 1);
            if (e->data == NULL) geng_crash("out of memory");
            memcpy(e->data, key->data, (size_t) key->length);
            e->length = key->length;
            e->id = ++used;
            return e->id;
        }
        if (e->length == key->length && memcmp(e->data, key->data, (size_t) key->length) == 0) return e->id;
    }
}
