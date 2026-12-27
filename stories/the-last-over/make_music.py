"""Original horror score for The Last Over (Lyria, about $0.04 each). make_music.py [cue ...]. Owner's rule: nothing cheerful or warm anywhere, so no cue has a melody, not even the sunny opening."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, "pipeline")
import common  # loads .env
from google import genai
D = Path(__file__).resolve().parent / "music"
END = " Pure dark horror film score, dissonant, minor and atonal, instrumental only, no melody, no vocals, no singing, no flute, no sitar, no cheerful or warm or hopeful sound at any moment, no major chords, no drum kit."
CUES = {
 "warning": "Abstract horror sound texture, completely free time: an extremely low trembling contrabass drone in an empty stone temple at night, long scraping bow noises on cymbals, slow swells of dissonant strings that fade into silence, a cold draught of air. Absolutely no beat, no rhythm, no pulse, no hip-hop, no synth bass line, no electronic drums, no percussion loop." + END,
 "unease": "Something is terribly wrong under a quiet evening: one very low bowed double bass note held almost without change, a thin high dissonant string harmonic that slowly bends out of tune, distant sub bass pulse, extremely sparse, 45 bpm." + END,
 "creep": "Abstract horror sound texture, completely free time, almost silent slow-burn dread: bowed metal and bowed glass, one whispering high string harmonic that slowly creeps upwards, scratching double bass overtones, a deep far rumble under the earth. No scream. Absolutely no beat, no rhythm, no pulse, no hip-hop, no synth bass line, no electronic drums, no percussion loop." + END,
 "follow": "Abstract horror sound texture, completely free time: scraping cello bow noise, slow breathing-like swells of dissonant strings, a deep rumble that comes closer and closer. Absolutely no beat, no rhythm, no electronic drums, no pulse." + END,
 "terror": "Abstract horror sound texture, completely free time, sleep paralysis in a dark bedroom: a suffocating dense low string cluster that slowly tightens and grows, slow screeching violin glissandos, groaning contrabass, breathless and heavy, no action music, no ostinato, no brass fanfare, no cymbal crash, never resolves. Absolutely no beat, no rhythm, no pulse, no hip-hop, no synth bass line, no electronic drums, no percussion loop." + END,
 "possessed": "Abstract horror sound texture, completely free time like a cold empty temple at night: one enormous detuned low brass and cello drone, slowly bending dissonant string cluster, rare single distant deep booms with long echo, icy metallic overtones. Absolutely no beat, no rhythm, no hip-hop, no synth bass line, no electronic drums." + END,
}
C = genai.Client()
def make(name):
    r = C.models.generate_content(model="lyria-3-clip-preview", contents=CUES[name])
    for part in r.candidates[0].content.parts:
        if part.inline_data and part.inline_data.data: f = D / (name + ".mp3"); f.write_bytes(part.inline_data.data); return f"{f.name} {len(part.inline_data.data)//1024} KB"
    return f"{name}: no audio"
D.mkdir(exist_ok=True)
with ThreadPoolExecutor(6) as ex:
    for line in ex.map(make, sys.argv[1:] or [c for c in CUES if not (D / (c + ".mp3")).exists()]): print(line)
