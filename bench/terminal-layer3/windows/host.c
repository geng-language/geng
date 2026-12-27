#include <windows.h>
#include <stdio.h>
#include <string.h>
static HANDLE outRead; static volatile LONG sawReady;
static DWORD WINAPI pump(LPVOID p) {
    char buf[4096], hist[8] = {0}; DWORD n;
    while (ReadFile(outRead, buf, sizeof buf, &n, NULL) && n) {
        for (DWORD i = 0; i < n; i++) {
            memmove(hist, hist + 1, 4); hist[4] = buf[i];
            if (!memcmp(hist, "ready", 5)) InterlockedIncrement(&sawReady);
        }
    }
    return 0;
}
static HANDLE start(HPCON pc, wchar_t *cmd) {
    STARTUPINFOEXW si; ZeroMemory(&si, sizeof si); si.StartupInfo.cb = sizeof si;
    si.StartupInfo.dwFlags = STARTF_USESTDHANDLES;
    SIZE_T sz = 0; InitializeProcThreadAttributeList(NULL, 1, 0, &sz);
    si.lpAttributeList = HeapAlloc(GetProcessHeap(), 0, sz);
    InitializeProcThreadAttributeList(si.lpAttributeList, 1, 0, &sz);
    UpdateProcThreadAttribute(si.lpAttributeList, 0, PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE, pc, sizeof pc, NULL, NULL);
    PROCESS_INFORMATION pi;
    if (!CreateProcessW(NULL, cmd, NULL, NULL, FALSE, EXTENDED_STARTUPINFO_PRESENT, NULL, NULL, &si.StartupInfo, &pi)) {
        printf("CreateProcess failed %lu\n", GetLastError()); return NULL; }
    CloseHandle(pi.hThread); return pi.hProcess;
}
/* host.exe ACTION CMD [CMD2]: runs CMD on a fresh 80x24 pseudo console; at
   "ready" types a, ^C, Up, or resizes, or closes the console; then runs CMD2
   on the same console. */
static wchar_t dir[MAX_PATH], buf1[2048], buf2[2048];
static wchar_t *build(wchar_t *out, const wchar_t *spec) {
    /* child:HOW, cmd:HOW, ps:HOW, mode:TAG */
    const wchar_t *how = wcschr(spec, L':') + 1;
    if (!wcsncmp(spec, L"child:", 6)) swprintf(out, 2048, L"\"%ls\\child.exe\" %ls", dir, how);
    else if (!wcsncmp(spec, L"mode:", 5)) swprintf(out, 2048, L"\"%ls\\mode.exe\" %ls", dir, how);
    else if (!wcsncmp(spec, L"cmd:", 4)) swprintf(out, 2048, L"cmd.exe /c \"\"%ls\\child.exe\" %ls & \"%ls\\mode.exe\" in-cmd\"", dir, how, dir);
    else swprintf(out, 2048, L"powershell.exe -NoProfile -Command \"& '%ls\\child.exe' %ls; & '%ls\\mode.exe' in-powershell\"", dir, how, dir);
    return out;
}
int wmain(int argc, wchar_t **argv) {
    GetModuleFileNameW(NULL, dir, MAX_PATH); *wcsrchr(dir, L'\\') = 0;
    HANDLE inRead, inWrite, outWrite;
    CreatePipe(&inRead, &inWrite, NULL, 0); CreatePipe(&outRead, &outWrite, NULL, 0);
    HPCON pc; COORD size = {80, 24};
    HRESULT hr = CreatePseudoConsole(size, inRead, outWrite, 0, &pc);
    if (hr != S_OK) { printf("CreatePseudoConsole %lx\n", hr); return 1; }
    CreateThread(NULL, 0, pump, NULL, 0, NULL);
    HANDLE p = start(pc, build(buf1, argv[2]));
    DWORD t0 = GetTickCount();
    while (!sawReady && GetTickCount() - t0 < 5000) Sleep(20);
    Sleep(300);
    DWORD w;
    if (!wcscmp(argv[1], L"type")) WriteFile(inWrite, "a\x03\x1b[A", 5, &w, NULL);
    if (!wcscmp(argv[1], L"resize")) { COORD s2 = {100, 30}; ResizePseudoConsole(pc, s2); }
    if (!wcscmp(argv[1], L"close")) { ClosePseudoConsole(pc); pc = NULL; }
    DWORD r = WaitForSingleObject(p, 15000); DWORD code = 0; GetExitCodeProcess(p, &code);
    printf("first: wait %lu exit %lx\n", r, code);
    if (pc && argc > 3) {
        HANDLE q = start(pc, build(buf2, argv[3])); WaitForSingleObject(q, 5000); GetExitCodeProcess(q, &code);
        printf("second: exit %lx\n", code);
    }
    if (pc) ClosePseudoConsole(pc);
    return 0;
}
