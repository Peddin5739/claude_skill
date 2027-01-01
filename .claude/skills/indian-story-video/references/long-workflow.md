# Long story, 10 to 25 minutes, cheap (landscape, chapters)

For a told story: fable, mythology, horror, history. The storyteller carries it, pictures live, clips come at the big moments.
A 20 minute comedy full of talking faces is another thing: nearly every second must be a clip, about $84-110. Say so first.

**Price of 20 minutes in Telugu: about $16, about $19 with 20% redone.** That is above the landscape limit in AGENTS.md: quote
`cost.py`, wait for a yes, and make chapter 1 as a sample (about $1.70 a minute) before the rest.

| 20 minutes | Amount | Price |
|---|---|---|
| Pictures | 180, half price as a batch | $4.50 |
| Moving clips | 150 s at $0.07 | $10.50 |
| Voice | about 170 lines | $0.60 per language |
| Music | 5-6 full songs (`pipeline/music.py`, `lyria-4`) | $0.60 |

Hindi on top costs only its voice while nobody talks on camera; `lines` clips are paid once per language.
The risk is known: "like watching audio when photos are moving" (Pelli Ayyaka Scam). Everything below is there to prevent it.

## 1. Script

`new_story.py <slug> --long` writes the template. 20 minutes are about 11,000 Telugu letters (spaces not counted), 170 scenes.

- **Chapters:** c1 is the opening, about one minute, and also the sample. Then 5-6 chapters of 3-4 minutes. Each has its own
  question, its own turning point and its own place or time of day; it ends on something unanswered.
- **First 30 seconds:** the strangest moment of the story, moving. Tease, never tell the rule or the twist.
- **Every 60-90 seconds something changes:** a new person, a wrong guess, a place, a price to pay. No chapter only explains.
- Introduce every person before they act. Say early what the hero must reach and what happens if not.
- After the middle, one sentence reminds late viewers who wants what. The ending answers the question of the opening.
- One line = one scene, 45-80 letters, 5-8 seconds. No `[0.5s]` marks inside: such lines cannot share a recording.
- Before drawing, a reader who has not seen the plan retells the script. What they get wrong is unclear: fix the script.
- Each video its own story, people and look. YouTube stops paying channels that upload the same thing again and again.

## 2. Pictures: one drawing, two or three shots

```jsonc
"shots": [
  {"visual": "wide shot of ...", "motion": "..."},                                         // drawn, paid
  {"of": "b07_1", "view": {"x": 36, "y": 58, "zoom": 1.9}, "camera": "push-in-right"}      // a part of it, free
]
```

- `x`, `y` = middle of the part in % of the picture. `zoom` up to 2; for more draw the picture with `"size": "4K"` ($0.06), up to 2.9.
- `of` may name any earlier picture: come back to a face or an object later in the scene. At most 3 uses of one picture.
- A new shot every 3-5 seconds. A view must show something new: the face, the hand, the thing in the corner. Never empty sky.
- **Ask for pictures that can be cut:** "wide shot, deep focus, Ravi's face clearly visible on the left, the locked well small at the
  right edge". Foreground, middle and background give the depth something to move.
- Every place gets one wide master picture; later pictures of it say `"like": ["b01_1"]`. Always the same master: each step in a chain
  of `like` is another waiting round for the batch.
- `"living": true`: `depth.py` measures depth on this computer (free) and the camera really travels past people.
  `effect` on stills: `mist`, `smoke`, `rain`, `light` (sun rays from the top left) lie behind people. Only where the story has them.
- `"batchImages": true`: half price, ready in minutes to hours. Stopping the script is safe. Repairs of under 6 pictures are drawn at once.

## 3. Clips: 150 seconds, where they count

- The opening (12 s or more of the first 30), the turning point of every chapter, the ending, and faces that say an important line.
- Never more than 90 seconds without one. Things that only a movement can tell come first: falling, breaking, turning round.
- A scene may start with a clip and go on with a free view of its picture: 4 s of clip in a 7 s scene.
- 40 clips a day is Google's limit.

## 4. Voice

- `"voiceTake": 300`: neighbouring lines with the same voice and the same `emotion` are recorded together and cut apart. Give 3-5 lines in
  a row one emotion; the voice keeps its mood, and about half as many recordings are needed (100 a day is the limit).
- `check.py voice STORY --chapter c2` after every recording: about 1 cut in 100 is wrong, and only this finds it. Redo: `--only b07 --force`.
- Read long numbers, ages and short words in the transcript yourself.

## 5. Order of work

```bash
python pipeline/validate.py STORY                      # chapter lengths, long pictures, gaps without clips: fix every warning
python pipeline/cost.py STORY                          # whole film; add --chapter c1 for the sample
python pipeline/make_video.py STORY --chapter c1       # the sample: voice, pictures, depth, clips, out/<slug>_te_landscape_c1.mp4
python pipeline/check.py board STORY --chapter c2      # free: every shot as it will be cut, next to its line
python pipeline/make_video.py STORY                    # the rest; everything made before is used again
```

1. Sample first. Show it and wait for the owner's yes. The film uses it again, so it is not lost money.
2. Per chapter: voice and its check, pictures, `board`, repairs, only then clips. Look at every sheet.
3. Music: one track per chapter, `"music": "music/c2.mp3", "musicVolume": 0.2` in the chapter (`{lang}` in the name = one per language).
   It starts and fades with the chapter. A single track as long as the film also works (`"music"` of the story).
4. `render.py STORY` renders chapters separately, two at a time, and joins them without a second encode. After a change only that
   chapter is made again. Pictures render at about 20 frames a second here: 20 minutes take roughly 25 minutes per language.
5. `check.py frames STORY --chapter c3`: every half second. Then let a model that has never seen the script retell the whole film.
6. Thumbnail, and 3-5 Shorts cut from the strongest minutes.

## 6. Before saying it is done

- [ ] No picture stays over 6 seconds, no 90 seconds without a clip, every view shows what is being said.
- [ ] Every chapter was looked at in `frames`, in every language; faces are the same in chapter 1 and 6.
- [ ] Voice check done for every line; the music never covers a word.
- [ ] Reported: length, price with the redone pictures and clips, and that nobody has listened yet.
