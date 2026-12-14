/* What the generated header for bench/embed/lib's Main would say (ffi.md F5's
 * layer 1), written by hand for the prototypes of docs/m3-embed.md. */

#ifndef PROBE_H
#define PROBE_H

#include "geng_embed.h"

/* Built against internal/c-backend/runtime (embed.py's `runtime` mode), whose
 * geng_embed.h names these as the generator will. */
#ifdef GENG_LIBRARY
#define EMBED(name) GENG_EXPORT(name)
#define EMBED_API GENG_API
#endif

/* Geng: add1 : Int -> Int */
EMBED_API geng_status EMBED(add1)(int32_t n, int32_t *out);
/* Geng: fib : Int -> Int */
EMBED_API geng_status EMBED(fib)(int32_t n, int32_t *out);
/* Geng: churn : Int -> Int */
EMBED_API geng_status EMBED(churn)(int32_t n, int32_t *out);
/* Geng: build : Int -> Dict Int Int */
EMBED_API geng_status EMBED(build)(int32_t n, geng_handle *out);
/* Geng: lookup : Dict Int Int -> Int -> Int */
EMBED_API geng_status EMBED(lookup)(geng_handle dict, int32_t k, int32_t *out);
/* Geng: greet : String -> String */
EMBED_API geng_status EMBED(greet)(geng_handle name, geng_handle *out);
/* Geng: check : Int -> Int */
EMBED_API geng_status EMBED(check)(int32_t n, int32_t *out);
/* Geng: deep : Int -> Int */
EMBED_API geng_status EMBED(deep)(int32_t n, int32_t *out);
/* Geng: deepAlloc : Int -> String -> Int, called with "" */
EMBED_API geng_status EMBED(deepAlloc)(int32_t n, int32_t *out);
/* Geng: fromTable : Int -> Int */
EMBED_API geng_status EMBED(fromTable)(int32_t k, int32_t *out);

/* Geng: applyTwice : (Int -> Int) -> Int -> Int */
typedef geng_status (*probe_i32_i32)(void *ctx, int32_t arg, int32_t *out);
EMBED_API geng_status EMBED(fn_of_i32_i32)(probe_i32_i32 f, void *ctx, geng_handle *out);
EMBED_API geng_status EMBED(applyTwice)(geng_handle f, int32_t n, int32_t *out);

#endif
