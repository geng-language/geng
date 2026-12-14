/* What the runtime asks of the operating system (geng-lang docs/m4-windows.md
 * §WN14, D1082): the shared runtime (`geng.c`, `geng_rt.c`) calls these, and
 * each platform defines them in a directory of its own, `linux/geng_sys.c`
 * and `windows/geng_sys.c`, which a build compiles the one of, with that
 * directory on the include path for its `geng_platform.h`. Nothing in the
 * shared files asks which platform it is on (D1078's rule, kept for the
 * runtime too).
 *
 * Internal to the runtime: a package's `src/Ext` C includes `geng.h`, never
 * this. */

#ifndef GENG_SYS_H
#define GENG_SYS_H

#include <stddef.h>
#include <stdint.h>

/* The catch's jump (`geng_catch`, D764): `geng_jump`, `GENG_SETJMP` and
 * `GENG_LONGJMP`, which are macros, since a `setjmp` cannot be wrapped in a
 * function that returns. */
#include "geng_platform.h"

/* MEMORY. A reservation of `bytes` of address space, or NULL. Its pages are
 * usable once `geng_sys_commit` has been called over them; `commit` asks for
 * the whole of it at once. On Linux every page is usable from the start and
 * takes memory when first written (`MAP_NORESERVE`); on Windows a page is
 * only usable once committed, and committed memory counts against the
 * machine's commit limit, so the nursery commits each chunk as it is first
 * taken. */
void *geng_sys_reserve(size_t bytes, int commit);
void geng_sys_commit(void *at, size_t bytes);

/* The writable static data of the executable or library holding `inside`,
 * each range handed to `each` (the minor collection's roots, D561). */
void geng_sys_statics(const void *inside, void (*each)(uintptr_t low, uintptr_t high));

/* A monotonic clock in nanoseconds, for `GENG_GC_PAUSES`. */
uint64_t geng_sys_clock_ns(void);

/* THE PROGRAM'S THREAD (D489). Runs `entry` on a thread with a 1 GiB stack
 * and answers its status. The thread calls `geng_program_stack` with its
 * stack's bounds before anything else, and a fault in its stack's guard
 * calls `geng_stack_exhausted`, which does not return. */
int geng_sys_program(int (*entry)(int argc, char **argv), int argc, char **argv);
void geng_program_stack(char *low, char *high);
_Noreturn void geng_stack_exhausted(void);

/* The frame of the innermost `geng_catch` open on this thread, or NULL. Every
 * frame below it is the job's, so the stack just below it is committed and
 * free to run on once the job's stack is exhausted (D1084). */
char *geng_catch_frame(void);

/* After a catch took the stack exhausted: what the recursion left of the
 * stack between `low` and `below`, the frame the catch is in, is given back,
 * and the guard is put back if the platform took it away. */
void geng_sys_stack_recovered(char *low, char *below);

/* A crash that cannot run anything else: `message` to standard error as it
 * is, and the process ends with status 1, with no exit handlers run. */
_Noreturn void geng_sys_die(const char *message, size_t length);

/* THE LOOP (D527 on Linux, D1075 on Windows). `geng_rt.c`'s scheduler keeps
 * the timers and the posts; the platform waits.
 *
 * `geng_sys_loop_prune` drops cancelled waits and answers whether any wait
 * left is loud, which the stall rule needs (D774). `geng_sys_loop_wait`
 * waits for at most `wait` ms, or without a limit when it is negative, and
 * hands on what happened. */
int geng_sys_loop_prune(void);
void geng_sys_loop_wait(double wait);

/* POSTS (D897). The queue is `geng_rt.c`'s, under `geng_sys_post_lock`. The
 * platform wakes the loop (`geng_sys_post_wake`, from any thread), and when
 * it is woken calls `geng_posts_ready`, which takes the queue.
 * `geng_sys_posts_open` makes the wake on the first post, answering 0 when it
 * cannot; `geng_sys_posts_arm` says whether any post is open and whether one
 * is owed something, which makes the wait loud; `geng_sys_posts_quiet` says
 * the second alone. */
void geng_sys_post_lock(void);
void geng_sys_post_unlock(void);
void geng_sys_post_wake(void);
int geng_sys_posts_open(void);
void geng_sys_posts_arm(int any, int loud);
void geng_sys_posts_quiet(int quiet);
void geng_posts_ready(void);

#endif
