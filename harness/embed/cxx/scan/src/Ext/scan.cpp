// harness/embed.py's C++ library check (geng-lang Dgmk70, ffi.md F9).

#include <stdexcept>
#include <string>
#include <vector>

#include "geng.h"
#include "geng_rows.h"

extern "C" void *scan_entries(int32_t n) {
    std::vector<std::pair<std::string, int>> spec;
    for (int k = 0; k < n; k++) spec.push_back({SCAN_PREFIX + std::to_string(k), k % 7 + 1});
    void *out = geng_array_of_pointers(static_cast<int32_t>(spec.size()));
    for (size_t k = 0; k < spec.size(); k++) {
        void *name = geng_string_from_utf8(spec[k].first.data(), spec[k].first.size());
        geng_array_set_pointer(out, static_cast<int32_t>(k), geng_Scan_Entry_new(name, spec[k].second));
    }
    return out;
}

extern "C" int32_t scan_number(void *text) {
    try {
        return std::stoi(std::string(reinterpret_cast<const char *>(geng_bytes_data(text)), static_cast<size_t>(geng_bytes_length(text))));
    } catch (const std::exception &) {
        return -1;
    }
}
