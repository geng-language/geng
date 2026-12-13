// `Parts.Extra.extra`, in a module the program does not import, in C++: its
// file is compiled all the same, by the C++ compiler (geng-lang Dgmk77).

#include "geng.h"
#include "geng_rows.h"

extern "C" void *parts_extra(int32_t n) { return geng_Parts_Extra_Extra_new(n, n + 1); }
