/* `Parts.answer`, the row the program calls (geng-lang Dgmk77). */

#include "geng.h"
#include "geng_rows.h"
#include "parts_common.h"

void *parts_answer(int32_t n) { return geng_Parts_Reply_new(n * 2, parts_notes(n)); }
