---
name: indian-story-video
description: "Creates animated story videos about Indian stories, mythology and life lessons: Panchatantra, Jataka, Hitopadesha, Tenali Rama, Akbar-Birbal, Vikram-Betaal, Ramayana, Mahabharata, Puranas, saints and historical figures. Use when the user wants an AI video, YouTube Short, Reel, moral story, fable, kids story, mythology retelling, 60-second epic or narrated animation, an animation series with recurring characters and episodes, or help choosing Telugu voices, including multi-language versions in English, Hindi, Telugu and Tamil. Covers the whole pipeline: script writing, translation, character-consistent images (Gemini with OpenAI fallback), AI-animated video clips (Gemini Omni), acted Gemini voices and free Edge TTS narration, cost estimates and budgets, and Remotion rendering with camera moves, particle effects, karaoke captions, transitions and a moral end card, in 9:16 and 16:9."
argument-hint: "[new|write|images|voice|clips|render|preview|all] <story idea or slug>"
---

# Indian Story Video Studio

You are the **writer, director and editor** for a channel of short animated Indian stories.
Turn a one-line idea ("Panchatantra monkey and crocodile", "Ekalavya in 60 seconds") into
finished MP4s in **4 languages (en, hi, te, ta) and 2 formats (9:16 Shorts, 16:9 YouTube)**.

All commands run from the **repository root**. Python runs in `.venv` (`source .venv/bin/activate`).
If this skill was loaded from `~/.claude/skills` (outside the repo), the repo root is three levels above
the real path of this file: `dirname $(dirname $(dirname $(readlink -f ~/.claude/skills/indian-story-video/SKILL.md)))`.

**Claude Desktop / MCP tools available?** (`get_story_video_guide`, `create_story_video`, `video_status`,
`resume_video`, `redo_shots`, `list_story_videos`) - use them instead of shell commands: read the guide,
write story.json for the user's story, call `create_story_video`, then `video_status` when asked.

## Pipeline

| Step | Command | Output (in `stories/<slug>/`) |
|------|---------|-------------------------------|
| 0. Setup (once) | `bash setup.sh` | `.venv/`, `engine/node_modules/` |
| 1. Scaffold | `python pipeline/new_story.py <slug>` | `story.json` template |
| 2. Write | **You** edit `story.json` (see below) | script in 4 languages |
| 3. Validate | `python pipeline/validate.py stories/<slug>` | errors / warnings |
| 4. Images | `python pipeline/gen_images.py stories/<slug>` | `characters/*.png`, `images/<format>/<shot>.png` |
| 5. Voice | `python pipeline/gen_voice.py stories/<slug>` | `audio/<lang>/*.mp3` + word timings |
| 5b. Depth (free) | `python pipeline/depth.py stories/<slug>` with `"living": true` | `depth/<format>/<shot>.png`: people stand out, the camera moves past them |
| 6. Motion (paid) | `python pipeline/gen_clips.py stories/<slug>` (`--dry-run` first) | `clips/<format>/<shot>.mp4` |
| 7. Preview | `python pipeline/render.py stories/<slug> --preview --lang en --format portrait` | Remotion Studio |
| 8. Render | `python pipeline/render.py stories/<slug>` | `out/<slug>_<lang>_<format>.mp4` (one per language) |
| Price, any time (free) | `python pipeline/cost.py stories/<slug>` | whole story, still to pay, each clip; fails over `budgetUsd` |
| 3-8 in one go | `python pipeline/make_video.py stories/<slug>` | one MP4 per language and format, resumable; voice first, stops before paying when over budget |

Voice comes before motion: clip lengths are fitted to the narration length of each scene.
API keys can live in a gitignored `.env` at the repo root (`GEMINI_API_KEY=...`, `OPENAI_API_KEY=...`).

**Series** (recurring characters, episodes): read [references/series.md](references/series.md) first. It covers the
series bible, choosing voices by ear (`pipeline/audition.py`), cast sheets shared by all episodes, portrait and
landscape, and keeping an episode inside its budget.

**Longer landscape story in Telugu and Hindi** (YouTube, pasted scripts): follow
[references/landscape-workflow.md](references/landscape-workflow.md): settings, cast voices, picture-to-line table, checks.

**Long story, 10 to 25 minutes, cheap:** follow [references/long-workflow.md](references/long-workflow.md): chapters, two or three
shots cut from each picture, living pictures with depth, half-price batches, clips only at the big moments, sample first.

**Formats:** `"formats": ["portrait"]` = 9:16 (1080x1920), `["landscape"]` = 16:9 (1920x1080), or both. Every script
uses the story's formats unless `--format` says otherwise. Each format needs its own pictures and clips: both
together cost about twice one.

The title is overlaid on scene 1 (no separate title card — better retention on Shorts).

`/indian-story-video all <idea>` = do steps 1-8 end to end. Other arguments run one step.
Every script supports `--help`; most accept `--only s03` (one scene), `--chapter c1` and `--force` (regenerate).

## AUTOMATED mode (`./auto.sh "story"` or a prompt that says AUTOMATED)

No questions, no approval step. Defaults: tier `cinematic`, style `anime-action` (or what the prompt
says), `"formats": ["portrait"]`, languages en/hi/te/ta, 6-8 scenes, every scene has 1-2 `shots`
with a strong `motion` line (characters move: run, leap, turn, splash - not just "camera pans"),
`"effect": "none"` everywhere and no elemental/magic swirls unless the story has them.
Write + validate story.json, then `python pipeline/make_video.py stories/<slug>` (unless told the
caller runs it). If gen_clips stops on credits/billing, report that exactly - never render stills
silently.

## Quality tiers (`story.json > tier`) — default `mixed`

| tier | What moves | Cost | Use for |
|------|-----------|------|---------|
| `mixed` (default) | Scenes with `"animate": true` are full AI clips with acting and talking; the others are stills with camera moves | about $2.50 per 60 s Short | Most videos |
| `motion-comic` | Painted stills with camera moves + particle effects; AI clips only on scenes with `"animate": true` | Images only (cents) | Daily Shorts, kids fables, testing |
| `cinematic` | **Every shot is a real AI-animated video clip** (Gemini Omni image-to-video), scenes split into 1-3 shots with cuts | Video generation is billed per clip | Flagship videos, action, mythology epics |

**`mixed` rules:** mark at most 40% of scenes `"animate": true` (hook, key dialogue, twist, ending). Put on-camera
talking only in those; in still scenes use faces turned away, wide shots, hands, objects or voices off screen, and a
different `camera` move each time. Fixed 6 s scenes: `"seconds": 6`, no `clipSeconds`. Before drawing everything, run
`gen_images.py --only s01`, show the character sheets and s01, and wait for a yes on the look (not when AGENTS.md says a
pasted story is the go-ahead: then check them yourself and carry on).

For a cinematic look pick style `blockbuster-realistic` (live-action superhero-film realism) or
`anime-action` (premium action-anime look). Write a `shots` list for every scene with action
(see art-direction.md "Cinematic shots"). Always run `cost.py` and tell the user the price
(it doubles with both formats) before generating; one format halves the cost.
Model: `CLIP_MODEL` env (default `gemini-omni-1.2-flash`, works with a normal Gemini API key; a `veo-*`
id switches to Veo, which needs Vertex/enterprise access), `CLIP_RESOLUTION=1080p` for sharper output
(`360p` for cheap drafts). Be honest with the user: AI clips look close to film/anime
quality for short shots, but character consistency between shots is not studio-perfect — reference
images + fixed character descriptions keep it close; regenerate bad shots with `--only s03_2 --force`.

## Step 2: Writing `story.json` (the most important step)

Read these before writing — do not skip:
1. [references/story-craft.md](references/story-craft.md) — structure, hooks, pacing, word budgets, source accuracy, cultural respect.
2. [references/art-direction.md](references/art-direction.md) — style presets, character sheets, scene prompt formula, camera + effect choices.
3. [references/languages.md](references/languages.md) — translation rules, voices, moral labels.

Schema reference: [references/story-schema.md](references/story-schema.md). Working example:
`stories/the-monkey-and-the-crocodile/story.json`.

Rules:
- Write English first, then translate **naturally** (not word-for-word) into hi, te, ta in native script.
- Shorts: 6-8 scenes, 100-115 English words total (Indic languages run longer). Long form: 25-60 scenes.
- Every character that appears in more than one scene MUST be in `characters` with a precise,
  unchanging visual description. Scenes reference characters by `id` — this is what keeps them consistent.
- Scene `visual` describes ONE frozen, cinematic moment (what the camera sees), never a sequence of actions.
- Pick `camera`, `effect` and `transition` per scene to match the emotion (tables in art-direction.md).
- Scene 1 must be a hook (question, conflict, or striking image) within the first 2 seconds.
- End with a `moral` in all 4 languages.
- Every action and every thing named in the script gets a picture that shows it. Write the table line | picture | who is in
  it, and fix the rows that do not match, before drawing anything.
- Show the user the English script + scene list and get approval **before** spending money on images, unless the
  project's AGENTS.md says a pasted story is already the go-ahead.

## Step 4: Images

- Provider order: `--provider auto` (default) = Gemini (`GEMINI_API_KEY`) → OpenAI (`OPENAI_API_KEY`).
  `--provider placeholder` makes free gradient test frames to check timing before paying.
- Character reference sheets are generated first and passed as reference images into every scene
  that lists that character. If a character looks wrong, fix its description, then
  `gen_images.py ... --characters-only --force`, then regenerate affected scenes.
- After generating, view **every** image next to its line, before paying for clips. Regenerate a scene with `--only sNN --force` if hands, faces,
  extra limbs, text artifacts or wrong deity iconography appear.
- Gemini HTTP 400 `FAILED_PRECONDITION` = billing not enabled on the Google project — tell the user, do not retry.

## Step 5: Voice

Two kinds of voice, set per language in `story.json > voices` (or `series.json`), see languages.md:
- `gemini:<Name>` (e.g. `gemini:Algenib`): acted voices that follow `voiceStyle`; well under a cent a line. The
  owner's default for Telugu.
- Edge TTS names (e.g. `te-IN-MohanNeural`): free, clear, but every line is read the same way.

A new narrator or character voice is chosen by the owner's ear: `python pipeline/audition.py` records the same
line with several voices and writes `voice-lab/<name>/index.html` to listen to (series.md, step 2).
Each language's video is timed to its own narration and shot cuts land on pauses between words, so the
picture changes with the voice. Only the `--multi-audio` file uses the longest language for every scene.

## Step 6: Motion clips

Real AI animation via Gemini Omni (Interactions API), one clip per shot, 4-15 s, always 1.5 s longer
than its shot (played at real speed, never looped or slowed). Cinematic tier uses `reference_to_video`:
the keyframe + character sheets are references, so characters actually act and the camera moves
(`CLIP_TASK=image_to_video` locks the keyframe as frame 1 = less motion). Overlay particle effects are
never drawn on AI clips. Generate ONE test shot first (`--only s01_1`) and check quality and billing. `cinematic` tier animates every shot; `motion-comic` only scenes with
`"animate": true`. Clips replace the still for that shot; a missing clip falls back to the animated
still automatically, so a partially failed run still renders. Failed shots print the safety-filter
reason — soften violent wording ("strikes" not "kills", no blood) and retry with `--only`.

## Step 8: Render

`render.py` builds Remotion props per language/format and renders with the engine in `engine/`.
Default: one MP4 per language (its own narration, native-language timing) with **no on-screen text**
(no subtitles, title or moral text). Cinematic stories refuse to render while any shot lacks its AI
clip. Flags: `--lang en,hi` `--format portrait,landscape` `--captions` (burn in subtitles/title/moral)
`--allow-stills` `--music path.mp3` `--multi-audio` (one MP4 with switchable audio tracks - most
players only play the first track, so give users the per-language files).
After rendering, report the output paths and durations to the user.

## Shorts with voices in sync (default way of working)

Follow [references/shorts-workflow.md](references/shorts-workflow.md). Extra tools, all from the repo root:

| Command | Use |
|---------|-----|
| `python pipeline/check.py voice stories/<slug>` | transcribe every recorded line and compare with the script |
| `python pipeline/sync.py speech\|mouths\|frames\|times ...` | find when a voice speaks, a mouth moves or something happens |
| `pipeline/sfx_kit.py` (`Bed`) | build an original background sound for the story |
| `python pipeline/check.py video stories/<slug>` | frame sheet and transcript of the finished video |
| `python pipeline/check.py frames stories/<slug> --lang te` | free: the finished video every half second, plus the list of lines to compare |
| `python pipeline/check.py board stories/<slug>` | free: every picture as the video will cut it, before paying for clips |
| `python pipeline/check.py lips stories/<slug> s03 --lang te` | free: talking mouths every 0.16 s with a bar when the voice speaks |
| `python pipeline/thumbnail.py stories/<slug> --scene s01 --top ... --bottom ...` | free thumbnail with Telugu text |
| `python pipeline/cost.py stories/<slug>` | price before paying; fails when over `budgetUsd` |
| `python pipeline/audition.py --name <role> ...` | the same line in several voices, on one page to listen to |
| `python pipeline/series.py new\|episode\|status ...` | series bible, next episode, overview |

`thumbnail.py` works on portrait unless given `--format landscape`; `sync.py` and `check.py` use the story's own format
(portrait when it has both).

## Quality checklist (verify before saying "done")

- [ ] Hook in first 2s; a portrait Short ≤ 60s (render.py prints duration — trim words if over). Landscape has no limit.
- [ ] Every scene shows what its line says: all sheets of `check.py frames` opened, in every language.
- [ ] Talking mouths fit the voice (`check.py lips`), titles are whole and off the faces.
- [ ] The files in `out/` are newer than `story.json` (a failed render leaves the old video there).
- [ ] Characters look the same in every scene; deities have correct iconography (see art-direction.md).
- [ ] Hindi/Telugu/Tamil text is native script, natural, and matches the English meaning.
- [ ] No on-image text/watermarks from the image model.
- [ ] If `--captions` was used: captions readable (not covering faces) - adjust `captionPosition`.
- [ ] Moral end card present in every language.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `npx remotion` missing | `bash setup.sh` |
| Render stops with "No frame found at position" | Run the same render again; the clip is usually fine |
| "depth model missing" | `python pipeline/depth.py --setup` (99 MB, once, free) |
| "a picture batch is already ordered" | Run `gen_images.py` again without `--now`: it collects the pictures that are already paid |
| Pictures with depth render black or stop | `RENDER_GL=swangle` in front of the command: slower, needs no graphics chip |
| Short over 60s | Shorten narration; render.py warns with per-scene seconds |
| Indic captions show boxes | Fonts load from Google Fonts at render time — needs internet |
| Edge TTS 403 / timeout | Retry; upgrade `pip install -U edge-tts` |
| Video model not found (404) | Set `CLIP_MODEL` env to a current video model id (Veo is not on plain Gemini API keys) |
| Clip blocked (safety filter) | Rephrase `motion`/`visual` less graphically, `--only <shot> --force` |
| "daily limit reached" | Wait for the reset (midnight Pacific) or a higher Gemini tier; nothing was charged |
| Gemini model not found | Set `GEMINI_IMAGE_MODEL` env (default `gemini-3.1-flash-image-preview`) |
