"""English text in the game's pictures (TIMs).  build(files, log) -> {disc path: bytes}
  python -X utf8 tools/pictures.py        builds and writes before/after sheets to captures/pics_*.png
Letters are drawn with the picture's own palette (only colours the old text used), nothing changes size."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import paths
from timlist import Tim
HERE = os.path.dirname(os.path.abspath(__file__)); SS = 8
FONT = {"cabin": "CabinCondensed-Bold.ttf", "serif": "DejaVuSerif-Bold.ttf", "sans": "DejaVuSans-Bold.ttf"}

def mask(text, font, size, xs=1.0):
    f = ImageFont.truetype(os.path.join(HERE, "fonts", FONT[font]), size * SS)
    w = int(f.getlength(text)) + 4 * SS; asc = int(size * 1.0) + 2
    im = Image.new("L", (w, (asc + size // 2) * SS), 0)
    ImageDraw.Draw(im).text((SS, asc * SS), text, font=f, fill=255, anchor="ls")
    im = im.resize((max(1, round(w / SS * xs)), im.height // SS), Image.BOX)
    a = np.clip(np.asarray(im, float) / 255 * 1.15, 0, 1); c = np.nonzero(a.max(0) > .1)[0]
    return a[:, c[0]:c[-1] + 1], asc

class Pic:
    def __init__(s, path, off, files):
        s.path = path; s.buf = files.setdefault(path, bytearray(open(os.path.join(paths.DISCDIR, path.lstrip("/")), "rb").read()))
        if not isinstance(s.buf, bytearray): s.buf = files[path] = bytearray(s.buf)
        s.t = Tim(bytes(s.buf), off); s.pix = s.t.pix.copy(); p = s.t.clut.reshape(-1)
        s.rgb = np.stack([p & 31, p >> 5 & 31, p >> 10 & 31], -1).astype(int)
    def erase(s, box, bg):
        x0, y0, x1, y1 = box; r = s.pix[y0:y1, x0:x1]; u, n = np.unique(r, return_counts=True)
        s.pal = u[(u != bg) & (n >= 3)]; r[:] = bg; s.bg = bg
    def text(s, x, base, text, font="cabin", size=13, fg=(31, 31, 31), align="l", maxw=None, clip=None, ramp=None):
        """base = baseline row; colour per pixel: background -> fg by coverage, nearest old text colour"""
        a, asc = mask(text, font, size)
        if maxw and a.shape[1] > maxw: a, asc = mask(text, font, size, maxw / (a.shape[1] + .5))
        if maxw: assert a.shape[1] <= maxw + 1, text
        h, w = a.shape; x = x - w // 2 if align == "c" else x - w if align == "r" else x
        bgc = s.rgb[s.bg]; pal = s.pal if ramp is None else ramp
        for j in range(h):
            y = base - asc + j
            for i in range(w):
                c = a[j, i]
                if c < .1: continue
                if not (0 <= y < s.pix.shape[0] and 0 <= x + i < s.pix.shape[1]):
                    if clip: continue
                    raise SystemExit(f"{s.path}: '{text}' outside the picture")
                f = fg(y) if callable(fg) else fg
                want = bgc * (1 - c) + np.array(f) * c
                s.pix[y, x + i] = pal[np.abs(s.rgb[pal] - want).sum(1).argmin()]
    def save(s):
        p = s.pix.astype(np.uint8)
        raw = (p[:, 0::2] | p[:, 1::2] << 4).tobytes() if s.t.mode == 0 else p.tobytes()
        s.buf[s.t.poff:s.t.poff + len(raw)] = raw

ITEMS = {0: (0, 0, "None", 31), 1: (0, 16, "Magnum", 63), 2: (0, 32, "Cigar Cracker", 127), 3: (0, 48, "Cigar Time Bomb", 127),
         4: (0, 64, "Oxy-Cigar", 127), 5: (0, 80, "Wristband Radar", 127), 6: (0, 96, "Wristband Radio", 127), 7: (0, 112, "Heal", 62),
         8: (0, 128, "Alpha Card", 62), 9: (64, 128, "Beta Card", 62), 10: (0, 144, "Gamma Card", 62), 11: (0, 160, "Guild Card", 79),
         12: (64, 144, "Bible", 62), 13: (0, 176, "Shield Film", 119), 14: (33, 0, "obtained.", 108)}

def items(files, path):
    p = Pic(path, 0, files)
    for x, y, t, w in ITEMS.values():
        p.erase((x, y, min(144, x + w + 3) if x else 32 if y == 0 else 64 if w < 64 else 128, y + 16), 0)
        p.pal = np.array([i for i in range(64, 80)]) if path else p.pal
        p.text(x + 1, y + 12, t, size=14, maxw=w - 2)
    # "It's locked" box, in two halves (128,128) 64 wide and (128,144) 44 wide
    q = np.full((15, 108), 0, np.uint8)
    keep = p.pix[128:143, 128:192].copy(), p.pix[144:159, 128:172].copy()
    save = p.pix.copy(); p.pix = np.zeros((15, 108), p.pix.dtype); p.bg = 0
    p.text(54, 11, "It's locked.", size=13, align="c"); q = p.pix; p.pix = save
    p.pix[129:142, 130:192] = np.where(True, q[1:14, 2:64], 0); p.pix[145:158, 128:170] = q[1:14, 64:106]
    p.save()

STAGES = ["The Bar", ("New York", "Martian Museum of Ancient Art 1"), ("New York", "Martian Museum of Ancient Art 2"), "The Masked Man", "Escape",
          "The Skies over New York", "Utopia's Research Ship", "Fossil Worm Research Camp", "The Desert", "The Wasteland",
          "Sand Castle", "The Truth", "The Archenemy", "Burning Sky", "The Deep Forest of Mars", "The Temple", "The Fortress",
          "The Time Gun", "Between Dimensions", "The Dimension Sub", "Golden Dog", "Nightmare", "Destiny"]

def stage(files, n, title):
    p = Pic(f"/GWAT/SMES{n:02d}.TEX", 0x3B3E0, files)
    wide = np.concatenate([p.pix[:64], p.pix[64:]], 1); p.pix = wide
    g = np.nonzero([abs(c - c[0]).max() <= 1 for c in p.rgb])[0]; g = g[p.rgb[g][:, 0] > 1]
    p.erase((0, 27, 256, 64), 0); p.pal = g
    if isinstance(title, tuple):
        p.text(128, 41, title[0], "serif", 14, align="c", maxw=250); p.text(128, 59, title[1], "serif", 14, align="c", maxw=250)
    else: p.text(128, 52, title, "serif", 17, align="c", maxw=250)
    p.pix = np.concatenate([p.pix[:, :128], p.pix[:, 128:]]); p.save()

RED, WHITE = (31, 0, 0), (31, 31, 31)
CONT = [(0, "If you do not need to save, you can go on with"), (12, "the game as it is."), (24, "(Press START to begin the game)")]
LOADC = [(0, "If you do not need to load, you can go on with"), (12, "the game as it is."), (24, "(Press START to begin the game)")]
OTHER = [(0, "This memory card cannot be saved to."), (12, "Please use another memory card.")]
at = lambda y, l: [(y + d, t) for d, t in l]
CARD0 = [((12, 4, 244, 86), [(16, "There is no memory card."), (36, "Please insert a memory card.")] + at(53, CONT)),
         ((12, 100, 244, 225), [(112, "This memory card is not formatted."), (140, "To save the game, the memory card must be"),
                                (152, "formatted. Press the O button to format it.")] + at(192, CONT))]
CARD1 = [((12, 4, 244, 97), [(15, "An unknown error has occurred.")] + at(35, OTHER) + at(64, CONT)),
         ((12, 108, 244, 201), [(118, "The memory card is full.")] + at(139, OTHER) + at(168, CONT))]
CARD2 = [((12, 4, 244, 63), [(14, "Formatting failed.")] + at(31, LOADC)), ((12, 76, 244, 135), [(87, "Loading failed.")] + at(103, LOADC)),
         ((12, 148, 244, 207), [(158, "Saving failed.")] + at(175, CONT))]

def card(files, path, off, boxes, fg=RED, x=17):
    p = Pic(path, off, files)
    for (x0, y0, x1, y1), lines in boxes:
        bg = int(p.pix[y0 + 1, x0 + 2]); p.erase((x0, y0, x1, y1), bg)
        for y, t in lines: p.text(x, y, t, size=12, fg=fg, maxw=x1 - x - 2)
    p.save()

def cards(files):
    for path, o in (("/TIM/FONT_CC.TIM", (0, 0xEA20)), ("/GAME/ENDFNT.TIM", (0, 0x10220))):
        card(files, path, o[0], CARD0); card(files, path, o[1], CARD1)
    card(files, "/TIM/FONT_CC.TIM", 0x1D440, CARD2, x=17)
    p = Pic("/TIM/FONT_CC.TIM", 0xEA20, files); p.erase((16, 213, 240, 228), int(p.pix[214, 16]))
    p.text(128, 224, "Formatting the memory card.", size=13, align="c"); p.save()
    p = Pic("/GAME/ENDFNT.TIM", 0x2FAE0, files); bg = 128
    for box, x, y, t, al in (((16, 5, 240, 20), 128, 16, "Formatting the memory card.", "c"), ((20, 37, 235, 52), 128, 48, "The memory card has been formatted.", "c"),
                             ((61, 69, 195, 82), 69, 80, "Save the game?", "l"), ((117, 82, 195, 94), 122, 92, "Save", "l"),
                             ((117, 94, 195, 107), 122, 104, "Do not save", "l"), ((80, 124, 176, 140), 128, 136, "Saved.", "c")):
        p.erase(box, bg); p.pal = np.array([244, 245, 246, 247, 249, 251, 253, 254, 255, 201, 155, 188, 175, 222])
        p.pal = p.pal[np.abs(p.rgb[p.pal] - p.rgb[p.pal][:, :1]).max(1) <= 1]
        p.text(x, y, t, size=13, align=al)
    p.save()
    for path, off in (("/GAME/ENDFNT.TIM", 0x288C0), ("/GAME/ENDFNT2.TIM", 0x8940)):
        p = Pic(path, off, files); p.erase((0, 128, 128, 180), int(p.pix[129, 1]))
        p.text(64, 146, "Bar", size=15, align="c"); p.text(64, 172, "Miss Madow's Room", size=15, align="c", maxw=124); p.save()

ATTRACT = ["One man, alone in the vastness of space...", "An immortal man with a gun in his left arm", "His name is...",
           "A \"Fossil Worm\" is captured on Mars...", "What secret is carved in its shell?", "The Pirate Guild closes in on Cobra",
           "What is the Guild after?", "His archenemy, Crystal Boy", "Cobra's greatest peril", "Seeking the secret of the birth of the universe",
           "A new adventure begins"]

def title_texts(files):
    p = Pic("/TIM/ZCOBRA.TIM", 0, files); p.erase((0, 0, 256, 176), 0); pal = p.pal
    for i, t in enumerate(ATTRACT): p.text(1, 16 * i + 12, t, size=15, maxw=252)
    for y, t, w in ((176, "Armaroid Lady", 172), (192, "Utopia Moore", 142), (208, "Golden Dog", 126), (224, "Crystal Boy", 142)):
        p.erase((0, y, w, y + 16), 0); p.pal = pal; p.text(1, y + 12, t, size=15, maxw=w - 2)
    p.erase((192, 176, 256, 192), 0); p.save()
    names = ["Psychogun", "Jump", "Crouch", "Use Item", "Step Left", "Step Right", "Look Up", "Look Down", "Change View", "Default Setup", None, "Select Gear"]
    for off, x0, w in ((0, 128, 103), (0x10860, 0, 103)):
        p = Pic("/TIM/ZCONFIG.TIM", off, files)
        for i, t in enumerate(names):
            if not t: continue
            old = p.pix[16 * i:16 * i + 16, x0:x0 + w + 1]
            grad = [p.rgb[old[r][old[r] > 0]] for r in range(16)]
            grad = [g[g.sum(1).argmax()] if len(g) else None for g in grad]
            first = next(g for g in grad if g is not None); last = first; g2 = []
            for g in grad: last = g if g is not None else last; g2.append(last)
            p.erase((x0, 16 * i, x0 + w + 1, 16 * i + 16), 0)
            p.text(x0 + 1, 16 * i + 12, t, size=15, maxw=w - 2, fg=lambda y, g2=g2, i=i: g2[min(15, max(0, y - 16 * i))])
        p.save()
    p = Pic("/MDEMO/DEMO21B.TIM", 0x49520, files); p.erase((0, 0, 256, 128), 0)
    for y, x, t in ((12, 2, "Cobra"), (28, 34, "No use hiding."), (44, 34, "This is where you get off."), (60, 2, "Golden Dog"), (76, 34, "Stop it!"),
                    (92, 2, "Golden Dog"), (108, 34, "Uwoooooh...!")): p.text(x, y, t, size=15, maxw=250 - x)
    p.save()
    for k, (n, a, b_) in enumerate((("Cobra", "How do we set this egg free?", None), ("Utopia", "If we do that, we'll be...", None), ("Utopia", ". . . . . . . .", None),
                                    ("Utopia", "The handle at the very top.", "Turn it to the left..."))):
        p = Pic("/TIM/S7GRP01.TIM", 0xD1F80 + k * 0x2040, files); p.erase((0, 16, 256, 64), 0)
        p.text(1, 28, n, size=15)
        for y, t in ((44, a), (60, b_)):
            if t: p.text(1, y, t, size=15, maxw=252)
        p.save()

# the advert picture stands in two halves side by side
def advert(files):
    l, r = Pic("/GETC/GMOVBG.TIM", 0x13040, files), Pic("/GETC/GMOVBG.TIM", 0x19660, files)
    p = Pic("/GETC/GMOVBG.TIM", 0x13040, files); p.pix = np.concatenate([l.pix, r.pix], 1)
    gray = np.nonzero((p.rgb.max(1) - p.rgb.min(1) <= 2) & (p.rgb.max(1) >= 9))[0]
    c = p.rgb[p.pix].astype(float); m = (c.max(2) >= 8) & (c[:, :, 0] - c[:, :, 2] < 4)
    z = np.zeros_like(m); 
    for y0, y1 in ((12, 52), (68, 94), (112, 136)): z[y0:y1] = m[y0:y1]
    z[:, :8] = False
    g = z.copy()
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2): g |= np.roll(np.roll(z, dy, 0), dx, 1)
    f = c.copy(); f[g] = c[~g].mean(0)
    for _ in range(400):                                                # smooth fill from the picture around
        n = (np.roll(f, 1, 0) + np.roll(f, -1, 0) + np.roll(f, 1, 1) + np.roll(f, -1, 1)) / 4; f[g] = n[g]
    dark = np.unique(p.pix[~g])
    for y, x in zip(*np.nonzero(g)): p.pix[y, x] = dark[np.abs(p.rgb[dark] - f[y, x] - (((x + y) % 2) - .5) * .5).sum(1).argmin()]
    p.bg = 255; p.pal = np.concatenate([gray, [255, 247, 138]])
    p.text(160, 30, "A grand space opera is about to begin.", "sans", 12, fg=(25, 25, 25), align="c", maxw=300)
    p.text(160, 50, "3D shooting action", "sans", 12, fg=(25, 25, 25), align="c")
    p.text(160, 90, "Cobra: The Psychogun", "sans", 17, align="c", maxw=300)
    p.text(160, 130, "On sale this fall.", "sans", 13, fg=(25, 25, 25), align="c")
    for q, a in ((l, p.pix[:, :160]), (r, p.pix[:, 160:])): q.pix = a; q.save()

def title_screen(files):
    p = Pic("/TIM/ZPANEL.TIM", 0x71470, files); p.erase((0, 16, 256, 56), 0)
    for y, t in ((26, "(C) BUICHI TERASAWA 1996"), (39, "(C) TAKARA CO.,LTD.1996"), (52, "Translation by shadwolf-labs")):
        p.text(2, y, t.replace("(C)", "\u00a9"), size=13, maxw=252)
    p.save()
    # ranking / name entry letters: the Japanese cells, 16 wide, in 24- and 16-line sizes
    # ZPANEL: 3 cells of 16 + 4 of 12 pixels; ANIME2_2: only the first 3 (then a dot and END, which stay)
    KBR = [(160, 16, "KO"), (176, 16, "BU"), (192, 16, "RA")]; SBK = [(208, 12, "SA"), (220, 12, "BE"), (232, 12, "KA"), (244, 12, "N")]
    for path, off, rows, cells in (("/TIM/ZPANEL.TIM", 0x840B0, ((48, 24, 20), (104, 16, 14)), KBR + SBK),
                                   ("/TIM/ANIME2_2.TIM", 0x82680, ((48, 24, 20), (128, 16, 14)), KBR)):
        p = Pic(path, off, files)
        for y, h, size in rows:
            ink = p.pix[y:y + h, 0:160]; fg = p.rgb[ink[ink > 0]]; fg = tuple(fg[fg.sum(1).argmax()])
            for x, w, t in cells:
                p.erase((x, y, x + w, y + h), 0); p.text(x + 1, y + h - 4 + (h == 24), t, size=size, fg=fg, maxw=w - 2)
        p.save()

S = "(Studio Cliche)"
CREDITS = {16: "Buichi Terasawa", 80: "Masahiro Morikawa", 145: "Takayuki Nakano", 208: "Shunichi Okusa", 273: "Hironori Ikuji", 336: "Toshihiro Morioka",
 352: "Hiroshi Takekawa", 368: "Katsuya Torihama", 513: "Satoshi Kumada", 529: "Tatsuya Hocho", 545: "Tatsuya Taura", 561: "Naoyuki Takada", 577: "Takeshi Ikegami",
 593: "Akihiko Kimura", 609: "Norihiro Hayasaka", 640: "Hiroshi Kasagawa", 656: "Fumihiko Ozawa", 672: "Tetsuya Iida", 688: "Mutsumi Nakamura",
 769: "Payazo FX Jr", 785: "Kamekichi Ninmari", 801: "Memory Hayashi", 864: "Toshihiko Kodama", 881: "Hoya 2001", 897: "Sabekan", 913: "Kanataro (Invincible)",
 977: "Fumito Tamayama", 993: ("r", S), 1005: "Shigenori Mashiko", 1022: ("r", S), 1152: ("l", "Cobra"), 1166: "Yusaku Yara", 1192: ("l", "Utopia"), 1206: "Hiromi Tsuru",
 1231: ("l", "Count Cliff Bold"), 1242: ("l", "Golden Dog"), 1257: "Kaneto Shiozawa", 1280: ("l", "Crystal Boy"), 1291: ("l", "Hammerbolt Joe"), 1304: "Koji Totani",
 1328: ("l", "Red Bone"), 1342: "Masaharu Sato", 1368: ("l", "Panther"), 1379: ("l", "Newscaster"), 1393: "Junko Hagimori", 1416: ("l", "Duck"),
 1427: ("l", "Helicopter Pilot"), 1441: "Hiroshi Kamiya", 1464: ("l", "Lady"), 1478: "Toshiko Fujita", 1504: ("l", "Miss Madow"), 1517: "Chiharu Kataishi",
 1592: "Hidehiko Enomoto", 1609: ("r", "(Muse Staff)"), 1625: "Yoichi Sogi", 1641: "Insect X Master", 1657: "Kage", 1673: "Masahiko Sekiguchi",
 1713: "Eigaal Co., Ltd.", 1737: "Aoni Production Co., Ltd."}

def credits(files):
    ps = [Pic("/TIM/S7GRP11.TIM", o, files) for o in (0x86820, 0x8E860, 0x968A0, 0x9E8E0)]
    p = Pic("/TIM/S7GRP11.TIM", 0x86820, files)
    p.pix = np.concatenate([q.pix[:, i:i + 128] for q in ps for i in (0, 128)]); pal = np.arange(1, 16)
    for y, v in CREDITS.items():
        small = isinstance(v, tuple); h = 11 if small else 16
        p.erase((0, y, 128, y + h), 0); p.pal = pal
        if small: p.text(1 if v[0] == "l" else 126, y + 9, v[1], size=11, fg=(25, 25, 25), align=v[0], maxw=124)
        else: p.text(64, y + 12, v, "serif", 12, align="c", maxw=125)
    for k, q in enumerate(ps):
        q.pix = np.concatenate([p.pix[k * 512:k * 512 + 256], p.pix[k * 512 + 256:k * 512 + 512]], 1); q.save()

def build(files, log=print):
    files = {}
    for path in ["/GAME/WINDOW.TIM", "/GAME/TIMALL.TIM", "/GWAT/TIMALL.TIM"] + [f"/GWAT/SMES{n:02d}.TEX" for n in range(1, 24)]: items(files, path)
    # small companion TIMs reload a palette together with a copy of the item picture's top left corner (8x8)
    old = Tim(open(os.path.join(paths.DISCDIR, "GAME", "WINDOW.TIM"), "rb").read(), 0).pix[:8, :8]
    corner = Pic("/GAME/WINDOW.TIM", 0, files).pix[:8, :8].copy()
    for path in ["/GAME/WINDOW2.TIM", "/GAME/WINDOW3.TIM"] + list(files):
        b = open(os.path.join(paths.DISCDIR, path.lstrip("/")), "rb").read(); k = b.find(b"\x10\0\0\0")
        while k >= 0:
            try:
                t = Tim(b, k)
                if t.rect == (512, 0, 4, 8) and (t.pix == old).all(): p = Pic(path, k, files); p.pix = corner.copy(); p.save()
            except (ValueError, struct.error): pass
            k = b.find(b"\x10\0\0\0", k + 4)
    for n, t in enumerate(STAGES, 1): stage(files, n, t)
    cards(files); title_texts(files); title_screen(files); advert(files); credits(files)
    log(f"pictures: {len(files)} files changed")
    return {k: bytes(v) for k, v in files.items()}

if __name__ == "__main__":
    out = build({})
    def sheet(name, lst, per, sc=2):
        im = [Tim(out[p], o).image().convert("RGB") for p, o in lst]
        w = max(i.width for i in im) * sc + 8; h = max(i.height for i in im) * sc + 8
        s = Image.new("RGB", (w * per, h * ((len(im) + per - 1) // per)), (90, 0, 90))
        for k, i in enumerate(im): s.paste(i.resize((i.width * sc, i.height * sc), 0), (k % per * w, k // per * h))
        s.save(os.path.join(paths.ROOT, "captures", f"pics_{name}.png"))
    sheet("stage", [(f"/GWAT/SMES{n:02d}.TEX", 0x3B3E0) for n in range(1, 24)], 6)
    sheet("card", [("/GAME/ENDFNT.TIM", 0), ("/GAME/ENDFNT.TIM", 0x10220), ("/GAME/ENDFNT.TIM", 0x2FAE0), ("/TIM/FONT_CC.TIM", 0xEA20), ("/TIM/FONT_CC.TIM", 0x1D440), ("/GAME/WINDOW.TIM", 0)], 3)
    sheet("title", [("/TIM/ZCOBRA.TIM", 0), ("/TIM/ZCONFIG.TIM", 0), ("/TIM/ZCONFIG.TIM", 0x10860), ("/MDEMO/DEMO21B.TIM", 0x49520), ("/TIM/S7GRP01.TIM", 0xD1F80), ("/TIM/S7GRP01.TIM", 0xD8040),
                    ("/GETC/GMOVBG.TIM", 0x13040), ("/GETC/GMOVBG.TIM", 0x19660), ("/GAME/ENDFNT.TIM", 0x288C0), ("/TIM/ZPANEL.TIM", 0x71470), ("/TIM/ZPANEL.TIM", 0x840B0), ("/TIM/ANIME2_2.TIM", 0x82680)], 3)
    sheet("credits", [("/TIM/S7GRP11.TIM", o) for o in (0x86820, 0x8E860, 0x968A0, 0x9E8E0)], 4)
