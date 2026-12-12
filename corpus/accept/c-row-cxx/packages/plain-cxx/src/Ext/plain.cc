// A .cc file, in a package with no [native] table (Dgmk70).

#include <numeric>
#include <vector>

#include "geng.h"
#include "geng_rows.h"

extern "C" int32_t plaincxx_sum_to(int32_t n) {
    std::vector<int32_t> v(static_cast<size_t>(n));
    std::iota(v.begin(), v.end(), 1);
    return std::accumulate(v.begin(), v.end(), 0);
}
