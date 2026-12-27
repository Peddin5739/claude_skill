"""tight.py [gap] [tempo] : lay every storyteller line again from its raw take with shorter pauses and a slightly brisker tempo (free). Without numbers: only measure. Character lines stay as acted."""
import json, re, sys, tempfile, wave, array
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, "pipeline")
import gen_voice as g
from common import load_story, write_json
from mutagen.mp3 import MP3
D = Path(__file__).resolve().parent; s = load_story(D); GAP, TEMPO = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
def spans(wav):
    with wave.open(str(wav)) as w: sr, ch = w.getframerate(), w.getnchannels(); pcm = array.array("h", w.readframes(w.getnframes()))[::ch]
    hop = sr // 50; env = [max(map(abs, pcm[i:i + hop])) for i in range(0, len(pcm) - hop, hop)]; fl = sorted(env)[len(env) // 12]; th = max(max(env) * .012, min(fl * 3, max(env) * .03)); o = []
    for i, e in enumerate(env):
        if e > th:
            if o and i - o[-1][1] < 11: o[-1][1] = i + 1
            else: o.append([i, i + 1])
    return [(a / 50, b / 50) for a, b in o]
def one(j):
    l, x = j; b = D / f"audio/{l}/{x['id']}"; m = json.loads(b.with_suffix(".json").read_text()); raw = D / "build/voice_raw" / f"{l}_{x['id']}_{m['key']}.wav"; t = x["narration"][l]
    q = spans(raw); talk = sum(e - a for a, e in q); gaps = [c[0] - a[1] for a, c in zip(q, q[1:])]; marks = [float(v) for v in g.PAUSE.findall(t)]
    if not GAP: return l, x["id"], talk, sum(min(v, .6) for v in gaps), len(g.PAUSE.sub("", t).replace(" ", "")), m["speechEnd"]
    kept = sorted(gaps)[:max(0, len(gaps) - len(marks))]; total = talk + sum(min(v, GAP) for v in kept) + sum(marks) + .1; limit = (total - sum(marks)) / TEMPO + sum(marks)
    lo = g.fit_gemini.__code__.co_consts; words, tempo = fit(t, raw, b.with_suffix(".mp3"), limit + .65); d = MP3(b.with_suffix(".mp3")).info.length
    write_json(b.with_suffix(".json"), {**{k: v for k, v in m.items() if k not in ("tailed", "voiceEnd", "fx")}, "rate": f"{(tempo - 1) * 100:+.0f}%", "duration": round(d, 3), "speechEnd": round(min(d, words[-1]["end"] + .25), 3), "words": words}); return l, x["id"], tempo
import inspect
exec(inspect.getsource(g.fit_gemini).replace("def fit_gemini", "def fit").replace("(0.6, 0.5, 0.42, 0.34)", "(GAP,)"), {**vars(g), "GAP": GAP}, ns := {}); fit = ns["fit"]
if __name__ == "__main__":
    want = sys.argv[3].split(",") if len(sys.argv) > 3 else []
    jobs = [(l, x) for l in s["languages"] for x in s["scenes"] if (not want or x["id"] in want) and x.get("narration") and not x.get("speaker") and (D / f"audio/{l}/{x['id']}.json").exists()]
    with ProcessPoolExecutor(8) as ex: r = list(ex.map(one, jobs))
    if not GAP:
        for l in s["languages"]: q = [v for v in r if v[0] == l]; print(l, f"speaking {sum(v[2] for v in q):.0f}s, pauses {sum(v[3] for v in q):.0f}s, {sum(v[4] for v in q)} letters = {sum(v[4] for v in q) / sum(v[2] for v in q):.1f} per second of speech")
    else: print("tempo", min(v[2] for v in r), "-", max(v[2] for v in r))
