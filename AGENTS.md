# Project guide for AI agents

This repo produces animated Indian story videos (fables, mythology, life lessons) in en/hi/te/ta,
9:16 and 16:9.

- For any video or story request, use the `indian-story-video` skill (`.claude/skills/indian-story-video/SKILL.md`).
- Run all commands from the repo root with the venv Python: `.venv/bin/python pipeline/<script>.py`.
- `story.json` is the single source of truth. Never hand-edit generated files in `audio/`, `images/` or `out/`.
  Regenerate them with the scripts instead.
- Engine code is in `engine/src` (Remotion + React + TypeScript). Run `cd engine && npx tsc --noEmit` after edits.
- Never commit API keys or generated media. `.gitignore` already covers them.
- Get the user's approval of the script before calling paid APIs (images, video clips).

## How new videos are made (owner's defaults)

- Telugu only, 9:16, about 60 seconds, unless asked for something else. Finish with a Telugu thumbnail.
- 16:9 on request: `"formats": ["landscape"]` (or both; both cost about twice one).
- A series with recurring characters: follow `.claude/skills/indian-story-video/references/series.md`.
- Run `pipeline/cost.py` and quote the price before any paid step.
- Stylized 3D animation, never photorealistic. Tier `mixed`.
- Follow `.claude/skills/indian-story-video/references/shorts-workflow.md` step by step.
- Commit code, rules and config only. Do not commit stories or videos unless asked.
