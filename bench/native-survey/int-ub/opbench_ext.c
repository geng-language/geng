#include <stdint.h>
#ifndef T
#define T int32_t
#define U uint32_t
#endif
T ext_add(T a, T b) { return (T) ((U) a + (U) b); }
