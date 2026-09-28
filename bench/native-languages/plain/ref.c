// Hand-written C for bench/js-languages/geng/src/Work.geng's workloads: the
// ceiling of docs/m3-native.md §NA14, not a peer. Hash tables where Geng's
// Dict is an ordered tree (D444), words as slices of the text where Geng's
// are strings of their own, and every table freed at the end of its round.
// `./ref WORKLOAD` runs it `rounds` times, as geng/src/<WORKLOAD>.geng does.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { rounds = 20 };

typedef struct { const char *p; size_t n; } word;

static char *text(int n, size_t *len) {
  char *t = malloc((size_t)n * 7);
  size_t at = 0;
  for (int i = 0; i < n; i++) {
    if (i) t[at++] = ' ';
    at += (size_t)sprintf(t + at, "w%d", (i * 7919) % 5000 + 1);
  }
  *len = at;
  return t;
}

static int32_t fib(int32_t n) { return n < 2 ? n : (int32_t)((uint32_t)fib(n - 1) + (uint32_t)fib(n - 2)); }

static word *split(const char *t, size_t len, size_t *count) {
  size_t cap = 1024, n = 0;
  word *ws = malloc(cap * sizeof *ws);
  size_t start = 0;
  for (size_t i = 0; i <= len; i++) {
    if (i == len || t[i] == ' ') {
      if (n == cap) ws = realloc(ws, (cap *= 2) * sizeof *ws);
      ws[n++] = (word){t + start, i - start};
      start = i + 1;
    }
  }
  *count = n;
  return ws;
}

static int32_t map_sum(void) {
  // Open addressing on the key, a power of two past twice the count.
  enum { n = 200000, cap = 1 << 19 };
  int32_t *keys = calloc(cap, sizeof *keys), *vals = malloc(cap * sizeof *vals);
  for (int32_t i = 1; i <= n; i++) {
    uint32_t h = ((uint32_t)i * 2654435761u) & (cap - 1);
    while (keys[h] && keys[h] != i) h = (h + 1) & (cap - 1);
    keys[h] = i;
    vals[h] = i % 1000;
  }
  int32_t s = 0;
  for (uint32_t h = 0; h < cap; h++)
    if (keys[h]) s += vals[h];
  free(keys);
  free(vals);
  return s;
}

static int32_t word_count(const char *t, size_t len) {
  size_t count;
  word *ws = split(t, len, &count);
  size_t cap = 1 << 14, used = 0;
  word *keys = calloc(cap, sizeof *keys);
  int32_t *vals = calloc(cap, sizeof *vals);
  for (size_t i = 0; i < count; i++) {
    uint64_t h = 1469598103934665603u;
    for (size_t k = 0; k < ws[i].n; k++) h = (h ^ (uint8_t)ws[i].p[k]) * 1099511628211u;
    size_t at = h & (cap - 1);
    while (keys[at].p && !(keys[at].n == ws[i].n && memcmp(keys[at].p, ws[i].p, ws[i].n) == 0))
      at = (at + 1) & (cap - 1);
    if (!keys[at].p) keys[at] = ws[i], used++;
    vals[at]++;
  }
  free(keys);
  free(vals);
  free(ws);
  return (int32_t)used;
}

int main(int argc, char **argv) {
  if (argc != 2) return 2;
  const char *name = argv[1];
  size_t len;
  char *t = text(200000, &len);
  int32_t acc = 0;
  if (!strcmp(name, "Base")) acc = (int32_t)len;
  else for (int r = 0; r < rounds; r++) {
    if (!strcmp(name, "Fib")) acc += fib(32);
    else if (!strcmp(name, "MapSum")) acc += map_sum();
    else if (!strcmp(name, "SplitCount")) { size_t c; free(split(t, len, &c)); acc += (int32_t)c; }
    else if (!strcmp(name, "WordCount")) acc += word_count(t, len);
    else return 2;
  }
  printf("%d\n", acc);
  free(t);
  return 0;
}
