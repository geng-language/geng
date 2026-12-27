import json, sys, re
log = json.load(open(sys.argv[1]))
reads = [(t, bytes.fromhex(h)) for t, h in log]
print('reads', len(reads), 'bytes', sum(len(b) for _, b in reads))
# a read that ends inside an escape sequence: find the last ESC and check if a sequence is complete after it
def ends_inside(b):
    i = b.rfind(b'\x1b')
    if i < 0: return False
    tail = b[i:]
    if tail == b'\x1b': return True
    if tail.startswith(b'\x1b['):
        return not re.fullmatch(rb'\x1b\[[0-?]*[ -/]*[@-~]', tail)
    return False
gaps = []
for k in range(len(reads) - 1):
    if ends_inside(reads[k][1]):
        gaps.append((reads[k+1][0] - reads[k][0], reads[k][1][-12:], k))
print('reads ending inside a sequence', len(gaps))
lone = [g for g in gaps if g[1].endswith(b'\x1b')]
print('of them ending in a lone ESC', len(lone))
if gaps:
    gs = sorted(g[0] for g in gaps)
    print('gap to the next read, ms: min %.2f median %.2f max %.2f' % (gs[0]*1000, gs[len(gs)//2]*1000, gs[-1]*1000))
    for g in sorted(gaps, reverse=True)[:5]: print('  %.2f ms after %r (read %d)' % (g[0]*1000, g[1], g[2]))
