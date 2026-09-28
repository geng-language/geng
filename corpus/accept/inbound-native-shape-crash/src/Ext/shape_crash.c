/* A Geng value handed out as a Handle, as `inbound-round-trip`'s row does:
 * the slot it is handed, boxed (D515, D516). */
#include "geng.h"

void *shape_crash_out(geng_slot value) {
    return geng_handle_box(value);
}
