/* C beside the C++, given the [native] table's c-flags (Dgmk70). */

#include "geng.h"
#include "geng_rows.h"

#ifndef CATALOG_FROM_C
#error "c-flags did not reach the package's C"
#endif
#ifdef CATALOG_SCALE
#error "cxx-flags reached the package's C"
#endif

int32_t catalog_from_c(int32_t n) { return n + CATALOG_FROM_C; }
