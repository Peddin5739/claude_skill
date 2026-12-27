"""watch.py te|hi [question ...] : Gemini watches the finished video without knowing the script (a few cents). Independent questions at the same time."""
import sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, "pipeline")
from check import listen
from sync import ff
D = Path(__file__).resolve().parent; l = sys.argv[1]; NAME = {"te": "Telugu", "hi": "Hindi"}[l]; v = D / f"out/the-last-over_{l}_landscape.mp4"
Q = {"retell": "You have not seen this Telugu video before. Retell the story in English scene by scene with times: who is who, what is said (in your own words), what happens, how it ends and what frightens the viewer. Then list everything a viewer who understands Telugu could find confusing or badly explained.",
 "faults": "You are a strict quality inspector of animated films. Watch this Telugu horror video closely. List every VISIBLE fault with its exact time (mm:ss): extra or missing hands/fingers/people (there are six boys, always the same six shirts: red, light blue, green, yellow, white, purple), people appearing or disappearing without reason, a person looking different from one shot to the next, objects changing, picture not fitting the spoken words, text cut off or covering a face, frozen pictures, hard jumps. Say how serious each one is (1 small - 5 ruins the scene). Do not invent faults; if a scene is fine, say nothing about it.",
 "sound": "Listen to this Telugu video closely. List with exact times (mm:ss): words that are hard to understand, wrong or odd pronunciation, music or effects that are too loud over speech, clicks, cut-off words, sudden jumps in loudness. Then rate from 1 to 10: clarity of speech, balance of music and voice, naturalness of the voice. Do not invent faults.",
 "mood": "This is meant to be a pure horror video. The owner complained that an earlier video had HAPPY sounds. Listen to the whole soundtrack and watch: list with exact times (mm:ss) every sound, music, voice tone or picture that feels cheerful, cute, funny, warm or like a children's film, or an effect that sounds silly instead of frightening. Then say how frightening the sound is (0-10), how frightening the pictures are (0-10), the three strongest moments and the three weakest moments. Do not invent."}
with tempfile.TemporaryDirectory() as t:
    s = Path(t) / "s.mp4"; ff("-i", v, "-vf", "scale=512:-2", "-c:v", "libx264", "-crf", 30, "-preset", "veryfast", "-c:a", "aac", "-b:a", "96k", s); b = s.read_bytes(); print(len(b) // 1000000, "MB")
    want = sys.argv[2:] or list(Q)
    with ThreadPoolExecutor(4) as ex:
        for k, r in zip(want, ex.map(lambda k: listen(b, "video/mp4", Q[k].replace("Telugu", NAME)), want)): print(f"\n===== {l} {k}\n{r}", flush=True)
