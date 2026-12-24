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
and the scene's own `visual` is ignored. The scene's narration plays across all its shots, split evenly.

## Generated files

```
stories/<slug>/
  story.json
  characters/<id>.png                 character reference sheets
  images/portrait/<shot>.png          9:16 keyframes (s01.png or s03_1.png, ...)
  images/landscape/<shot>.png         16:9 keyframes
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
| `speech` | `{"at": 0.5, "end": 5.2, "pause": 0.3}`: speak inside these seconds of the scene; `pause` replaces the `[0.4s]` markers |
| `seconds` | minimum scene length, so an action can finish after the voice |
| `clipSeconds` | force the length of the AI clip |
| `voiceFilter` | `"glass"`: muffled voice behind a closed window |
| `animate` | `true`: this scene becomes an AI clip in the `mixed` tier |

`[0.4s]` inside narration is an exact pause.
