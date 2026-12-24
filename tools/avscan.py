"""Sub-headers of XA / STR files: which file/channel numbers, how many sectors, coding.  python -X utf8 -I tools/avscan.py"""
import collections, glob, os
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work', 'disc')
for f in sorted(glob.glob(R + '/XA/*.XA') + glob.glob(R + '/ZSTR/*.STR')):
    b = open(f, 'rb').read(); n = len(b) // 2352
    c = collections.OrderedDict(); eof = collections.defaultdict(list)
    for i in range(n):
        s = b[i * 2352 + 16:i * 2352 + 20]
        k = (s[0], s[1], 'A' if s[2] & 4 else 'V' if s[2] & 2 else 'D' if s[2] & 8 else '-', s[3])
        c[k] = c.get(k, 0) + 1
        if s[2] & 0x81: eof[k].append(i)
    print(os.path.basename(f), n, 'sectors', '%.1fs at 2x' % (n / 150))
    for k, v in sorted(c.items()): print('   file %d ch %d %s coding %02x' % k, v, 'eof/eor at', eof[k][:12])
