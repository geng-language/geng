// c rows in C++ (geng-lang Dgmk70, ffi.md F9): geng.h and geng_rows.h as
// C++, each row extern "C", and no exception let out of one.

#include <cstring>
#include <stdexcept>
#include <string>
#include <vector>

#include "geng.h"
#include "geng_rows.h"
#include "catalog_scale.hpp"

#if __cplusplus < 202002L
#error "cxx-flags' -std=c++20 did not come after the build's -std=c++17"
#endif
#ifdef CATALOG_FROM_C
#error "c-flags reached the package's C++"
#endif

namespace {

// The library's own structure, as a C++ library would hold it.
struct PartSpec {
    std::string name;
    int count;
};

struct ShelfSpec {
    std::string name;
    std::vector<PartSpec> parts;
};

std::vector<ShelfSpec> stock(int n) {
    std::vector<ShelfSpec> out;
    for (int m = 0; m < n; m++) {
        ShelfSpec spec{"s" + std::to_string(m), {}};
        for (int k = 0; k < m % 4; k++) spec.parts.push_back({"p" + std::to_string(k), k + 1});
        out.push_back(spec);
    }
    return out;
}

void *string_of(const std::string &s) { return geng_string_from_utf8(s.data(), s.size()); }

std::string text_of(void *s) {
    return std::string(reinterpret_cast<const char *>(geng_bytes_data(s)), static_cast<size_t>(geng_bytes_length(s)));
}

} // namespace

// Geng values are made straight into a Geng array, which is on this stack:
// a std::vector of them would be memory the collector does not scan.
extern "C" void *catalog_shelves(int32_t n) {
    std::vector<ShelfSpec> specs = stock(n);
    void *shelves = geng_array_of_pointers(static_cast<int32_t>(specs.size()));
    for (size_t m = 0; m < specs.size(); m++) {
        const ShelfSpec &spec = specs[m];
        void *parts = geng_array_of_pointers(static_cast<int32_t>(spec.parts.size()));
        for (size_t k = 0; k < spec.parts.size(); k++) {
            void *part = geng_Catalog_Part_new(spec.parts[k].count, string_of(spec.parts[k].name));
            geng_array_set_pointer(parts, static_cast<int32_t>(k), part);
        }
        geng_array_set_pointer(shelves, static_cast<int32_t>(m), geng_Catalog_Shelf_new(string_of(spec.name), parts));
    }
    return shelves;
}

extern "C" void *catalog_describe(void *shelf) {
    std::string line = text_of(geng_Catalog_Shelf_name(shelf)) + ":";
    void *parts = geng_Catalog_Shelf_parts(shelf);
    for (int32_t k = 0; k < geng_array_length(parts); k++) {
        void *part = static_cast<void **>(geng_array_items(parts))[k];
        line += " " + text_of(geng_Catalog_Part_name(part)) + "[" + std::to_string(geng_Catalog_Part_count(part)) + "]";
    }
    return string_of(line);
}

// The failure is by the exception's type: what() is the C++ library's own
// text, which libstdc++ and libc++ do not agree on.
extern "C" geng_cancel catalog_parse_count(void *text, geng_wait *wait) {
    try {
        size_t used = 0;
        int count = std::stoi(text_of(text), &used);
        if (used != static_cast<size_t>(geng_bytes_length(text))) throw std::invalid_argument("trailing text");
        geng_succeed(wait, geng_slot_I4(count));
    } catch (const std::invalid_argument &) {
        geng_fail(wait, geng_slot_P(string_of("not a count")));
    } catch (const std::out_of_range &) {
        geng_fail(wait, geng_slot_P(string_of("too large")));
    }
    return geng_cancel{};
}

extern "C" int32_t catalog_scaled(int32_t n) { return catalog_scale(n); }

// catalog_linked_alias is defined by nothing but the link-flags'
// --defsym, which makes it catalog_linked_target: without them the link fails.
extern "C" int32_t catalog_linked_alias(void);

extern "C" int32_t catalog_linked_target(void) { return 42; }

extern "C" int32_t catalog_linked(geng_unit) { return catalog_linked_alias(); }
