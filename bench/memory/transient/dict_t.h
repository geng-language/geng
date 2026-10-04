/* D518's `Dict` transient by hand, over the node the C backend emits
 * (docs/m3-inplace.md §IP3). Included into a program's own `program.c` by
 * `patch.py`, once per specialisation, after the constructors it names:
 *
 *   T_NAME   a prefix for this specialisation's functions
 *   T_NODE   the RBNode constructor's struct (f0 colour, f1 key, f2 left,
 *            f3 right, f4 value, as the backend lays every `Dict` out)
 *   T_NEW    its maker, geng_new_...(f0, f1, f2, f3, f4)
 *   T_EMPTY  the RBEmpty static
 *   T_KEY, T_VAL         the key's and value's C types
 *   T_CMP(a, b)          <0, 0 or >0
 *   T_VAL_PTR            1 when the value is a pointer (a write needs the barrier)
 *   T_UPDATE             1 for `update` too, with T_ALTER, T_NOTHING, T_JUST,
 *                        T_JUST_VALUE (the program's `Maybe v`) and T_REMOVE
 *
 * The owner lives in the colour field's spare bits: colour | owner << 1
 * (§IP3.2 for the alternatives). Every node a transient makes or copies
 * carries the loop's owner; a node with any other owner, 0 included, is
 * copied once on first touch and stamped, and written in place after that.
 * Each reused node keeps its own key and value, so only colours, children
 * and, at an equal key, the value are written, and a child that comes back
 * the same pointer is not written at all: a path whose nodes are all owned
 * is walked and nothing above the change is touched.
 *
 * The functions below are core's `setHelp`, `balance`, `set` and
 * `updateHelp`/`update` (vendor/gren-lang/core/src/Dict.geng) case for case,
 * with `node c k v l r` replaced by a reuse of the node the case took apart. */

#ifndef GENG_T_COMMON
#define GENG_T_COMMON
static uint32_t geng_t_counter; /* the last owner handed out */
static uint32_t geng_t_owner;   /* the running loop's owner, 0 outside one */
/* At a loop's entry and exit (§IP3.1): an owner is never reused. */
static inline uint32_t geng_t_enter(void) {
    uint32_t outer = geng_t_owner;
    geng_t_owner = ++geng_t_counter & 0x7fffffff;
    return outer;
}
static inline void geng_t_leave(uint32_t outer) { geng_t_owner = outer; }
#define T_RED 0
#define T_BLACK 1
#endif

#define T_CAT2(a, b) a##b
#define T_CAT(a, b) T_CAT2(a, b)
#define T_FN(name) T_CAT(T_NAME, name)

#define T_COLOR(n) ((n)->f0 & 1)
#define T_OWNED(n) (((uint32_t) (n)->f0 >> 1) == geng_t_owner)
#define T_STAMP(c) ((int32_t) ((uint32_t) (c) | geng_t_owner << 1))
#define T_IS_NODE(d) (*(int32_t *) (d) == 0)
#define T_SET_COLOR(n, c) ((n)->f0 = ((n)->f0 & ~1) | (c))
/* A child written only when it changed, with the nursery's barrier. */
#define T_SET_CHILD(n, field, value)                                                                          \
    do {                                                                                                      \
        void *v_ = (value);                                                                                   \
        if ((n)->field != v_) {                                                                               \
            (n)->field = v_;                                                                                  \
            geng_write_barrier((n), &(n)->field, v_);                                                         \
        }                                                                                                     \
    } while (0)

static inline struct T_NODE *T_FN(_new)(int32_t color, T_KEY key, T_VAL value, void *left, void *right) {
    return T_NEW(T_STAMP(color), key, left, right, value);
}

/* The node itself if this loop owns it, else a copy it owns. */
static inline struct T_NODE *T_FN(_edit)(struct T_NODE *n) {
    if (T_OWNED(n)) return n;
    return T_FN(_new)(T_COLOR(n), n->f1, n->f4, n->f2, n->f3);
}

/* balance color key value left right, where color, key and value are `n`'s. */
static void *T_FN(_balance)(struct T_NODE *n, void *left, void *right) {
    if (T_IS_NODE(right) && T_COLOR((struct T_NODE *) right) == T_RED) {
        if (T_IS_NODE(left) && T_COLOR((struct T_NODE *) left) == T_RED) {
            /* node Red key value (node Black lK lV lLeft lRight) (node Black rK rV rLeft rRight) */
            struct T_NODE *l = T_FN(_edit)(left);
            struct T_NODE *r = T_FN(_edit)(right);
            struct T_NODE *top = T_FN(_edit)(n);
            T_SET_COLOR(l, T_BLACK);
            T_SET_COLOR(r, T_BLACK);
            T_SET_COLOR(top, T_RED);
            T_SET_CHILD(top, f2, l);
            T_SET_CHILD(top, f3, r);
            return top;
        }
        /* node color rK rV (node Red key value left rLeft) rRight */
        int32_t color = T_COLOR(n);
        struct T_NODE *r = T_FN(_edit)(right);
        struct T_NODE *below = T_FN(_edit)(n);
        void *rLeft = r->f2;
        T_SET_COLOR(below, T_RED);
        T_SET_CHILD(below, f2, left);
        T_SET_CHILD(below, f3, rLeft);
        T_SET_COLOR(r, color);
        T_SET_CHILD(r, f2, below);
        return r;
    }
    if (T_IS_NODE(left) && T_COLOR((struct T_NODE *) left) == T_RED && T_IS_NODE(((struct T_NODE *) left)->f2) &&
        T_COLOR((struct T_NODE *) ((struct T_NODE *) left)->f2) == T_RED) {
        /* node Red lK lV (node Black llK llV llLeft llRight) (node Black key value lRight right) */
        struct T_NODE *l = T_FN(_edit)(left);
        struct T_NODE *ll = T_FN(_edit)(l->f2);
        struct T_NODE *below = T_FN(_edit)(n);
        void *lRight = l->f3;
        T_SET_COLOR(ll, T_BLACK);
        T_SET_COLOR(below, T_BLACK);
        T_SET_CHILD(below, f2, lRight);
        T_SET_CHILD(below, f3, right);
        T_SET_COLOR(l, T_RED);
        T_SET_CHILD(l, f2, ll);
        T_SET_CHILD(l, f3, below);
        return l;
    }
    /* node color key value left right: nothing to write if neither child moved */
    if (n->f2 == left && n->f3 == right) return n;
    struct T_NODE *top = T_FN(_edit)(n);
    T_SET_CHILD(top, f2, left);
    T_SET_CHILD(top, f3, right);
    return top;
}

static void *T_FN(_setHelp)(T_KEY key, T_VAL value, void *dict) {
    if (!T_IS_NODE(dict)) return T_FN(_new)(T_RED, key, value, (void *) &T_EMPTY, (void *) &T_EMPTY);
    struct T_NODE *n = dict;
    int32_t c = T_CMP(key, n->f1);
    if (c < 0) return T_FN(_balance)(n, T_FN(_setHelp)(key, value, n->f2), n->f3);
    if (c > 0) return T_FN(_balance)(n, n->f2, T_FN(_setHelp)(key, value, n->f3));
    struct T_NODE *e = T_FN(_edit)(n);
    e->f4 = value;
#if T_VAL_PTR
    geng_write_barrier(e, &e->f4, (void *) value);
#endif
    return e;
}

static void *T_FN(_set)(T_KEY key, T_VAL value, void *dict) {
    struct T_NODE *r = T_FN(_setHelp)(key, value, dict);
    if (T_COLOR(r) == T_RED) {
        r = T_FN(_edit)(r);
        T_SET_COLOR(r, T_BLACK);
    }
    return r;
}

#if T_UPDATE
/* updateHelp answers the node, which may be the one it was given, or one of
 * these two: what core's `Updated` says with an allocation, said with none. */
static char T_FN(_unchanged), T_FN(_removed);

static void *T_FN(_updateHelp)(T_KEY key, void *alter, void *dict) {
    if (!T_IS_NODE(dict)) {
        void *found = T_ALTER(alter, T_NOTHING);
        if (*(int32_t *) found != 0) return &T_FN(_unchanged);
        return T_FN(_new)(T_RED, key, T_JUST_VALUE(found), (void *) &T_EMPTY, (void *) &T_EMPTY);
    }
    struct T_NODE *n = dict;
    int32_t c = T_CMP(key, n->f1);
    if (c < 0) {
        void *l = T_FN(_updateHelp)(key, alter, n->f2);
        if (l == &T_FN(_unchanged) || l == &T_FN(_removed)) return l;
        return T_FN(_balance)(n, l, n->f3);
    }
    if (c > 0) {
        void *r = T_FN(_updateHelp)(key, alter, n->f3);
        if (r == &T_FN(_unchanged) || r == &T_FN(_removed)) return r;
        return T_FN(_balance)(n, n->f2, r);
    }
    void *found = T_ALTER(alter, T_JUST(n->f4));
    if (*(int32_t *) found != 0) return &T_FN(_removed);
    struct T_NODE *e = T_FN(_edit)(n);
    e->f4 = T_JUST_VALUE(found);
#if T_VAL_PTR
    geng_write_barrier(e, &e->f4, (void *) e->f4);
#endif
    return e;
}

/* A removal falls back to the persistent path (neither program removes). */
static void *T_FN(_update)(T_KEY key, void *alter, void *dict) {
    void *r = T_FN(_updateHelp)(key, alter, dict);
    if (r == &T_FN(_unchanged)) return dict;
    if (r == &T_FN(_removed)) return T_REMOVE(key, alter, dict);
    struct T_NODE *n = r;
    if (T_COLOR(n) == T_RED) {
        n = T_FN(_edit)(n);
        T_SET_COLOR(n, T_BLACK);
    }
    return n;
}
#endif

#undef T_COLOR
#undef T_OWNED
#undef T_STAMP
#undef T_IS_NODE
#undef T_SET_COLOR
#undef T_SET_CHILD
