"""What a story costs, before paying anything (free, no API calls).

python pipeline/cost.py stories/<slug> [--format portrait] [--budget 2.5]

Pictures and AI clips are priced; voice lines are well under a cent each. Clip seconds are exact once the
voices are recorded (gen_voice.py) and estimated from the text before that.
"to pay" = what is not generated yet. "whole story" = the price from nothing.
Budget (--budget, or "budgetUsd" in story.json / series.json): the command fails when the whole story costs
more, so make_video.py stops before the paid steps. Redone pictures and clips are extra and not counted.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import gen_clips
import gen_images
from common import CLIP_USD, FORMATS, load_story, parse_list, scene_shots, story_dir, story_formats, story_langs


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--format", default=None, help="portrait,landscape (default: story formats)")
    ap.add_argument("--budget", type=float, default=None, help="US dollars for the whole story")
    a = ap.parse_args()

    d = story_dir(a.story)
    s = load_story(d)
    fmts = parse_list(a.format, list(FORMATS), story_formats(s))
    budget = a.budget if a.budget is not None else s.get("budgetUsd")

    # pictures: an episode's own character sheets + one keyframe per shot and format (series sheets are paid once)
    sheets = [c for c in s.get("characters", []) if not c.get("shared")]
    shared_todo = [c for c in s.get("characters", []) if c.get("shared") and not Path(c["sheet"]).exists()]
    shots = [(fmt, sh["id"]) for fmt in fmts for sc in s["scenes"] for sh in scene_shots(sc)]
    pics_all = len(sheets) + len(shared_todo) + len(shots)
    pics_todo = (sum(not Path(c["sheet"]).exists() for c in sheets) + len(shared_todo)
                 + sum(not (d / "images" / fmt / f"{sid}.png").exists() for fmt, sid in shots))
    model = gen_images.image_model(s)
    pic_usd = gen_images.IMAGE_USD.get(model) if gen_images.GEMINI_SIZE == "2K" else None

    clips_all = gen_clips.clip_jobs(d, s, fmts, force=True)
    todo = {(fmt, sh["id"]) for fmt, sh, _ in gen_clips.clip_jobs(d, s, fmts)}
    clip_usd = None if gen_clips.USE_VEO else CLIP_USD.get(gen_clips.CLIP_RESOLUTION)
    sec_all = sum(sec for *_, sec in clips_all)
    sec_todo = sum(sec for fmt, sh, sec in clips_all if (fmt, sh["id"]) in todo)
    recorded = all((d / "audio" / l / f"{sc['id']}.json").exists() for l in story_langs(s) for sc in s["scenes"])

    if s.get("series"):
        print(f"Series {s['series']}, episode {s.get('episode', '?')}: {len(s['characters']) - len(sheets)} cast sheets shared"
              + (f" ({len(shared_todo)} still to draw, paid once for the series)" if shared_todo else ""))
    if pic_usd is None:
        print(f"Pictures  {pics_all} ({pics_todo} to make) - no price known for {model} at {gen_images.GEMINI_SIZE}")
    else:
        print(f"Pictures  {pics_all} x ${pic_usd:.2f} = ${pics_all * pic_usd:.2f}   to pay: ${pics_todo * pic_usd:.2f} ({pics_todo})")
    if clip_usd is None:
        print(f"Clips     {len(clips_all)}, {sec_all}s ({sec_todo}s to make) - no price known for "
              f"{gen_clips.CLIP_MODEL} at {gen_clips.CLIP_RESOLUTION}")
    else:
        print(f"Clips     {len(clips_all)}, {sec_all}s x ${clip_usd} = ${sec_all * clip_usd:.2f}   to pay: ${sec_todo * clip_usd:.2f} "
              f"({len(todo)} clips, {gen_clips.CLIP_RESOLUTION}{'' if recorded else ', estimated: voices not recorded yet'})")
        for fmt, sh, sec in sorted(clips_all, key=lambda j: -j[2]):
            print(f"   {sh['id']} {fmt}: {sec}s ${sec * clip_usd:.2f}{'' if (fmt, sh['id']) in todo else '  (made)'}")
    print(f"Voice     {len(s['scenes']) * len(story_langs(s))} lines, well under a cent each (not counted)")
    if pic_usd is None or clip_usd is None:
        sys.exit("No total: a price is missing (see above)." if budget else 0)
    whole = pics_all * pic_usd + sec_all * clip_usd
    print(f"Whole story ${whole:.2f}   still to pay ${pics_todo * pic_usd + sec_todo * clip_usd:.2f}"
          + (f"   budget ${budget:.2f}" if budget else ""))
    if budget and whole > budget + 0.005:
        sys.exit(f"OVER BUDGET by ${whole - budget:.2f}. What saves most: one format instead of two; fewer animated scenes "
                 f"(\"animate\": false where a still works); shorter lines in the longest clips above (a clip is as long "
                 f"as its scene's voice + 1.5 s, 4 s at least). Or raise \"budgetUsd\".")


if __name__ == "__main__":
    main()
