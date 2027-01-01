# Project guide for AI agents

This repo produces animated Indian story videos (fables, mythology, life lessons) in en/hi/te/ta,
9:16 and 16:9.

- For any video or story request, use the `indian-story-video` skill (`.claude/skills/indian-story-video/SKILL.md`).
- Episodes of The Vasistha Multiverse (Yoga Vasistha, anime look): use the `vasistha-multiverse` skill first; it builds on the one above.
  `pipeline/qa.py STORY` must say "QA OK" before one of its videos is sent.
- Run all commands from the repo root with the venv Python: `.venv/bin/python pipeline/<script>.py`.
- `story.json` is the single source of truth. Never hand-edit generated files in `audio/`, `images/` or `out/`.
  Regenerate them with the scripts instead.
- Engine code is in `engine/src` (Remotion + React + TypeScript). Run `cd engine && npx tsc --noEmit` after edits.
- Never commit API keys or generated media. `.gitignore` already covers them.
- A story the owner pastes or describes is the go-ahead for one video ("dont ask every time go ahead create"): quote the
  price in one line and make it. **Stop and ask first** when the cost would go over the limit below, and before any paid
  repair after a video was delivered. Never raise `budgetUsd` yourself.
  Limits: Short $3.50, landscape in Telugu + Hindi $14. An idea that is still being discussed is not a go-ahead.

## How new videos are made (owner's defaults)

- Telugu only, 9:16, about 60 seconds, unless asked for something else. Finish with a Telugu thumbnail.
- A longer pasted script (over about 90 seconds) or "landscape": 16:9 in Telugu **and** Hindi, no English, thumbnails in
  both. Follow `.claude/skills/indian-story-video/references/landscape-workflow.md` step by step.
- 10 minutes or longer: `.claude/skills/indian-story-video/references/long-workflow.md`. About $19 for 20 minutes, so quote it, wait for a
  yes, and make chapter 1 as a sample first.
- 16:9 for anything else on request: `"formats": ["landscape"]` (or both; both cost about twice one).
- **Every picture must show what is being said at that moment.** Compare each picture with its line before paying for clips,
  and check the finished video with `pipeline/check.py frames` (every half second, free) before sending it.
- A series with recurring characters: follow `.claude/skills/indian-story-video/references/series.md`.
- Run `pipeline/cost.py` and quote the price before any paid step.
- New background music always comes from `lyria-4` through `pipeline/music.py` ($0.10 a song, owner's choice). No other music model.
- Stylized 3D animation, never photorealistic. Tier `mixed`.
- Shorts: follow `.claude/skills/indian-story-video/references/shorts-workflow.md` step by step.
- Commit code, rules and config only. Do not commit stories or videos unless asked.
