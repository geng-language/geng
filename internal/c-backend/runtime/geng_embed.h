/* The embedding runtime's names (docs/m3-embed.md §EM16): what a library's
 * generated exports call, and what geng.c calls back. Compiled only into a
 * library, a build with `GENG_LIBRARY` defined to the library's name, which
 * prefixes every name a host sees (D617): `-DGENG_LIBRARY=probe` makes
 * `probe_init`.
 *
 * Every symbol here is hidden, as the whole runtime is in a library (D617);
 * only a name declared with GENG_API is a host's to call. */

#ifndef GENG_EMBED_H
#define GENG_EMBED_H

#include <stddef.h>
#include <stdint.h>

/* ffi.md F5's statuses, in the order the survey's hosts numbered them, and
 * D618's last. */
typedef enum {
    GENG_OK = 0,
    GENG_CRASH,           /* Debug.todo, an incomplete match, the stack exhausted */
    GENG_INVALID_HANDLE,  /* released, never made, or of another library */
    GENG_TYPE_ERROR,      /* a handle of the wrong type */
    GENG_NOT_INITIALIZED, /* a call before init */
    GENG_REENTRANT,       /* D20: a call from inside a call */
    GENG_BAD_UTF8,        /* a String handed in that is not UTF-8 */
    GENG_UNUSABLE,        /* D618: a crash inside the runtime left its heap half done */
} geng_status;

/* F4: an index and a generation, never a pointer. */
typedef uint64_t geng_handle;

#define GENG_EMBED_CAT2(a, b) a##_##b
#define GENG_EMBED_CAT(a, b) GENG_EMBED_CAT2(a, b)
/* A host's name for `name`: the library's, prefixed (D617). */
#define GENG_EXPORT(name) GENG_EMBED_CAT(GENG_LIBRARY, name)
#define GENG_API __attribute__((visibility("default")))

/* The handle types every library has; a generated one numbers its own types
 * after them. */
#define GENG_HANDLE_STRING 1u
#define GENG_HANDLE_BYTES 2u
#define GENG_HANDLE_FIRST_GENERATED 3u

/* LAYER 1's side: each export is a job, run on the library's stack behind
 * D20's lock, its crash the call's status (D21). */
typedef void (*geng_embed_job)(void *);
geng_status geng_embed_enter(geng_embed_job job, void *arg);
/* D633: a job that reads and allocates nothing a collection could move, a
 * handle's release, a String's bytes, a tag or a field. From inside a host
 * function it runs there and then, on the host's stack, while the call that
 * called the host function waits; from anywhere else it is entered as any
 * job is. */
geng_status geng_embed_read(geng_embed_job job, void *arg);
geng_handle geng_embed_handle_new(void *value, uint32_t type);
geng_status geng_embed_handle_get(geng_handle h, uint32_t type, void **out);
/* A host's function, called back from Geng: run on the host's own stack
 * (D615), since a host may hold that its code runs there. */
void geng_embed_on_host(geng_embed_job job, void *arg);

/* GENG.C'S side, which geng.c calls under GENG_LIBRARY. */
void geng_embed_crash(const char *where, const char *message, int length);
void geng_embed_slow_enter(void);
void geng_embed_slow_leave(void);
void geng_embed_minor_roots(void *(*forward)(void *));
void geng_embed_push_roots(void);

/* And geng.c's, which this calls: Boehm and the nursery started with the
 * library's stack as the only one, and a minor and a whole collection. */
void geng_library_start(char *stack_high);
void geng_library_collect(void);
uint64_t geng_nursery_minors(void);
/* A call that crashed back to the boundary: any `geng_catch` it was inside is
 * gone with its frames (D764). */
void geng_library_crashed(void);

/* LAYER 0 (ffi.md F5, prefixed by D617). */
GENG_API geng_status GENG_EXPORT(init)(void);
GENG_API geng_status GENG_EXPORT(last_error)(const char **message, size_t *length);
GENG_API geng_status GENG_EXPORT(release)(geng_handle h);
GENG_API geng_status GENG_EXPORT(string_from_utf8)(const uint8_t *bytes, size_t length, geng_handle *out);
/* Borrowed: valid until the handle's release, whatever is called meanwhile,
 * from this thread or another (D635): an old String's own bytes, or a young
 * one's copied for the handle (D639). */
GENG_API geng_status GENG_EXPORT(string_to_utf8)(geng_handle s, const uint8_t **bytes, size_t *length);

#ifdef GENG_EMBED_PROBES
/* For a harness: a minor collection and then a whole one, and counts since
 * init. Not in a library a person builds. */
GENG_API geng_status GENG_EXPORT(collect)(void);
GENG_API void GENG_EXPORT(stats)(uint64_t *minors, uint64_t *majors, uint64_t *handles_live);
/* A crash inside the runtime's slow path, as a fault in Boehm's own code
 * would be, which leaves the library unusable (D618). */
GENG_API geng_status GENG_EXPORT(crash_in_runtime)(void);
#endif

#endif
