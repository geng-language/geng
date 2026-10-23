/* `ZlibCrc.crc32`: zlib's own crc32, which this package's [native] table links
 * (geng-lang D890). <zlib.h> is found only through zlib's --cflags. */

#include "geng.h"

#include <zlib.h>

geng_cancel zlib_crc_crc32(void *bytes, geng_wait *wait) {
    geng_bytes *b = bytes;
    uLong crc = crc32(0L, Z_NULL, 0);
    crc = crc32(crc, b->data, (uInt) b->length);
    geng_succeed(wait, geng_slot_I4((int32_t) (uint32_t) crc));
    return (geng_cancel) {0};
}
