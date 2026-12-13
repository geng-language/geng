/* `Parts.report` and `Parts.note`, rows the program does not call, whose
 * file is compiled all the same: it makes a custom type's constructors and
 * a record through the shared helper (geng-lang Dgmk77). */

#include "geng.h"
#include "geng_rows.h"
#include "parts_common.h"

void *parts_report(int32_t n) { return n == 0 ? geng_Parts_Report_Clean_new() : geng_Parts_Report_Count_new(n); }

void *parts_note(int32_t n) { return parts_note_at(n); }
