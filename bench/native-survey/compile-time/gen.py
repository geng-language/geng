#!/usr/bin/env python3
"""Synthetic C shaped like Generate.LowC's output (compare
.spike-work/out/*/spike.c), for timing C compilers on a large program.

    gen.py OUTDIR LINES UNITS

writes OUTDIR/geng_gen.h and OUTDIR/unit_<k>.c for k < UNITS, ~LINES lines of
function bodies in total. Each function is one Low binding: a switch over a
custom type's tag with a case per constructor, a join point written as a label
and a goto, calls to earlier functions, constructor calls through geng_alloc,
the i32/f64 primitives, and a closure built and called through a cast code
pointer. With UNITS == 1 every function is `static` (the spike's layout); with
more, functions are extern and the header declares them all, so each unit sees
every prototype and none of the other units' bodies.
"""
import os, random, sys

out, target, units = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rng = random.Random(1)
os.makedirs(out, exist_ok=True)

HEADER = r'''#include <stdint.h>
#include <stddef.h>
void *geng_alloc(size_t);
_Noreturn void geng_crash(const char *);
typedef struct geng_closure { void *code; char env[]; } geng_closure;
static inline int32_t geng_prim_i32_add(int32_t a, int32_t b) { return (int32_t) ((uint32_t) a + (uint32_t) b); }
static inline int32_t geng_prim_i32_sub(int32_t a, int32_t b) { return (int32_t) ((uint32_t) a - (uint32_t) b); }
static inline int32_t geng_prim_i32_mul(int32_t a, int32_t b) { return (int32_t) ((uint32_t) a * (uint32_t) b); }
static inline int32_t geng_prim_i32_lt(int32_t a, int32_t b) { return a < b ? 1 : 0; }
static inline int32_t geng_prim_i32_eq(int32_t a, int32_t b) { return a == b ? 1 : 0; }
static inline int32_t geng_prim_i32_div(int32_t a, int32_t b) { if (b == -1) return (int32_t) (0u - (uint32_t) a); return a / b; }
static inline double geng_prim_f64_add(double a, double b) { return a + b; }
static inline double geng_prim_f64_mul(double a, double b) { return a * b; }
'''
NTYPES = 40
types = []
for t in range(NTYPES):
    nctor = rng.randint(2, 5)
    ctors = []
    for c in range(nctor):
        fields = [rng.choice(["int32_t", "double", f"struct geng_d{rng.randrange(NTYPES)} *"]) for _ in range(rng.randint(0, 3))]
        ctors.append(fields)
    types.append(ctors)

def type_decls():
    s = []
    for t in range(NTYPES):
        s.append(f"struct geng_d{t};")
    for t, ctors in enumerate(types):
        s.append(f"struct geng_d{t} {{\n    int32_t tag;\n    union {{")
        for c, fields in enumerate(ctors):
            if fields:
                fs = " ".join(f"{ty} f{i};" for i, ty in enumerate(fields))
                s.append(f"        struct {{ {fs} }} c{c};")
        s.append("        char geng_empty;\n    } payload;\n};")
        for c, fields in enumerate(ctors):
            params = ", ".join(f"{ty} f{i}" for i, ty in enumerate(fields)) or "void"
            body = "".join(f" it->payload.c{c}.f{i} = f{i};" for i in range(len(fields)))
            s.append(f"static inline struct geng_d{t} *geng_new_d{t}_{c}({params}) {{ struct geng_d{t} *it = geng_alloc(sizeof *it); it->tag = {c};{body} return it; }}")
    return "\n".join(s)

# Plan functions: each takes (closure self, struct geng_dT *x, int32_t n) and returns int32_t.
funcs = []
lines = 0
k = 0
while lines < target:
    t = rng.randrange(NTYPES)
    body = []
    ctors = types[t]
    body.append("    (void) geng_self;")
    body.append("    int32_t v_acc = v_n;")
    body.append("    int32_t geng_t_1;")
    body.append("    switch (v_x->tag) {")
    for c, fields in enumerate(ctors):
        body.append(f"    case {c}: {{")
        for i, ty in enumerate(fields):
            if ty == "int32_t":
                body.append(f"        v_acc = geng_prim_i32_add(v_acc, v_x->payload.c{c}.f{i});")
            elif ty == "double":
                body.append(f"        v_acc = geng_prim_i32_add(v_acc, (int32_t) (geng_prim_f64_mul(v_x->payload.c{c}.f{i}, 0.5) > 1.0));")
            elif k > 0:
                callee = rng.randrange(k)
                ft = funcs[callee]
                # only call a function over the same pointee type
                pointee = int(ty.split("geng_d")[1].split()[0])
                if ft == pointee:
                    body.append(f"        v_acc = geng_prim_i32_add(v_acc, geng_fn{callee}(NULL, v_x->payload.c{c}.f{i}, v_acc));")
                else:
                    body.append(f"        if (v_x->payload.c{c}.f{i}->tag == 0) v_acc = geng_prim_i32_sub(v_acc, 1);")
        # a join point: a counted loop as a label and a goto (D82)
        if rng.random() < 0.5:
            body.append(f"        int32_t v_i{c} = 0;")
            body.append(f"    geng_join_{c}:;")
            body.append(f"        if (geng_prim_i32_lt(v_i{c}, geng_prim_i32_div(v_n, 7)) == 1) {{")
            body.append(f"            v_acc = geng_prim_i32_mul(v_acc, 31);")
            body.append(f"            v_i{c} = geng_prim_i32_add(v_i{c}, 1);")
            body.append(f"            goto geng_join_{c};")
            body.append(f"        }}")
        # construct a value of this type and recurse on it at a smaller n
        c2 = rng.randrange(len(ctors))
        args = []
        for ty in ctors[c2]:
            if ty == "int32_t": args.append("v_acc")
            elif ty == "double": args.append("(double) v_acc")
            else: args.append("NULL")
        body.append(f"        struct geng_d{t} *v_y{c} = geng_new_d{t}_{c2}({', '.join(args)});")
        body.append(f"        (void) v_y{c};")
        if rng.random() < 0.3:
            body.append(f"        geng_closure *v_k{c} = geng_alloc(sizeof *v_k{c} + sizeof(int32_t));")
            body.append(f"        v_k{c}->code = (void *) geng_lam{k};")
            body.append(f"        *(int32_t *) v_k{c}->env = v_acc;")
            body.append(f"        v_acc = ((int32_t (*)(geng_closure *, int32_t)) v_k{c}->code)(v_k{c}, v_acc);")
        body.append(f"        geng_t_1 = v_acc;")
        body.append(f"        break;")
        body.append(f"    }}")
    body.append('    default: geng_crash("incomplete match");')
    body.append("    }")
    body.append("    return geng_t_1;")
    funcs.append(t)
    fn = "\n".join(body)
    k_lines = len(body) + 8
    funcs[-1] = t
    globals().setdefault("bodies", []).append((t, fn))
    lines += k_lines
    k += 1

static = "static " if units == 1 else ""
with open(os.path.join(out, "geng_gen.h"), "w") as h:
    h.write(HEADER)
    h.write(type_decls() + "\n")
    for i, (t, _) in enumerate(bodies):
        h.write(f"{static}int32_t geng_fn{i}(geng_closure *geng_self, struct geng_d{t} *v_x, int32_t v_n);\n")
        h.write(f"{static}int32_t geng_lam{i}(geng_closure *geng_self, int32_t v_z);\n")
per = (len(bodies) + units - 1) // units
total = 0
for u in range(units):
    with open(os.path.join(out, f"unit_{u}.c"), "w") as f:
        f.write('#include "geng_gen.h"\n')
        for i in range(u * per, min(len(bodies), (u + 1) * per)):
            t, fn = bodies[i]
            f.write(f"{static}int32_t geng_lam{i}(geng_closure *geng_self, int32_t v_z) {{\n"
                    f"    return geng_prim_i32_add(v_z, *(int32_t *) geng_self->env);\n}}\n\n")
            f.write(f"{static}int32_t geng_fn{i}(geng_closure *geng_self, struct geng_d{t} *v_x, int32_t v_n) {{\n{fn}\n}}\n\n")
        # Every emitted function is reachable in a linked program (Core.Program
        # emits only what the root reaches), so each unit exports a table of
        # its own: nothing here is dead code for the compiler to drop.
        f.write(f"void *const geng_table_{u}[] = {{\n")
        for i in range(u * per, min(len(bodies), (u + 1) * per)):
            f.write(f"    (void *) geng_fn{i}, (void *) geng_lam{i},\n")
        f.write("};\n")
print(f"{len(bodies)} functions in {units} unit(s)")
