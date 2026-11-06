/* Windows' half of `geng_sys.h` (geng-lang docs/m4-windows.md §WN14).
 *
 * The catch's jump restores the registers and nothing else. mingw-w64's
 * `setjmp` passes its frame to `_setjmp`, and `longjmp` then unwinds every
 * frame between through the system's exception unwinder, which the C a Geng
 * program is made of does not need, since no frame of it has anything to
 * undo. Given no frame, `longjmp` unwinds nothing (D1085). The compiler's own
 * `__builtin_setjmp` was tried first: built by clang, a `geng_crash` inside
 * the catch came back to it as if it had just been set, and ran the job
 * again, for ever. */

#ifndef GENG_PLATFORM_H
#define GENG_PLATFORM_H

#include <setjmp.h>

typedef jmp_buf geng_jump;
#define GENG_SETJMP(j) _setjmp((j), NULL)
#define GENG_LONGJMP(j) longjmp((j), 1)

#endif
