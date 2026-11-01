#include <stdio.h>
#include <stdlib.h>
/* EXPERIMENT (m4-unique.md survey): free what a resize leaves dead, at the
 * point an ownership proof would allow. GENG_EXP_FREE: 0 none, 1 the old
 * ring's buffer, 2 and the old pages' blocks no new page holds. */
void *GC_base(void *);
void GC_free(void *);
static int exp_mode = -1;
static unsigned long exp_freed_bytes, exp_freed_blocks, exp_kept_blocks;
static void exp_report(void) {
    if (getenv("GENG_EXP_STATS")) fprintf(stderr, "exp: freed %lu blocks, %lu bytes; kept %lu shared\n", exp_freed_blocks, exp_freed_bytes, exp_kept_blocks);
}
static void *exp_block_of(void *bytes) {
    geng_bytes *b = bytes;
    void *p = b->buffer ? (void *) b->buffer : b->block;
    if (p == NULL) {
        /* the bytes inside the struct: the struct is the block */
        if (b->length == 0 || geng_young(b)) return NULL;
        void *base = GC_base(b);
        if (base == NULL) return NULL;
        extern size_t GC_size(const void *);
        if ((char *) b->data < (char *) base || (char *) b->data >= (char *) base + GC_size(base)) return NULL;
        return base;
    }
    if (geng_young(p)) return NULL;
    void *base = GC_base(p);
    return base;
}
#define EXP_BITS 17
#define EXP_CAP (1u << EXP_BITS)
static void **exp_set;
static void ***exp_used;
static unsigned exp_used_n;
static void exp_clear(void) { for (unsigned i = 0; i < exp_used_n; i++) *exp_used[i] = NULL; exp_used_n = 0; }
static int exp_add(void *p) { /* 1 if it was there */
    unsigned h = (unsigned) (((uintptr_t) p >> 4) * 2654435761u) >> (32 - EXP_BITS);
    while (exp_set[h]) { if (exp_set[h] == p) return 1; h = (h + 1) & (EXP_CAP - 1); }
    exp_set[h] = p; exp_used[exp_used_n++] = &exp_set[h]; return 0;
}
static int exp_held(void *p) {
    unsigned h = (unsigned) (((uintptr_t) p >> 4) * 2654435761u) >> (32 - EXP_BITS);
    while (exp_set[h]) { if (exp_set[h] == p) return 1; h = (h + 1) & (EXP_CAP - 1); }
    return 0;
}
static void exp_free_block(void *base) {
    extern size_t GC_size(const void *);
    exp_freed_bytes += GC_size(base);
    exp_freed_blocks++;
    GC_free(base);
}
static void exp_after_resize(void *old_screen, void *old_pages, void *built) {
    if (exp_mode < 0) {
        const char *m = getenv("GENG_EXP_FREE");
        exp_mode = m ? atoi(m) : 0;
        exp_set = calloc(EXP_CAP, sizeof *exp_set);
        exp_used = calloc(EXP_CAP, sizeof *exp_used);
        atexit(exp_report);
    }
    if (exp_mode == 0) return;
    struct geng_r_H328b1358615c45fc *os = old_screen;
    struct geng_r_H328b1358615c45fc *ns = ((struct geng_r_back_P__screen_P *) built)->f_screen;
    geng_transient *ot = os->f_cells, *nt = ns->f_cells;
    if (ot != nt && ot->link != nt->link && !geng_young(ot->link)) {
        void *base = GC_base(ot->link);
        if (base) exp_free_block(base);
    }
    if (exp_mode < 2) return;
    /* the blocks the new pages hold */
    struct geng_r_H5a62ddb84bc6b5bb *nb = ((struct geng_r_back_P__screen_P *) built)->f_back;
    geng_transient *np = nb->f_pages;
    exp_clear();
    void **items = (void **) np->items;
    for (int i = 0; i < np->live; i++) {
        struct geng_r_cols_I4__heads_P__plain_I4__runs_P__text_P *pg = items[i];
        if (pg == NULL) continue;
        void *bs[3] = { pg->f_text, pg->f_heads, pg->f_runs };
        for (int k = 0; k < 3; k++) {
            void *b = exp_block_of(bs[k]);
            if (b) exp_add(b);
            /* a view's data may sit in a block it does not name */
            geng_bytes *g = bs[k];
            if (g->length > 0 && !geng_young(g->data)) {
                void *d = GC_base(g->data);
                if (d) exp_add(d);
            }
        }
    }
    int32_t n = geng_array_length(old_pages);
    void **op = (void **) GENG_ITEMS(old_pages);
    for (int i = 0; i < n; i++) {
        struct geng_r_cols_I4__heads_P__plain_I4__runs_P__text_P *pg = op[i];
        void *bs[3] = { pg->f_text, pg->f_heads, pg->f_runs };
        for (int k = 0; k < 3; k++) {
            void *b = exp_block_of(bs[k]);
            if (b == NULL) continue;
            if (exp_held(b)) { exp_kept_blocks++; continue; }
            /* two old Bytes on one block: free it once */
            exp_add(b);
            exp_free_block(b);
        }
    }
}
