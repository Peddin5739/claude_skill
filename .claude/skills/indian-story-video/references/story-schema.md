# `story.json` schema

```jsonc
{
  "slug": "the-monkey-and-the-crocodile",          // folder name, kebab-case
  "source": "Panchatantra, Book 4",                 // shown under the title
  "style": "storybook-3d",                          // preset id or custom style sentence
  "tier": "mixed",                                 // mixed (only "animate": true scenes are AI clips) | motion-comic | cinematic (every shot)
  "languages": ["en", "hi", "te", "ta"],
  "formats": ["portrait", "landscape"],             // portrait = 1080x1920, landscape = 1920x1080
  "fps": 30,
  "accent": "#FF9933",                              // caption highlight / title colour
  "voices": {},                                     // optional overrides, see languages.md
  "voiceRate": "+8%",                              // Shorts: +5..+12%, long form: -5..+0%
  "voicePitch": "+0Hz",
  "music": null,                                    // optional path relative to story folder, e.g. "music.mp3"
  "musicVolume": 0.12,

  "title":  { "en": "...", "hi": "...", "te": "...", "ta": "..." },
  "moral":  { "en": "...", "hi": "...", "te": "...", "ta": "..." },

  "characters": [
    { "id": "monkey", "description": "young grey langur monkey, cream face, amber eyes, red cloth band on left wrist" }
  ],

  "scenes": [
    {
      "id": "s01",                                  // s01, s02, ... (file names)
      "visual": "wide shot of ...",                 // image prompt: one frozen moment
      "characters": ["monkey"],                     // ids from characters[]
      "camera": "zoom-in",                          // art-direction.md
      "effect": "fireflies",                        // art-direction.md
      "text": {"en": "PART 1\nRule #1..."},        // optional words on the picture; also "position" top|middle|bottom, "at" seconds, "size" (2 = twice as big, for a time card), "x" (centre in %, to stay off a face), "y" with position middle (height in %, default 50), "until" (seconds, then it is gone); "style": "note" = handwriting with "x", "y" (centre, %) and "rotate"
      "transition": "fade",                         // into the next scene
      "captionPosition": "bottom",                  // bottom | middle | top
      "animate": false,                             // mixed and motion-comic tiers: true = generate an AI clip
      "motion": "",                                 // video motion prompt (action + camera move)
      "shots": [                                    // optional: split the scene into camera cuts
        { "visual": "...", "motion": "...", "characters": ["monkey"] }  // characters/motion default to the scene's
      ],
      "narration": { "en": "...", "hi": "...", "te": "...", "ta": "..." }
    }
  ]
}
```

Without `shots` a scene is one shot with id = scene id (`s03`). With `shots`, ids are `s03_1`, `s03_2`, ...
and the scene's own `visual` is ignored. The scene's narration plays across all its shots, split evenly at pauses.
`"cutAt": {"te": [2], "hi": [3]}` starts the next picture on that word (0 = first word), so each picture shows what is
being said. `"like": ["s14"]` on a scene or shot copies the place and objects of another picture (same balcony, same car).

## Views, depth and chapters (long stories: long-workflow.md)

| Field | Where | Meaning |
|-------|-------|---------|
| `of` | shot or scene | show another shot's picture instead of drawing one; free |
| `view` | shot or scene | `{"x": 36, "y": 58, "zoom": 1.9}`: the part of the picture that fills the frame, its middle in %; zoom up to 2 (2.9 on a 4K picture) |
| `camera` | shot | camera move of this shot; without it later shots of a scene take turns |
| `size` | shot or scene | `"4K"`: draw this picture larger, for strong zooms |
| `animate` | shot | `false`: this shot stays a still inside an animated scene |
| `living` | story | `true`: pictures get depth (`depth.py`, free). `mist`, `smoke`, `rain`, `light` then lie behind people |
| `batchImages` | story | `true`: pictures at half price, ready in minutes to hours |
| `voiceTake` | story | `300`: lines with one voice and direction are recorded together, up to so many letters |
| `titleStyle` | story | `"gold"`: the words of `text` and of the thumbnail in metallic gold Noto Serif (`titles.py`), letters shaped correctly |
| `titleFont` | story | `"sans"`: the gold words in Noto Sans (Telugu, Devanagari, Tamil, Latin) instead of Noto Serif |
| `endPad`, `endFade` | story | seconds of picture after the last word (`2`), seconds of fade to black and silence at the very end (`1`) |
| `mark` | character | forehead mark in a few words; stands in front of every picture prompt with this character, tested by `qa.py` |
| `chapters` | story | `[{"id": "c1", "from": "a01", "music": "music/c1.mp3", "musicVolume": 0.2}]`: `from` = first scene; rendered separately, joined, short fade to black between |

`--chapter c1` works in `gen_voice`, `gen_images`, `depth`, `gen_clips`, `cost`, `render`, `check` and `make_video`.

## Generated files

```
stories/<slug>/
  story.json
  characters/<id>.png                 character reference sheets
  images/portrait/<shot>.png          9:16 keyframes (s01.png or s03_1.png, ...)
  images/landscape/<shot>.png         16:9 keyframes
  depth/<format>/<shot>.png           depth maps (white = near)
  clips/<format>/<shot>.mp4           AI video clips
  audio/<lang>/<scene>.mp3            narration
  audio/<lang>/<scene>.json           {duration, words:[{text,start,end}]} seconds
  audio/<lang>/moral.mp3|json         moral narration
  out/<slug>_<lang>_<format>.mp4      final videos (nothing else goes in out/)
  build/srt/<slug>_<lang>_<format>.srt  subtitles
  build/*.props.json, build/*.m4a     render inputs, audio-only tracks
```

## Voice and timing fields (Gemini voices)

Story level: `"voices": {"te": "gemini:Algenib"}`, `"voiceStyle"` (default direction), `"music": "sfx.wav"`,
`"musicVolume": 1`, `"blackAt": 58.9` (cut to black at this second), `"endCard": "black"`, `"moral": {"te": ""}` (no moral card).

Scene level:

| Field | Meaning |
|-------|---------|
| `voice` | another speaker for this scene, e.g. `"gemini:Fenrir"` (needs `speech`) |
| `voiceStyle` | who speaks and with which emotion; never spoken aloud |
| `speech` | `{"at": 0.5, "end": 5.2, "pause": 0.3}`: speak inside these seconds of the scene; `pause` replaces the `[0.4s]` markers. `"parts": [[0.1, 1.1], [1.3, 2.0]]` places each phrase on its lip movement (one phrase per `[..s]` gap). Per language: `{"te": {...}, "hi": {...}}` |
| `seconds` | minimum scene length, so an action can finish after the voice |
| `clipSeconds` | force the length of the AI clip |
| `clipFrom` | start the clip this many seconds in (skips a slow beginning); one number or `{"te": 0.4, "hi": 0.2}`; also allowed on one shot |
| `dubTail` | with `dub`: seconds kept after the last word (e.g. 0.3); without it the scene lasts 1.5 s longer than the line |
| `lips` | when the mouth is really seen speaking in the clip, for `dub.py`: `{"hi": [[0.54, 1.36], [1.74, 2.66]]}`. After a `fade` into a talking scene the voice starts one fade (0.4 s) later than the clip: let the clip wait as long at its start, or cut hard, then check with `check.py lips` |
| `ready` | `true`: this scene came finished from another video (a series' ending): `gen_voice.py` leaves its recording alone |
| `lines` | on-camera line per language in Latin letters: one clip per language, so the lips fit both (`{language}` and `{line}` in `motion`; `{end}` = the second in `lineEnd`: {"te": 4.2, "hi": 4.1} at which the line is over). Write "spoken exactly once, nothing else is said", or the model repeats or adds words |
| `voiceFilter` | `"glass"`: muffled voice behind a closed window |
| `animate` | `true`: this scene becomes an AI clip in the `mixed` tier |

`[0.4s]` inside narration is an exact pause. A scene without words (sight gag, action): leave out `narration` and set `seconds`.

## Series, cast voices and budget

Story level: `"series": "<name>"` + `"episode": 3` take style, tier, languages, formats, narrator voice, `voiceStyle`,
`budgetUsd`, `living`, `batchImages`, `voiceTake` and the cast from `series/<name>/series.json`; anything the episode sets itself wins. `characters` then
lists only this episode's guests. `"budgetUsd": 2.5` (story or series): `cost.py` and `make_video.py` stop above it.

Character level (story or series): `"voice": "gemini:Puck"` and `"voiceStyle"` (who this is; never changes).

| Scene field | Meaning |
|-------------|---------|
| `speaker` | id of a character with a `voice`: the line is spoken in that voice |
| `emotion` | how this one line is said; added after the speaker's (or the narrator's) `voiceStyle` |

A scene's own `voice` / `voiceStyle` replace both. Series cast sheets live in `series/<name>/characters/<id>.png`.
