"""Whole script -> script/CobraShooting_script.xlsx (Japanese, English, where used).  python -X utf8 tools/script_xlsx.py"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openpyxl
from openpyxl.styles import Alignment, Font
import dumpjp, paths, moviesubs
S = os.path.join(paths.ROOT, "script")
wb = openpyxl.Workbook(); wb.remove(wb.active)
def sheet(name, head, rows, w):
    s = wb.create_sheet(name); s.append(head)
    for r in rows: s.append(r)
    for i, x in enumerate(w): s.column_dimensions[chr(65 + i)].width = x
    for c in s[1]: c.font = Font(bold=True)
    for r in s.iter_rows(min_row=2):
        for c in r: c.alignment = Alignment(wrap_text=True, vertical="top")
    s.freeze_panes = "A2"
clean = lambda t: re.sub(r"\{(?!P)[^}]*\}|<\d+>", "", t).replace("|", "\n").replace("{P}", "\n--\n").replace("^", "\n--\n").strip()
EN = {}
for l in open(os.path.join(S, "messages_en.txt"), encoding="utf8"):
    m = re.match(r"#(\d+) (.*)", l.rstrip("\n"))
    if m: EN[int(m[1])] = m[2]
rows = []
for i in range(dumpjp.N):
    v = [f"XA{c[1] >> 4} ch{c[1] & 15}" for c in dumpjp.controls(i) if c[0] == "V"]; f = dumpjp.first(i)
    rows.append((i, clean(dumpjp.text(i)), clean(EN.get(i, EN.get(f, ""))), ", ".join(v), f"same text as message {f}" if f != i else ""))
sheet("Story messages", ["Message", "Japanese", "English", "Voice", "Note"], rows, (9, 50, 60, 18, 26))
jp = os.path.join(S, "movies_jp.txt"); J = {}
if os.path.exists(jp):
    cur = None
    for l in open(jp, encoding="utf8"):
        l = l.rstrip("\n")
        if l[:1] == "[": cur = l[1:-1]
        elif "\t" in l: t, s = l.split("\t"); J[cur, t] = s
r = [(m, f"{a:g}-{b:g}", J.get((m, f"{a:g}-{b:g}"), ""), re.sub(r"^@\S+ ", "", s).replace("|", "\n")) for m, cs in moviesubs.parse().items() for a, b, s in cs]
sheet("Movies", ["Movie", "Seconds", "Japanese (spoken)", "English"], r, (12, 14, 50, 60))
jr = {l.split("\t")[0]: l.rstrip("\n").split("\t")[1] for l in open(os.path.join(S, "roll_jp.txt"), encoding="utf8") if "\t" in l} if os.path.exists(os.path.join(S, "roll_jp.txt")) else {}
rl = [l.rstrip("\n").split("\t") for l in open(os.path.join(S, "roll.txt"), encoding="utf8") if l[0] != "#"]
sheet("Staff roll", ["Line", "Japanese", "English"], [(int(x[0]), jr.get(x[0], ""), x[5]) for x in rl], (8, 30, 40))
p = os.path.join(S, "pictures.tsv")
if os.path.exists(p): sheet("Pictures", ["Picture", "Japanese", "English"], [l.rstrip("\n").split("\t") for l in open(p, encoding="utf8") if l.count("\t") == 2], (34, 46, 60))
wb.save(os.path.join(S, "CobraShooting_script.xlsx")); print({s.title: s.max_row - 1 for s in wb})
