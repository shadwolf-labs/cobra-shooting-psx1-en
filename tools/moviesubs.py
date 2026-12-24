r"""Movie subtitles, drawn over the picture while the movie plays (the video files are never changed).

The movies are shown in 24-bit colour, where the GPU cannot draw. The player (same code in MAINP.EXE and ACE.EXE)
decodes 16-pixel wide strips into memory and an MDEC callback sends each to video memory with LoadImage; we paint the
black box and the letters into the strip in memory just before that.

Our program + font + texts replace GAME/FONT16E.TIM (a kanji font the English text no longer needs; its only other
user, the message font loader, is pointed to FONT16B). It is loaded to OVL when a movie starts:
  jal bzero (player start)  -> j STUB: load the file, then OVL+0 INIT(movie, program)
  jal DecDCTin              -> OVL+8 FRAME: the frame number comes from the stream, so timing follows the movie at any CD speed
  jal LoadImage (callback)  -> OVL+16 SLICE
STUB and the file name stand on two "$Id: ..." version strings of the Sony library (never read by the game).

Texts: script/movies.txt    [MOVIE] / start-end seconds TAB text ('|' = new line; '@x,y,w,h ' = own box, left aligned)
       script/roll.txt      staff roll: roll line number TAB English
  python -X utf8 tools/moviesubs.py            checks + a simulated picture in captures/moviesubs.png
"""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import paths
from mipsasm import assemble
OVL, LIMIT, BITS = 0x801BF40C, 33312, 0x801C7C00        # file size limit; work area 2 x 9600 bytes after it
FPS, BOTTOM, LH, ROWS = 15, 218, 14, 14
MOVIES = ["OPENING", "A1A", "A2A", "A3A", "A4A", "A56A", "A7A", "A8A", "ESROLL", "ENDING"]
EXES = {"/MAINP.EXE": dict(id=0, bzero=0x800381EC, buf=0x800C9C44, dec=0x80038388, load=0x80039398, frame=0x8012F67C,
                           j_dec=0x800376B8, j_load=0x80037C54, zero=(0x80037508, 0x80037600), cdload=0x80016360),
        "/ACE.EXE": dict(id=1, bzero=0x80027980, buf=0x80089AFC, dec=0x80027B0C, load=0x80028B1C, frame=0x800EF534,
                         j_dec=0x8001D918, j_load=0x8001DEB4, zero=(0x8001D768, 0x8001D860), cdload=0x80027808)}
ROLLBIAS, ROLLSTEP = 100, 16

ASM = r"""
        j INIT
        nop
        j FRAME
        nop
        j SLICE
        nop
MOVIE:  .word 0
CUR:    .word 0
ON:     .word 0
YMIN:   .word 0
YMAX:   .word 0
DEC:    .word 0
LOAD:   .word 0
FRM:    .word 0
EXETAB: .word @EXETAB@
INIT:                           # a0 = movie, a1 = program
        la t9, MOVIE
        sw a0, 0(t9)
        addiu t0, zero, -1
        sw t0, 4(t9)
        sw zero, 8(t9)
        sw zero, 12(t9)
        ori t0, zero, 240
        sw t0, 16(t9)
        la t0, EXETAB
        beq a1, zero, IN1
        nop
        addiu t0, t0, 28
IN1:    lw t1, 0(t0)
        lw t2, 4(t0)
        lw t3, 8(t0)
        sw t1, 20(t9)
        sw t2, 24(t9)
        sw t3, 28(t9)
        lw a0, 12(t0)
        lw a1, 16(t0)
        lw t4, 20(t0)
        lw ra, 24(t0)
        jr t4
        nop

FRAME:  addiu sp, sp, -56       # a0, a1 = DecDCTin's
        sw ra, 16(sp)
        sw s0, 20(sp)
        sw s1, 24(sp)
        sw s2, 28(sp)
        sw a0, 32(sp)
        sw a1, 36(sp)
        la s0, MOVIE
        lw t0, 28(s0)
        lw t1, 0(s0)
        lhu s1, 0(t0)           # frame number
        ori t2, zero, 8
        beq t1, t2, ROLL
        sll t1, t1, 1
        la t0, MOVTAB
        addu t0, t0, t1
        lhu t1, 0(t0)
        la t0, BASE
        beq t1, zero, FR_OFF
        addu t1, t1, t0
FR_C:   lhu t2, 0(t1)           # card: start, end, list
        lhu t3, 2(t1)
        ori t4, zero, 0xffff
        beq t2, t4, FR_OFF
        sltu t5, s1, t2
        bne t5, zero, FR_OFF
        sltu t5, s1, t3
        beq t5, zero, FR_C
        addiu t1, t1, 6
        lhu s2, -2(t1)
        lw t2, 4(s0)
        nop
        beq t2, s2, FR_ON
        nop
        jal CLEAR
        sw s2, 4(s0)
        la a0, BASE
        addu a0, a0, s2
        jal DRAW
        move a1, zero
FR_ON:  ori t0, zero, 1
        b FR_OUT
        sw t0, 8(s0)
FR_OFF: sw zero, 8(s0)
FR_OUT: lw t9, 20(s0)
        lw ra, 16(sp)
        lw s0, 20(sp)
        lw s1, 24(sp)
        lw s2, 28(sp)
        lw a0, 32(sp)
        lw a1, 36(sp)
        jr t9
        addiu sp, sp, 56

ROLL:   jal CLEAR
        addiu s1, s1, -1        # frames count from 0 here
        srl t0, s1, 4
        sll t0, t0, 1
        la t1, ROLLPOS
        addu t1, t1, t0
        lhu t2, 0(t1)
        lhu t3, 2(t1)
        andi t4, s1, 15
        subu t3, t3, t2
        multu t3, t4
        mflo t3
        sll t2, t2, 4
        addu t2, t2, t3
        srl t2, t2, 8
        addiu s1, t2, -100      # roll line at the top of the screen (ROLLBIAS)
        la s2, ROLLTAB
RO_L:   lh t0, 0(s2)            # y, height, list
        lh t1, 2(s2)
        ori t2, zero, 0x7fff
        beq t0, t2, FR_ON
        subu a1, t0, s1
        slti t2, a1, 240
        beq t2, zero, FR_ON
        addu t1, a1, t1
        blez t1, RO_N
        lhu t0, 4(s2)
        la a0, BASE
        jal DRAW
        addu a0, a0, t0
RO_N:   b RO_L
        addiu s2, s2, 6

CLEAR:  la t0, BITS             # rows YMIN..YMAX of both bit pictures
        la t9, MOVIE
        lw t1, 12(t9)
        lw t2, 16(t9)
        ori t3, zero, 240
        sw t3, 12(t9)
        sw zero, 16(t9)
        subu t2, t2, t1
        blez t2, CL_X
        sll t3, t1, 5
        sll t4, t1, 3
        addu t3, t3, t4
        addu t0, t0, t3
CL_R:   addiu t3, zero, 10
CL_W:   sw zero, 0(t0)
        sw zero, 9600(t0)
        addiu t3, t3, -1
        bne t3, zero, CL_W
        addiu t0, t0, 4
        addiu t2, t2, -1
        bgtz t2, CL_R
        nop
CL_X:   jr ra
        nop

DRAW:                           # a0 = list, a1 = y offset.  entries: 0 x8 y w8 h = box; 1 x y text(offset) ; 0xffff end
        addiu sp, sp, -24
        sw s0, 0(sp)
        sw s1, 4(sp)
        sw s2, 8(sp)
        sw s3, 12(sp)
DR_L:   lhu t0, 0(a0)
        ori t1, zero, 0xffff
        beq t0, t1, DR_X
        lhu t2, 2(a0)           # x
        lh t3, 4(a0)            # y
        beq t0, zero, DR_BOX
        addu t3, t3, a1
        lhu t4, 6(a0)
        la s0, BASE
        addu s0, s0, t4
        b DR_CH
        addiu a0, a0, 8
DR_GL:  addiu t4, t4, -32       # one letter: 14 rows of 16 bits, left pixel = top bit
        la t5, ADV
        addu t5, t5, t4
        lbu s3, 0(t5)
        sll t5, t4, 5
        sll t6, t4, 2
        subu t5, t5, t6         # * 28
        la t6, GLYPHS
        addu t5, t5, t6
        move t6, zero           # row
        sll t7, t3, 5
        sll t8, t3, 3
        addu t7, t7, t8
        srl t8, t2, 3
        addu t7, t7, t8
        la t8, BITS+9600
        addu t7, t7, t8         # byte address in the ink picture
        andi s1, t2, 7
        ori t8, zero, 8
        subu s1, t8, s1
DR_RW:  addu t8, t3, t6
        sltiu t8, t8, 240       # also false for negative rows
        beq t8, zero, DR_RN
        lhu t9, 0(t5)
        nop
        beq t9, zero, DR_RN
        sllv t9, t9, s1
        lbu t8, 2(t7)
        nop
        or t8, t8, t9
        sb t8, 2(t7)
        lbu t8, 1(t7)
        srl s2, t9, 8
        or t8, t8, s2
        sb t8, 1(t7)
        lbu t8, 0(t7)
        srl s2, t9, 16
        or t8, t8, s2
        sb t8, 0(t7)
DR_RN:  addiu t6, t6, 1
        addiu t5, t5, 2
        slti t8, t6, 14
        bne t8, zero, DR_RW
        addiu t7, t7, 40
        addu t2, t2, s3
DR_CH:  lbu t4, 0(s0)
        addiu s0, s0, 1
        bne t4, zero, DR_GL
        nop
        b DR_L
        nop
DR_BOX: lhu t4, 6(a0)           # w8
        lhu t5, 8(a0)           # h
        addiu a0, a0, 10
        addu t5, t3, t5         # y end
        bgez t3, DR_B1
        nop
        move t3, zero
DR_B1:  slti t6, t5, 241
        bne t6, zero, DR_B2
        nop
        ori t5, zero, 240
DR_B2:  slt t6, t3, t5
        beq t6, zero, DR_L
        nop
        la t9, MOVIE
        lw t6, 12(t9)
        lw t7, 16(t9)
        slt t8, t3, t6
        beq t8, zero, DR_B3
        slt t8, t7, t5
        sw t3, 12(t9)
DR_B3:  beq t8, zero, DR_B4
        nop
        sw t5, 16(t9)
DR_B4:  sll t6, t3, 5
        sll t7, t3, 3
        addu t6, t6, t7
        addu t6, t6, t2
        la t7, BITS
        addu t6, t6, t7
        ori t9, zero, 255
DR_BR:  move t7, t6
        addu t8, t6, t4
DR_BB:  sb t9, 0(t7)
        addiu t7, t7, 1
        bne t7, t8, DR_BB
        nop
        addiu t3, t3, 1
        bne t3, t5, DR_BR
        addiu t6, t6, 40
        b DR_L
        nop
DR_X:   lw s0, 0(sp)
        lw s1, 4(sp)
        lw s2, 8(sp)
        lw s3, 12(sp)
        jr ra
        addiu sp, sp, 24

SLICE:                          # LoadImage(a0 = rect, a1 = 16 x 240 pixels, 3 bytes each): in the MDEC callback
        la t9, MOVIE
        lw t0, 8(t9)
        lw t1, 12(t9)
        beq t0, zero, SL_X
        lw t2, 16(t9)
        lhu t3, 0(a0)           # x in halfwords: 24 per strip
        slt t0, t1, t2
        beq t0, zero, SL_X
        ori t4, zero, 24
        divu t3, t4
        sll t5, t1, 5
        sll t6, t1, 3
        addu t5, t5, t6
        la t6, BITS
        addu t5, t5, t6
        sll t7, t1, 5
        sll t8, t1, 4
        addu t7, t7, t8
        addu t7, t7, a1         # row address in the strip
        mflo t3
        sll t3, t3, 1
        addu t5, t5, t3         # mask bytes
        subu t2, t2, t1         # rows
        addiu v1, zero, -1
SL_R:   lbu t0, 0(t5)
        lbu t1, 1(t5)
        sll t0, t0, 8
        or t0, t0, t1
        beq t0, zero, SL_N
        ori t1, zero, 0xffff
        bne t0, t1, SL_P
        nop
        sw zero, 0(t7)
        sw zero, 4(t7)
        sw zero, 8(t7)
        sw zero, 12(t7)
        sw zero, 16(t7)
        sw zero, 20(t7)
        sw zero, 24(t7)
        sw zero, 28(t7)
        sw zero, 32(t7)
        sw zero, 36(t7)
        sw zero, 40(t7)
        sw zero, 44(t7)
        b SL_I
        nop
SL_P:   move t3, t7             # half black: 8 pixels left or right (boxes stand on 8-pixel columns)
        andi t1, t0, 0xff
        beq t1, zero, SL_P2
        nop
        addiu t3, t3, 24
SL_P2:  sw zero, 0(t3)
        sw zero, 4(t3)
        sw zero, 8(t3)
        sw zero, 12(t3)
        sw zero, 16(t3)
        sw zero, 20(t3)
SL_I:   lbu t0, 9600(t5)
        lbu t1, 9601(t5)
        sll t0, t0, 24
        sll t1, t1, 16
        or t0, t0, t1
        beq t0, zero, SL_N
        move t3, t7
SL_B:   bgez t0, SL_S
        sll t0, t0, 1
        sb v1, 0(t3)
        sb v1, 1(t3)
        sb v1, 2(t3)
SL_S:   bne t0, zero, SL_B
        addiu t3, t3, 3
SL_N:   addiu t5, t5, 40
        addiu t2, t2, -1
        bgtz t2, SL_R
        addiu t7, t7, 48
SL_X:   la t9, MOVIE
        lw t9, 24(t9)
        nop
        jr t9
        nop
"""

def font():
    import subfont
    adv, rects = subfont.build(False); adv = [4] + list(adv[1:]); out = bytearray()
    G = []
    for r in rects:
        m = np.zeros((ROWS, 16), int)
        for x, y, w, h in r: m[y:y + h, max(0, x):x + w] = 1
        G.append(m); out += struct.pack("<14H", *[int("".join(map(str, row)), 2) for row in m])
    return bytes(adv), bytes(out), G

def tw(s, adv): return sum(adv[ord(c) - 32] for c in s)

def parse():
    cards, cur = {m: [] for m in MOVIES}, None
    p = os.path.join(paths.ROOT, "script", "movies.txt")
    for l in open(p, encoding="utf8"):
        l = l.rstrip("\n")
        if not l or l[0] == "#": continue
        if l[0] == "[": cur = l[1:-1]; continue
        t, s = l.split("\t"); a, b = map(float, t.split("-")); cards[cur].append((a, b, s))
    return cards

def lists(adv):
    """-> cards {movie: [(f0, f1, entries)]}, roll [(y, h, entries)]"""
    out = {}
    for m, cs in parse().items():
        r, last = [], 0
        for a, b, s in cs:
            f0, f1 = round(a * FPS) + 1, round(b * FPS) + 1
            assert f0 >= last and f1 > f0, (m, s); last = f1
            g = re.match(r"@(\d+),(\d+),(\d+),(\d+) (.*)", s); e = []
            if g:
                x, y, w, h = map(int, g.groups()[:4]); L = g[5].split("|"); e.append((0, x // 8, y, w // 8, h))
                assert x % 8 == w % 8 == 0
                ty = y + (h - LH * len(L)) // 2
                for i, t in enumerate(L): assert tw(t, adv) <= w - 6, t; e.append((1, x + 4, ty + i * LH, t))
            else:
                L = s.split("|"); w = max(tw(t, adv) for t in L); assert w <= 280 and len(L) <= 2, (m, w, s)
                x0 = (160 - w // 2 - 4) // 8; x1 = (160 + w // 2 + 4 + 7) // 8; y = BOTTOM - LH * len(L)
                e.append((0, x0, y - 2, x1 - x0, LH * len(L) + 3))
                for i, t in enumerate(L): e.append((1, 160 - tw(t, adv) // 2, y + i * LH, t))
            r.append((f0, f1, e))
        out[m] = r
    roll = []
    for l in open(os.path.join(paths.ROOT, "script", "roll.txt"), encoding="utf8"):
        if l[0] == "#" or not l.strip(): continue
        y0, y1, x0, x1, al, t = l.rstrip("\n").split("\t"); y0, y1, x0, x1 = map(int, (y0, y1, x0, x1)); w = tw(t, adv)
        x = {"c": (x0 + x1 - w) // 2, "l": x0, "r": x1 - w}[al]; x = max(8, min(x, 312 - w))
        b0, b1 = min(x0, x) - 2, max(x1, x + w) + 2; b0, b1 = max(0, b0) // 8, min(320, b1 + 7) // 8
        h = max(y1 - y0 + 2, LH if al == "c" else 12); top = y0 - 1
        roll.append((top, h, [(0, b0, 0, b1 - b0, h), (1, x, (h - 13) // 2, t)]))
    return out, sorted(roll, key=lambda r: r[0])

def rollpos():
    n = np.arange(0, 960, ROLLSTEP); c = (1.84845860e-08, 1.98402728e-04, 2.64430943e+00)
    f = np.polyint(c); return np.round((np.polyval(f, n) - np.polyval(f, 30) + ROLLBIAS) * 16).astype(int)

def overlay():
    adv, glyphs, G = font(); cards, roll = lists(adv)
    tab = []
    for p, x in EXES.items():
        tab += [x["dec"], x["load"], x["frame"], x["buf"], 0x65A3C, x["bzero"], ret_addr(p)]
    src = ASM.replace("@EXETAB@", ", ".join(hex(v) for v in tab))
    names = ["MOVTAB", "ROLLPOS", "ROLLTAB", "ADV", "GLYPHS"]
    n = len(assemble(src, OVL, dict({k: 0 for k in names}, BASE=OVL, BITS=BITS))[0])
    blob = bytearray(n); at = {}
    def put(k, b):
        while len(blob) % 4: blob.append(0)
        at[k] = OVL + len(blob); blob.extend(b)
    put("ADV", adv + b"\0"); put("GLYPHS", glyphs); put("ROLLPOS", struct.pack("<60H", *rollpos()))
    texts = {}
    def text(t):
        if t not in texts: texts[t] = len(blob); blob.extend(t.encode("ascii") + b"\0")
        return texts[t]
    def dl(e):
        r = b""
        for i in e: r += struct.pack("<2HhH", 1, i[1], i[2], text(i[3])) if i[0] else struct.pack("<2Hh2H", *i)
        if len(blob) % 2: blob.append(0)
        o = len(blob); blob.extend(r + b"\xff\xff"); return o
    mt = []
    for m in MOVIES:
        if not cards[m]: mt.append(0); continue
        c = b"".join(struct.pack("<3H", f0, f1, dl(e)) for f0, f1, e in cards[m]) + b"\xff\xff\0\0\0\0"
        if len(blob) % 2: blob.append(0)
        mt.append(len(blob)); blob.extend(c)
    rt = b"".join(struct.pack("<2hH", y, h, dl(e)) for y, h, e in roll) + struct.pack("<2hH", 0x7FFF, 0, 0)
    put("ROLLTAB", rt); put("MOVTAB", struct.pack("<10H", *mt))
    blob[:n] = assemble(src, OVL, dict(at, BASE=OVL, BITS=BITS))[0]
    if len(blob) > LIMIT: raise SystemExit(f"movie overlay too big: {len(blob)}")
    return bytes(blob), cards, roll

def _exe(p, files=None): return (files or {}).get(p) or open(os.path.join(paths.DISCDIR, p[1:]), "rb").read()
off = lambda a: a - 0x80010100 + 0x800
jal = lambda a: 0x0C000000 | a >> 2 & 0x3FFFFFF

def ret_addr(p):
    x, b = EXES[p], _exe(p)
    h = [a for a in range(*x["zero"], 4) if struct.unpack_from("<I", b, off(a))[0] == jal(x["bzero"])]
    assert len(h) == 1, (p, h); return h[0] + 8

def build(files, log=print):
    blob, cards, roll = overlay(); out = {"/GAME/FONT16E.TIM": blob.ljust(LIMIT, b"\0")}
    for p, x in EXES.items():
        b = bytearray(_exe(p, files)); ids = [m.start() for m in re.finditer(rb"\$Id: [ -~]{40,}\0", bytes(b)) if m.start() % 4 == 0]
        assert len(ids) >= 2, p
        name, stub = ids[0], ids[1]; A = lambda o: o - 0x800 + 0x80010100
        code = assemble(f"""la a0, {A(name)}
            la a1, {OVL}
            jal {x['cdload']}
            move a2, zero
            ori a1, zero, {x['id']}
            j {OVL}
            move a0, s3""", A(stub), {})[0]
        assert len(code) <= 48, len(code)
        b[name:name + 48] = b"\\GAME\\FONT16E.TIM;1".ljust(48, b"\0"); b[stub:stub + 48] = code.ljust(48, b"\0")
        def patch(a, old, new):
            assert struct.unpack_from("<I", b, off(a))[0] == old, (p, hex(a)); struct.pack_into("<I", b, off(a), new)
        patch(ret_addr(p) - 8, jal(x["bzero"]), 0x08000000 | A(stub) >> 2 & 0x3FFFFFF)
        patch(x["j_dec"], jal(x["dec"]), jal(OVL + 8)); patch(x["j_load"], jal(x["load"]), jal(OVL + 16))
        if p == "/MAINP.EXE":
            k = [m.start() for m in re.finditer(rb"\\GAME\\FONT16E\.TIM;1", bytes(b)) if m.start() != name]; assert len(k) == 1
            b[k[0] + 12:k[0] + 13] = b"B"
        out[p] = bytes(b)
    log(f"movies: overlay {len(blob)} of {LIMIT} bytes, {sum(map(len, cards.values()))} subtitles, {len(roll)} roll lines")
    return out

if __name__ == "__main__": build({})
