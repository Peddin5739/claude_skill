# Shorts workflow: voice in sync with the picture

The recipe behind the finished Telugu shorts. About $3-3.50 and 10-12 scenes for 55-70 seconds.

## 1. Script first (approval: see AGENTS.md)

- Show a table: scene, picture, who speaks and how, exact Telugu line, which scenes are moving clips. Quote the cost
  from `cost.py STORY` (it works before anything is recorded; redone pictures and clips come on top).
- Every row: does the picture show what the line says? Two things in one line: `shots` with `cutAt`.
- Repair the source story before showing it, and say what changed: plot holes, hooks that do not match the story,
  a missing ending, a hero who ends up worse off, foreign place names in Telugu narration.
- Everyday spoken Telugu, not textbook. Humour must work for the whole family; no foul language, no stale jokes.
- 5-6 scenes are clips: every on-screen speaker and the 2-3 moments that must be seen moving. The rest are stills.
- End on a line people want to answer in the comments.

## 2. Voices before clips

- Narrator `gemini:Algenib` for all narration; a separate Gemini voice for each speaking character.
- Every scene gets its own `voiceStyle`: who is speaking plus the emotion of that line (whisper, panic, pride...).
  For a reel say "brisk lively pace with short pauses"; "slow" or "unhurried" adds 10 seconds or more.
- Directions belong in `voiceStyle`, never in the line: anything in the line is read aloud. `[0.4s]` is a pause.
- Check every line: `check.py voice STORY`. Slow takes: change the style, re-record. Do not speed up above x1.15.
- `sync.py speech audio/te/s05.mp3` gives the second of each phrase.
- With the voices recorded, `cost.py STORY` is exact. Over budget: shorten the lines of the longest clips first.

## 3. Pictures

- Look at every picture next to its line before animating it. Common faults seen so far:
  - sindoor (red in the hair parting) on unmarried women: write "plain natural black parting, no red powder" in the
    character description from the start;
  - calendars, flags or signs with fake writing; national flags; car badges; round "mangoes"; hazy bands at the bottom;
  - boards and notes: ask for a blank board and let the narrator read it.
- A small fault: pass the picture back as the only reference and ask for that one change, so everything else stays.

## 4. Clips timed to the recorded voice

- Put the measured second into `motion`: "At second 5.6 she snaps the padlock shut". Without dialogue add
  "Mouth closed, nobody speaks".
- Dialogue: `From second 0.3 to second 3.8 Nandan says mockingly in Telugu: "<line in Latin letters>"`, with a window as
  long as the recorded line. The model really forms the words.
- Do one test clip in a new style, then the rest in parallel.

## 5. Match voice to picture

- Fastest way to find the lip times: the clip's own soundtrack says the line in sync with the mouth, so
  `sync.py speech clips/landscape/s03_te.mp4` gives the seconds for `speech.parts` (subtract `clipFrom`). The recorded
  line needs a clear gap at every part: write `[0.6s]` between the phrases.
- Two languages: `lines` (one clip per language) only for clean-shaven close-ups. A moustache, beard, raised hand or turned
  head lets one clip serve both languages.
- Clips without speech carry usable real sounds (meow, scooter, thunder) for `sfx.wav`; `render.py` itself mutes clips.
- `sync.py mouths STORY s03:.4,.2,.75,.45` shows when a mouth moves; `sync.py frames STORY s05 --at 5,5.4,5.8` finds
  the exact moment of an action.
- Set `speech {at, end, pause}` and `seconds`, run `gen_voice.py` without `--force`: the same take is moved, free.
- If the line is much longer than the mouth movement, shorten the line; do not squeeze it.

## 6. Sound

- `sync.py times STORY` lists scene starts. Write a small script with `sfx_kit.Bed` and save `sfx.wav` in the story
  (`"music": "sfx.wav", "musicVolume": 1`). One idea per scene, hits on the exact moment, always below the voice.

## 7. Render, check, deliver

- `render.py STORY`, then `check.py frames STORY` (free): open every sheet and compare each scene with its line.
  `check.py lips STORY s03 ...` (free) for talking mouths. `check.py video STORY` for the transcript.
- `thumbnail.py STORY --scene s01 --top "..." --bottom "..."`: at most 5-6 words, make people curious, never the twist.
- Say plainly that nobody has listened yet; the owner judges the feeling.

## Limits and prices (checked December 2026, look them up again before quoting)

- Clips $0.07 per second at 720p, pictures about $0.05, a voice line well under a cent.
- Gemini Tier 1: 40 clips and 100 voice lines per day. The scripts stop with a clear message when a limit is hit;
  refused requests are not charged.
