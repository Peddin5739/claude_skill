#!/usr/bin/env bash
# Story in, finished videos out (Claude writes the script, the pipeline makes the videos).
#
#   ./auto.sh "Ekalavya and Drona"                 # idea or full story text
#   ./auto.sh -f my_story.txt                      # story from a file
#   STYLE=blockbuster-realistic ./auto.sh "..."    # live-action look (default: anime-action)
#   FORMAT=landscape ./auto.sh "..."               # 16:9 (default: portrait 9:16; portrait,landscape = both, twice the cost)
#
# Output: stories/<slug>/out/<slug>_<lang>_<format>.mp4 - one video per language (en, hi, te, ta),
# each with its own narration, every shot AI-animated, no on-screen text.
set -euo pipefail
cd "$(dirname "$0")"

if [[ "${1:-}" == "-f" ]]; then STORY="$(cat "$2")"; else STORY="$*"; fi
[[ -n "${STORY// }" ]] || { echo 'usage: ./auto.sh "story or idea"  |  ./auto.sh -f story.txt'; exit 1; }
STYLE="${STYLE:-anime-action}"
FORMAT="${FORMAT:-portrait}"
[[ "$FORMAT" =~ ^(portrait|landscape)(,(portrait|landscape))?$ ]] || { echo "FORMAT must be portrait, landscape or portrait,landscape"; exit 1; }
FORMATS_JSON="[\"${FORMAT//,/\", \"}\"]"
CLAUDE="${CLAUDE_BIN:-claude}"
PY=.venv/bin/python
[[ -x "$PY" ]] || { echo "Run: bash setup.sh"; exit 1; }

PROMPT="Use the indian-story-video skill in AUTOMATED mode (no questions, no approval step).
Story / idea:
---
$STORY
---
1. Pick a kebab-case slug and run: $PY pipeline/new_story.py <slug> --tier cinematic --style $STYLE
2. Read the skill references, then write the complete stories/<slug>/story.json: languages en, hi, te, ta;
   \"formats\": $FORMATS_JSON; tier cinematic; 6-8 scenes, each with 1-2 shots that have a vivid 'motion'
   describing character movement; fixed character descriptions; moral in all 4 languages.
3. Run $PY pipeline/validate.py stories/<slug> and fix every error.
Do NOT generate images, voice, clips or render - the caller does that.
The last line of your reply must be exactly: SLUG=<slug>"

echo ">> Claude is writing the story script..."
OUT="$("$CLAUDE" -p "$PROMPT" --permission-mode acceptEdits \
  --allowedTools "Read Write Edit Glob Grep Bash($PY pipeline/new_story.py:*) Bash($PY pipeline/validate.py:*)" \
  | tee /dev/stderr)"
SLUG="$(grep -oE 'SLUG=[a-z0-9-]+' <<<"$OUT" | tail -1 | cut -d= -f2 || true)"
[[ -n "$SLUG" && -f "stories/$SLUG/story.json" ]] || { echo "Claude did not produce a story.json"; exit 1; }

echo ">> Making videos for $SLUG..."
"$PY" -u pipeline/make_video.py "stories/$SLUG" --format "$FORMAT"
