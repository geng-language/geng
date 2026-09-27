/* What raw C division does at the rows A3 and A6 name. Operands come from argv
 * so nothing is folded at compile time.
 *   trap <i32|i64> <div|rem> <a> <b>          raw a/b or a%b
 *   trap <i32|i64> <div|rem> <a> <b> geng     geng_prim_*_div/rem as the spike
 *                                             kernel writes them, plus A3's
 *                                             zero-divisor rows (which Geng's
 *                                             Basics puts in front of the prim)
 */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int32_t i32_div(int32_t a, int32_t b) { if (b == -1) return (int32_t) (0u - (uint32_t) a); return a / b; }
static int32_t i32_rem(int32_t a, int32_t b) { if (b == -1) return 0; return a % b; }
static int64_t i64_div(int64_t a, int64_t b) { if (b == -1) return (int64_t) (0u - (uint64_t) a); return a / b; }
static int64_t i64_rem(int64_t a, int64_t b) { if (b == -1) return 0; return a % b; }

int main(int argc, char **argv) {
    if (argc < 5) return 2;
    int w64 = !strcmp(argv[1], "i64"), div = !strcmp(argv[2], "div"), geng = argc > 5;
    int64_t a = strtoll(argv[3], NULL, 10), b = strtoll(argv[4], NULL, 10);
    int64_t r;
    if (w64) {
        if (geng) r = b == 0 ? (div ? 0 : a) : (div ? i64_div(a, b) : i64_rem(a, b));
        else r = div ? a / b : a % b;
    } else {
        int32_t x = (int32_t) a, y = (int32_t) b;
        if (geng) r = y == 0 ? (div ? 0 : x) : (div ? i32_div(x, y) : i32_rem(x, y));
        else r = div ? x / y : x % y;
    }
    printf("%" PRId64 "\n", r);
    return 0;
}
