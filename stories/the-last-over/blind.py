"""blind.py [te|hi] [ids] : every recorded line written down by a listener who does not know the script, then compared with the script letter by letter. Shows only lines that differ. A few cents."""
import difflib, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, "pipeline"); D = Path(__file__).resolve().parent; sys.path.insert(0, str(D))
from check import listen
from lines import LINES
L = sys.argv[1:2] or ["te", "hi"]; only = sys.argv[2].split(",") if len(sys.argv) > 2 else None; N = {"te": "Telugu", "hi": "Hindi"}
key = lambda t: re.sub(r"[^\u0900-\u097f\u0c00-\u0c7f0-9]", "", re.sub(r"\[.*?\]", "", t)).replace("\u200c", "")
def one(j):
    l, i = j; f = D / f"audio/{l}/{i}.mp3"
    if not f.exists(): return
    t = listen(f.read_bytes(), "audio/mpeg", f"Write down exactly what is spoken in this {N[l]} recording, in {N[l]} script, numbers as words, wrong or strange words exactly as they sound. Only the words, nothing else.").strip()
    w = LINES[i][l == "hi"]; return l, i, difflib.SequenceMatcher(None, key(w), key(t)).ratio(), w, t
with ThreadPoolExecutor(8) as ex: R = [r for r in ex.map(one, [(l, i) for l in L for i in LINES if not only or i in only]) if r]
for l, i, q, w, t in R:
    if q < .985 or only: print(f"{l} {i} {q:.2f}\n   script: {w}\n   heard : {t}")
print(len(R), "lines,", sum(r[2] >= .985 for r in R), "word for word")
