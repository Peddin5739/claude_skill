"""hear_mix.py file.wav|mp4 [seconds per piece] : a listener judges the finished sound piece by piece: anything cheerful, any melody, any odd noise. Under a cent each."""
import json, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, "pipeline")
from check import listen
from sync import ff
f = Path(sys.argv[1]).resolve(); n = float(sys.argv[2]) if len(sys.argv) > 2 else 20
Q = ('This is a piece of the soundtrack of a horror film. Judge the music and sound effects, not the words. Answer only as JSON: {"happy": 0-10 (cheerful, cute, funny, playful or warm music or sounds), "scary": 0-10, '
     '"melody": "none" or describe, "beat": "none" or describe a dance or drum rhythm, "heard": "sounds with seconds, short", "disturbing_fault": "none" or a click, distortion, digital glitch, beep or sound that does not belong into a horror film, with second"}')
def one(k):
    try:
        with tempfile.TemporaryDirectory() as t:
            w = Path(t) / "a.mp3"; ff("-ss", k * n, "-i", f, "-t", n, "-vn", "-ac", 1, "-af", "volume=2.0", "-b:a", "128k", w)
            if w.stat().st_size < 4000: return k, None
            r = listen(w.read_bytes(), "audio/mpeg", Q); return k, json.loads(r[r.index("{"):r.rindex("}") + 1])
    except Exception as e: return k, {"happy": -1, "scary": -1, "melody": "", "beat": "", "heard": f"ERROR {e}"[:150], "disturbing_fault": ""}
T = float(sys.argv[3]) if len(sys.argv) > 3 else 260
with ThreadPoolExecutor(8) as ex: R = list(ex.map(one, range(int(T // n) + 1)))
for k, r in R:
    if r: print(f"{k * n:.0f}-{(k + 1) * n:.0f}s HAPPY {r['happy']} SCARY {r['scary']} | melody: {r['melody']} | beat: {r['beat']} | fault: {r['disturbing_fault']} | {str(r['heard'])[:230]}")
