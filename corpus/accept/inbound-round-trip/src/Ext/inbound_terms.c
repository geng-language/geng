/* A Geng value handed out as a Handle, for Case.geng's round trips: `out`'s
 * type is a variable, so the row is handed a slot (D515), and a Handle that
 * holds a Geng value is a box of one (D516). */
#include "geng.h"

void *inbound_terms_out(geng_slot value) {
    return geng_handle_box(value);
}
