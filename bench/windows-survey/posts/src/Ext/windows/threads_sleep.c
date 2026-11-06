/* A thread's sleep on Windows. */

#define WIN32_LEAN_AND_MEAN

#include <stdint.h>
#include <windows.h>

void threads_sleep(int32_t ms) { Sleep((DWORD) ms); }
