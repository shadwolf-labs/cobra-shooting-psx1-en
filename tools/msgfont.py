"""English font for the story messages (GAME/FONT16.TIM): Cabin Condensed Bold, grey-smoothed, 12-row letters.
Each letter stands twice in the 16x16 cells: cell 2n starts on an even pixel, 2n+1 one pixel to the right (the game
can only copy 2-pixel units in video memory), so letters can stand at any pixel.
  python tools/msgfont.py OUT.png     preview"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
SIZE, SS, BASE, ROWS = 12, 8, 9, 12
_c = None

def build():
    global _c
    if _c: return _c
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(os.path.join(HERE, "fonts", "CabinCondensed-Bold.ttf"), SIZE * SS)
    adv, cells = [], []
    for c in range(32, 127):
        ch = chr(c); im = Image.new("L", (24 * SS, ROWS * SS), 0)
        l, t, r, b = f.getbbox(ch, anchor="ls")
        ImageDraw.Draw(im).text((-l, BASE * SS), ch, font=f, fill=255, anchor="ls")
        m = np.asarray(im.resize((24, ROWS), Image.BOX), float) / 255
        m = np.clip(m * 1.25, 0, 1)
        if ch == "`": m[:] = 0   # one-pixel blank, for lining things up
        ink = np.nonzero(m.max(0) > .12)[0]
        w = int(ink[-1]) + 1 if len(ink) and ch != " " else (0 if ch == "`" else 2)
        m[m < .08] = 0
        assert w <= 14, ch
        adv.append(w + 1); cells.append(m[:, :14])
    _c = (adv, cells); return _c

def width(s):
    a = build()[0]; return sum(a[ord(c) - 32] for c in s) - 1 if s else 0

def make(tim):
    """FONT16.TIM bytes -> the same file with our letters (same size, palette kept: 64 white .. 78 dark, 79 empty)."""
    from timlist import Tim
    t = Tim(tim, 0); pix = np.full(t.pix.shape, 79, np.uint8)
    for n, m in enumerate(build()[1]):
        q = np.where(m > 0, 79 - np.round(m * 15), 79).astype(np.uint8)
        for p in (0, 1):
            c = 2 * n + p; y, x = c // 16 * 16, c % 16 * 16
            pix[y:y + ROWS, x + p:x + p + 14] = q
    out = bytearray(tim); o = t.poff; out[o:o + pix.size] = pix.tobytes()
    return bytes(out)

if __name__ == "__main__":
    from PIL import Image
    adv, cells = build(); im = np.zeros((40, 640))
    x = 2; y = 2
    for s in ("The Tear of the Nile, huh... (500-carat) \"God?!\" $3,000,000", "Quick brown fox jumps over lazy dog & WMwm 0123456789"):
        x = 2
        for ch in s:
            m = cells[ord(ch) - 32]; w = adv[ord(ch) - 32]
            im[y:y + 12, x:x + w] = m[:, :w]; x += w
        y += 14
    Image.fromarray((im * 255).astype("uint8")).crop((0,0,400,32)).resize((1600, 128), 0).save(sys.argv[1])
    print(adv)
