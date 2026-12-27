"""sheets.py : reference sheets. Arjun, the line-up of all six friends, the bell, the shadow. $0.05 each; existing sheets are kept."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, "pipeline")
import gen_images as g
from common import NO_TEXT, load_story
D = Path(__file__).resolve().parent; C = D / "characters"; g.GEMINI_MODEL = g.MIXED_MODEL; T = {c["id"]: c["description"] for c in load_story(D)["characters"]}
LOOK = ("Premium stylized 3D animated feature film character, high-end CGI: sculpted slightly simplified face, slightly larger expressive eyes, smooth stylized skin with soft subsurface light, chunky sculpted hair strands, detailed fabric. Clearly an animated character, never photorealistic")
def draw(name, prompt, refs=(), aspect="3:4"):
    o = C / f"{name}.png"
    if not o.exists(): g.save_png(g.gemini_image(prompt, list(refs), aspect), o)
def boys():
    draw("arjun", f"{T['arjun']}. Relaxed standing pose, neutral face, mouth closed, empty hands. {LOOK}. One single full-body figure from head to feet, front three-quarter view, exactly two arms and five fingers on each hand, plain empty soft cream background, even studio light. No other figures, no panels. {NO_TEXT}")
    draw("six", "Character line-up for an animated film. Exactly six Indian village boys aged 17 stand side by side in one row, full body from head to shoes, facing us, relaxed, neutral friendly faces, empty hands. From left to right: first Arjun exactly as in the reference image (slim, wavy black hair, plain brick-red T-shirt, beige track pants); second a tall boy with a long face, plain sky-blue short-sleeve shirt, black track pants; third a chubby boy with a round face and round glasses, "
         "plain bottle-green T-shirt, grey track pants; fourth a boy with thick curly hair, plain mustard-yellow T-shirt, brown track pants; fifth a boy with very short cropped hair, plain white T-shirt, navy track pants; sixth a small thin boy with neat side-parted hair, plain violet T-shirt, dark grey track pants. All wear long pants and worn white canvas shoes, all clean-shaven, six clearly different faces. "
         f"{LOOK}. Exactly six figures, each one only once, plain empty soft cream background, even studio light, no panels. {NO_TEXT}", [C / "arjun.png"], "16:9")
def bell(): draw("bell", f"Object design for an animated ghost film: {T['bell']}. Exactly ONE bell, seen large from the front and slightly from above, lying on a plain empty soft cream background, even studio light. High-end stylized CGI, clearly animated, never photorealistic. No ankle strap, no second bell, no hands, no people, no panels. {NO_TEXT}", aspect="4:3")
def shadow(): draw("shadow", f"Creature design for an animated ghost film without blood: {T['shadow']}. The body faces us, standing stooped, but the bare ash-grey feet are turned completely backward: we see both heels in front and the toes point away behind. One single full-body figure from head to feet on a plain pale grey background, even studio light. High-end stylized CGI, clearly animated, never photorealistic. No eyes, no mouth, no teeth, no clothes details, no other figures, no panels. {NO_TEXT}")
with ThreadPoolExecutor(3) as ex: [f.result() for f in [ex.submit(boys), ex.submit(bell), ex.submit(shadow)]]
from PIL import Image
c = Image.new("RGB", (2000, 1160), "white"); f = lambda n: Image.open(C / f"{n}.png")
c.paste(f("six").resize((1160, 653)), (0, 0)); c.paste(f("arjun").resize((375, 500)), (0, 657)); c.paste(f("bell").resize((667, 500)), (400, 657)); c.paste(f("shadow").resize((810, 1080)), (1170, 0)); c.save(D / "build/sheets.jpg", quality=90)
