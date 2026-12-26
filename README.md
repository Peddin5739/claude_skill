# Indian Story Video Studio

Animated videos of **Indian stories, mythology and life lessons**, such as Panchatantra fables, Jataka tales,
Tenali Rama, Akbar-Birbal, and 60-second retellings of the Ramayana, the Mahabharata and historical figures.
Every story renders in **4 languages** (English, Hindi, Telugu, Tamil) and **2 formats**
(9:16 Shorts/Reels and 16:9 YouTube).

This repo includes an AI agent skill that works with **Claude Code** and **GitHub Copilot (VS Code)**:
`.claude/skills/indian-story-video/`.

## How it works

```
idea ──► story.json (script, 4 languages, scenes, characters)
     ──► character sheets + shot keyframes (Gemini Nano Banana → OpenAI fallback)
     ──► narration + word timings          (Edge TTS, free Indian voices)
     ──► AI-animated video clips per shot  (Gemini Omni image-to-video)
     ──► Remotion render                   (camera moves, particles, transitions; captions optional)
     ──► out/<slug>_<lang>_<format>.mp4    (one video per language, its own narration)
```

## Fully automatic: story in, videos out

```bash
./auto.sh "The story of Ekalavya and Drona"        # or: ./auto.sh -f my_story.txt
STYLE=blockbuster-realistic ./auto.sh "..."         # live-action look (default anime-action)
```

Claude Code (headless) writes the cinematic script in en/hi/te/ta. Then `pipeline/make_video.py` makes the
images, voices and an AI motion clip for every shot, and renders portrait MP4s with no on-screen text.
This needs Gemini credits for the video clips. If they run out, the run stops; re-run the same command to resume.

Each language's video is timed to its own narration (shot cuts land on pauses in the voice).
`out/<slug>_multi_portrait.mp4` has all languages as switchable audio tracks (VLC: Audio > Audio Track).

## Claude Desktop (any story, from chat)

`pipeline/mcp_server.py` is a local MCP server that gives Claude Desktop these tools:
`get_story_video_guide`, `create_story_video`, `video_status`, `resume_video`, `redo_shots`, `list_story_videos`.
Add it to `~/.config/Claude/claude_desktop_config.json` (Linux; macOS: `~/Library/Application Support/Claude/`),
then restart Claude Desktop:

```json
{
  "mcpServers": {
    "indian-story-video": {
      "command": "/ABSOLUTE/PATH/claude_skill/.venv/bin/python",
      "args": ["/ABSOLUTE/PATH/claude_skill/pipeline/mcp_server.py"]
    }
  }
}
```

Then in a chat: *"Make a video of this story: ..."*. Claude writes the 4-language script and starts the
job; ask *"status?"* any time. Videos land in `stories/<slug>/out/`. Bad shot? *"redo shot s03_2"*.

For Claude Code from any folder: `ln -s "$PWD/.claude/skills/indian-story-video" ~/.claude/skills/`.

## Quality tiers

| `tier` | Result | Cost |
|--------|--------|------|
| `motion-comic` | AI-painted stills with camera moves, particles, cuts; AI clips only on chosen scenes | images only |
| `cinematic` | Every shot is a real AI-animated clip, with multi-shot scenes and cuts | Gemini Omni video, billed per clip (`gen_clips.py --dry-run` shows the total) |

Cinematic styles: `blockbuster-realistic` (photoreal live-action look) and `anime-action` (action-anime look).
The example story uses `cinematic` + `anime-action`. Change one line to `blockbuster-realistic` for live action.

## Setup

Requirements: Python 3.10+, Node.js 18+, internet access (TTS, fonts, image APIs).

```bash
bash setup.sh
source .venv/bin/activate
export GEMINI_API_KEY=...      # primary image provider (billing must be enabled)
export OPENAI_API_KEY=...      # fallback image provider (optional)
```

Or put the keys in a `.env` file in the repo root (gitignored). The pipeline loads it automatically.

## Use with an AI agent

In Claude Code or Copilot Chat:

```
/indian-story-video all Tenali Rama and the thieves, 60 second short
```

The agent writes the script, gets your approval, and then generates the images, voice and videos.

## Use manually

```bash
python pipeline/new_story.py the-thirsty-crow --source "Panchatantra"
# edit stories/the-thirsty-crow/story.json
python pipeline/validate.py   stories/the-thirsty-crow
python pipeline/gen_images.py stories/the-thirsty-crow            # --provider placeholder = free test frames
python pipeline/gen_voice.py  stories/the-thirsty-crow
python pipeline/gen_clips.py  stories/the-thirsty-crow --dry-run  # shows clips + seconds of video (cost)
python pipeline/gen_clips.py  stories/the-thirsty-crow            # paid: AI animation (Gemini Omni)
python pipeline/render.py     stories/the-thirsty-crow --preview --lang en --format portrait
python pipeline/render.py     stories/the-thirsty-crow            # all languages × formats
```

Try the included example: `stories/the-monkey-and-the-crocodile`.

## Series, voices, cost, landscape

```bash
python pipeline/series.py new chintu-kathalu --format landscape   # series bible: look, cast, voices, budget (16:9)
python pipeline/audition.py --name narrator                       # same Telugu line in many voices -> voice-lab/narrator/index.html
python pipeline/series.py episode chintu-kathalu chintu-ep1       # next episode; the cast and its voices come from the series
python pipeline/cost.py stories/chintu-ep1                        # price before paying; fails when over "budgetUsd"
python pipeline/make_video.py stories/chintu-ep1                  # renders the story's formats (portrait, landscape or both)
python pipeline/check.py frames stories/chintu-ep1 --lang te      # free: finished video every half second, next to its lines
```

Cast sheets are drawn once per series and reused by every episode. Details:
`.claude/skills/indian-story-video/references/series.md`.

## Layout

| Path | Purpose |
|------|---------|
| `.claude/skills/indian-story-video/` | Agent skill: workflow plus references for story craft, art direction and languages |
| `pipeline/` | Python scripts for images, clips, voice and render orchestration |
| `engine/` | Remotion (React) video engine |
| `stories/<slug>/story.json` | One story. Generated media is gitignored |

## Licensing notes

- [Remotion](https://www.remotion.dev/license) is free for individuals and companies with 3 or fewer employees.
  Larger companies need a company license.
- Edge TTS uses Microsoft's online read-aloud voices. Check the terms before you use it at large commercial scale.
- Ancient texts are public domain, but modern translations and comic artwork are not. Retell stories in your own words.
