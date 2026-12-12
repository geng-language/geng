// Found through the package's [native] include-directories (Dgmk70).
#pragma once

template <typename T> constexpr T catalog_scale(T n) { return n * CATALOG_SCALE; }
