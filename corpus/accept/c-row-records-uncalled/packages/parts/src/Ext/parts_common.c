/* A helper the rows of `Parts` share, which makes `Note` records, a type
 * only `Parts.note` answers: a program that calls only `Parts.answer`
 * still compiles it (geng-lang Dgmk77). */

#include "geng.h"
#include "geng_rows.h"
#include "parts_common.h"

int32_t parts_notes(int32_t n) { return n % 3; }

void *parts_note_at(int32_t line) {
    return geng_Parts_Note_new(line > 10 ? geng_Parts_Level_High : geng_Parts_Level_Low, line);
}
