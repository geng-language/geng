/* D490's UBSan on Windows (§WN8): the mingw toolchain has no UBSan runtime,
 * so -fsanitize=undefined fails to link and -fsanitize-trap=all traps. */
#include <stdio.h>
#include <stdint.h>
int main(int c, char**v){ int32_t x = INT32_MAX - 1 + c; printf("%d\n", x + 1); return 0; }
