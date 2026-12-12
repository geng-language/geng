// harness/embed.py's C++ host (geng-lang Dgmk70, ffi.md F9): a library whose
// rows are C++, its header included by C++, called from THREADS std::threads
// ROUNDS times each, every answer held to the first.
//
//     ./cxxhost THREADS ROUNDS

#include "scan.h"

#include <cstdio>
#include <cstdlib>
#include <optional>
#include <string>
#include <thread>
#include <vector>

static std::optional<std::string> summary(int32_t n) {
    geng_handle s = 0;
    const uint8_t *bytes = nullptr;
    size_t length = 0;
    if (scan_summary(n, &s) != GENG_OK || scan_string_to_utf8(s, &bytes, &length) != GENG_OK) return std::nullopt;
    std::string out(reinterpret_cast<const char *>(bytes), length);
    if (scan_release(s) != GENG_OK) return std::nullopt;
    return out;
}

int main(int argc, char **argv) {
    if (argc != 3) return std::fprintf(stderr, "usage: cxxhost THREADS ROUNDS\n"), 2;
    int threads = std::atoi(argv[1]), rounds = std::atoi(argv[2]);
    if (scan_init() != GENG_OK) return std::fprintf(stderr, "init failed\n"), 1;
    std::optional<std::string> first = summary(200000);
    if (!first) return std::fprintf(stderr, "the first call failed\n"), 1;
    std::fputs(first->c_str(), stdout);
    std::fflush(stdout);
    std::vector<std::thread> running;
    std::vector<int> failed(static_cast<size_t>(threads), 0);
    for (int t = 0; t < threads; t++)
        running.emplace_back([&, t] {
            for (int r = 0; r < rounds; r++)
                if (summary(200000) != first) failed[static_cast<size_t>(t)] = 1;
        });
    for (std::thread &t : running) t.join();
    for (int f : failed)
        if (f) return std::fprintf(stderr, "a thread was answered what the first call was not\n"), 1;
    return 0;
}
