"""Labelled shelf-packed sheets of the exported TIMs (duplicates once).  python -X utf8 tools/timsheets.py PREFIX OUT_BASE [W H]"""
import glob, hashlib, os, sys
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pre, out = sys.argv[1].split(','), sys.argv[2]
W, H = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (1400, 1400)
seen, page, x, y, rowh, n = set(), None, 0, 0, 0, 0
def flush():
    global page, n
    if page: page.save('%s_%02d.png' % (out, n)); n += 1; page = None
for f in sorted(sum((glob.glob(os.path.join(ROOT, 'work/tims', p + '*.png')) for p in pre), [])):
    im = Image.open(f).convert('RGB')
    h = hashlib.md5(im.tobytes()).digest()
    if h in seen or im.width < 12 or im.height < 8: continue
    seen.add(h)
    w, hh = max(im.width, 100) + 4, im.height + 14
    if page is None: page, x, y, rowh = Image.new('RGB', (W, H), (60, 0, 70)), 0, 0, 0
    if x + w > W: x, y, rowh = 0, y + rowh, 0
    if y + hh > H: flush(); page, x, y, rowh = Image.new('RGB', (W, H), (60, 0, 70)), 0, 0, 0
    page.paste(im, (x, y + 12))
    ImageDraw.Draw(page).text((x, y), os.path.basename(f)[:-4].replace('.TIM', '').replace('.TEX', '')[-18:], fill=(255, 255, 0))
    x += w; rowh = max(rowh, hh)
flush(); print(n, 'pages')
