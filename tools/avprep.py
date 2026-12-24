"""Audio + pictures out of XA / STR.
  python tools/avprep.py   -> work/audio/xa/XAn_cc.wav, work/audio/str/NAME.wav, work/movies/NAME.mp4 (NAME_silent)
STR files ENDING/ESROLL/OPENING carry plain 'data' subheaders (no sound): given the usual video flags for ffmpeg."""
import collections, glob, os, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
R = paths.ROOT; D = paths.DISCDIR
hdr = lambda n: b'RIFF' + struct.pack('<I', n + 36) + b'CDXAfmt ' + struct.pack('<I', 16) + bytes(16) + b'data' + struct.pack('<I', n)
for s in ('xa', 'str'): os.makedirs(f'{R}/work/audio/{s}', exist_ok=True)
os.makedirs(R + '/work/movies', exist_ok=True)
ff = lambda *a: subprocess.run([paths.FFMPEG, '-v', 'error', '-y', *a], check=False)
tot = 0
for f in sorted(glob.glob(D + '/XA/*.XA')):
    b = open(f, 'rb').read(); st = collections.defaultdict(bytearray)
    for i in range(0, len(b), 2352):
        s = bytearray(b[i:i + 2352])
        if s[18] & 4:
            s[18] &= 0x7e; s[22] &= 0x7e; st[s[17]] += s
    for c, d in sorted(st.items()):
        o = f'{R}/work/audio/xa/{os.path.basename(f)[:-3]}_{c:02d}'
        open(o + '.xa', 'wb').write(hdr(len(d)) + d)
        ff('-i', o + '.xa', '-ac', '1', o + '.wav'); os.remove(o + '.xa')
        tot += len(d) / 2352 * 4032 / 37800
print('xa minutes', tot / 60)
for f in sorted(glob.glob(D + '/ZSTR/*.STR')):
    n = os.path.basename(f)[:-4]; b = bytearray(open(f, 'rb').read())
    if n in ('ENDING', 'ESROLL', 'OPENING'):
        for i in range(0, len(b), 2352):
            b[i + 16:i + 24] = bytes((1, 1, 0x42, 0x80)) * 2
    t = f'{R}/work/movies/{n}.tmp.str'
    open(t, 'wb').write(hdr(len(b)) + b)
    ff('-i', t, '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', '-c:a', 'aac', f'{R}/work/movies/{n}.mp4')
    if n not in ('ENDING', 'ESROLL', 'OPENING'): ff('-i', t, '-vn', f'{R}/work/audio/str/{n}.wav')
    os.remove(t)
