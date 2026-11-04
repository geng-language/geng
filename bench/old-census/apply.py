#!/usr/bin/env python3
"""Puts the old-object census into a build's copy of the runtime.

    ./apply.py DIR.native-build
    sh DIR.native-build/compile.sh OUT -DGENG_OLD_CENSUS -fno-omit-frame-pointer

DIR.native-build is what `geng make --debug-info` keeps (m4-profile.md
D1002). Its geng.h and geng.c are edited in place; every hook is under
GENG_OLD_CENSUS, so the directory still builds the program as it was without
the flag. See census.inc for what is counted.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def edit(text: str, old: str, new: str, count: int = 1) -> str:
    found = text.count(old)
    if found != count:
        sys.exit(f"!! expected {count} of {old!r}, found {found}")
    return text.replace(old, new)


def main() -> None:
    build = Path(sys.argv[1])
    h = (build / "geng.h").read_text()
    if "GENG_OLD_CENSUS" in h:
        sys.exit(f"!! {build} already has the census")
    h = edit(
        h,
        "static inline void *geng_alloc(size_t bytes, geng_header header) { GENG_ALLOC_INLINE(bytes, header, 0); }\n"
        "static inline void *geng_alloc_atomic(size_t bytes, geng_header header) { GENG_ALLOC_INLINE(bytes, header, 1); }\n",
        "#ifdef GENG_OLD_CENSUS\n"
        "static inline void *geng_alloc_inner(size_t bytes, geng_header header, int atomic) { GENG_ALLOC_INLINE(bytes, header, atomic); }\n"
        "void *geng_alloc(size_t bytes, geng_header header);\n"
        "void *geng_alloc_atomic(size_t bytes, geng_header header);\n"
        "#else\n"
        "static inline void *geng_alloc(size_t bytes, geng_header header) { GENG_ALLOC_INLINE(bytes, header, 0); }\n"
        "static inline void *geng_alloc_atomic(size_t bytes, geng_header header) { GENG_ALLOC_INLINE(bytes, header, 1); }\n"
        "#endif\n",
    )
    (build / "geng.h").write_text(h)

    c = (build / "geng.c").read_text()
    hooks = (
        "#ifdef GENG_OLD_CENSUS\n"
        "static void census_entered(void *it, size_t bytes, geng_header header, int cause, uint32_t site);\n"
        "static void census_promoted(void *young, void *copy, size_t bytes, geng_header header);\n"
        "static void census_freed(void *block);\n"
        "static uint32_t census_site_here(void);\n"
        "static void census_start(void);\n"
        "static uint32_t census_cur;\n"
        "#define CENSUS(x) x\n"
        "#else\n"
        "#define CENSUS(x) ((void) 0)\n"
        "#endif\n"
    )
    c = edit(c, "/* An object in Boehm, the old generation. */\n", hooks + "/* An object in Boehm, the old generation. */\n")
    # Born old: too large for a chunk, ANY, or the nursery full.
    c = edit(c, "        N.any_bytes += bytes;\n        any_register(it);\n",
             "        N.any_bytes += bytes;\n        any_register(it);\n        CENSUS(census_entered(it, bytes, header, 2, census_cur));\n")
    c = edit(c, "    N.large += bytes;\n", "    N.large += bytes;\n    CENSUS(census_entered(it, bytes, header, 1, census_cur));\n")
    c = edit(c, "    N.old_bytes += bytes;\n",
             "    N.old_bytes += bytes;\n    CENSUS(census_entered(it, bytes, header, 3, census_cur ? census_cur : census_site_here()));\n")
    # Promoted.
    c = edit(c, "    N.promoted += keep;\n", "    N.promoted += keep;\n    CENSUS(census_promoted(object, copy, keep, trimmed));\n")
    c = edit(c, "            N.promoted += own;\n            return copy;\n",
             "            N.promoted += own;\n            CENSUS(census_promoted(object, copy, own, GENG_HEADER_BYTES(own)));\n            return copy;\n")
    c = edit(c, "            N.promoted += own;\n            if (!flat)",
             "            N.promoted += own;\n            CENSUS(census_promoted(object, copy, own, GENG_HEADER_ARRAY));\n            if (!flat)")
    c = edit(c, "    N.promoted += body;\n    if (!atomic) PUSH(N.copied, ((old_object) {copy, h}));\n",
             "    N.promoted += body;\n    CENSUS(census_promoted(object, copy, body, h));\n    if (!atomic) PUSH(N.copied, ((old_object) {copy, h}));\n")
    # Dropped (D1026, D1031).
    c = edit(c, "    GC_free(buffer);\n    dropped_buffers++;", "    CENSUS(census_freed(buffer));\n    GC_free(buffer);\n    dropped_buffers++;")
    c = edit(c, "    GC_free(block);\n    dropped_owned++;", "    CENSUS(census_freed(block));\n    GC_free(block);\n    dropped_owned++;")
    # Outgrown (D1051).
    c = edit(c, "    GC_free(old);\n    outgrown_buffers++;", "    CENSUS(census_freed(old));\n    GC_free(old);\n    outgrown_buffers++;")
    # An accumulator's outgrown buffer (D1056).
    c = edit(c, "    GC_free(block);\n    appended_buffers++;", "    CENSUS(census_freed(block));\n    GC_free(block);\n    appended_buffers++;")
    # Started after the nursery's reservation.
    c = edit(c, "    geng_nursery_span = RESERVE;\n    take_stock();\n", "    geng_nursery_span = RESERVE;\n    CENSUS(census_start());\n    take_stock();\n")
    c += "\n#ifdef GENG_OLD_CENSUS\n" + (HERE / "census.inc").read_text().replace("static uint32_t census_cur;\n", "") + "#endif\n"
    (build / "geng.c").write_text(c)
    print(f"census hooks in {build}")


if __name__ == "__main__":
    main()
