/* The embedding ABI's layers 0 and 2 (ffi.md F5) as the prototypes of
 * docs/m3-embed.md build them. Every name is prefixed by the library's
 * (EMBED_PREFIX, `probe` unless the build says otherwise), since two Geng
 * libraries in one process each have their own runtime (§EM8). */

#ifndef GENG_EMBED_TYPES_H
#define GENG_EMBED_TYPES_H

#include <stddef.h>
#include <stdint.h>

typedef enum {
    GENG_OK = 0,
    GENG_CRASH,           /* Debug.todo, an incomplete match, the stack exhausted */
    GENG_INVALID_HANDLE,  /* released, never made, or of another library */
    GENG_TYPE_ERROR,      /* a handle of the wrong type */
    GENG_NOT_INITIALIZED, /* before init, or after a crash the runtime cannot recover from */
    GENG_REENTRANT,       /* D20: a call from inside a call */
    GENG_BAD_UTF8,        /* a String handed in that is not UTF-8 */
    GENG_UNUSABLE,        /* D618, the runtime's (embed.py's `runtime` mode); the
                           * prototypes answer GENG_NOT_INITIALIZED for it */
} geng_status;

typedef uint64_t geng_handle;

#define EMBED_CAT2(a, b) a##_##b
#define EMBED_CAT(a, b) EMBED_CAT2(a, b)
#define EMBED(name) EMBED_CAT(EMBED_PREFIX, name)
#define EMBED_API __attribute__((visibility("default")))

#endif

/* The declarations, once for each prefix a unit includes this under. */
#ifndef EMBED_PREFIX
#define EMBED_PREFIX probe
#endif

EMBED_API geng_status EMBED(init)(void);
EMBED_API geng_status EMBED(last_error)(const char **message, size_t *length);
EMBED_API geng_status EMBED(release)(geng_handle h);
EMBED_API geng_status EMBED(string_from_utf8)(const uint8_t *bytes, size_t length, geng_handle *out);
/* Borrowed: valid until the next call into the library, or the handle's
 * release, whichever comes first. */
EMBED_API geng_status EMBED(string_to_utf8)(geng_handle s, const uint8_t **bytes, size_t *length);
/* For the prototypes' tests: a minor collection, and then a whole one. */
EMBED_API geng_status EMBED(collect)(void);
/* For the prototypes' measurements: counts since init. */
EMBED_API void EMBED(stats)(uint64_t *minors, uint64_t *majors, uint64_t *handles_live);
/* The runtime's only (embed.py's `runtime` mode), for `host unusable`. */
EMBED_API geng_status EMBED(crash_in_runtime)(void);
