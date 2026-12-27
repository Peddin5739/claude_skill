"""durations.py [ids] : seconds each shot is on screen, Telugu / Hindi, next to the length of its clip. Free."""
import sys
from pathlib import Path
sys.path.insert(0, "pipeline")
from common import load_story
from render import build
D = Path(__file__).resolve().parent; o = {}
for l in ("te", "hi"):
    p, _ = build(D, load_story(D), l, "landscape", True, None)
    for s in p["scenes"]:
        for q in s["shots"]: o.setdefault(q["id"], []).append((round(q.get("clipDuration") or 0, 2), round(q["durationInFrames"] / 24, 2)))
for k, v in o.items():
    if len(sys.argv) < 2 or k in sys.argv[1:]: print(k, "(clip left, used) te/hi", v, "  <-- TOO SHORT" if any(c < u - .02 for c, u in v) else "")
