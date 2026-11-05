/* stdio on Windows (§WN4.2): text mode writes \n as \r\n and reads \r\n as
 * \n. Given any argument, stdout is set to _O_BINARY first and its \n stays
 * one byte; stdin stays in text mode, and the bytes read are printed. */
#include <stdio.h>
#include <string.h>
#include <io.h>
#include <fcntl.h>
int main(int argc, char **argv) {
    if (argc > 1) _setmode(1, _O_BINARY);
    fwrite("a\nb\n", 1, 4, stdout);
    fflush(stdout);
    _write(1, "c\n", 2);
    char buf[16]; size_t n = fread(buf, 1, sizeof buf, stdin);
    fprintf(stderr, "read %zu bytes:", n); for (size_t i = 0; i < n; i++) fprintf(stderr, " %02x", (unsigned char) buf[i]); fprintf(stderr, "\n");
    return 0;
}
