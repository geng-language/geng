// Native read cost of a slice header against today's flat block (geng_array),
// and a push loop with D607's claim rule. malloc, not Boehm: a layout micro.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
typedef struct { int32_t length; uint16_t size, pointers; } flat;                 // today: header, then items
typedef struct { int32_t used, capacity; } buf;                                    // D607-like buffer header
typedef struct { int32_t length, pad; int64_t *data; buf *b; } slice;               // a view; fresh: items in the same block
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }
static slice *push(slice *s, int64_t x) {
    slice *r = malloc(sizeof *r);
    buf *b = s->b;
    if (b && s->data + s->length == (int64_t *) (b + 1) + b->used && b->used < b->capacity) {
        ((int64_t *) (b + 1))[b->used++] = x; *r = *s; r->length++; return r;
    }
    int32_t cap = s->length < 8 ? 16 : s->length * 2;
    b = malloc(sizeof *b + cap * sizeof(int64_t)); b->capacity = cap; b->used = s->length + 1;
    int64_t *d = (int64_t *) (b + 1); if (s->length) memcpy(d, s->data, s->length * sizeof(int64_t)); d[s->length] = x;
    r->length = s->length + 1; r->data = d; r->b = b; return r;
}
static flat *flat_push(flat *a, int64_t x) {   // today's arr_append of one
    flat *r = malloc(sizeof *r + (a->length + 1) * sizeof(int64_t)); *r = *a; r->length++;
    memcpy(r + 1, a + 1, a->length * sizeof(int64_t)); ((int64_t *) (r + 1))[a->length] = x; return r;
}
int main(int argc, char **argv) {
    const char *mode = argv[1]; int n = argc > 2 ? atoi(argv[2]) : 0; double t0 = now(); int64_t sum = 0;
    if (!strcmp(mode, "flat-push")) { flat *a = calloc(1, sizeof *a); a->size = 8; for (int i = 0; i < n; i++) { flat *o = a; a = flat_push(a, i); free(o); } sum = a->length; }
    else if (!strcmp(mode, "slice-push")) { slice *s = calloc(1, sizeof *s); for (int i = 0; i < n; i++) s = push(s, i); sum = s->length; }
    else if (!strcmp(mode, "slice-two")) { slice *s = calloc(1, sizeof *s); for (int i = 0; i < n; i++) { push(s, -1); s = push(s, i); } sum = s->length; }
    else { // 1,000,000 arrays of 4, element 2 of each read in a random order, 20 times
        int m = 1000000; void **arr = malloc(m * sizeof *arr); int32_t *order = malloc(m * sizeof *order);
        for (int i = 0; i < m; i++) {
            if (!strcmp(mode, "read-flat")) { flat *a = malloc(sizeof *a + 4 * sizeof(int64_t)); a->length = 4; for (int k = 0; k < 4; k++) ((int64_t *) (a + 1))[k] = i + k; arr[i] = a; }
            else { slice *s = malloc(sizeof *s + 4 * sizeof(int64_t)); s->length = 4; s->b = NULL; s->data = (int64_t *) (s + 1); for (int k = 0; k < 4; k++) s->data[k] = i + k; arr[i] = s; }
            order[i] = i;
        }
        srand(1); for (int i = m - 1; i > 0; i--) { int j = rand() % (i + 1); int32_t t = order[i]; order[i] = order[j]; order[j] = t; }
        double t1 = now();
        for (int r = 0; r < 20; r++) for (int k = 0; k < m; k++) {
            if (mode[5] == 'f') { flat *a = arr[order[k]]; sum += 2 < a->length ? ((int64_t *) (a + 1))[2] : 0; }
            else { slice *s = arr[order[k]]; sum += 2 < s->length ? s->data[2] : 0; }
        }
        printf("%s read only %.3f\n", mode, now() - t1);
    }
    printf("%s %d %lld %.3f\n", mode, n, (long long) sum, now() - t0); return 0;
}
