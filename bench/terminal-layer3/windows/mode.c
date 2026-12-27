#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) {
    FILE *f = fopen(getenv("PROBE_LOG"), "a");
    DWORD mi = 0, mo = 0;
    GetConsoleMode(GetStdHandle(STD_INPUT_HANDLE), &mi); GetConsoleMode(GetStdHandle(STD_OUTPUT_HANDLE), &mo);
    fprintf(f, "mode %s: in=%04lx out=%04lx\n", argc > 1 ? argv[1] : "", mi, mo); fclose(f);
    return 0;
}
