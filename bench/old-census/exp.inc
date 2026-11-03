/* bench/old-census: frees that stand in for proofs (m4-dies-old.md).
 *
 * GENG_EXP is a mask, read at the first use:
 *
 *   1  a builder's buffer, when a write outgrows it and copies it, is given
 *      back if the handle owned it (MINE), under D1026's tests: no pointers,
 *      old, the start of a block. D976's checker already says no older
 *      handle is read, so this needs no new proof.
 *   2  at the accumulator appends `exp.py` names (geng_exp_arr_append_u,
 *      geng_exp_str_append_u), a buffer that such an append made and that a
 *      later one outgrows is given back. Only buffers those appends made, and
 *      only old ones, are freed: never one the accumulator started from,
 *      which may be a value someone else still holds. The set is emptied at
 *      every full collection, since a dead block's address is used again.
 *
 * GENG_EXP_STATS=1 prints what was given back. */

static int exp_mode = -1;
static unsigned long long exp_freed[3], exp_freed_bytes[3];
static uintptr_t *exp_keys;
static unsigned long long *exp_tags;
static size_t exp_cap, exp_used;
/* Which site made a buffer: set before each call at a site (exp.py), with
 * String.join's call number in the low half, so that a join started from
 * another join's result does not free what that one made. */
unsigned long long geng_exp_tag, geng_exp_join_epoch;
#define EXP_TOMB ((uintptr_t) 1)

static void exp_stats(void) {
    fprintf(stderr, "exp: builder growth %llu blocks %.1f MB; accumulators %llu blocks %.1f MB\n", exp_freed[1], exp_freed_bytes[1] / 1e6, exp_freed[2],
            exp_freed_bytes[2] / 1e6);
}

static GC_on_collection_event_proc exp_before;

static void exp_event(GC_EventType e) {
    if (exp_before) exp_before(e);
    if (e == GC_EVENT_END && exp_keys) {
        memset(exp_keys, 0, exp_cap * sizeof *exp_keys);
        memset(exp_tags, 0, exp_cap * sizeof *exp_tags);
        exp_used = 0;
    }
}

int geng_exp_mode(void) {
    if (exp_mode < 0) {
        const char *m = getenv("GENG_EXP");
        exp_mode = m ? atoi(m) : 0;
        if (exp_mode & 2) {
            exp_before = GC_get_on_collection_event();
            GC_set_on_collection_event(exp_event);
        }
        if (getenv("GENG_EXP_STATS")) atexit(exp_stats);
    }
    return exp_mode;
}

static size_t exp_slot(uintptr_t k) { return (size_t) ((k >> 4) * 0x9e3779b97f4a7c15ull) & (exp_cap - 1); }

void geng_exp_u_made(void *block) {
    if (geng_young(block)) return;
    if (2 * (exp_used + 1) > exp_cap) {
        uintptr_t *old = exp_keys;
        unsigned long long *oldt = exp_tags;
        size_t oc = exp_cap;
        exp_cap = oc ? 2 * oc : 1 << 12;
        exp_keys = calloc(exp_cap, sizeof *exp_keys);
        exp_tags = calloc(exp_cap, sizeof *exp_tags);
        exp_used = 0;
        for (size_t i = 0; i < oc; i++)
            if (old[i] > EXP_TOMB) {
                size_t j = exp_slot(old[i]);
                while (exp_keys[j]) j = (j + 1) & (exp_cap - 1);
                exp_keys[j] = old[i];
                exp_tags[j] = oldt[i];
                exp_used++;
            }
        free(old);
        free(oldt);
    }
    size_t j = exp_slot((uintptr_t) block);
    while (exp_keys[j] > EXP_TOMB) j = (j + 1) & (exp_cap - 1);
    exp_keys[j] = (uintptr_t) block;
    exp_tags[j] = geng_exp_tag;
    exp_used++;
}

static int exp_take(void *block) {
    if (!exp_cap) return 0;
    size_t j = exp_slot((uintptr_t) block);
    while (exp_keys[j]) {
        if (exp_keys[j] == (uintptr_t) block) {
            if (exp_tags[j] != geng_exp_tag) return 0;
            exp_keys[j] = EXP_TOMB;
            return 1;
        }
        j = (j + 1) & (exp_cap - 1);
    }
    return 0;
}

static void exp_free(void *block, int which) {
    if (geng_young(block) || GC_base(block) != block) return;
    exp_freed[which]++;
    exp_freed_bytes[which] += GC_size(block);
#ifdef GENG_OLD_CENSUS
    /* Its link out of Boehm's table, as a drop's is (census.inc). */
    census_freed(block);
#endif
    GC_free(block);
}

/* Mode 1: what geng_transient_copy outgrew. */
void geng_exp_outgrown(void *old_buffer) {
    geng_array *old = old_buffer;
    if (!(geng_exp_mode() & 1) || old->pointers) return;
    exp_free(old, 1);
}

/* Mode 2: what an accumulator's append outgrew, if one made it. */
void geng_exp_u_outgrown(void *block) {
    if (exp_take(block)) exp_free(block, 2);
}
