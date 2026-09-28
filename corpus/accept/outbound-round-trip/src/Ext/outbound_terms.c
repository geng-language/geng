/* A Handle handed straight back, for Case.geng's round trips: what arrives is
 * the box `outbound` made of the value (D516), and it goes on to `inbound`. */
#include "geng.h"

void *outbound_terms_keep(void *term) {
    return term;
}
