# Landscape story in Telugu and Hindi (YouTube)

The recipe behind "The Curse of the Sexy Car": a pasted English comedy script, about 2:30, 16:9, one video per language.
Use it when the owner pastes a longer script or asks for landscape. Shorts: [shorts-workflow.md](shorts-workflow.md);
its voice, picture and clip tips apply here too.

**The one rule above all: every picture shows what is being said at that moment.** The first version of that video
broke it in the middle and in the accident part. The owner saw it at once, and the repair cost $5.35 on top of $13.60.

## Settings that worked

```jsonc
"tier": "mixed", "languages": ["te", "hi"], "formats": ["landscape"], "look": "bright",
"budgetUsd": 14, "musicVolume": 1, "moral": {"te": "", "hi": ""},          // comedy: no moral card
"voices": {"te": "gemini:Puck", "hi": "gemini:Puck"},
"voiceStyle": "Natural native speaker with everyday spoken rhythm, fast comic timing like a hit family comedy film. Only the words, no laughing, no sighs",
"style": "Premium stylized 3D animated comedy feature film look: original human characters with slightly big heads, large expressive eyes, elastic exaggerated faces and strong funny poses, soft smooth skin, detailed fabric, warm Indian sunlight, rich saturated colours, gentle depth of field, crisp comic staging, clearly animated and never photorealistic, zero text, letters, signs, logos or watermarks"
```

- About 40 scenes, 2-6 s each, for 2:30. 24 were clips and 16 stills; `validate.py` warns above half, which is fine here.
- The characters tell the story themselves, each with an own voice: Karthik `gemini:Puck`, Grandma `gemini:Gacrux`,
  Mom `gemini:Kore`, Dad `gemini:Iapetus`, the neighbour `gemini:Fenrir`, the holy man `gemini:Algenib`. Another mood
  (fable, mythology, horror) needs its own `style`, `voiceStyle` and narrator, usually `gemini:Algenib`.
- Things count as characters too: a car or a pet that appears twice gets an entry in `characters` and a sheet.
- Give people who talk a lot in both languages a moustache, beard or veil over the mouth: one clip then serves both.

## 1. Script

- Keep the owner's jokes and scene order. Translate the joke, not the words, into everyday spoken Telugu and Hindi.
- Split the script into beats: a new thing named = a new picture. Every action in the script gets its own scene or
  shot, including the ones without words (getting into the car, the pebble hopping, the scratch).
- Before drawing, write this table for the whole script and fix every row where the last two columns differ:

  | scene | exact line or action | what the viewer must see | who is in the picture |
  |-------|----------------------|--------------------------|-----------------------|

- Two or three things in one line: use `shots` and `cutAt`, so each picture starts on its own word.
  "He bought a black car. Next day all his hair fell out. Don't risk it!" = man with hair, the same man bald, warning finger.
- A story or a comparison somebody tells ("Saturn will sit on your dashboard") is shown literally, not as a talking head.
- A jump in time gets a title: `"text": {"te": "...", "hi": "...", "size": 1.5, "until": 1.6}`.

## 2. Price

- About $13.50 for 2:30 in two languages (24 clips, 40-50 pictures). Quote `cost.py STORY` before paying.
- Never raise `budgetUsd` yourself. If the estimate or a repair would go over it, stop, show the problem and the price, ask.
- Redone pictures and clips are not in the `cost.py` total: add them when reporting what was spent.

## 3. Voices, pictures, clips (in this order)

- Voices first, then `check.py voice STORY --lang te` and `--lang hi`.
- Pictures: draw them all, then open each one next to its line **before paying for a single clip**. A wrong picture costs
  $0.05 to redo, a wrong clip about $0.35. Check: the right people and nobody extra, the right action, the right place,
  mouths closed for whoever is not talking, objects in the right number, no writing, no badges or number plates.
- Same place or object as an earlier picture: `"like": ["s14"]`. Without it the balcony, street or car changes.
- Small but important things (a scratch, a pebble): tight frame, described as clearly visible, same shape in every shot.
- Clips: one action per clip with its second ("At second 1.3 the pebble hops"), then say what must stay still:
  "locked camera", "no other people", "his left hand stays empty". Say who keeps their mouth closed.
- Watch every clip as frames (`sync.py frames STORY s24 --at 0.5,1,1.5,2 --format landscape`): AI clips add strangers,
  extra objects and letters after the first second.
- Talking faces with a visible mouth: `lines` (one clip per language), then set `speech.parts` from the clip's own sound.

## 4. Sound

- Film music from `pipeline/music.py` (`lyria-4`, $0.10 a song of 45 seconds to 5 minutes, so one song can carry several scenes) plus effects from `sfx_kit.Bed` and real sounds from the clips. One file per
  language, because scene lengths differ: `render.py STORY --lang te --music STORY/sfx_te.wav`.
- The music steps back while somebody speaks. Half a second of silence after a deadpan line makes the joke.
- Changed a scene length, `cutAt` or a voice? Build the sound files again before rendering.

## 5. Render and check (all free except the last line)

1. Titles first, on one frame per language. `render.py STORY --lang te --props-only`, then in `engine/`:
   `npx remotion still src/index.ts Story t.jpg --image-format=jpeg --scale=0.34 --frame=<n>
   --props=<STORY>/build/<slug>_te_landscape.props.json --public-dir=<STORY>` (absolute paths). Telugu titles are longer
   than Hindi ones; they must not run off the edge or cover a head (`size`, `x`, `until`).
2. Render both languages at the same time, about 5-8 minutes. Read the end of each log: a render can stop on "No frame
   found" and leave the **old** file in `out/`. Run it again and look at the file time.
3. `check.py frames STORY --lang te` and `--lang hi`: the finished video every half second plus the list of lines. Open
   **every** sheet and go through the list scene by scene. Three frames per scene are not enough.
4. `check.py lips STORY s03 s15:.3,.05,.75,.75 --lang te`: all scenes with a visible talking mouth, both languages.
5. `thumbnail.py` in both languages with `--format landscape`.
6. `check.py video STORY --lang te` (well under a cent): transcript and hard-to-hear lines.

Send the videos only when every scene matches its line. Then report: length, what was changed in the story, what it cost,
and that nobody has listened to it yet. Any paid repair after delivery: price first, then wait for a yes.

## 6. Dialogue stories: what worked for "Colony Racha Banda" (3:24, Telugu only, all clips)

- Quote the line in Latin letters in the clip prompt (`lines`), then listen to what the clip really says before anything else
  (transcribe the clip's own sound, compare with the script). 15 of 17 lines were right at the first try.
- One person who speaks only on camera: keep the clip's **own** speech, cleaned and levelled (`own_voice.py` in that story).
  The lips fit exactly and the voice stayed the same from clip to clip. A person who also speaks off camera: our cast voice,
  fitted with `pipeline/dub.py`, so both kinds of line sound the same.
- Sounds after the line ("hmm", nonsense words): give an end second and leave them out. A repeated half sentence: cut it out
  between two sentences and go on 14% closer (`cut.py`), it looks like an edit.
- Group shots of five or more: `CLIP_TASK=image_to_video`, a keyframe that already shows everybody, "everybody stays in
  place". Otherwise strangers or a second copy of somebody walk in.
- "prohibited_content" for a harmless line: blocked tries cost nothing. Say the same thing in other everyday words
  ("fix cheddaam" instead of "fix cheseddaam") and change the script line to what is then really said.
- `finlips.py`, `offset.py`, `watch.py` in that story check the finished file: all mouths in 10 seconds, milliseconds between
  lips and sound, and a retelling plus fault list by a model that has never seen the script. Look at every fault it names:
  it found a real one (a man walked in, then sat on a motorcycle one second later), fixed free with a tighter frame.
