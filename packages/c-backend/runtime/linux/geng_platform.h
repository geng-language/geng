/* Linux's half of `geng_sys.h`: the catch's jump restores the signal mask,
 * so a fault's handler jumping out leaves its signal unblocked, at a system
 * call per catch. */

#ifndef GENG_PLATFORM_H
#define GENG_PLATFORM_H

#include <setjmp.h>

typedef sigjmp_buf geng_jump;
#define GENG_SETJMP(j) sigsetjmp((j), 1)
#define GENG_LONGJMP(j) siglongjmp((j), 1)

#endif
