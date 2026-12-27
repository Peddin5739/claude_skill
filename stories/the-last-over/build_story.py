"""The Last Over: possession horror, landscape, Telugu + Hindi, storyteller only (one set of clips for both languages), every shot moves.
Writes story.json. From the repo root: build_story.py   (run again after the voices are recorded: clip lengths follow them)"""
import json, math, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D)); from lines import CUT, LINES
L = ("te", "hi"); FPS = 24
STYLE = ("Premium stylized dark 3D animated horror feature film, high-end CGI animation look: original human characters with sculpted slightly simplified faces, slightly larger expressive eyes, smooth stylized skin, chunky sculpted hair, "
         "detailed fabric, dramatic cinematic light, deep shadows that stay clearly readable, soft volumetric mist, rural South India, clearly animated and never photorealistic, every person has exactly two arms and two hands with five fingers, "
         "no blood, zero text, letters, signs, logos or watermarks")
NARR = ("Master Indian horror storyteller, deep male voice very close to the microphone, low and intimate, natural native speaker with everyday spoken rhythm, not an announcer, hushed dread, gripping like a viral horror reel, "
        "fast-paced urgent telling with hardly any pauses, every word clear. Only the words, no laughing, no sighs, no breaths")
CAST = [
 {"id": "arjun", "description": "stylized 3D animated Arjun, Indian village boy of 17, slim, warm brown skin, oval face, clean-shaven, big dark-brown eyes, thick eyebrows, wavy black hair falling over the forehead, plain brick-red cotton T-shirt, beige track pants, worn white canvas shoes"},
 {"id": "six", "description": "the six friends, all 17-year-old Indian village boys, exactly six of them and each one only once: 1 Arjun, slim, wavy black hair, brick-red T-shirt, beige track pants; 2 the tall one, sky-blue short-sleeve shirt, black track pants; 3 the chubby one, round glasses, bottle-green T-shirt, grey track pants; "
  "4 the curly one, thick curly hair, mustard-yellow T-shirt, brown track pants; 5 the cropped one, very short hair, white T-shirt, navy track pants; 6 the small one, neat side-parted hair, violet T-shirt, dark grey track pants. All wear long pants and worn canvas shoes, no writing on the clothes"},
 {"id": "bell", "description": "the silver ghungroo: one single heavy antique round silver ankle bell, as big as a small lime, with fine old engraved rings, a cross-shaped slit at the bottom and a small loop at the top, blackened with soot in all grooves, a frayed faded red thread tied through the loop, and one strand of long coarse black hair knotted into the red thread"},
 {"id": "shadow", "description": "the seventh shadow: an extremely tall, very thin, stooped human-like figure made of pitch-black hollow darkness with frayed smoky edges, no face at all, only an empty black hollow where the face should be, long thin arms with very long ash-grey fingers, thin ash-grey lower legs and bare ash-grey feet that are twisted completely backward"},
]
SIX = "all six friends (brick-red, sky-blue, bottle-green, mustard-yellow, white and violet shirts)"
GOLD = "Warm golden evening sunlight, long soft shadows, dust glowing in the air, cheerful"
GREY = "Sickly bruised grey-violet sky without any sun, cold dim light, thin mist, everything looks drained of colour, ominous but clearly readable"
NIGHT = "Moonlit night, cold deep-blue light, thin ground mist, dark but every shape clearly readable"
GROUND = "a dusty village cricket ground of packed red earth at the edge of a South Indian village, three simple wooden stumps, coconut palms and tiled village houses far behind"
FARM = "the abandoned farm right beside the ground: dense dry thorny bushes, dead grey trees, a broken old wooden fence"
ROOM = "Arjun's small village bedroom: pale blue-green lime-washed walls with cracks, a simple wooden bed with a white sheet and a pillow, one barred window with cold moonlight, beside the bed a small old wooden study table with a few closed books and the silver ghungroo lying alone at its front edge, a ceiling fan. No pictures on the walls"
HOUSE = "a simple old South Indian village house with lime-washed wall, a dark wooden front door with a stone threshold painted with yellow turmeric and red kumkum dots, and right beside the door outside a brass water tap on a short pipe over a wet stone slab with a small brass pot"
QUIET = " Mouths closed, nobody speaks."
S = []
def meta(i, l):
    p = D / f"audio/{l}/{i}.json"; return json.loads(p.read_text()) if p.exists() else None
def base(i, chars, visual, motion, **k):
    x = {"id": i, "characters": chars, "animate": True, "camera": "static", "effect": "none", "transition": "none", "captionPosition": "bottom", "visual": visual, "motion": motion, **k}; S.append(x); return x
def fit(m, n):
    """the last moment named in a motion lies at 70% of the time the shot is seen, at the latest"""
    q = [float(v) for v in re.findall(r"second (\d+(?:\.\d+)?)", m)]
    if not n or not q or max(q) <= .7 * n: return m
    return re.sub(r"second (\d+(?:\.\d+)?)", lambda v: f"second {float(v[1]) * .7 * n / max(q):.1f}", m)
def length(i, tail):
    m = [meta(i, l) for l in L]
    return max(math.ceil((q.get("voiceEnd", q["speechEnd"]) + tail) * FPS) + 9 for q in m) / FPS if all(m) else None
def cut_len(i, te_hi, k, n, tail):
    """seconds shot k of n lasts in the longer language"""
    o = []
    for l in L:
        m = meta(i, l)
        if not m: return None
        end = (math.ceil((m.get("voiceEnd", m["speechEnd"]) + tail) * FPS) + 8) / FPS; e = [0, *[m["words"][w]["start"] + .12 for w in te_hi[l]], end]; o.append(e[k + 1] - e[k])
    return max(o)
def N(i, chars, visual, motion, tail=.2, emo="", like=(), i2v=False, **k):
    te, hi = LINES[i]
    if i in CUT: k["cutAt"] = CUT[i]
    x = base(i, chars, visual, motion + QUIET, narration={"te": te, "hi": hi}, like=list(like), tail=tail, i2v=i2v, **k); x["voiceStyle"] = NARR + ("; " + emo if emo else "")
    if k.get("shots"):
        for n, h in enumerate(k["shots"]):
            u = cut_len(i, k["cutAt"], n, len(k["shots"]), tail); h["motion"] += QUIET
            if u: h["clipSeconds"] = max(4, math.ceil(u + .15)); h["motion"] = fit(h["motion"], u)
    else:
        n = length(i, tail)
        if n and .02 < n % 1 < .3 and tail > n % 1: x["tail"] = tail = round(tail - n % 1 - .01, 3); n = length(i, tail)   # a few hundredths over a full second would pay for a whole one
        if n: x["clipSeconds"] = max(4, math.ceil(n - .02)); x["motion"] = fit(x["motion"], n)
def A(i, use, chars, visual, motion, like=(), i2v=False, **k): base(i, chars, visual, motion + QUIET, seconds=use, clipSeconds=max(4, math.ceil(use)), like=list(like), i2v=i2v, **k)
def CARD(i, use=None, tail=.4, emo="", **k):
    te, hi = LINES.get(i, (None, None))
    x = base(i, [], "black picture (made free by cards.py)", "made by cards.py", tail=tail, card=True, clipSeconds=4, **k)
    if te: x["narration"] = {"te": te, "hi": hi}; x["voiceStyle"] = NARR + ("; " + emo if emo else "")
    if use: x["seconds"] = use
# 0 ------------------------------------------------------------------ caution
CARD("c01", use=3.4, tail=.1, emo="urgent low whisper")
N("c02", [],
  "Close medium shot of a very old Indian village grandfather with deep wrinkles, white moustache, white cotton shawl over his shoulders, sitting in the dark on a village porch, lit only from below by one small clay oil lamp in front of him, grave warning eyes looking straight at us, one hand raised beside his face showing exactly two fingers, index and middle finger, black night behind him",
  "The lamp flame flickers and shadows move over his face, he slowly lifts his hand with the two raised fingers a little higher and slowly nods once, never blinking. Slow push-in to his eyes", emo="urgent low whisper")
N("c03", [],
  "Low close shot at deep dusk of a strange small bundle of dark red cloth tied with black thread, with dried lemons and red kumkum powder around it, lying alone on cracked dry field soil in front of black thorny bushes, a young person's bare forearm and hand reaches down into the picture from the upper left toward it, the fingers still a hand's breadth away",
  "The hand slowly comes closer to the bundle; at second 4.5 the bundle suddenly twitches by itself and the hand stops dead and quickly pulls back out of the picture. The thorns sway. Slow push-in to the bundle", emo="urgent low whisper", tail=.3)
N("c04", [],
  "Low close shot at night outside a village house: a man's two bare dusty feet and lower legs, white dhoti lifted a little, standing on a wet stone slab in front of a stone threshold painted with yellow turmeric and red dots, one hand holds a small brass pot and pours clear water over the feet, warm lamplight from the open door, darkness behind him",
  "Water pours steadily from the brass pot over both feet and washes grey dust away in streams over the stone; at second 4.5 one clean wet foot lifts and steps over the painted threshold into the warm light. Static low camera", emo="urgent low whisper", tail=.3)
N("c05", ["six"],
  f"Wide shot in cold blue mist just before sunrise: {SIX} stand in one straight row side by side on an empty village road, seen from behind, backs to us, arms hanging down stiffly, heads hanging forward, completely motionless, bare trees and dark tiled houses fade into the fog in front of them",
  "All six stand completely still, only mist drifts and clothes move faintly; at second 6 all six heads slowly tilt to the right shoulder at exactly the same moment and stay like that. Nobody walks, nobody turns around. Slow push-in from behind", emo="urgent low whisper, the last sentence slower and chilling", tail=.7, i2v=True)
# 1 ------------------------------------------------------------------ the ball
N("h01", ["six"],
  f"Very wide establishing shot of {GROUND}: {SIX} playing cricket, small in the wide picture, one batsman at the stumps, one bowler, one wicketkeeper and three fielders spread out. On the right edge {FARM}. {GOLD}, big golden sun low on the left",
  "The bowler jogs in, the fielders clap and bounce on their feet, palm leaves sway, birds fly across the golden sky. Slow crane move forward", tail=1.6, emo="calm and low, as if he already knows how terribly this evening ends",
  text={"te": "చివరి ఓవర్\n ", "hi": "आख़िरी ओवर\n ", "position": "top", "at": 0.5, "until": 3.05, "size": 1.75})
N("h02", ["six"],
  f"Medium wide shot of {SIX} standing close together in a happy huddle on {GROUND}, arms around shoulders, laughing, faces to us, the tall one in the sky-blue shirt holds a wooden cricket bat over his shoulder. {GOLD}",
  "The six friends laugh and sway together, the curly one playfully ruffles Arjun's hair, the tall one bounces the bat on his shoulder. Everybody stays in place. Slow push-in", emo="calm and low, a hint of unease underneath", like=["h01"], i2v=True)
N("h03", ["six"],
  f"Medium shot of the curly boy in the mustard-yellow T-shirt, the bowler, grinning on {GROUND}, he holds a bright yellow-green tennis ball in his left hand and raises his right hand high showing exactly two fingers, behind him the cropped boy in white and Arjun in brick-red stand and cheer, soft in the background. {GOLD}",
  "The bowler wiggles his two raised fingers, tosses the tennis ball up once, catches it and turns to run in; the two friends behind him clap. Slow sideways glide", emo="low, tension slowly building", like=["h01"])
N("h04", ["six"],
  f"Dynamic low angle shot from the front of the tall boy in the sky-blue shirt batting in front of the three wooden stumps on {GROUND}, wooden bat lifted high behind his shoulder, eyes fixed on a yellow-green tennis ball flying toward him, only this one boy in the picture. {GOLD}",
  "At second 1.2 he swings the bat with full power and hits the ball hard in front of him, the ball shoots up over the camera and out of the picture, dust bursts from the ground, he follows through and looks up after it with an open proud smile. Camera tilts up a little", emo="low, tension building", tail=.9, like=["h01"])
N("h05", [], "", "", tail=.35, shots=[
  {"characters": ["six"], "like": ["h01"], "visual": f"Wide low shot from behind the cropped boy in white and Arjun in brick-red, who stand on {GROUND} with their heads thrown back, looking up at a small yellow-green tennis ball flying high through the golden sky toward {FARM}. {GOLD}", "motion": "The tennis ball flies in a high arc from the left to the right over the thorny bushes, both boys turn their heads and follow it with their eyes. The camera pans right with the ball."},
  {"characters": [], "like": ["h01"], "visual": f"Low shot inside {FARM}, seen from the ground between dry thorny twigs, dead leaves and dusty soil in front, last golden sunbeams fall through the thorns, a yellow-green tennis ball drops down from above, no people", "motion": "At second 0.8 the tennis ball crashes down through the thorny twigs, bounces once on the dusty soil and rolls slowly away from us into the dark under the bushes, dry leaves fly up. Locked camera."}])
N("h06", ["six"],
  f"Very wide shot of {GROUND} with {SIX} standing spread out, small in the picture, all looking toward {FARM} on the right. Half of the picture on the left still in warm golden sunlight, but from the farm on the right a huge unnatural black shadow already covers a quarter of the ground, and above it the sky turns bruised grey-violet",
  "The huge shadow races from the farm on the right across the whole ground to the left and swallows the boys one after another; the golden sunlight dies completely, the whole sky turns sickly bruised grey, dust blows, the boys shrink back and look up. Slow pull-back", emo="suddenly hushed, dread", tail=.9, like=["h01"], i2v=True)
N("h07", [],
  f"Medium shot of a bare dead grey tree branch with seven small brown sparrows sitting in a row, some with open beaks in the middle of singing, behind them the pale sun disappears behind a wall of bruised grey-violet cloud. {GREY}. No people",
  "The last light behind the birds goes out like a lamp; at second 1.8 all birds close their beaks and freeze, then all turn their heads to the right at the same moment and stare, completely still. Slow push-in", emo="hushed dread", i2v=True)
N("h08", [], "", "", tail=.25, emo="hushed dread", shots=[
  {"characters": ["six"], "like": ["h06"], "visual": f"Medium shot of the chubby boy with round glasses in bottle-green, the small boy in violet and the tall boy in sky-blue standing on {GROUND} side by side, freezing, arms wrapped around themselves, worried eyes looking to the right. {GREY}", "motion": "A hard icy wind from the right presses their shirts and hair flat to the left, dust and dry leaves fly past, they shiver, squint and press their arms tighter. No breath and no smoke comes out of any mouth, the air in front of their faces stays completely clear, no white streaks. Slow push-in."},
  {"characters": [], "like": ["h05_2"], "visual": f"Low close shot on the ground inside {FARM}: a small heap of wet grey-black ash with a half-burnt white camphor tablet glowing at its edge, thin pale smoke curls up between the thorny twigs. {GREY}. No people", "motion": "Thin pale smoke curls up from the camphor and is blown toward the camera, flakes of ash lift off and drift through the air. Slow push-in."}])
N("h09", ["arjun"],
  f"Medium shot from inside the thorny bushes of {FARM}: Arjun pushes two thorny branches apart with both hands and steps in toward us, bent forward, searching with his eyes on the ground, the grey empty cricket ground behind him. {GREY}",
  "Arjun pushes the thorny branches aside, ducks under one and takes two careful steps toward us, his eyes search the ground, he flinches when a thorn catches his sleeve. The camera moves slowly backwards in front of him", emo="hushed, tense", like=["h08_2"])
N("h10", ["bell"],
  f"High angle shot looking down on bare cracked soil between thorny twigs: a small perfect circle drawn with dry black ash, as wide as a dinner plate, inside it lies one yellow-green tennis ball and right next to the ball one small silver ghungroo with a red thread, half in shadow. {GREY}. No people, no hands",
  "Everything lies completely still, a little ash dust drifts; the camera sinks slowly closer and glides from the tennis ball to the silver bell beside it; at second 6 a cold gleam of light runs over the silver", emo="hushed, tense, the last words slower", like=["h08_2"], i2v=True)
N("h11", ["bell"],
  f"Extreme close-up of the single silver ghungroo lying on black ash and cracked soil, soot in all the engraved grooves, the frayed faded red thread tied through its loop, one strand of long coarse black hair knotted into the red thread and trailing away over the ash toward the right, the tennis ball only a soft blur behind. {GREY}. No people, no hands",
  "The camera glides extremely close and slowly along the silver bell, then along the red thread to the knot and on along the long black hair; at second 6 the end of the black hair slowly curls by itself like something alive", emo="hushed, almost disgusted fascination", like=["h10"], i2v=True, tail=.3)
N("h12", ["arjun", "bell"],
  f"Medium close shot of Arjun crouching between the thorny bushes, he holds the silver ghungroo by its red thread with one hand in front of his face, eyes wide with greedy wonder, the other hand rests on his knee. {GREY}, a faint cold silver gleam on his face",
  "Arjun turns the bell slowly before his eyes and smiles a little with closed lips; at second 3.8 he shakes it three times next to his ear and listens. Slow push-in", emo="hushed, tense", like=["h09"])
N("h13", ["arjun", "shadow", "bell"],
  f"Close shot of Arjun's face on the left third of the picture, turned slightly sideways, he holds the silver ghungroo beside his ear and frowns, puzzled. Behind him on the right, out of focus among the dead trees, stands an extremely tall thin pitch-black figure without a face, motionless. {GREY}",
  "Arjun shakes the bell once more beside his ear and frowns, he does not notice anything; behind him the tall black figure stands still, then at second 3 slowly tilts its head to one side. Almost still camera, very slow push-in", emo="barely audible whisper, frozen", like=["h12"], tail=.9)
N("h14", ["arjun", "bell"],
  f"Medium shot from the side of Arjun standing between the thorny bushes, shoulders pulled up, shivering, looking back over his shoulder with uneasy eyes, his right hand with the silver ghungroo is just above the open side pocket of his beige track pants, behind him only empty grey mist and dead trees. {GREY}",
  "Arjun shivers and looks back over his shoulder into the empty mist; at second 3.2 he shrugs, slips the silver bell into his side pocket and pats the pocket. Slow push-in", emo="hushed, tense", like=["h12"])
N("h15", ["arjun"],
  f"Shot from deep inside the dark thorny bushes looking out through a gap in the thorns: in the middle distance Arjun, seen from behind, holds the yellow-green tennis ball in his raised throwing hand at the edge of the grey cricket ground, his friends small and far away on the ground. The thorny branches in the near foreground frame the picture left and right, black and out of the light. {GREY}",
  "Arjun throws the ball toward his friends and runs away from us out to them; at second 2.6 four very long thin ash-grey fingers slowly curl around the thorny branch in the near foreground on the right, as if something watches him from the bushes. Locked camera", emo="hushed, ominous", like=["h09"], tail=1.1)
# 2 ------------------------------------------------------------------ the unwashed feet
N("u01", ["six"],
  f"Wide shot of {SIX} on {GROUND}, the match goes on without joy: the tall boy stands at the stumps with the bat hanging down, the curly boy holds the tennis ball without throwing, the others stand far apart with hanging shoulders, serious uneasy faces. {GREY}, thin mist crawls over the ground from the farm on the right",
  "The bowler throws the ball limply, the batsman only blocks it with a dull tap, nobody cheers, two boys look uneasily over their shoulders toward the farm, mist crawls over the ground. Slow pull-back", emo="low, uneasy", like=["h06"], i2v=True)
N("u02", ["six"],
  f"Close shot from directly behind the cropped boy in the white T-shirt, his bare neck and the back of his head fill the middle of the picture, goosebumps on the skin, beyond him the tall boy in sky-blue stands small and blurred on the empty ground. {GREY}. Nobody else",
  "The camera creeps slowly closer to the boy's bare neck like someone breathing on it; the tiny hairs on his neck rise; at second 3.4 he puts one hand on his neck and turns his head halfway around with frightened eyes, there is nobody. Slow creeping push-in", emo="barely above a whisper, very close to the ear", like=["u01"], tail=.4)
N("u03", ["six"],
  f"Wide shot of a narrow South Indian village lane at nightfall between old lime-washed walls and tiled roofs, one single dim yellow street lamp on a wooden pole: {SIX} walk toward us in a loose group, tired and silent, the tall one carries the bat, the curly one carries three wooden stumps under his arm. Behind them the lane disappears in blue-black darkness. {NIGHT}",
  "The six boys walk slowly toward us, tired, looking at the ground, the street lamp flickers twice; far behind them in the darkness of the lane something tall and black stands for a moment. The camera moves slowly backwards in front of them", emo="low, ominous", i2v=True, tail=.4)
A("u04", 4.6, ["six"],
  f"Very low shot just above the dusty ground of the village lane at night: in the background the canvas shoes and lower legs of the boys walk away from us toward the dim yellow street lamp, in the near foreground the empty dusty lane with two fresh bare human footprints of dark grey ash, clear toes and heels, in the light of the lamp. {NIGHT}",
  "The boys' shoes walk away from us in the background; in the dust between them and us bare footprints of dark grey ash appear out of nowhere one after another, left, right, left, right, one every half second, following the shoes; there is no person above them, a little dust jumps up with every print. Locked low camera", like=["u03"], i2v=True)
N("u05", [],
  "Wide shot of a long pale lime-washed village wall at night, lit by a dim yellow street lamp, no people in the picture, only shadows on the wall: the sharp dark shadows of six walking boys of normal height in a row, one of them with a cricket bat, moving to the left, and behind them on the right edge a seventh shadow, twice as tall, terribly thin and stooped, with very long hanging fingers",
  "The six shadows of the boys walk along the wall to the left at the same calm speed; the seventh, terribly tall thin shadow follows them on the wall with slow long steps and slowly stretches one long-fingered hand toward the last boy's shadow. Locked camera", emo="whisper, ominous", i2v=True, tail=.9)
N("u06", ["arjun"],
  f"Medium wide shot at night from the dark lane: {HOUSE}. Arjun, tired, clothes and shoes covered with dust, is just stepping over the painted threshold through the open door into the warm yellow light, he does not look at the water tap beside him. {NIGHT}",
  "Arjun walks tired over the painted threshold into the house with his dusty shoes, small clouds of dust fall from them, the warm light swallows him; at second 4 the door slowly swings half shut behind him. A drop falls from the tap. Slow push-in to the door", emo="low, regretful")
N("u07", ["arjun", "bell"], "", "", tail=.35, emo="low, regretful", shots=[
  {"characters": ["arjun"], "like": [], "visual": "Very low close shot of a smooth grey cement floor inside a village house at night, warm yellow light: a boy's legs in beige track pants, one dusty white canvas shoe is just being pushed off with the other foot, grey-black dust and ash fall from the shoes onto the clean floor", "motion": "He kicks the first dusty shoe off, then the second one, the shoes tumble onto the floor and grey-black dust spills out over the clean floor, then the feet walk out of the picture to the right. Locked low camera."},
  {"characters": ["arjun", "bell"], "like": [], "visual": f"Medium wide shot of {ROOM}. In the near foreground on the left the study table with the silver ghungroo, behind it Arjun in his brick-red T-shirt and beige track pants falls backwards onto the bed, exhausted, eyes closing. Dim warm light from the door mixes with cold moonlight", "motion": "Arjun drops heavily onto the bed on his back, the mattress bounces, his arm falls beside him and he falls asleep at once. The silver bell in the foreground stays perfectly still. Slow push-in toward the bell."}])
N("u08", [],
  f"Close medium shot at night of the brass water tap beside the closed dark wooden front door, an unused dry small brass pot under it on the stone slab, one drop of water hangs from the tap, the painted threshold at the right. {NIGHT}. No people",
  "One drop falls slowly from the tap into the empty pot; at second 3.5 a bare footprint of dark grey ash appears out of nowhere on the stone slab, then a second one on the painted threshold, directly before the closed door; there is nobody. Slow push-in", emo="low, regretful, ominous", like=["u06"], i2v=True, tail=.9)
N("u09", ["shadow"],
  "Low shot from inside a village house at night looking out through the open front door: in the near foreground on the warm lit cement floor two clean wet bare feet of a boy have just stepped in, wet shining footprints behind them, then the stone threshold painted with yellow turmeric and red kumkum dots, and outside in the blue moonlight behind the threshold stands the tall black faceless shadow, stopped, it cannot come in",
  "The clean wet feet walk on toward us and out of the picture; the tall black shadow outside stretches one long ash-grey hand over the painted threshold, the threshold glows faintly golden, and at second 4 the hand jerks back as if burnt and the shadow shrinks away into the night. Locked low camera", emo="low, regretful")
N("u10", ["arjun"],
  f"Low shot along the floor of a dark passage inside the village house at night: on the clean grey cement floor dusty shoe prints lead from us to an open bedroom door, beside them the first bare footprints of black ash, through the open door the wooden bed with sleeping Arjun in brick-red T-shirt in cold moonlight. {NIGHT}. Nobody else",
  "Bare footprints of black ash appear out of nowhere one after another on the floor, left, right, left, right, always closer to the open bedroom door and to the bed where Arjun sleeps; there is nobody. The camera follows them slowly just above the floor", emo="low, fateful", like=["u07_2"], i2v=True, tail=.7)
# 3 ------------------------------------------------------------------ the night
N("n01", ["arjun", "bell"],
  f"Wide shot of {ROOM}: Arjun sleeps on his back on the bed in his brick-red T-shirt, deep blue darkness, one stripe of moonlight falls exactly on the study table and the silver ghungroo in the foreground. The fan turns slowly. {NIGHT}",
  "The ceiling fan turns slowly, the curtainless window lets moonlight move over the floor, Arjun's chest rises and falls, everything is quiet. Very slow push-in toward the silver bell on the table", emo="whisper", like=["u07_2"], tail=1.3,
  text={"te": "2:15 AM", "hi": "2:15 AM", "position": "top", "at": 0.3, "until": 1.75, "size": 1.9})
N("n02", ["bell"],
  f"Extreme close-up of the silver ghungroo with red thread and black hair lying alone on the old wooden study table in a stripe of cold moonlight, the sleeping boy only a dark blur behind. {NIGHT}. No hands",
  "The bell lies still; at second 2.6 it trembles, then it jerks up and shakes hard by itself, three violent shakes one after another, the red thread whips, the bell dances on the wood; nobody touches it. Slow push-in", emo="whisper, dread", like=["n01"], i2v=True, tail=1.9)
N("n03", [],
  f"Low angle shot from a bed straight up to an old brown three-bladed ceiling fan spinning fast under a dark cracked village ceiling, cold moonlight from the side throws the shadows of the blades over the ceiling. {NIGHT}. No people",
  "The fan spins fast, then slows down more and more and at second 3.8 stops dead with a small jerk; its shadow on the ceiling stays still. Locked camera", emo="whisper, dread", tail=.5)
BED = ("the camera close beside the pillow at mattress height: his face lies large in the lower left on the pillow, seen from the side and slightly from above, his body under a thin sheet leads away to the foot of the bed in the upper right, behind the foot of the bed a big empty dark corner of the room. Deep blue moonlit darkness. Nobody else in the room")
B6 = [("g1", "Arjun, slim boy of 17 with wavy black hair, brick-red T-shirt", "pale blue-green cracked walls"), ("g2", "the tall boy of 17, long face, sky-blue shirt", "plain grey brick walls"), ("g3", "the chubby boy of 17 with a round face, bottle-green T-shirt, his round glasses folded beside the pillow", "faded pink walls"),
      ("g4", "the curly-haired boy of 17, mustard-yellow T-shirt", "yellowish walls and a small wooden cupboard"), ("g5", "the boy of 17 with very short cropped hair, white T-shirt", "rough mud walls"), ("g6", "the small boy of 17 with side-parted hair, violet T-shirt", "white walls and a barred window")]
SHADOW = "an extremely tall, very thin, stooped pitch-black faceless figure with smoky edges and long ash-grey fingers"
N("n04", ["arjun"], "", "", tail=.5, emo="breathless whisper", shots=[
  {"characters": [], "grid": "a", "visual": "six bedrooms at once (made free by grid.py from the clips g1 to g6)", "motion": "made by grid.py"},
  {"characters": ["arjun"], "like": ["n01"], "visual": f"Extreme close-up from above of Arjun's face on the white pillow, eyes wide open in terror staring straight up, beads of cold sweat on forehead and temples, lips pressed together, wavy black hair stuck to the skin. {NIGHT}", "motion": "Only his eyes move, darting left and right in panic, sweat runs down his temple, his jaw trembles, he strains with all his strength but his head and body do not move at all. Very slow push-in."}])
N("n05", ["shadow"], "", "", tail=1.0, emo="breathless whisper, terrified", shots=[
  {"characters": [], "grid": "b", "visual": "six bedrooms at once (made free by grid.py from the clips g1 to g6)", "motion": "made by grid.py"},
  {"characters": ["shadow"], "like": ["n01"], "visual": f"Low angle shot from the pillow of the bed over the white sheet toward the foot of the bed in {ROOM}: behind the wooden foot of the bed stands the tall faceless pitch-black shadow, so tall that its bent neck and hollow head press against the ceiling, long ash-grey fingers rest on the wooden foot of the bed. {NIGHT}. Nobody else", "motion": "The shadow stands motionless, black smoke crawls off its edges; at second 1.6 it slowly bends forward over the foot of the bed toward us, its long grey fingers tighten around the wood one after another. Almost still camera."}])
N("n06", ["shadow"],
  f"Very low close shot on the bedroom floor at the foot of the wooden bed: two thin ash-grey bare lower legs of a tall figure stand there, knees and shins face us but the feet are twisted completely backward, so that both heels point toward us and the toes point away from us, black ash around them on the cement floor, black smoke above the knees. {NIGHT}. Nobody else",
  "Black smoke sinks around the ankles; at second 1.8 one backward foot lifts slowly and steps toward us, heel first, leaving an ash print on the floor. Locked low camera", emo="barely a whisper, horror", like=["n05_2"], i2v=True, tail=1.0)
N("n07", ["arjun"],
  f"Close shot from the side of Arjun lying flat on his back in bed, head pressed into the pillow, mouth wide open in a silent scream, eyes huge with terror, arms stiff at his sides, a tall black shadow falls over the white sheet. {NIGHT}",
  "Arjun screams with a wide open mouth without moving his body, his whole face trembles, veins show at his neck, the black shadow creeps up over the sheet to his chest. Very slow push-in", emo="breathless whisper", like=["n04_2"], tail=.5)
S[-1]["motion"] = S[-1]["motion"].replace(QUIET, " He does not speak, the scream is completely silent.")
N("n08", ["bell"],
  f"Close shot of the old wooden study table in cold moonlight with the silver ghungroo lying on it, from the dark right side one very long, thin, ash-grey hand with black nails has crept over the edge of the table, its long fingers spread around the bell without touching it yet. {NIGHT}. Nobody else",
  "The long ash-grey fingers creep over the wood toward the bell like spider legs; at second 2.8 they snatch the bell with one sudden jerk and pull it away into the darkness on the right, the table stays empty. Locked camera", emo="whisper, tense", like=["n02"], i2v=True, tail=.7)
N("n09", ["arjun", "shadow"],
  f"Side profile shot of the bed: Arjun lies flat on his back on the left, mouth open, eyes wide; from the right the tall faceless pitch-black shadow bends far down over him, its hollow head very close above his face, a thin stream of black smoke begins to flow from the hollow of its head down toward his open mouth. Cold blue moonlit window behind them makes both outlines clear. {NIGHT}. Nobody else",
  "A steady stream of thick black smoke flows from the shadow's hollow head down into Arjun's open mouth, his chest lifts, his fingers stiffen on the sheet; at second 5 his eyes slowly roll. Very slow push-in", emo="whisper, horror, slower", like=["n07"], tail=.5)
A("n10", 3.6, ["arjun"],
  f"Extreme macro close-up of one single wide open dark-brown human eye of Arjun, seen from the front, brown skin and eyelashes with sweat, a small reflection of a tall black figure in the pupil, cold blue light. {NIGHT}",
  "Black ink spreads from the pupil over the iris and then over the whole white of the eye until the entire eye is shiny pitch black at second 2.6; the eye does not blink. Slow push-in", i2v=True)
N("n11", ["six"],
  f"Very wide symmetrical shot down an empty South Indian village street at night, three old tiled houses on the left and three on the right, all six front doors stand open and are black inside, in each doorway stands exactly one of the six friends, stiff, arms hanging, facing the street: brick-red, sky-blue and bottle-green shirts on the left, mustard-yellow, white and violet shirts on the right. Fog, one dim street lamp. {NIGHT}",
  "At second 2.4 all six boys take one stiff step out of their doorways at exactly the same moment and stop, arms hanging, fog rolls along the street. Nobody else appears. Slow push-in down the street", emo="whisper, cold", i2v=True, tail=.9,
  text={"te": "3:30 AM", "hi": "3:30 AM", "position": "middle", "at": 0.2, "until": 2.2, "size": 1.9})
N("n12", ["arjun", "six"], "", "", tail=1.0, emo="whisper, cold horror", shots=[
  {"characters": ["arjun"], "like": [], "visual": f"Frontal close-up of Arjun on the foggy night street, brick-red T-shirt, pale ashen skin, both eyes completely shiny pitch black without any white, looking straight at us, mouth closed, face empty. {NIGHT}, dim yellow street lamp behind him", "motion": "He stares at us without blinking; the corners of his closed mouth slowly begin to pull upwards. Slow push-in."},
  {"characters": ["six"], "like": ["n11"], "visual": f"Medium wide frontal shot of {SIX} walking side by side toward us on the foggy night street, pale skin, all eyes completely pitch black, all with the same unnaturally wide stretched smile, arms hanging stiffly. {NIGHT}", "motion": "All six walk toward us in perfect step like one body, arms hanging, wide smiles frozen, black eyes never blinking, fog swirls around their legs. The camera moves slowly backwards in front of them."}])
N("n13", ["six"],
  f"Very wide shot from behind {SIX} walking in one line away from us over the dark cricket ground toward {FARM}, in the farm between the dead trees stands the tiny outline of a very tall thin black figure waiting. Big pale moon behind the dead trees, fog. {NIGHT}",
  "The six boys walk away from us in perfect step toward the black farm, fog closes behind them; the tall figure between the trees slowly raises one long arm. Slow crane up", emo="whisper", like=["h01"], i2v=True, tail=.5)
N("n14", ["shadow", "bell"],
  f"Extreme low close-up on ash-covered ground between thorny twigs: one thin ash-grey bare foot twisted backward, heel toward us, toes away from us, around the ankle a faded red thread with the silver ghungroo tied to it, black smoke around the leg. {NIGHT}. Nobody else",
  "The ash-grey foot lifts slowly and sets down hard at second 1.6 and again at second 3.0, each time the silver bell on the ankle swings and jumps and black ash puffs up. Locked low camera", emo="low, fateful", like=["n06"], i2v=True, tail=.8)
N("n15", ["six", "shadow"],
  f"Medium wide frontal shot at night in front of the dead trees of the farm: {SIX} stand close together in one row facing us, pitch-black eyes, heads slightly bowed, behind them the giant faceless black shadow towers over all of them, its two long arms spread out around the group, the very long ash-grey fingers lie on the shoulders of the two outer boys. {NIGHT}",
  "The giant shadow slowly pulls its long arms closer around the six boys like a cage, its fingers curl on their shoulders; at second 5 all six lift their heads at the same moment and smile. Slow push-in", emo="low, fateful, the last words slow", i2v=True, tail=.9)
N("n16", ["six"],
  f"Medium wide shot in bright warm daylight: {SIX} sit together on a low stone platform around a big banyan tree in the village, holding small tea glasses, laughing and chatting, normal healthy faces and normal brown eyes, Arjun in brick-red sits in the middle and faces us. Friendly sunny village behind them",
  "The friends laugh and chat with natural gestures; at second 4.6 Arjun in the middle stops laughing, slowly turns his face straight to the camera and his eyes are suddenly completely black while the others go on laughing. Slow push-in to Arjun", emo="calm on the surface, uneasy underneath", tail=.7)
S[-1]["motion"] = S[-1]["motion"].replace(QUIET, " No audible speech.")
N("n17", ["six"],
  f"Medium shot from behind at the edge of the dense black thorny bushes at midnight, full moon: {SIX} walk one behind the other into a narrow black gap in the bushes, the first two already half swallowed by the darkness, Arjun in brick-red is the last one. {NIGHT}",
  "One boy after another disappears into the black gap in the bushes; Arjun, the last one, stops at second 4.5, slowly turns his head back over his shoulder toward us with pitch-black eyes and a wide smile, then he goes in. Slow push-in", emo="whisper, ominous", like=["n13"], i2v=True, tail=.4)
N("n18", ["six", "shadow"], f"High wide shot at night into a clearing between black thorny bushes and dead trees: {SIX} kneel in a circle, seen from behind and from above, heads bowed to the ground before the giant faceless black shadow standing in the middle of the circle with spread arms, a big ring of black ash around them. {NIGHT}",
  "The six kneeling boys slowly rock forward and back in the same rhythm, black smoke rises from the ash ring and flows into the giant shadow, which grows taller. Slow crane up.", tail=1.2, emo="slow, chilling whisper", like=["n15"])
# 4 ------------------------------------------------------------------ closing caution
CARD("e01", use=5.6, tail=1.0, emo="slow, chilling, direct to the listener")
N("e02", ["bell"],
  f"Low wide shot of a lonely crossroads of four dusty village paths at night under a full moon: exactly in the middle in the near foreground a small circle of black ash with a gleaming silver ghungroo with red thread inside it, far behind at the edge of the path stands one motionless boy as a dark outline, watching. {NIGHT}",
  "The silver bell gleams in the moonlight, mist drifts over the crossroads; the dark figure of the boy in the far background slowly tilts his head. Slow push-in to the bell", emo="slow, chilling, direct to the listener", i2v=True, tail=.4)
N("e03", [],
  f"Low medium shot at night: {HOUSE}, the tap is running, a young Indian woman in a plain teal salwar kameez holds up the hem a little and washes her bare feet under the running water, black ash flows away from her feet over the stone, warm light from the open door. {NIGHT}",
  "Clear water runs over her feet and black ash streams away over the stone into the dark, she rubs one foot over the other; at second 4.5 she turns off the tap. Slow push-in to the feet", emo="slow, chilling, direct to the listener", like=["u06"], tail=.3)
N("e04", [],
  f"Low shot from inside a dark modern Indian home hallway at night toward the closed wooden front door, a thin line of cold light under the door, on the clean pale floor tiles two bare footprints of black ash just inside the door, clear toes and heels. {NIGHT}. No people",
  "Bare footprints of black ash appear out of nowhere one after another on the tiles, left, right, left, right, coming straight from the door toward the camera, faster and faster, the last one directly in front of us; nobody is there. Locked low camera", emo="slowest and quietest, a whisper into the ear", i2v=True, tail=.5)
CARD("e05", use=2.6)
OV = {
 "n09": ("Extreme close side view: Arjun lies on his back on the pillow, eyes wide, mouth wide open; from the upper right hangs the hollow faceless black head of the shadow very close above his face, thick black smoke pours from the hollow head into his open mouth. " + NIGHT,
         "The thick black smoke flows steadily out of the hollow black head down into his open mouth, the head sinks slowly even closer, his eyes tremble and roll upward. He lies rigid. Very slow push-in"),
 "n12_2": ("Medium shot from the waist up of the six friends standing shoulder to shoulder facing us on the foggy night street, ashen grey skin, completely shiny pitch-black eyes, the same unnaturally wide stiff joyless grin on every face. " + NIGHT,
           "They stand perfectly still like dolls, grinning without blinking, only fog moves; at second 1.6 all six heads tilt slowly to the same side at exactly the same moment and all take one stiff step toward us. Slow push-in"),
 "e04": ("Low frontal shot along the floor of a dark modern Indian home hallway at night, the closed wooden front door in the centre at the far end, a trail of black ash prints of bare feet comes from the door over the pale tiles toward the camera. No people",
         "New black ash footprints of bare feet appear out of nowhere one after another on the tiles, left, right, left, right, always closer to the camera, faster and faster, the last one directly in front of us; nobody is there. The door stays closed. Locked low camera"),
 "h06": ("Very wide shot of a red-earth village cricket ground with six boys standing spread out, all looking toward the abandoned thorny farm on the right. Golden evening light on the left, a flat dark shadow lies over the ground in front of the farm on the right, grey-violet clouds above it",
         "Only the light changes: a huge flat cloud shadow glides over the ground from right to left like an eclipse until the whole ground lies in the dark, the sun goes out behind grey cloud, the golden colour drains out of the picture and the sky turns bruised grey-violet. The six boys stay where they are, shrink together and slowly look up at the sky. No creature, no smoke, no figure, nothing flies, only light and wind. Slow pull-back"),
 "h03": ("Medium shot of the curly boy in the mustard-yellow T-shirt and long brown trousers, the bowler, grinning on the cricket ground, a yellow-green tennis ball in one hand, the other hand raised high with exactly two fingers, two friends far behind him clap. Warm golden evening light",
         "He stands in place facing us the whole time: he shakes his two raised fingers twice, lowers that hand, tosses the tennis ball up once and catches it, then his grin fades and he narrows his eyes in concentration. He does not turn around and does not run. The two friends in the background clap. Slow push-in to his face"),
 "n06": ("Very low close shot on a dark bedroom floor: two thin ash-grey bare lower legs and feet of a ghost figure, the feet twisted backward so that both heels point toward us, black ash on the floor, black smoke around the shins, behind them the wooden front of a bed. " + NIGHT,
         "Black smoke sinks around the ankles; at second 1.8 one foot lifts slowly and steps toward us, heel first, leaving a black ash print on the floor. Locked low camera"),
 "e02": ("A lonely crossroads of four pale dusty village paths at night under a full moon, seen slightly from above, exactly where the paths cross lies a thin circle of black ash with one gleaming silver ghungroo inside, far behind stands one motionless boy as a dark outline. " + NIGHT, None),
}
for x in S:
    for k, h in enumerate(x.get("shots") or [x], 1):
        o = OV.get(f"{x['id']}_{k}" if x.get("shots") else x["id"])
        if o: h["visual"] = o[0]; h["motion"] = fit(o[1], h.get("clipSeconds")) + QUIET if o[1] else h["motion"]
# where a clip starts, so that the action falls on its words (seconds, per language)
FROM = {"h04": (.68, .68), "c04": (.6, 1.5), "h13": (.5, 1.5), "h15": (.6, .6), "u05": (1.2, 1.2), "u06": (.95, 1.0), "u08": (1.0, 1.0), "u09": (.45, .45), "n02": (1.3, 1.5), "n03": (.9, 1.2), "n06": (1.0, .6),
        "n08": (1.2, 1.3), "n13": (.9, 1.6), "n14": (.9, 1.2), "n16": (2.1, 1.35), "n17": (.19, .19)}
for x in S:
    if x["id"] in FROM: x["clipFrom"] = dict(zip(L, FROM[x["id"]]))
# the opening keeps the two rules secret; the story and the ending tell them (owner, 28 Dec 2026)
S[:] = [x for x in S if x["id"] not in ("c03", "c04")]
story = {"slug": "the-last-over", "source": "Original horror story", "style": STYLE, "tier": "mixed", "languages": list(L), "formats": ["landscape"], "fps": FPS, "accent": "#D32222", "budgetUsd": 30,
 "voices": {l: "gemini:Algenib" for l in L}, "voiceStyle": NARR, "musicVolume": 1, "endCard": "black", "title": {"te": "చివరి ఓవర్", "hi": "आख़िरी ओवर"}, "moral": {"te": "", "hi": ""}, "characters": CAST, "scenes": S,
 "rooms": [{"id": i, "visual": f"Wide 16:9 shot at night in a simple South Indian village bedroom with {w}, {BED}. He is asleep with closed eyes and closed mouth: {b}".replace("his face", f"the face of the sleeping boy"),
            "motion": f"He sleeps; at second 1.0 his eyes snap wide open in terror and he lies completely rigid, only his eyes move, mouth closed; at second 2.6 the darkness in the corner behind the foot of the bed gathers into {SHADOW}, which rises slowly behind the foot of the bed until it stands there motionless. Locked camera, no camera movement." + QUIET} for i, b, w in B6]}
(D / "story.json").write_text(json.dumps(story, ensure_ascii=False, indent=1))
sh = [h for x in S if not x.get("card") for h in (x.get("shots") or [x]) if not h.get("grid")]
sec = sum(h.get("clipSeconds", 5) for h in sh) + 6 * 5; print(len(S), "scenes,", len(sh) + 6, "clips,", sec, f"s of clips = ${sec * .07:.2f}, {len(sh) + 6 + 4} pictures = ${(len(sh) + 10) * .05:.2f}")
