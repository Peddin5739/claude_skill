"""film.py workers [id ...] [--again] : every clip that is still missing (or the ids given). The checked picture is the exact first frame (image_to_video), so people and places stay as approved.
Finished clips are never paid for again; --again moves the old clip to clips/old first. $0.07 a second."""
import json, sys, time, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, "pipeline")
import gen_clips as g
from common import FORMATS, load_story, scene_shots
from google import genai
D = Path(__file__).resolve().parent; s = load_story(D); A = [a for a in sys.argv[2:] if a[0] != "-"]; again = "--again" in sys.argv; g.CLIP_TASK = "image_to_video"
J = [(h, h.get("clipSeconds") or x.get("clipSeconds")) for x in s["scenes"] if not x.get("card") for k, h in enumerate(scene_shots(x)) if not (x.get("shots") and x["shots"][k].get("grid"))] + [({**r, "characters": []}, 5) for r in s["rooms"]]
O = D / "clips/landscape"; (D / "clips/old").mkdir(exist_ok=True); lock = threading.Lock(); paid = [0]
def one(j):
    h, sec = j; i = h["id"]; o = O / f"{i}.mp4"
    if o.exists(): o.rename(D / f"clips/old/{i}_{int(time.time())}.mp4")
    c = genai.Client(http_options={"api_version": "v1beta"}); p = g.motion_prompt(s["style"], h, True, "landscape", [])
    for wait in (20, 45, 90, 0):
        try:
            b = g.omni_request(c, p, [D / f"images/landscape/{i}.png"], "16:9", int(sec), "image_to_video"); o.write_bytes(b)
            with lock: paid[0] += sec; print(f"saved {i} {sec}s  (${paid[0] * .07:.2f} so far)", flush=True)
            return
        except Exception as e:
            m = str(e).replace("\n", " ")
            if "per day" in m or "PerDay" in m or "credits" in m: print("STOP", i, m[:300], flush=True); return
            print("again" if wait and ("429" in m or "50" in m or "imed out" in m) else "FAILED", i, m[:220], flush=True)
            if not (wait and ("429" in m or "50" in m or "imed out" in m)): return
            time.sleep(wait)
J = [j for j in J if (j[0]["id"] in A if A else True) and (again or not (O / f"{j[0]['id']}.mp4").exists())]
print(len(J), "clips", sum(j[1] for j in J), f"s = ${sum(j[1] for j in J) * .07:.2f}", flush=True)
if "--dry" not in sys.argv:
    with ThreadPoolExecutor(int(sys.argv[1])) as ex: list(ex.map(one, sorted(J, key=lambda j: -j[1])))
