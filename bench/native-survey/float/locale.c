/* strtod and printf against LC_NUMERIC.
 *   locale none      never calls setlocale: the program runs in "C"
 *   locale env       setlocale(LC_ALL, "") -- what a runtime that honours the
 *                    user's environment for anything (messages, ctype) does
 *   locale env-l     setlocale(LC_ALL, ""), but parses with strtod_l and a
 *                    newlocale("C") handle, and prints with uselocale("C")
 */
#define _GNU_SOURCE
#include <locale.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    const char *mode = argc > 1 ? argv[1] : "none";
    if (strcmp(mode, "none")) {
        const char *got = setlocale(LC_ALL, "");
        printf("setlocale(LC_ALL, \"\") = %s\n", got ? got : "(null)");
    }
    const char *inputs[] = { "3.25", "3,25", "1e3", "-0.5" };
    locale_t c = newlocale(LC_ALL_MASK, "C", (locale_t) 0);
    for (size_t i = 0; i < sizeof inputs / sizeof *inputs; i++) {
        char *end;
        double d = !strcmp(mode, "env-l") ? strtod_l(inputs[i], &end, c) : strtod(inputs[i], &end);
        printf("  strtod(\"%s\") = %.17g, consumed %d of %d\n", inputs[i], d,
               (int) (end - inputs[i]), (int) strlen(inputs[i]));
    }
    char buf[64];
    locale_t old = 0;
    if (!strcmp(mode, "env-l")) old = uselocale(c);
    snprintf(buf, sizeof buf, "%.17g", 3.25);
    if (old) uselocale(old);
    printf("  snprintf(\"%%.17g\", 3.25) = %s\n", buf);
    return 0;
}
