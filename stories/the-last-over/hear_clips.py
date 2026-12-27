"""hear_clips.py [id ...] : what the clips' own sound contains (music, voices, anything cheerful), so only clean natural sounds go into the film. Under a cent each. Writes build/clip_sounds.json"""
import json, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, "pipeline")
from check import listen
from sync import ff
D = Path(__file__).resolve().parent; O = D / "build/clip_sounds.json"; R = json.loads(O.read_text()) if O.exists() else {}
Q = 'Listen to this sound clip from a silent film. Answer only as JSON: {"sounds": "short list of what is heard with seconds", "music": true/false (any instrument, tone, sting or score), "voices": "none" or what kind (laughing, gasp, talking, screaming), "cheerful": 0-10}'
def one(i):
    try:
        with tempfile.TemporaryDirectory() as t:
            w = Path(t) / "a.mp3"; ff("-i", D / f"clips/landscape/{i}.mp4", "-vn", "-ac", 1, "-b:a", "96k", w); r = listen(w.read_bytes(), "audio/mpeg", Q)
        return i, json.loads(r[r.index("{"):r.rindex("}") + 1])
    except Exception as e: return i, {"sounds": f"ERROR {e}"[:120], "music": True, "voices": "?", "cheerful": 10}
ids = sys.argv[1:] or [p.stem for p in sorted((D / "clips/landscape").glob("*.mp4")) if p.stem not in R and p.stem[:3] not in ("c01", "e01", "e05") and p.stem not in ("n04_1", "n05_1")]
with ThreadPoolExecutor(12) as ex: R.update(dict(ex.map(one, ids)))
O.write_text(json.dumps(R, indent=1, ensure_ascii=False))
for i in ids: r = R[i]; print(i, "MUSIC" if r["music"] else "clean", "| voices:", r["voices"], "| cheerful", r["cheerful"], "|", str(r["sounds"])[:150])
