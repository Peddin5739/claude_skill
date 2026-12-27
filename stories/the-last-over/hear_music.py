"""hear_music.py [files] : a model that does not know the plan describes every cue: anything cheerful, melodic or sung is thrown out. Under a cent."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, "pipeline")
from check import listen
D = Path(__file__).resolve().parent
Q = ("Describe this music honestly in one line (instruments, mood). Then answer in this form: HAPPY 0-10 (0 = nothing cheerful, warm, hopeful or playful at any moment), SCARY 0-10, MELODY yes/no, VOICES yes/no, and the exact seconds of any moment that sounds cheerful, warm, romantic or like a normal song (or 'none').")
fs = [Path(a) for a in sys.argv[1:]] or sorted((D / "music").glob("*.mp3"))
with ThreadPoolExecutor(8) as ex:
    for f, r in zip(fs, ex.map(lambda f: listen(f.read_bytes(), "audio/mpeg", Q), fs)): print(f"== {f.name}\n{r}")
