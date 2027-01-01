# QA guardrails: check every one before a video is sent

The owner's rules (2026-12-29), made after the first trailer broke most of them. **Never send a video that fails one.**
One command tests them on the finished files, exit code 1 means "do not send":

```bash
.venv/bin/python pipeline/qa.py stories/<slug>          # make_video.py runs it at the end by itself
```

After it, still look at the `check.py frames` sheets yourself: every face, every mark, every word.

## 1. Letters

- Never ffmpeg `drawtext`: it breaks joined Telugu, Hindi and Tamil letters. Words on screen are transparent pictures from
  `pipeline/titles.py` (Pillow with raqm). `"titleStyle": "gold"` in `series.json` switches this on.
  The owner asked for **Noto Sans** Telugu and Devanagari in the episodes (2026-12-30): `"titleFont": "sans"` in `story.json`. The trailer has Noto Serif.
- The rounded Baloo font hides the small stroke of ష, so it is read as ప. Never use it for words on screen in this series.
- Look: metallic gold serif, dark drop shadow, soft outer glow. Never flat yellow or white block letters, thumbnails included.
- Read these letters twice: ష / ప, శ / స, joined letters. Right: `ఐదు నిమిషాల జీవితం`, `లైక్ · షేర్ · సబ్‌స్క్రైబ్`, `వసిష్ఠ`.
  A new trap goes into `WRONG` in `titles.py`, which then stops the render.
- Look at the words first, free: `titles.py stories/<slug>` draws them all on one sheet.

## 2. Forehead marks and Rama's colour

Every royal, sage, queen and deity has the right mark in **every shot**: pictures, clips and thumbnails.

| Who | Mark |
|---|---|
| Rama | sky-blue skin everywhere (face, neck, ears, chest, arms, hands, feet); U-shaped white tilak that meets in a V between the brows, red teardrop inside, tiny gold dot below. Eyes stay dark brown with white around them. |
| Vasistha | three horizontal white vibhuti lines. **No red bottu**: the owner took it off ("only rama i said"). |
| Other rishis | horizontal vibhuti lines with a small chandan-kumkum dot |
| Kings, warriors, queens, goddesses | bold royal kumkum-chandan tilak, or a red bottu (Lavana, Lila) |

- The mark stands in the first 25 words of the character's `description` and in its `"mark"`: `gen_images.py` puts `mark` in front of every picture prompt.
- Look at all pictures of Rama and Vasistha **before** the clips are paid: a clip repeats the mistakes of its picture.
- Mark or colour missing: paint it for free with `pipeline/tilak.py` (example with pictures and a moving clip:
  `stories/vasistha-trailer/add_tilak.py`). It always starts from the untouched copy.

## 3. One character, one voice

- `voices.json` in the project folder holds voice, speed and usual pitch of NARRATOR, RAMA and VASISTHA. A new speaking character goes in there first.
- Gemini voices have no "stability" setting: Vasistha's friendly ending came out up to three semitones higher and sounded like another man.
  `voice_lock.py STORY` measures every line, `--fix` moves a drifted line back for free (same length, same words). Listen again afterwards.

## 4. Ending

- 2.0 seconds of picture after the last spoken syllable (`"endPad": 2`), then 1.0 second fade to black and to silence (`"endFade": 1`).
- The last clip has to be long enough for it. Too short: slow down its silent end (see `clip()` in `add_tilak.py`), never freeze or cut.

## 5. Thumbnail

- Rama and Vasistha both on it, faces large, marks right. Series name THE VASISTHA MULTIVERSE, episode number and title; TRAILER in English letters on a trailer.
- No word over a face, nothing in the bottom right corner (YouTube shows the length there). Look at it as small as on a phone (320 pixels wide).

## 6. Cuts and music

- Soft fades between scenes. A hard cut only after the Mandala Fracture and where a shock is wanted.
- **No quick "ta ta ta" sounds in the background** (owner, 2026-12-29): no plucked runs, chimes, drum loops, crackle or beeps. Only long flute and string
  notes, quiet under speech; gong, shankha or glass break once at a big moment, a damaru only as a slow heartbeat. `qa.py` listens to the background alone and prints CLEAN or BAD. How to build it: `SKILL.md`, section 4.
  A battle for which the owner's script asks for war drums: `"warDrums": ["first scene", "last scene"]` in `story.json`. `qa.py` then judges everything except those scenes and says so.
- **Rama never winks:** look at both eyes in every talking clip, frame by frame. Both close together, or none.

The owner's text broke off inside section 4, so section 6 is written from its title line only. If the rest arrives, add it here.
