"""ask.py file start seconds "question" : one question about a piece of sound, asked three times. Under a cent."""
import sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, "pipeline")
from check import listen
from sync import ff
f, a, n, q = Path(sys.argv[1]).resolve(), *sys.argv[2:5]
with tempfile.TemporaryDirectory() as t:
    w = Path(t) / "a.mp3"; ff("-ss", a, "-i", f, "-t", n, "-vn", "-ac", 1, "-b:a", "160k", w); b = w.read_bytes()
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(lambda _: listen(b, "audio/mpeg", q), range(3)): print("-", r.strip().replace("\n", " ")[:500])
