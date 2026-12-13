// VARS_SCALE comes from the include directory ${GENG_CORPUS_VARS_DIR}/include
// and VARS_FROM_ENV from the c-flags' ${GENG_CORPUS_VARS_VALUE} (Dgmk74):
// without them this does not compile.

#include "geng.h"
#include "geng_rows.h"
#include "vars_scale.h"

int32_t vars_value(int32_t n) { return n * VARS_SCALE + VARS_FROM_ENV; }
