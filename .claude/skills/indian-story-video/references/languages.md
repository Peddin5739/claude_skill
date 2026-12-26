# Languages, Voices and Captions

## Supported languages

| code | Language | Default narrator | Native female / male | Caption font | Moral label |
|------|----------|------------------|----------------------|--------------|-------------|
| `en` | English | `en-US-AvaMultilingualNeural` | `en-IN-NeerjaExpressiveNeural` / `en-IN-PrabhatNeural` | Baloo 2 | Moral |
| `hi` | Hindi | `en-US-AvaMultilingualNeural` | `hi-IN-SwaraNeural` / `hi-IN-MadhurNeural` | Baloo 2 (Devanagari) | सीख |
| `te` | Telugu | `en-US-AvaMultilingualNeural` | `te-IN-ShrutiNeural` / `te-IN-MohanNeural` | Baloo Tammudu 2 | నీతి |
| `ta` | Tamil | `en-US-AvaMultilingualNeural` | `ta-IN-PallaviNeural` / `ta-IN-ValluvarNeural` | Baloo Thambi 2 | நீதி |

Ava Multilingual is the most natural-sounding free Edge voice and auto-detects the language of the
text, so one narrator voices every language. If a listener prefers a native Indian accent, switch that
language to its native voice. `en-US-AndrewMultilingualNeural` (male) works for en/hi but fails on Telugu.

Override per story in `story.json`:
```json
"voices": { "hi": "hi-IN-MadhurNeural" },
"voiceRate": "+0%",
"voicePitch": "+0Hz"
```
List all voices: `.venv/bin/edge-tts --list-voices | grep -E "Multilingual|en-IN|hi-IN|te-IN|ta-IN"`.
After changing voices, run `gen_voice.py` again (it detects the change) and re-render.

## Telugu voices

| Voice | Cost | Character |
|-------|------|-----------|
| `gemini:<Name>` (Algenib is the narrator of the finished Telugu shorts) | well under a cent a line, daily limit | acted: follows `voiceStyle` and `emotion` (whisper, panic, pride, comedy) |
| `te-IN-MohanNeural` (male), `te-IN-ShrutiNeural` (female) | free | native Telugu, clear, one even reading tone |
| `en-US-AvaMultilingualNeural`, `en-US-BrianMultilingualNeural` and other Multilingual voices | free | read Telugu correctly; accent and feeling are for a native listener to judge |

No table can say which voice is best: record the candidates on one real line with
`python pipeline/audition.py --name <role> --voices ... --text "..." --style "..."` and let the owner listen to
`voice-lab/<role>/index.html`. The "match" column there only catches wrong or swallowed words.
For drama and comedy use Gemini voices; free Edge voices suit plain narration and tests.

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
- Captions are OFF by default (no subtitles, title or moral text on screen); `render.py --captions` burns them in.
- `.srt` files are always written to `build/srt/` (`out/` holds only the finished videos).
  For YouTube long form upload all 4 SRTs as optional subtitles.

## Multi-language publishing

Scene timings are synced across languages, so:
- **Default**: `render.py <story>` makes one MP4 per language (`out/<slug>_hi_portrait.mp4` has Hindi
  narration, etc.). Give users these files.
- **One file, switchable languages**: `render.py <story> --multi-audio` makes
  `out/<slug>_multi_<format>.mp4` with English/Hindi/Telugu/Tamil audio tracks (switch in VLC:
  Audio > Audio Track; mpv: `#`). Most phone/browser players only play the first track.
- **YouTube long form**: upload the English MP4, then add hi/te/ta as extra audio tracks
  (`build/<slug>_<lang>_landscape.m4a` via `render.py --audio-only`) where the channel has multi-language audio,
  plus all SRTs. Otherwise upload each language as its own video.
- **Shorts/Reels**: upload each language version separately (separate channels/playlists per language work well).
