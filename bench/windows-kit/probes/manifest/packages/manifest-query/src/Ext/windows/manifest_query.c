/* What the runtime's manifest changes (geng-lang m4-windows.md Dnene1). */

#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include "geng.h"

geng_cancel manifest_query_acp(geng_wait *wait) {
    geng_succeed(wait, geng_slot_I4((int32_t) GetACP()));
    return (geng_cancel) {0};
}

geng_cancel manifest_query_long_paths(geng_wait *wait) {
    typedef BOOLEAN (WINAPI *query)(void);
    query q = (query) (void (*)(void)) GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "RtlAreLongPathsEnabled");
    geng_succeed(wait, geng_slot_I4(q == NULL ? -1 : q() ? 1 : 0));
    return (geng_cancel) {0};
}
