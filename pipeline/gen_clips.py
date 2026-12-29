"""Animate shots with AI video (image-to-video). PAID - billed per generated video.

tier "cinematic": every shot of every scene is animated (full animation).
tier "mixed": scenes with "animate": true get the same full animation, the rest stay stills (cheaper).
tier "motion-comic": scenes with "animate": true get subtle motion.
Run gen_voice.py first: clip lengths are matched to the narration of each scene.

python pipeline/gen_clips.py stories/<slug> [--format portrait,landscape] [--only s03,s05_2] [--chapter c1] [--force] [--dry-run]

Env: GEMINI_API_KEY
     CLIP_MODEL      default gemini-omni-1.2-flash (Gemini API, 3-15 s clips).
                     Any id starting with "veo" (e.g. veo-3.1-generate-preview) uses Veo instead,
                     which needs a key/project with Veo access (4/6/8 s clips).
     CLIP_RESOLUTION default 720p (360p draft, 720p, 1080p, 4k)
     CLIP_TASK       default reference_to_video: the keyframe + character sheets are references, so the
                     model animates a real shot (characters act, camera moves) instead of wobbling a
                     still. image_to_video = lock the keyframe as frame 1 (less motion).
"""
from __future__ import annotations

import argparse
import base64
import json
import math
import os
import re
import time
from pathlib import Path

from common import (fixed_seconds, CLIP_USD, FORMATS, FULL_FRAME, NO_TEXT, die, load_story, parse_list, pick_ids, scene_animated, scene_shots, shot_animated, speak_seconds,
                    stop_on_daily_limit, story_dir, story_formats, story_langs, story_tier, style_text)

CLIP_MODEL = os.environ.get("CLIP_MODEL") or os.environ.get("VEO_MODEL") or "gemini-omni-1.2-flash"
CLIP_RESOLUTION = os.environ.get("CLIP_RESOLUTION") or os.environ.get("VEO_RESOLUTION") or "720p"
CLIP_TASK = os.environ.get("CLIP_TASK") or "reference_to_video"
USE_VEO = CLIP_MODEL.startswith("veo")
VEO_DURATIONS = (4, 6, 8)
NEGATIVE = ("text, subtitles, captions, watermark, logo, distorted faces, extra limbs, extra fingers, "
            "morphing or melting characters, changing character design, flicker, low quality, scene cut")


def scene_seconds(d: Path, s: dict, sc: dict) -> float:
    """Longest narration across languages (+ breathing room); estimate from word count if voice is missing."""
    durs = []
    for lang in story_langs(s):
        p = d / "audio" / lang / f"{sc['id']}.json"
        if p.exists():
            m = json.loads(p.read_text(encoding="utf-8"))
            durs.append(m.get("speechEnd", m["duration"]))
    if durs:
        return max(durs) + 0.8
    return speak_seconds(sc.get("narration", {}), story_langs(s)) + 0.8


def clip_seconds(shot_sec: float) -> int:
    # +1.5 s headroom: the renderer cuts shots on word boundaries, so a shot can run a bit longer than
    # the even split; a clip must never be shorter than its shot (no slow-motion, no frozen frames)
    if USE_VEO:
        return next((v for v in VEO_DURATIONS if v >= shot_sec + 1.5), VEO_DURATIONS[-1])
    return max(4, min(15, math.ceil(shot_sec + 1.5)))


def is_photoreal(style: str) -> bool:
    """True for photorealistic styles, False for "never photorealistic" / "not photorealistic"."""
    return re.search(r"(?<!never )(?<!not )photorealistic", style.lower()) is not None


def motion_prompt(style: str, shot: dict, cinematic: bool, fmt: str, chars: list[dict]) -> str:
    action = shot["motion"] or shot["visual"]
    if cinematic:
        kind = ("Real live-action film footage of real people, not animation" if is_photoreal(style)
                else "Fully hand-animated feature-film shot, not a moving still")
        p = (f"{style}. {kind}: the characters really act - "
             f"bodies, limbs, heads, eyes and expressions move with weight, anticipation and follow-through, at "
             f"a natural speed. Scene: {shot['visual']}. Action and camera: {action}. The camera moves with "
             f"purpose (dolly, pan, tilt or tracking) and reveals depth and parallax. Keep every character's "
             f"design, colours and proportions on-model. One continuous shot, no cuts. {FULL_FRAME[fmt]} {NO_TEXT}")
    else:
        p = (f"{style}. Animate this exact image with subtle, smooth, continuous motion: "
             f"{action}. Keep characters, colours and composition identical. "
             f"Slow gentle camera. {NO_TEXT}")
    if USE_VEO:
        return p
    # Omni has no negative_prompt field and adds cuts/dialogue unless told not to
    if CLIP_TASK == "reference_to_video":
        refs = "Reference image 1 is the keyframe: match its setting, lighting, colours and framing."
        refs += "".join(f" Reference image {i + 2} is the character {c['id']} ({c['description']})."
                         for i, c in enumerate(chars))
        p = refs + " Make one single unbroken continuous shot with no scene cuts: " + p
    else:
        p = ("Use the provided image as the exact first frame. In a single unbroken continuous shot with no "
             "scene cuts: " + p)
    if "sings" in action:  # song videos: the singer's mouth should move
        return p + " Only the singer's mouth moves, softly and naturally as if singing. No voiceover, no music, no on-screen text."
    if '"' in action:  # drama: a quoted line is spoken on camera (the voice is dubbed over it later)
        return p + (" Only the named speaker's mouth moves, forming exactly the quoted words with natural lip movement; "
                    "everyone else keeps their mouth closed. No other dialogue, no voiceover, no music, no on-screen text.")
    return p + " No dialogue, no speaking mouths, no voiceover, no music, no on-screen text."


def omni_request(client, prompt: str, imgs: list[Path], aspect: str, seconds: int, task: str) -> bytes:
    it = client.interactions.create(
        model=CLIP_MODEL,
        input=[
            *({"type": "image", "data": base64.b64encode(p.read_bytes()).decode(), "mime_type": "image/png"}
              for p in imgs),
            {"type": "text", "text": prompt},
        ],
        response_format={"type": "video", "aspect_ratio": aspect, "duration": f"{seconds}s",
                         "resolution": CLIP_RESOLUTION, "delivery": "uri"},
        generation_config={"video_config": {"task": task}},
        timeout=900,
    )
    v = it.output_video
    if v is None:
        raise RuntimeError(f"no video returned (status={getattr(it, 'status', '?')})")
    if getattr(v, "uri", None):
        return client.files.download(file=v.uri)
    return base64.b64decode(v.data) if isinstance(v.data, str) else v.data


def request(client, types, prompt: str, img: Path, aspect: str, seconds: int, full: bool):
    cfg = {"aspect_ratio": aspect, "negative_prompt": NEGATIVE}
    if full:
        cfg["duration_seconds"] = seconds
        if CLIP_RESOLUTION:
            cfg["resolution"] = CLIP_RESOLUTION
    op = client.models.generate_videos(
        model=CLIP_MODEL,
        prompt=prompt,
        image=types.Image(image_bytes=img.read_bytes(), mime_type="image/png"),
        config=types.GenerateVideosConfig(**cfg),
    )
    while not op.done:
        time.sleep(10)
        op = client.operations.get(op)
    return op


def clip_jobs(d: Path, s: dict, fmts: list[str], only: set | None = None, force: bool = False) -> list[tuple]:
    """(format, shot, seconds) for every clip still to make; force=True lists every clip of the story."""
    jobs = []
    for fmt in fmts:
        for sc in s["scenes"]:
            if not scene_animated(s, sc):
                continue
            shots = scene_shots(sc)
            n_shots = len(shots)
            sec = clip_seconds(scene_seconds(d, s, sc) / n_shots)
            slot = fixed_seconds(sc)
            if slot and n_shots == 1 and slot >= scene_seconds(d, s, sc) - 0.8 and not USE_VEO:
                sec = max(4, min(15, math.ceil(sc.get("clipSeconds") or slot)))  # fixed slot has no cuts to move: no headroom needed
            elif sc.get("clipSeconds") and n_shots == 1 and not USE_VEO:
                sec = max(4, min(15, math.ceil(sc["clipSeconds"])))
            shots = [sh for sh in shots if shot_animated(s, sc, sh)]
            if sc.get("lines"):  # spoken on camera: one clip per language so the lips fit each voice
                names = {"en": "English", "hi": "Hindi", "te": "Telugu", "ta": "Tamil"}
                shots = [{**sh, "image": sh["id"], "id": f"{sh['id']}_{l}",
                          "motion": sh["motion"].replace("{language}", names[l]).replace("{line}", sc["lines"][l])
                          .replace("{end}", str((sc.get("lineEnd") or {}).get(l, "")))}
                         for sh in shots for l in story_langs(s) if sc["lines"].get(l)]
            for shot in shots:
                if only and sc["id"] not in only and shot["id"] not in only:
                    continue
                if (d / "clips" / fmt / f"{shot['id']}.mp4").exists() and not force:
                    continue
                jobs.append((fmt, shot, max(4, min(15, math.ceil(shot["clipSeconds"]))) if shot.get("clipSeconds") else sec))  # one shot may need more than its share
    return jobs


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--format", default=None)
    ap.add_argument("--only", default=None, help="scene or shot ids")
    ap.add_argument("--chapter", default=None, help="only these chapters")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="list clips and total seconds without calling Veo")
    a = ap.parse_args()

    d = story_dir(a.story)
    s = load_story(d)
    fmts = parse_list(a.format, list(FORMATS), story_formats(s))
    only = pick_ids(s, a.only, a.chapter)
    cinematic = story_tier(s) in ("cinematic", "mixed")  # full acting, not subtle motion
    style = style_text(s)

    jobs = clip_jobs(d, s, fmts, only, a.force)
    if not jobs:
        print("Nothing to animate (all clips exist, or no scenes selected)")
        return
    total = sum(j[2] for j in jobs)
    usd = "" if USE_VEO or CLIP_RESOLUTION not in CLIP_USD else f", about ${total * CLIP_USD[CLIP_RESOLUTION]:.2f}"
    print(f"{len(jobs)} clips, {total}s of video with {CLIP_MODEL} at {CLIP_RESOLUTION}{usd}")
    if a.dry_run:
        for fmt, shot, sec in jobs:
            print(f"  {shot['id']} {fmt}: {sec}s")
        return

    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
        die("GEMINI_API_KEY is required for video clips (put it in .env)")
    from google import genai
    from google.genai import types

    stop_on_daily_limit()
    client = genai.Client() if USE_VEO else genai.Client(http_options={"api_version": "v1beta"})
    chars = {c["id"]: c for c in s.get("characters", [])}
    for fmt, shot, sec in jobs:
        img = d / "images" / fmt / f"{shot.get('image', shot['id'])}.png"
        out = d / "clips" / fmt / f"{shot['id']}.mp4"
        if not img.exists():
            print(f"  skip {shot['id']} {fmt}: run gen_images.py first")
            continue
        sh_chars = [chars[c] for c in shot["characters"]
                    if c in chars and Path(chars[c]["sheet"]).exists()][:3]
        task = CLIP_TASK if cinematic else "image_to_video"
        imgs = [img] + ([Path(c["sheet"]) for c in sh_chars] if task == "reference_to_video" else [])
        print(f"  {shot['id']} {fmt}: {sec}s ({task}) ...", flush=True)
        if not USE_VEO:
            data = None
            for wait in (60, 120, 240, 0):
                try:
                    prompt = motion_prompt(style, shot, cinematic, fmt, sh_chars if task == "reference_to_video" else [])
                    data = omni_request(client, prompt, imgs, FORMATS[fmt]["aspect"], sec, task)
                    break
                except Exception as e:
                    msg = str(e)
                    if task == "reference_to_video" and ("INVALID_ARGUMENT" in msg or "400" in msg):
                        print(f"  reference_to_video rejected ({msg[:200]}) - using image_to_video", flush=True)
                        task, imgs = "image_to_video", [img]
                        continue
                    if "NOT_FOUND" in msg or "404" in msg:
                        die(f"{CLIP_MODEL} is not available for this API key ({msg[:300]})")
                    if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                        if wait:
                            print(f"  rate limited, retrying in {wait}s ({msg[:200]})", flush=True)
                            time.sleep(wait)
                            continue
                        die(f"Quota exhausted - re-run later; finished clips are kept ({msg[:400]})")
                    if "402" in msg or "credits are depleted" in msg:
                        die("Gemini prepaid credits are used up - add funds at https://aistudio.google.com/projects, "
                            "then re-run (finished clips are kept)")
                    if "FAILED_PRECONDITION" in msg:
                        die(f"Video generation needs billing enabled on this API key's project ({msg[:300]})")
                    print(f"  {shot['id']} {fmt}: failed ({msg[:300]}) - renderer will use the still image")
                    break
            if data is None:
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
            print(f"  saved {out}", flush=True)
            continue
        prompt = motion_prompt(style, shot, cinematic, fmt, [])
        try:
            op = request(client, types, prompt, img, FORMATS[fmt]["aspect"], sec, full=True)
        except Exception as e:
            msg = str(e)
            if "FAILED_PRECONDITION" in msg or "billing" in msg.lower():
                die("Veo needs billing enabled on the Google project for this API key")
            if "INVALID_ARGUMENT" not in msg and "400" not in msg:
                print(f"  {shot['id']} {fmt}: failed ({msg[:200]}) - renderer will use the still image")
                continue
            print(f"  {shot['id']} {fmt}: {msg[:160]} - retrying with default duration/resolution")
            try:
                op = request(client, types, prompt, img, FORMATS[fmt]["aspect"], sec, full=False)
            except Exception as e2:
                print(f"  {shot['id']} {fmt}: failed ({str(e2)[:200]}) - renderer will use the still image")
                continue
        videos = op.response.generated_videos if op.response else None
        if op.error or not videos:
            reasons = getattr(op.response, "rai_media_filtered_reasons", None) if op.response else None
            print(f"  {shot['id']} {fmt}: failed ({op.error or reasons}) - renderer will use the still image")
            continue
        client.files.download(file=videos[0].video)
        out.parent.mkdir(parents=True, exist_ok=True)
        videos[0].video.save(str(out))
        print(f"  saved {out}")
    print("Done")


if __name__ == "__main__":
    main()

