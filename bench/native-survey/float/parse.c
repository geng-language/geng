/* Reads decimal strings, one per line, and writes strtod's result as the
 * double's 64 bits in hex. parse_check.py compares against Python's float(),
 * which is correctly rounded (David Gay's algorithm). */
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(void) {
    char line[4096];
    while (fgets(line, sizeof line, stdin)) {
        line[strcspn(line, "\n")] = 0;
        double d = strtod(line, NULL);
        uint64_t u; memcpy(&u, &d, sizeof u);
        printf("%016" PRIx64 "\n", u);
    }
    return 0;
}
