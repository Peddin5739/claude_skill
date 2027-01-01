"""What a story costs, before paying anything (free, no API calls).

python pipeline/cost.py stories/<slug> [--format portrait] [--budget 2.5] [--chapter c1]

Pictures, AI clips and Gemini voices are priced. Clip seconds are exact once the voices are recorded (gen_voice.py) and
estimated from the text before that. "batchImages": true counts pictures at half price; a shot with "of" is free.
"to pay" = what is not generated yet. "whole story" = the price from nothing. --chapter c1: the price of a sample.
Budget (--budget, or "budgetUsd" in story.json / series.json): the command fails when the whole story costs
more, so make_video.py stops before the paid steps. Redone pictures and clips are extra: the last line adds 20% for them.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import gen_clips
import gen_images
import takes
from common import CLIP_USD, DEFAULT_VOICES, FORMATS, load_story, own_pictures, parse_list, pick_ids, speak_seconds, story_dir, story_formats, story_langs

VOICE_USD = 0.00045  # Gemini voice per second of speech from January 2027 (half of it until then)
DAY = {"clips": 40, "voice recordings": 100}  # Gemini tier 1
REDO = 0.2  # share of pictures and clips that is usually made twice


def recordings(s: dict, only: set | None) -> int:
    """Gemini voice recordings the story needs, with "voiceTake" grouping."""
    n = 0
    for lang in story_langs(s):
        lines = []
        for i, sc in enumerate(s["scenes"]):
            text = ((sc.get("narration") or {}).get(lang) or "").strip()
            v = sc.get("voice") if sc.get("voice") and (sc.get("speaker") or sc.get("speech")) else s.get("voices", {}).get(lang) or DEFAULT_VOICES[lang]
            if not text or not v.startswith("gemini:") or (only and sc["id"] not in only):
                continue
            if sc.get("speech") or "s]" in text:
                n += 1
            else:
                lines.append({"n": i, "text": text, "voice": v, "style": str(sc.get("voiceStyle", s.get("voiceStyle", "")))})
        n += len(takes.group(lines, int(s.get("voiceTake") or 0)))
    return n


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--format", default=None, help="portrait,landscape (default: story formats)")
    ap.add_argument("--budget", type=float, default=None, help="US dollars for the whole story")
    ap.add_argument("--chapter", default=None, help="only these chapters (a sample)")
    a = ap.parse_args()

    d = story_dir(a.story)
    s = load_story(d)
    fmts = parse_list(a.format, list(FORMATS), story_formats(s))
    budget = a.budget if a.budget is not None else s.get("budgetUsd")

    only = pick_ids(s, None, a.chapter)
    # pictures: an episode's own character sheets + one keyframe per drawn shot and format (series sheets are paid once)
    drawn = {k: sh for k, sh in own_pictures(s).items() if not only or k in only or k.rsplit("_", 1)[0] in only}
    views = sum(1 for sc in s["scenes"] if not only or sc["id"] in only for sh in sc.get("shots") or [sc] if sh.get("of"))
    cast = {c for sh in drawn.values() for c in sh["characters"]} if only else {c["id"] for c in s.get("characters", [])}
    sheets = [c for c in s.get("characters", []) if not c.get("shared") and c["id"] in cast]
    shared_todo = [c for c in s.get("characters", []) if c.get("shared") and not Path(c["sheet"]).exists()]
    batch = gen_images.wants_batch(s)
    price = lambda size: gen_images.picture_usd(s, size, batch)  # noqa: E731
    pics = [(price(None), Path(c["sheet"]).exists()) for c in sheets] + [(price(None), False) for _ in shared_todo]
    pics += [(price(sh.get("size")), (d / "images" / fmt / f"{k}.png").exists()) for fmt in fmts for k, sh in drawn.items()]
    model = gen_images.image_model(s)
    priced = all(p is not None for p, _ in pics)
    pics_all, pics_todo = len(pics), sum(not there for _, there in pics)
    pics_usd, pics_todo_usd = (sum(p for p, _ in pics), sum(p for p, there in pics if not there)) if priced else (0, 0)

    clips_all = gen_clips.clip_jobs(d, s, fmts, only, force=True)
    todo = {(fmt, sh["id"]) for fmt, sh, _ in gen_clips.clip_jobs(d, s, fmts, only)}
    clip_usd = None if gen_clips.USE_VEO else CLIP_USD.get(gen_clips.CLIP_RESOLUTION)
    sec_all = sum(sec for *_, sec in clips_all)
    sec_todo = sum(sec for fmt, sh, sec in clips_all if (fmt, sh["id"]) in todo)
    recorded = all((d / "audio" / l / f"{sc['id']}.json").exists() for l in story_langs(s) for sc in s["scenes"])

    if s.get("series"):
        print(f"Series {s['series']}, episode {s.get('episode', '?')}: {sum(bool(c.get('shared')) for c in s['characters'])} cast sheets shared"
              + (f" ({len(shared_todo)} still to draw, paid once for the series)" if shared_todo else ""))
    if not priced:
        print(f"Pictures  {pics_all} ({pics_todo} to make) - no price known for {model} at {gen_images.GEMINI_SIZE}")
    else:
        print(f"Pictures  {pics_all} = ${pics_usd:.2f}{' (half price, as a batch)' if batch else ''}   to pay: ${pics_todo_usd:.2f} ({pics_todo})"
              + (f"   + {views} views of them, free" if views else ""))
    if clip_usd is None:
        print(f"Clips     {len(clips_all)}, {sec_all}s ({sec_todo}s to make) - no price known for "
              f"{gen_clips.CLIP_MODEL} at {gen_clips.CLIP_RESOLUTION}")
    else:
        print(f"Clips     {len(clips_all)}, {sec_all}s x ${clip_usd} = ${sec_all * clip_usd:.2f}   to pay: ${sec_todo * clip_usd:.2f} "
              f"({len(todo)} clips, {gen_clips.CLIP_RESOLUTION}{'' if recorded else ', estimated: voices not recorded yet'})")
        for fmt, sh, sec in sorted(clips_all, key=lambda j: -j[2]):
            print(f"   {sh['id']} {fmt}: {sec}s ${sec * clip_usd:.2f}{'' if (fmt, sh['id']) in todo else '  (made)'}")
    scenes = [sc for sc in s["scenes"] if not only or sc["id"] in only]
    talk = {l: sum(speak_seconds(sc.get("narration") or {}, [l]) for sc in scenes) for l in story_langs(s)}
    n_rec = recordings(s, only)
    voice_usd = sum(talk.values()) * VOICE_USD if n_rec else 0.0
    print(f"Voice     {n_rec} Gemini recordings, about ${voice_usd:.2f}" if n_rec else "Voice     free Edge voices")
    if not priced or clip_usd is None:
        sys.exit("No total: a price is missing (see above)." if budget else 0)
    whole = pics_usd + sec_all * clip_usd + voice_usd
    print(f"{'Chapter ' + a.chapter if a.chapter else 'Whole story'} ${whole:.2f}   still to pay ${pics_todo_usd + sec_todo * clip_usd:.2f} + voices"
          + (f"   budget ${budget:.2f}" if budget else ""))
    print(f"With {REDO:.0%} for redone pictures and clips: ${whole + (pics_usd + sec_all * clip_usd) * REDO:.2f} (music at $0.10 a song and checks: about $0.50 to $0.80 more)")
    days = max(math.ceil(len(todo) / DAY["clips"]), math.ceil(n_rec / DAY["voice recordings"]))
    if days > 1:
        print(f"Needs {days} days: Google allows {DAY['clips']} clips and {DAY['voice recordings']} voice recordings a day")
    if s.get("chapters") and not only:
        moving = sum(sec for *_, sec in clips_all) / max(1, len(fmts))
        print(f"Length about {max(talk.values()) / 60 * 1.12:.0f} min; about {moving / 60:.1f} min of it are moving clips")
    if budget and not only and whole > budget + 0.005:
        sys.exit(f"OVER BUDGET by ${whole - budget:.2f}. What saves most: one format instead of two; fewer animated scenes "
                 f"(\"animate\": false where a still works); shorter lines in the longest clips above (a clip is as long "
                 f"as its scene's voice + 1.5 s, 4 s at least). Or raise \"budgetUsd\".")


if __name__ == "__main__":
    main()
