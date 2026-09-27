/* fma.c's three functions without stdio, for cross-compiling to asm only. */
static inline double geng_prim_f64_mul(double a, double b) { return a * b; }
static inline double geng_prim_f64_add(double a, double b) { return a + b; }
double direct(double a, double b, double c) { return a * b + c; }
double prims(double a, double b, double c) { return geng_prim_f64_add(geng_prim_f64_mul(a, b), c); }
double stmts(double a, double b, double c) { double t = a * b; double r = t + c; return r; }
