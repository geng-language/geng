/* §FD14: per-input edge coverage of fdlibm, for choosing accept/float-fdlibm's
   inputs (D395). The fdlibm sources are built with
   -fsanitize-coverage=trace-pc, so every basic block they enter calls
   __sanitizer_cov_trace_pc; this records the edge from the block before, which
   tells an `if` taken from one not taken where the blocks alone cannot. The
   driver itself is not instrumented. For each input line it prints the
   function, the input and the sorted edge hashes. */
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>

#define CAP 4096
static uintptr_t prev;
static uint64_t seen[CAP];
static int nseen;

void __sanitizer_cov_trace_pc(void) {
  uintptr_t pc = (uintptr_t)__builtin_return_address(0);
  uint64_t e = ((uint64_t)prev * 0x9E3779B97F4A7C15ull) ^ pc;
  prev = pc;
  for (int i = 0; i < nseen; i++) if (seen[i] == e) return;
  if (nseen < CAP) seen[nseen++] = e;
}

double __ieee754_pow(double,double), __ieee754_log(double), __ieee754_log10(double),
  __ieee754_atan2(double,double), __ieee754_asin(double), __ieee754_acos(double),
  fd_sin(double), fd_cos(double), fd_tan(double), fd_atan(double);

static double d(uint64_t u) { double x; memcpy(&x, &u, 8); return x; }
static int cmp(const void *a, const void *b) {
  uint64_t x = *(const uint64_t *)a, y = *(const uint64_t *)b;
  return x < y ? -1 : x > y;
}

int main(int argc, char **argv) {
  const char *fn = argv[1];
  char line[128];
  int two = !strcmp(fn, "pow") || !strcmp(fn, "atan2");
  while (fgets(line, sizeof line, stdin)) {
    unsigned long long a, b = 0;
    if (sscanf(line, two ? "%llx %llx" : "%llx", &a, &b) < 1) continue;
    prev = 0; nseen = 0;
    double x = d(a), y = d(b);
    if (!strcmp(fn, "pow")) __ieee754_pow(x, y);
    else if (!strcmp(fn, "atan2")) __ieee754_atan2(x, y);
    else if (!strcmp(fn, "sin")) fd_sin(x);
    else if (!strcmp(fn, "cos")) fd_cos(x);
    else if (!strcmp(fn, "tan")) fd_tan(x);
    else if (!strcmp(fn, "atan")) fd_atan(x);
    else if (!strcmp(fn, "asin")) __ieee754_asin(x);
    else if (!strcmp(fn, "acos")) __ieee754_acos(x);
    else if (!strcmp(fn, "log")) __ieee754_log(x);
    else __ieee754_log10(x);
    qsort(seen, nseen, sizeof seen[0], cmp);
    if (two) printf("%016llx %016llx", a, b); else printf("%016llx", a);
    for (int i = 0; i < nseen; i++) printf(" %llx", (unsigned long long)seen[i]);
    putchar('\n');
  }
  return 0;
}
