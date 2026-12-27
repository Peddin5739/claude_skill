"""takes.py te:h02,u06 hi:n05 [n] : n fresh takes of a line (cents), laid out like the others (tight.py), each written down blind three times; the clearest one is kept."""
import difflib, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path[:0] = ["pipeline", str(D)]
from check import listen
from lines import LINES
J = [(l, i) for a in sys.argv[1:] if ":" in a for l, v in [a.split(":")] for i in v.split(",")]; n = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 3; T = D / "build/takes"; T.mkdir(exist_ok=True); N = {"te": "Telugu", "hi": "Hindi"}
key = lambda t: re.sub(r"[^\u0900-\u097f\u0c00-\u0c7f0-9]", "", re.sub(r"\[.*?\]", "", t)).replace("ఁ", "").replace("़", "").replace("ँ", "ं")
run = lambda *c: subprocess.run([sys.executable, *map(str, c)], capture_output=True, text=True)
S = {}
for k in range(n):
    with ThreadPoolExecutor(8) as ex: r = list(ex.map(lambda j: run("pipeline/gen_voice.py", D, "--lang", j[0], "--only", j[1], "--force"), J))
    for x in r:
        if x.returncode: print(x.stdout[-300:], x.stderr[-300:])
    run(D / "tight.py", ".4", "1.12", ",".join({i for _, i in J}))
    def judge(j):
        l, i = j; f = D / f"audio/{l}/{i}"; [shutil.copy2(f.with_suffix(e), T / f"{l}_{i}_{k}{e}") for e in (".mp3", ".json")]; b = f.with_suffix(".mp3").read_bytes()
        w = [listen(b, "audio/mpeg", f"Write down exactly what is spoken in this {N[l]} recording, in {N[l]} script, numbers as words, wrong or strange words exactly as they sound. Only the words, nothing else.").strip() for _ in range(3)]
        q = [difflib.SequenceMatcher(None, key(LINES[i][l == "hi"]), key(t)).ratio() for t in w]; S.setdefault(j, []).append((sum(q) / 3, k, w))
    with ThreadPoolExecutor(6) as ex: list(ex.map(judge, J))
for (l, i), v in S.items():
    q, k, w = max(v); [shutil.copy2(T / f"{l}_{i}_{k}{e}", D / f"audio/{l}/{i}{e}") for e in (".mp3", ".json")]
    print(f"{l} {i} kept take {k} ({', '.join(f'{x[0]:.2f}' for x in v)})\n   script: {LINES[i][l == 'hi']}"); [print("   heard :", t) for t in w]
