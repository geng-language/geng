#!/usr/bin/env python3
"""Rewrite an importer's qualified references `Alias.name` to the module each
name now lives in, adding `import M as A` for each, and keeping the old
import if anything still lives in the old module."""
import re
def requalify(path, alias, old_module, where_mod, mod_alias):
    """where_mod: name -> new module name; mod_alias: module name -> alias."""
    s=open(path).read()
    used=set()
    def sub(m):
        n=m.group(1)
        mod=where_mod.get(n)
        if mod is None or mod==old_module:
            used.add(old_module); return m.group(0)
        used.add(mod); return mod_alias[mod]+'.'+n
    s=re.sub(r'(?<![\w.])'+re.escape(alias)+r'\.([A-Za-z_]\w*)',sub,s)
    imp_re=re.compile(r'^import '+re.escape(old_module)+r' as '+re.escape(alias)+r'\b[^\n]*\n',re.M)
    m=imp_re.search(s); assert m,(path,'import')
    lines=[]
    for mod in sorted(used):
        if mod==old_module: lines.append(m.group(0).rstrip('\n'))
        else: lines.append('import '+mod+' as '+mod_alias[mod])
    s=s[:m.start()]+'\n'.join(lines)+'\n'+s[m.end():]
    # keep the import block sorted by module name
    block=re.search(r'(?:^import [^\n]*\n(?:[ \t]+[^\n]*\n)*)+',s,re.M)
    imps=re.findall(r'^import [^\n]*\n(?:[ \t]+[^\n]*\n)*',block.group(0),re.M)
    imps.sort(key=lambda i:i.split()[1])
    s=s[:block.start()]+''.join(imps)+s[block.end():]
    open(path,'w').write(s)
