/* Which of the raw C spellings UBSan calls undefined. Operands from argv.
 *   ubsan <a> <c>  -> runs each spelling and prints its value; UBSan (built
 *                     with -fsanitize=undefined) reports the undefined ones. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) {
    int32_t a = (int32_t) atoi(argv[1]); int32_t c = (int32_t) atoi(argv[2]);
    int64_t A = a;
    printf("signed a << c        = %d\n", a << c);                         /* UB if a < 0, or c >= 32, or overflow */
    printf("unsigned (u)a << c   = %d\n", (int32_t) ((uint32_t) a << (c & 31)));
    printf("signed a >> c        = %d\n", a >> c);                         /* impl-defined if a < 0; UB if c >= 32 */
    printf("int64 A << c         = %lld\n", (long long) (A << c));
    printf("a + INT32_MAX        = %d\n", a + INT32_MAX);                  /* UB on overflow */
    printf("(int32_t)(double)3e9 = %d\n", (int32_t) (3e9 + a * 0.0));      /* UB: out of range float->int */
    printf("(int32_t)(int64_t)3e9= %d\n", (int32_t) (int64_t) (3000000000LL + a * 0)); /* impl-defined (gcc: modulo) */
    return 0;
}
