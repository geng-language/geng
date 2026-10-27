# MEASUREMENT ONLY (m4-visiterm.md §VA15): a built program's record updates of
# the named struct types written into the old record, as a compiler that
# trusted the ownership checker's proof that an affine record is used once
# could emit; a pointer field written passes the barrier an old object needs.
import re, sys
src, dst = sys.argv[1], sys.argv[2]
types = {"geng_r_Hf2fbc8ef357ad0de": ["f_back", "f_params", "f_replies", "f_saved", "f_screen", "f_styles"],
         "geng_r_base_I4__extent_P__rows_P": ["f_extent", "f_rows"]}
s = open(src).read()
count = 0
for t, ptrs in types.items():
    alloc = re.compile(r'struct ' + t + r' \*(geng_u_\w+) = geng_alloc\(sizeof \*\1, [^;]*\);\n((?:#line[^\n]*\n)?)(\s*)\*\1 = \*\(struct ' + t + r' \*\) (\w+);')
    def repl(m):
        global count
        count += 1
        return f'struct {t} *{m.group(1)} = (struct {t} *) {m.group(4)};\n{m.group(2)}{m.group(3)}(void) 0;'
    s = alloc.sub(repl, s)
    for p in ptrs:
        field = re.compile(r'^(\s*)(geng_u_\w+)->' + p + r' = ([^;]+);$', re.M)
        s = field.sub(lambda m: f'{m.group(1)}{m.group(2)}->{p} = {m.group(3)}; geng_write_barrier({m.group(2)}, &{m.group(2)}->{p}, {m.group(2)}->{p});', s)
open(dst, "w").write(s)
print(count, "updates in place")
