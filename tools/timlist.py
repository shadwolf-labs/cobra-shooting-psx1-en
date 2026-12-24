"""Every TIM on the disc (files hold several TIMs one after another): list + PNGs + contact sheets.
  python -X utf8 tools/timlist.py            -> work/tims/FILE_nn.png, work/tims/list.tsv
"""
import glob, os, struct, sys
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISC = os.path.join(ROOT, 'work', 'disc')


def rgb_arr(v):
    v = v.astype(np.uint32)
    return np.stack([(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3], -1).astype(np.uint8)


class Tim:
    """one TIM inside a file: off, bpp mode, clut rect/array (rows x n), image rect, pixel array"""
    def __init__(s, b, k):
        if b[k:k + 4] != b'\x10\0\0\0':
            raise ValueError
        fl = struct.unpack_from('<I', b, k + 4)[0]
        if fl not in (0, 1, 2, 3, 8, 9):
            raise ValueError
        s.off, s.flags, s.mode = k, fl, fl & 3
        p = k + 8
        s.clut = None
        if fl & 8:
            cl, cx, cy, cw, ch = struct.unpack_from('<IHHHH', b, p)
            if not (0 < cw <= 1024 and 0 < ch <= 512 and cl == 12 + cw * ch * 2):
                raise ValueError
            s.crect = (cx, cy, cw, ch)
            s.coff = p + 12
            s.clut = np.frombuffer(b, '<u2', cw * ch, p + 12).reshape(ch, cw)
            p += cl
        il, x, y, w, h = struct.unpack_from('<IHHHH', b, p)
        if not (0 < w <= 1024 and 0 < h <= 512) or p + 12 + w * h * 2 > len(b):
            raise ValueError
        s.rect = (x, y, w, h)
        s.poff = p + 12
        raw = np.frombuffer(b, 'u1', w * h * 2, p + 12).reshape(h, w * 2)
        if s.mode == 0:
            s.pix = np.stack([raw & 15, raw >> 4], -1).reshape(h, w * 4)
        elif s.mode == 1:
            s.pix = raw
        elif s.mode == 2:
            s.pix = np.frombuffer(b, '<u2', w * h, p + 12).reshape(h, w)
        else:
            s.pix = raw[:, :w * 2 // 3 * 3].reshape(h, -1, 3)
        s.end = p + max(il, 12 + w * h * 2)

    def image(s, row=0):
        if s.mode == 3:
            return Image.fromarray(s.pix.copy())
        if s.mode == 2:
            return Image.fromarray(rgb_arr(s.pix))
        n = 16 if s.mode == 0 else 256
        if s.clut is None:
            return Image.fromarray((s.pix * (17 if n == 16 else 1)).astype('u1')).convert('RGB')
        c = s.clut.reshape(-1)[row * n:row * n + n]
        c = np.concatenate([c, np.zeros(n - len(c), 'u2')]).astype('u2')
        return Image.fromarray(rgb_arr(c)[s.pix])


def tims(b):
    k = 0
    while k + 20 <= len(b):
        try:
            t = Tim(b, k)
            yield t
            k = t.end
        except (ValueError, struct.error):
            k += 4


def files():
    for f in sorted(glob.glob(os.path.join(DISC, '**', '*'), recursive=True)):
        if os.path.isfile(f) and not f.upper().endswith(('.XA', '.STR', '.VB', '.SEQ')):
            yield os.path.relpath(f, DISC).replace('\\', '/'), open(f, 'rb').read()


if __name__ == '__main__':
    out = os.path.join(ROOT, 'work', 'tims')
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'list.tsv'), 'w') as L:
        for name, b in files():
            for n, t in enumerate(tims(b)):
                t.image().save(os.path.join(out, name.replace('/', '_') + '_%02d.png' % n))
                print(name, n, hex(t.off), '%dbpp' % (4, 8, 16, 24)[t.mode], 'vram', t.rect, 'clut', getattr(t, 'crect', None),
                      '%dx%d' % (t.pix.shape[1], t.pix.shape[0]), sep='\t', file=L)
