import sys, os
d=sys.argv[1]; os.makedirs(d,exist_ok=True)
lines=0
for c in range(200):
    o=[f"final class M{c} {{"]
    for f in range(60):
        o+= [f"  static Object f{f}(Object a, int n) {{",
             "    int acc = 0;","    loop: while (true) {",f"      if (n == 0) return new R{f%5}(acc, a);",
             "      j1: {","        if ((n & 1) == 0) { acc = acc + n; break j1; }",f"        acc = acc ^ {f};","      }",
             f"      if (n > 100000) return M{(c+1)%200}.f{f}(a, n - 100000);","      n = n - 1; continue loop;","    }","  }"]
    o+=["}"]; lines+=len(o); open(f"{d}/M{c}.java","w").write("\n".join(o))
for r in range(5): open(f"{d}/R{r}.java","w").write(f"final class R{r} {{ final int x; final Object y; R{r}(int x, Object y) {{ this.x=x; this.y=y; }} }}")
print(lines,"lines")
