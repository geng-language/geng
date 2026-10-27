# MEASUREMENT ONLY (m4-visiterm.md §VA16): inplace_records.py's rewrite at
# chosen sites, numbered in the order it finds them, `Term`'s first.
#
# usage: inplace_sites.py PROGRAM_C OUT_C SITES
#   SITES is `all` or a comma list of indices; how many sites the build has
#   goes to stderr. One site at a time is how §VA16 found the update whose
#   old record is read after it.
import re, sys
src, dst, sel = sys.argv[1], sys.argv[2], sys.argv[3]
types = {"geng_r_Hf2fbc8ef357ad0de": ["f_back", "f_params", "f_replies", "f_saved", "f_screen", "f_styles"],
         "geng_r_base_I4__extent_P__rows_P": ["f_extent", "f_rows"]}
s = open(src).read()
idx = [0]
want = None if sel == "all" else set(int(x) for x in sel.split(",") if x)
done = []
for t, ptrs in types.items():
    alloc = re.compile(r'struct ' + t + r' \*(geng_u_\w+) = geng_alloc\(sizeof \*\1, [^;]*\);\n((?:#line[^\n]*\n)?)(\s*)\*\1 = \*\(struct ' + t + r' \*\) (\w+);')
    def repl(m):
        i = idx[0]; idx[0] += 1
        if want is not None and i not in want:
            return m.group(0)
        done.append(m.group(1))
        return f'struct {t} *{m.group(1)} = (struct {t} *) {m.group(4)};\n{m.group(2)}{m.group(3)}(void) 0;'
    s = alloc.sub(repl, s)
    for p in ptrs:
        field = re.compile(r'^(\s*)(geng_u_\w+)->' + p + r' = ([^;]+);$', re.M)
        s = field.sub(lambda m: f'{m.group(1)}{m.group(2)}->{p} = {m.group(3)}; geng_write_barrier({m.group(2)}, &{m.group(2)}->{p}, {m.group(2)}->{p});' if m.group(2) in done else m.group(0), s)
open(dst, "w").write(s)
print(idx[0], "sites,", len(done), "in place", file=sys.stderr)
