"""The Japanese story messages in MAINP.EXE (see NOTES.md, message engine).  python -X utf8 tools/dumpjp.py"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
F16 = ["あいうえおかきくけこさしすせそた","ちつてとなにぬねのはひふへほまみ","むめもやゆよらりるれろわをんぁぃ","ぅぇぉっゃゅょがぎぐげござじずぜ","ぞだぢづでどばびぶべぼぱぴぷぺぽ","アイウエオカキクケコサシスセソタ","チツテトナニヌネノハヒフヘホマミ","ムメモヤユヨラリルレロワヲンァィ","ゥェォッャュョガギグゲゴザジズゼ","ゾダヂヅデドバビブベボパピプペポ","ABCDEFGHIJKLMNOP","QRSTUVWXYZ      ","abcdefghijklmnop","qrstuvwxyz      ","0123456789○×△□  ","!?&;:,.・、。「」/%ー "]
KANJI = [
 ["古代美術館最上階","眠秘宝涙情報来屋","首賞金今度百万光","栄誰撤退博士乗下","飛麻薬売人品爆発","逃助命恩所知虫種","族動物溶液体純度","高特間密生伝説男","日聞前次元潜行艦","横通常空位置計算","捜死化腹中維持吸","込早終迎悪夢宇宙","創造星雲何千億々","暗黒開銀河系放伯","爵手入渡達破壊後","回収素直伏降道絶"],
 ["名前特徴左手持賞","金万壁張紙神見照","運命変占師表顔訳","題天使宴時間物達","空僕気夕食刻水赤","線集月送美術館関","係者以外立入禁止","涙保管最上階施利","用遠慮数字明後日","移午出中全閉拡工","事来週予定騒音了","承方警備室連絡解","除緊急非難研究兼","建"],
 ["調査船大私案内的","潜入出口博士報告","怠特気温度差着用","火星日射病徴候現","早医務室数字森何","望故者近無限地獄","引知恵言人情○離","同色結手合外敵"],
 ["警戒厳重手製聖書","試求道開貯水屋上","行拝借待助感謝何","者泥一体盗浮路中","複雑気逃離同色結","来所罠解限永遠森","抜出遺跡隠家深守","誰近訳博士外飛降","大掛怪配連暗黒空","間回復達号改造私","今追貴様決着神父","変装簡単入罰当振","落停留先奴等報仕","業占拠誰捜声久会","急前次元潜行艦聞","横"]]
BASE, PTR, N = 0x80010100, 0x8006705C, 123
off = lambda a: a - BASE + 0x800
EXE = open(os.path.join(paths.DISCDIR, "MAINP.EXE"), "rb").read()
P = struct.unpack_from("<%dI" % N, EXE, off(PTR))

def ch(c, m):
    if c < 0x100: return F16[c >> 4][c & 15]
    k = KANJI[0 if m < 52 else 1 if m < 80 else 2 if m < 97 else 3]; r, i = c >> 4 & 15, c & 15
    return k[r][i] if c & 0x800 and r < len(k) and i < len(k[r]) else "{%04x}" % c

def words(m):
    a, r = off(P[m]), []
    while 1:
        w = struct.unpack_from("<H", EXE, a)[0]; a += 2; r.append(w)
        if w & 0x8000: return r

def first(m): return P.index(P[m])

def controls(m):
    """[(kind, value, ticks before it)] without new lines, ticks as the game counts them"""
    t, out = 0, []
    for w in words(m):
        v = w & 0x1FF; c = w & 0xFE00
        if not c & 0xF600: t += 2; continue
        if c & 0x2000: t += 1
        for bit, k in ((0x4000, "W"), (0x1000, "P"), (0x400, "V"), (0x200, "F"), (0x8000, "END")):
            if c & bit: out.append((k, v if k in "WV" else 0, t)); t = 0
    return out

def text(m):
    s = ""
    for w in words(m):
        c, v = w & 0xFE00, w & 0x1FF
        if c & 0xF600:
            for bit, k in ((0x4000, "{W%d}" % v), (0x1000, "{P}"), (0x400, "{V%x.%x}" % (v >> 4 & 15, v & 15)), (0x200, "{F}"), (0x2000, "\n"), (0x8000, "")):
                if c & bit: s += k
        else: s += ch(w, m)
    return s

if __name__ == "__main__":
    for m in range(N): print("#%d" % m, text(m).replace("\n", "|") if first(m) == m else "= #%d" % first(m))
