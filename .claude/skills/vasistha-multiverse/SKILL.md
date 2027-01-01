---
name: vasistha-multiverse
description: "Production skill for The Vasistha Multiverse, an original anime-style series retelling the ancient Yoga Vasistha (King Lavana, Queen Lila, Karkati and other tales of illusion, time dilation and parallel worlds, framed by young Rama and Sage Vasistha). Use for any episode, script, storyboard, image or video prompt, sound plan or subtitle work for this series, or when the user mentions Yoga Vasistha. Covers the locked visual style and characters, copyright-safe scripts in English, Telugu, Hindi and Tamil, storyboards, sound design and assembly. Works on top of the indian-story-video pipeline."
argument-hint: "[script|storyboard|episode] <tale, e.g. King Lavana> [short|long] [te|hi|en|ta]"
---

# The Vasistha Multiverse

This skill says what an episode **is**. How it is **made** (voices, pictures, clips, render, checks, prices) is in the
`indian-story-video` skill: read its `references/series.md`, `landscape-workflow.md`
and `long-workflow.md` (living pictures), or `shorts-workflow.md` for a Short.
Where the two disagree on look or story, this skill wins; on money, checks and commands, `indian-story-video` and AGENTS.md win.

The look and the cast live in `series/vasistha-multiverse/series.json`. The scripts add them to every picture by
themselves: never repeat the style or a cast description in an episode.

**Before the first recording, song or picture: `references/divine-direction.md`** (how Rama and Vasistha sound, which music, dress and marks from the
scriptures, sacred places). The viewer should feel spiritual awe, not watch a cartoon.
**Before any video is sent: `references/qa-guardrails.md`** (letters, forehead marks, voices, ending). Read it before the first picture too.

## 1. Series bible

An original anime-style anthology from the public-domain *Yoga Vasistha*. Each episode explores mind-bending realities,
time dilation, parallel worlds and ancient Indian metaphysics through a cinematic anime lens.

### Visual lock

- **Look:** high-budget 2D painted anime cinema, crisp linework, dramatic volumetric lighting, rich atmospheric depth, subtle film grain.
  This replaces the 3D look of the other videos. Still clearly drawn, never photorealistic. Faces are cel-shaded and
  detailed; only the backgrounds look painted. Do not use `paint.py`.
- **Colour:** sacred gold and indigo for the framing world (Ayodhya); a distinct palette of its own for each illusion or other reality.
- **Format (owner's choice, 2026-12-29):** landscape 16:9, mostly living pictures, Telugu and Hindi. 9:16 Shorts only when asked for.

### Locked cast

- **Young Prince Rama (`rama`, about 16):** **luminous sky-blue skin** on face, neck, chest, arms, hands and feet, and **his tilak in every shot**:
  two white upright lines that meet in a V between the brows, a red teardrop inside, a tiny gold dot below (the owner's picture).
  Lean, athletic royal youth, dark brown eyes, wavy shoulder-length black hair tied partly back with a simple gold band,
  cream and muted-gold dhoti and angavastram, rudraksha bracelet, no beard. A contemplative, questioning seeker with a calm divine presence.
- **Sage Vasistha (`vasistha`):** tall, serene ancient rishi, weathered bronze skin, three horizontal white vibhuti
  lines on the forehead and **no red bottu**, calm dark-brown eyes with a warm light (never "luminous":
  they come out white and blind), long white moustache and beard, silver-white
  matted hair in a high jata, saffron-ochre and unbleached cotton, sacred thread, subtle golden rim light.

Rama is a prince at his teacher's feet here, so no bow and no crown, unlike the table in `art-direction.md`. His blue skin stays.

### Signature motifs

1. **Ayodhya frame, about 5 seconds, in every episode:** a moonlit palace terrace under a sky full of stars, Rama sitting across from
   Vasistha beside a flickering brass oil lamp, then a direct cut into the story. The terrace must be the same in every
   episode: give that shot `"like": ["../../../vasistha-trailer/images/landscape/s02"]` (the master picture, made for the trailer).
2. **Mandala Fracture, at every crossing into an illusion, dream or other dimension:** a glowing golden geometric mandala expands
   across the frame, fractures like glass and gives way to the new world. Circles, lotus petals and triangles only: image
   models turn "Sanskrit" into fake letters. How to build it: section 3.
3. **The outro, at the end of every video of this series** (episode, Short, trailer; every language): back on the moonlit Ayodhya terrace,
   golden embers, soft flute. Vasistha turns to the viewer with a calm half-smile and speaks the first sentence, then
   **Rama asks for like, share and subscribe, in a godly manner**. The words never change:

   | | VASISTHA `[warm, calm, to the viewer]` | RAMA `[calm, slow, kind, like a blessing]` |
   |---|---|---|
   | English | "This journey has only just begun. If you wish to continue through the multiverse..." | "Please like, share, and subscribe." |
   | Telugu | "ఈ ప్రయాణం ఇప్పుడే మొదలైంది. ఈ లోకాల్లో ఇంకా ప్రయాణించాలంటే..." | "లైక్ చేయండి... షేర్ చేయండి... సబ్‌స్క్రైబ్ చేయండి." |
   | Hindi | "यह यात्रा तो अभी शुरू हुई है। इन लोकों में आगे भी चलना हो..." | "तो लाइक कीजिए... शेयर कीजिए... सब्सक्राइब कीजिए।" |
   | Tamil | "இந்தப் பயணம் இப்போதுதான் தொடங்கியிருக்கிறது. இந்த உலகங்களில் தொடர்ந்து பயணிக்க..." | "லைக், ஷேர், சப்ஸ்கிரைப் செய்யுங்கள்." |

   - **Godly manner:** Rama faces the viewer, still and upright, a gentle smile, right hand raised in blessing (open palm, five fingers), a soft
     golden glow around him, one slow push-in. His voice is slow and gentle with a breath between the three words. Never excited,
     never like an advertisement, no pointing at buttons.
   - It comes after the story, so the rule "no like and subscribe" in `story-craft.md` does not apply here. Nobody else ever asks for it.
   - **Both parts are made (landscape, Telugu and Hindi): copy them, never pay again.** Everything lies in `stories/vasistha-trailer`:
     - Vasistha is scene `s12`: `images/landscape/s12.png`, `clips/landscape/s12.mp4` (one clip for both languages, his beard hides the lips), `audio/<lang>/s12.*`.
     - Rama is scene `s13`: `images/landscape/s13.png`, `clips/landscape/s13_te.mp4` and `s13_hi.mp4` (7 s, lips fit the language), `audio/<lang>/s13.*`.
     - Keep the soft fade between the two: Rama's clip waits 0.4 s for it, otherwise his lips start before his voice.
     - Copy the two scenes of its `story.json` as well, at the end of `scenes`; keep the ids or rename the files. Their `"ready": true` keeps
       `gen_voice.py` away from the finished recordings. English, Tamil and a portrait version have to be made once: quote them first.
   - If his part is ever made again: look at both eyes in every frame. The first Telugu clip closed one eye only, like a wink (repaired by `fix_blessing.py`).
   - The sign is never part of the picture or clip prompt: image models draw fake letters and logos. Use the scene's `text`
     (`లైక్ · షేర్ · సబ్‌స్క్రైబ్`, `लाइक · शेयर · सब्सक्राइब`), low and away from the faces, and keep subtitles off that spot.

### Copyright and respect

- Plot beats only from the ancient *Yoga Vasistha* and other ancient Indian scriptures. If you are not sure a detail is in the
  source, look it up or leave it out. `"source": "Yoga Vasistha"` plus the section when it is known.
- Never reproduce sentences, phrasing or commentary from modern translations, modern mythological novels, book covers or logos.
- Never name anime characters, studios or franchises in a prompt. Describe original Indian robes, armour, light and faces.
- Keep the dignity of Rama, Vasistha and all deities. Drama comes from surreal places, human psychology and cosmic stakes, never mockery.
- In the tales of Lavana and Gadhi the other life is spent among an outcast community. Show those people with warmth and
  dignity, name no caste, and let the loss of that family hurt.

## 2. Script

Without a word about the format: long episode, 16:9, Telugu and Hindi.

### Length

| | Time | English | Telugu | Hindi | Tamil |
|---|---|---|---|---|---|
| Short / Reel | 55-60 s | 130-150 words | about 540 letters | about 460 | about 670 |
| Long episode | 5-8 min | 750-1,100 words | about 2,700-4,300 | about 2,300-3,700 | about 3,400-5,400 |

Letters without spaces, about 10% of the time left for pauses. `validate.py` and the recorded voice decide.

### Short, 60 seconds

| Time | Beat | Content |
|---|---|---|
| 0:00-0:05 | Cold hook | Mid-crisis, one bold line that joins ancient lore and a mind-bending idea (time dilation, nested worlds). Never "Welcome back". |
| 0:05-0:11 | Vasistha frame | Rama asks one sharp question, Vasistha opens the tale. 1-2 lines. |
| 0:11-0:38 | Escalation | 4-5 tight visual beats: heat, hunger, shifting skies, crumbling palaces. No abstract philosophy. |
| 0:38-0:47 | Snap-back twist | One second of silence, then the reveal, cleanly. |
| 0:47-0:53 | Takeaway and tease | One line from Vasistha, then a cliffhanger for the next episode. |
| 0:53-1:02 | Outro | Signature motif 3: Vasistha, then Rama's blessing. Always the same words. |

### Long episode

- **Act 1 (0:00-1:00):** cold open on the climax, title card *The Vasistha Multiverse*, terrace with Rama and Vasistha.
- **Act 2 (1:00-4:30):** full immersion in the other world: the new life, its struggles, its people, the loss.
- **Act 3 (4:30-6:00):** the illusion breaks (Mandala Fracture), the truth hits, Rama asks what is real, next episode teased.
  For 8 minutes stretch Act 2, not the others.
- **Outro (last 10 to 12 seconds):** signature motif 3 with Rama's blessing, after the tease.

The cold open shows the strangest moment but never says that it is an illusion: that is the twist.

### Trailer, last 12 seconds

| Time | Picture | Sound |
|---|---|---|
| 0:48-0:53 | Metallic gold title card rises out of stardust: THE VASISTHA MULTIVERSE, below it fades in "Episode 1: The 5-Minute Lifetime - Coming Soon" (the current episode) | one second of silence, one deep temple gong, a soft shankha, then the flute comes back |
| 0:53-1:04 | The outro on the terrace (signature motif 3): Vasistha, then Rama's blessing | their voices over the quiet flute |

Draw only the stardust; the title is the scene's `text`, drawn in metallic gold by `titles.py`.

### Languages

- Never translate word for word. Rewrite for spoken rhythm, feeling (*bhava*) and a storyteller's cadence.
- Everyday spoken language around accurate Sanskrit terms (*Maya*, *Loka*, *Tapas*, *Siddhi*). The first time, the sentence itself makes the term clear.
- `...` or `—` mark a breath; `[0.5s]` is an exact pause.

### What the owner sees

Timestamps, speaker, cue, line and picture:

```
[0:05-0:08] RAMA [awe]: "..."            | terrace, Rama leans towards the lamp, eyes wide
[0:38-0:40] NARRATOR [pause 1s] [whispered]: "..." | the throne room again, nobody has moved
```

The same in `story.json`. Cues never go into `narration`: everything there is read aloud.

| Script | `story.json` |
|---|---|
| NARRATOR | no `speaker` |
| RAMA, VASISTHA | `"speaker": "rama"`, `"speaker": "vasistha"` |
| episode character | in the episode's `characters` with its own `voice`, then `speaker` |
| `[whispered]`, `[tense]`, `[awe]` | `"emotion": "whispered, full of awe"` |
| `[pause 1s]` | `[1s]` inside `narration` |
| timestamps | come from the recorded voice |

## 3. Storyboard

1. **Palettes first.** World A (baseline), e.g. torchlit gold, sandstone, deep crimson. World B (illusion), e.g. cold desaturated teal,
   ash-grey dust, stark shadows. Every `visual` names the colours and light of its world: the series style does not know them.
   Two or three things from the list of sacred places in `divine-direction.md`, section 4, go into every `visual`.
   Pictures without people need the words `no people`, or strangers appear in them. Palaces and temples: "stepped stone temple
   towers, pillared halls, no onion domes, no minarets", or they look like the Taj Mahal.
2. **Character reference** for each new lead (Lavana, Lila, Karkati ...) before any scene: **forehead mark first**, then outfit, face, hair, in
   the episode's `characters`, plus `"mark"`; dress and ornaments by the table in `divine-direction.md`, section 3. A new speaker also goes into `voices.json`. A lead who looks different in World B (older, ragged) gets a second entry,
   e.g. `lavana` and `lavana-exile`: same face words, other clothes.
3. **Shot table:** `Shot and time | Script line | Keyframe image prompt | Video motion prompt | Transition`.
   Every picture shows what its line says.
4. **One action per shot, one camera move:** slow push-in, whip pan, low-angle tilt up, embers drifting. More makes the clip warp.

**Prompts for other tools** (Midjourney, Kling, Runway ...), only when the user wants to paste them there: put the look from
`series.json` in front and end with `--ar 9:16` or `--ar 16:9` and `no text, no watermark, no modern clothing, no extra limbs`.
Never write `--ar` into `story.json`: the format is set there and the text could be drawn.

**Mandala Fracture:** the last shot of World A is a clip. `motion`: "a thin glowing golden mandala of circles, lotus petals and
triangles grows from the centre until it fills the frame, at second 2.5 it cracks like glass and the pieces fly towards the
camera". `"transition": "none"`, then World B as a hard cut. One shot does not have to melt into the other world.

**Living pictures carry a long episode.** `series.json` already switches on depth, half-price pictures and shared recordings.
- About 9 drawn pictures a minute, each cut into two or three shots with `of` and `view`; a new shot every 3-5 seconds.
- 9 clips in 5 minutes, 11 in 8, each with a line of at most 35 Telugu letters (longer lines cost about $1.20 more): cold open (12 s of the first 30 s move), Rama's question, Vasistha's answer, every Mandala
  Fracture, the twist, the ending. Never 90 seconds without a clip.
- Rama's talking clip: `"dub": true` with `lines`, then `dub.py STORY --only <scene>` in both languages; the match must be 0.8 or more. His scene and the one before it
  have `"transition": "none"` (a fade delays the voice against the lips) and `"dubTail": 0.3`, so the clip is never slowed. If the clip pauses where the
  recording does not, put `[0.6s]` there in `narration` and the times of the moving mouth into `lips`.
- Rama and Vasistha talk on camera only in those clips; `lines` clips are paid once per language. The hero of the tale and
  his people do not talk on camera: the narrator tells it.
- Chapters: cold open and terrace, the other world (one or two), the break and the ending.

**Clips in a Short (`"animate": true`), five of 12 scenes:** hook, Rama's question, Vasistha's answer, Mandala Fracture, twist. Their lines
have at most 35 Telugu letters, the long lines go on stills: that keeps the episode under $3.50, a sixth clip or longer lines do not.
The landscape outro is copied for free from the trailer; a portrait one costs about $0.80 once.
Whoever speaks on camera must be seen moving and talking, so Vasistha's last line runs over a picture without his face (the
lamp, the stars, the next episode's place). His beard hides small lip errors; Rama's face does not.

## 4. Sound and subtitles

- **Voice:** warm, resonant, human pace, `[0.5s]` to `[1s]` of breath before a big twist. Narrator `gemini:Algenib`.
  Rama is `gemini:Achird`, Vasistha `gemini:Orus` (the owner agreed on 2026-12-29); both are in `series.json` and never change.
  `voices.json` locks voice, speed and pitch; `voice_lock.py STORY --fix` corrects a line that drifted. How to
  write their lines: `divine-direction.md`, section 1. No echo, no new voices (owner, 2026-12-30: "existing voices are good").
- **Background: clean and calm.** The owner about the first trailer: "that crap background noise, ta ta ta". Never in this series: plucked runs, chimes,
  shimmer, tanpura plucks, quick veena or sitar, drum rolls and loops, drum hits on cuts, crackle, splashes, chirps, beeps, sounds made from maths as music.
- **Music:** real, original music with long notes only (bansuri, esraj, sarangi, bowed strings, tanpura hum), one mood per part of the story: the table of
  moments is in `divine-direction.md`, section 2. Never an anime soundtrack.
  Three songs are bought already and free for every episode, in `stories/vasistha-trailer/music/`; use only their clean parts:

  | File | Clean part | Mood |
  |---|---|---|
  | `c.mp3` | 12-41 s and 45-59 s (a harp run at 42 s, voices at 78 s) | calm flute: terrace, wonder, ending |
  | `b.mp3` | 4-32 s and 50-78 s | low dark strings: the other world, danger |
  | `a.mp3` | none, a guitar is plucked all the time | do not use |

  Bought for episode 1, in `stories/five-minute-life/music/`, free for every later episode as well:

  | File | Clean part | Mood |
  |---|---|---|
  | `darbari.mp3` | 98-119 s (a voice sings in 0-47 s) | bowed esraj, night, the royal court |
  | `shivaranjani.mp3` | 20-45 s (a voice at 98 s) | grief, hunger, loss |
  | `reveal.mp3` | 24-61 s, swells at 30 s (a guitar at 62 s) | gong, conch, strings: the great truth |
  | `life.mp3` | 0-118 s | warm flute: family, love, years passing |

  A long episode may need more: write the cue like the ones in `make_music.py` (`lyria-4`, $0.10 a song, in the quote), then listen to each part before using it.
- **Level:** 20 dB below the voice while somebody speaks, 10 dB below at crossings and the title, gliding, never jumping. Real silence around the twist.
- **Effects:** only for a big moment, each sound once: the mandala (a breath of wind, one clean glass break, one deep note), the title or divine reveal
  (1.0 second of silence, one temple gong, a deep shankha). The only drum is a slow damaru heartbeat before a crossing, at most one soft stroke a second.
- Copy `stories/vasistha-trailer/make_sound.py`, set `UNDER, ALONE = -20, -10`: it does the rest from the finished scene lengths (`render.py STORY --props-only` first) and writes one
  `sfx_<lang>.wav` per language: `render.py STORY --lang te --music STORY/sfx_te.wav`. `qa.py` listens to it and refuses quick repeated sounds.

- **Subtitles:** only Shorts of this series have them, not the landscape episodes: `make_video.py STORY --captions`, or `render.py STORY --captions`.
  At most 4 words at a time, bold white with a dark outline, the word being spoken in gold, above the app buttons.
  `"captionPosition": "middle"` or `"top"` where they would cover a face. This also shows the title in scene 1 and a moral
  card at the end; Vasistha's last line is the moral, so leave `moral` empty.

## 5. Making an episode

```bash
.venv/bin/python pipeline/series.py episode vasistha-multiverse <slug> --scenes 45
.venv/bin/python pipeline/validate.py stories/<slug>
.venv/bin/python pipeline/cost.py stories/<slug>
.venv/bin/python pipeline/make_video.py stories/<slug>             # Short: add --captions
```

1. The faces and voices of Rama and Vasistha are done and approved; every episode uses them for free. A new lead: draw the sheet first and look
   at it. King Lavana and Queen Lila exist already: copy them from `stories/vasistha-trailer/characters/`.
2. Script and shot table, the list in `divine-direction.md`, section 5, `validate.py`, `cost.py`, price in one line. Then the steps and checks of `long-workflow.md`
   and `landscape-workflow.md`.
3. Price in Telugu and Hindi, tested with `cost.py`: 5 minutes 6 to 8 US dollars, 8 minutes 8 to 10 (the higher number has the redone
   pictures, clips and music in it). `budgetUsd` in `series.json` is still the $3.50 of a Short, so
   a long episode stops there: the owner names the amount, never raise it yourself.
   A Short: `"formats": ["portrait"]`, `"languages": ["te"]`, `"living": false`, `"batchImages": false`, about 3 US dollars, then `shorts-workflow.md`.
4. `qa.py STORY` must say "QA OK", then `check.py frames`, thumbnails, report.
5. **Every thumbnail of this series** (episode, trailer, Short, every language) shows **Rama and Vasistha** and says the series name
   **THE VASISTHA MULTIVERSE**, plus the episode ("ఎపిసోడ్ 1: ...", "एपिसोड 1: ..."). A trailer also says **TRAILER** at the top, in English letters in every language (the owner's wish).
   `thumbnail.py` adds the name and the picture of the two by itself (free, `series/vasistha-multiverse/thumbnail_landscape.png`):

   ```bash
   .venv/bin/python pipeline/thumbnail.py stories/<slug> --format landscape --lang te --top "TRAILER" --bottom "ఎపిసోడ్ 1: ఐదు నిమిషాల జీవితం"
   ```

   For an episode `--top` is one or two words of its hook, never the twist. Another picture (`--scene`) only when both of them are in it with
   their marks. No portrait picture exists yet: build one like `make_thumbnail_picture.py` does before the first Short.

## 6. Assembly by hand (only for clips made outside this repo)

`render.py` does all of this for normal episodes. These commands need a full ffmpeg (`sudo apt install ffmpeg`): the one that comes
with Remotion has no `fps` and no `subtitles` filter. Clips in `clips.txt` need the same codec and size.

```bash
# 1. join the clips, 1080x1920, 30 fps
ffmpeg -f concat -safe 0 -i clips.txt \
  -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,format=yuv420p" \
  -c:v libx264 -crf 18 -preset medium -an video_track.mp4

# 2. voice and music (the music is simply quiet all the time, it does not swell in the pauses)
ffmpeg -i voiceover.wav -i bgm.wav -filter_complex \
  "[1:a]volume=0.15[bgm];[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2,loudnorm=I=-14:TP=-1.5:LRA=11[aout]" \
  -map "[aout]" -c:a aac -b:a 192k mixed_audio.m4a

# 3. video, sound and burned-in subtitles
ffmpeg -i video_track.mp4 -i mixed_audio.m4a \
  -vf "subtitles=captions.ass" \
  -c:v libx264 -crf 18 -preset medium -c:a copy -shortest final_short.mp4
```
