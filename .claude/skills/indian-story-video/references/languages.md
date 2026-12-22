# Languages, Voices and Captions

## Supported languages

| code | Language | Female voice (default) | Male voice | Caption font | Moral label |
|------|----------|------------------------|------------|--------------|-------------|
| `en` | English (India) | `en-IN-NeerjaNeural` | `en-IN-PrabhatNeural` | Baloo 2 | Moral |
| `hi` | Hindi | `hi-IN-SwaraNeural` | `hi-IN-MadhurNeural` | Baloo 2 (Devanagari) | सीख |
| `te` | Telugu | `te-IN-ShrutiNeural` | `te-IN-MohanNeural` | Baloo Tammudu 2 | నీతి |
| `ta` | Tamil | `ta-IN-PallaviNeural` | `ta-IN-ValluvarNeural` | Baloo Thambi 2 | நீதி |

Override per story in `story.json`:
```json
"voices": { "en": "en-IN-PrabhatNeural", "hi": "hi-IN-MadhurNeural" },
"voiceRate": "+8%",
"voicePitch": "+0Hz"
```
List all voices: `.venv/bin/edge-tts --list-voices | grep -E "en-IN|hi-IN|te-IN|ta-IN"`.

## Translation rules

- Translate meaning and tone, not words. Re-order sentences to sound native.
- Keep names in their traditional form per language:
  Rama → राम / రాముడు / ராமன்; Krishna → कृष्ण / కృష్ణుడు / கிருஷ்ணன்; Hanuman → हनुमान / హనుమంతుడు / அனுமன்.
- Hindi: simple spoken Hindi (Hindustani), avoid heavy Sanskritised words for kids content.
- Telugu: spoken standard Telugu, story-telling style ("అనగనగా" only if it is the opener — hooks preferred).
- Tamil: spoken-literary balance suitable for kids ("ஒரு காலத்தில்" only if needed).
- Numbers: write as words so TTS reads them naturally.
- Avoid English words inside Indic narration unless that is how people actually say it.
- Keep each language's sentence count close to English so scenes stay in sync.

## Captions

- Word-by-word karaoke highlight (saffron) using Edge TTS word boundaries.
  If a voice gives no word timings, words are spread proportionally across the clip.
- Portrait: lower third, 3-5 words per line group. Landscape: bottom, up to 8 words.
- `scenes[].captionPosition`: `"bottom"` (default), `"top"`, `"middle"` to avoid covering faces.
- `.srt` files are written next to each MP4 for YouTube upload (better than burned-in for long form —
  use `--no-captions` and upload all 4 SRTs).

## Multi-language publishing

Scene timings are synced across languages, so:
- **YouTube long form**: upload the English MP4, then add hi/te/ta as extra audio tracks
  (`out/<slug>_<lang>_landscape.m4a` via `render.py --audio-only`) where the channel has multi-language audio,
  plus all SRTs. Otherwise upload each language as its own video.
- **Shorts/Reels**: upload each language version separately (separate channels/playlists per language work well).
