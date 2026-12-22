# `story.json` schema

```jsonc
{
  "slug": "the-monkey-and-the-crocodile",          // folder name, kebab-case
  "source": "Panchatantra, Book 4",                 // shown under the title
  "style": "storybook-3d",                          // preset id or custom style sentence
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
      "animate": false,                             // true = generate a Veo motion clip
      "motion": "",                                 // Veo motion prompt when animate = true
      "narration": { "en": "...", "hi": "...", "te": "...", "ta": "..." }
    }
  ]
}
```

## Generated files

```
stories/<slug>/
  story.json
  characters/<id>.png                 character reference sheets
  images/portrait/<scene>.png         9:16 stills
  images/landscape/<scene>.png        16:9 stills
  clips/<format>/<scene>.mp4          optional Veo clips
  audio/<lang>/<scene>.mp3            narration
  audio/<lang>/<scene>.json           {duration, words:[{text,start,end}]} seconds
  audio/<lang>/moral.mp3|json         moral narration
  out/<slug>_<lang>_<format>.mp4      final videos
  out/<slug>_<lang>_<format>.srt      subtitles
```
