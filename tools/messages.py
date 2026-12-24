"""English story messages: script/messages_en.txt -> MAINP.EXE (text, letter-pair table and drawing code all go in
the space of the Japanese text, nothing else grows) + GAME/FONT16.TIM (English letters).
  python -X utf8 tools/messages.py        checks + report
Timing: the waits are changed so every voice/wait/page point comes at the same moment as in the Japanese."""
import os, re, struct, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, dumpjp, msgfont
from mipsasm import assemble
FAIL = []
WIDTH, LINES = 188, 4
SRC = os.path.join(paths.ROOT, "script", "messages_en.txt")
AREA, END = min(dumpjp.P), dumpjp.PTR
CODE = {"END": 1, "N": 2, "P": 3, "F": 4, "V": 5, "W": 6}

def load():
    out = {}
    for l in open(SRC, encoding="utf8"):
        m = re.match(r"#(\d+) (.*)", l.rstrip("\n"))
        if m: out[int(m[1])] = m[2]
    return out

def tokens(s):
    s = re.sub(r"<(\d+)>", lambda m: " " * (int(m[1]) // 3) + "`" * (int(m[1]) % 3), s)
    out = []
    for t in re.findall(r"\{[^}]*\}|.", s):
        if t == "|": out.append(("N", 0))
        elif t == "^": out.append(("XP", 0))
        elif t[0] == "{":
            k = t[1:-1]
            if k[0] == "V": a, b = k[1:].split("."); out.append(("V", int(a, 16) << 4 | int(b, 16)))
            elif k[0] == "W": out.append(("W", int(k[1:])))
            else: out.append((k, 0))
        else: out.append(("c", t))
    return out

def wrap(num, toks):
    """break lines at spaces; returns tokens, checks the box size"""
    out, line0, sp, lines, err = [], 0, None, 1, []
    def w(a): return msgfont.width("".join(v for k, v in a if k == "c"))
    for t in toks:
        out.append(t)
        if t[0] in ("N", "P", "XP"):
            lines = lines + 1 if t[0] == "N" else 1; line0, sp = len(out), None
        elif t == ("c", " "): sp = len(out) - 1
        elif t[0] == "c" and w(out[line0:]) > WIDTH:
            if sp is None: err.append("word too long"); continue
            out[sp] = ("N", 0); lines += 1; line0, sp = sp + 1, None
        if lines > LINES: err.append("more than %d lines" % LINES); lines = 1
    if err: print("message %d: %s" % (num, err)); FAIL.append(num)
    return out

def fit_time(num, toks, enc):
    """[(token|bytes)] with waits changed to the Japanese timing"""
    jp = dumpjp.controls(num)
    en = [t for t in toks if t[0] in ("W", "P", "V", "F", "END")]
    if [(k, v) for k, v, _ in jp] != en: raise SystemExit("message %d: codes differ\n %s\n %s" % (num, [(k, v) for k, v, _ in jp], en))
    out, i, t, lag, seg = bytearray(), 0, 0, 0, ""
    def flush():
        nonlocal seg, t
        b = enc(seg); out.extend(b); t += len(b); seg = ""
    for k, v in toks:
        if k == "c": seg += v; continue
        flush()
        if k in ("N", "XP"): out.append(CODE["N" if k == "N" else "P"]); t += 1; continue
        lag += t - jp[i][2]; t = 0; i += 1
        if k == "W":
            n = max(0, v - lag); lag -= v - n; n = min(n, 511)
            out.extend((6 + (n >> 8), n & 255))
        elif k == "V":
            if lag < 0: out.extend((6, min(255, -lag - 1))); lag = 0   # wait before the voice
            out.extend((5, v))
        else:
            if k == "P" and lag < -1: out.extend((6, min(255, -lag - 1))); lag = 0
            out.append(CODE[k])
    return bytes(out), lag

def build_pairs(segs, n=128):
    """letter-pair table by repeated counting"""
    pairs, work = [], [list(s) for s in segs]
    for _ in range(n):
        c = Counter()
        for s in work:
            j = 0
            while j < len(s) - 1:
                if len(s[j]) == 1 and len(s[j + 1]) == 1:
                    c[s[j] + s[j + 1]] += 1
                    if j + 2 < len(s) and s[j] == s[j + 1] == s[j + 2]: j += 1
                j += 1
        if not c or c.most_common(1)[0][1] < 3: break
        p = c.most_common(1)[0][0]; pairs.append(p)
        for s in work:
            j = 0
            while j < len(s) - 1:
                if s[j] + s[j + 1] == p: s[j:j + 2] = [p]
                j += 1
    return pairs

ASM = """
hook:   lw v1, 0x90(gp)
        sll t0, s0, 2
        bgtz v1, back
        lui at, %hi(PTR)
        addu at, at, t0
        lw t8, %lo(PTR)(at)
        lw t9, 0x8c(gp)
        nop
        addu t8, t8, t9
        lbu t7, 0(t8)
        addiu t9, t9, 1
        sltiu at, t7, 0x20
        bne at, zero, ctrl
        sw t9, 0x8c(gp)
        andi v0, t7, 0x80
        beq v0, zero, draw
        move s1, zero
        sll t7, t7, 1
        lui at, %hi(PAIRS)
        addu at, at, t7
        lbu s1, %lo(PAIRS)(at)
        lui at, %hi(PAIRS+1)
        addu at, at, t7
        lbu t7, %lo(PAIRS+1)(at)
draw:   lw t0, 0x84(gp)
        addiu t7, t7, -32
        andi t1, t0, 1
        sll t2, t7, 1
        addu t2, t2, t1
        andi t3, t2, 15
        sll t3, t3, 3
        addiu t3, t3, 0x200
        sh t3, 0x18(sp)
        andi t3, t2, 0xf0
        sh t3, 0x1a(sp)
        lui at, %hi(ADV)
        addu at, at, t7
        lbu t4, %lo(ADV)(at)
        addiu a0, sp, 0x18
        addu t5, t0, t4
        sw t5, 0x84(gp)
        addu t4, t4, t1
        addiu t4, t4, 1
        srl t4, t4, 1
        sh t4, 0x1c(sp)
        ori t4, zero, 12
        sh t4, 0x1e(sp)
        srl a1, t0, 1
        addiu a1, a1, 0x194
        lw v1, 0x88(gp)
        lw v0, 0x80(gp)
        sll a2, v1, 1
        addu a2, a2, v1
        sll a2, a2, 2
        addu a2, a2, v0
        jal MOVE
        addiu a2, a2, 0x105
        beq s1, zero, done
        move t7, s1
        j draw
        move s1, zero
done:   j 0x80025d08
        move v0, s3
ctrl:   sll t0, t7, 1
        lui at, %hi(CODES)
        addu at, at, t0
        lh a3, %lo(CODES)(at)
        sltiu at, t7, 5
        bne at, zero, noarg
        addiu t9, t9, -1
        lbu t0, 1(t8)
        addiu t9, t9, 1
        or a3, a3, t0
noarg:  sw t9, 0x8c(gp)
        andi s0, a3, 0xfe00
        andi s1, a3, 0x1ff
        lw a0, 0x84(gp)
        move v1, zero
back:   j 0x80025a78
        nop
CODES:  .half 0, 0x8000, 0x2000, 0x1000, 0x0200, 0x0400, 0x4000, 0x4100
"""

def build(log=print):
    en = load(); need = [m for m in range(dumpjp.N) if dumpjp.first(m) == m]
    miss = [m for m in need if m not in en]
    if miss: raise SystemExit("no English for %s" % miss)
    toks = {m: wrap(m, tokens(en[m])) for m in need}
    if FAIL: raise SystemExit("too long")
    segs = []
    for m in need:
        s = ""
        for k, v in toks[m] + [("END", 0)]:
            if k == "c": s += v
            elif s: segs.append(s); s = ""
    pairs = build_pairs(segs); idx = {p: 0x80 + i for i, p in enumerate(pairs)}
    rank = {p: i for i, p in enumerate(pairs)}
    def enc(s):
        a = list(s)
        for p in pairs:
            j = 0
            while j < len(a) - 1:
                if a[j] + a[j + 1] == p: a[j:j + 2] = [p]
                j += 1
        return bytes(idx[x] if len(x) == 2 else ord(x) for x in a)
    adv = msgfont.build()[0]
    ext = {"PTR": dumpjp.PTR, "MOVE": 0x80039460, "ADV": 0, "PAIRS": 0}
    n = len(assemble(ASM, AREA, ext)[0])
    A = AREA + n; PA = A + len(adv); ext["ADV"] = A; ext["PAIRS"] = PA - 0x100
    code = assemble(ASM, AREA, ext)[0]
    blob = bytearray(code + bytes(adv))
    for p in pairs: blob += bytes((ord(p[1]), ord(p[0])))       # table: second letter, first letter
    ptr, lags = {}, {}
    for m in need:
        ptr[m] = AREA + len(blob); b, lags[m] = fit_time(m, toks[m], enc); blob += b
    room = END - AREA
    log("messages: %d of %d bytes used, code %d, pairs %d; later than the Japanese at the end (ticks): %s" % (
        len(blob), room, n, len(pairs), {m: l for m, l in lags.items() if l > 4}))
    if len(blob) > room: raise SystemExit("too long by %d" % (len(blob) - room))
    exe = bytearray(dumpjp.EXE); o = dumpjp.off
    exe[o(AREA):o(END)] = bytes(blob).ljust(room, b"\0")
    for m in range(dumpjp.N): struct.pack_into("<I", exe, o(dumpjp.PTR) + 4 * m, ptr[dumpjp.first(m)])
    assert exe[o(0x80025a00):o(0x80025a04)] == bytes.fromhex("80181000") and struct.unpack_from("<I", exe, o(0x80025c24))[0] & 0xffff == 0x10
    struct.pack_into("<II", exe, o(0x80025a00), 0x08000000 | AREA >> 2 & 0x3FFFFFF, 0)
    struct.pack_into("<H", exe, o(0x80025c24), 0x7FFF)
    font = msgfont.make(open(os.path.join(paths.DISCDIR, "GAME", "FONT16.TIM"), "rb").read())
    return {"/MAINP.EXE": bytes(exe), "/GAME/FONT16.TIM": font}

if __name__ == "__main__": build()
