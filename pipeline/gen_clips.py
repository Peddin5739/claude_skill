"""Optional: animate scenes with Google Veo (image-to-video). PAID - use for 1-3 key scenes.

Only scenes with "animate": true are processed. Requires images from gen_images.py.

python pipeline/gen_clips.py stories/<slug> [--format portrait,landscape] [--only s03] [--force]

Env: GEMINI_API_KEY, VEO_MODEL (default veo-3.1-fast-generate-preview)
"""
from __future__ import annotations

import argparse
import os
import time

from common import FORMATS, NO_TEXT, die, load_story, parse_list, story_dir, story_formats, style_text

VEO_MODEL = os.environ.get("VEO_MODEL", "veo-3.1-fast-generate-preview")
NEGATIVE = "text, captions, watermark, distorted faces, extra limbs, morphing characters, fast camera shake"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--format", default=None)
    ap.add_argument("--only", default=None)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
        die("GEMINI_API_KEY is required for Veo")
    from google import genai
    from google.genai import types

    d = story_dir(a.story)
    s = load_story(d)
    fmts = parse_list(a.format, list(FORMATS), story_formats(s))
    only = set(a.only.split(",")) if a.only else None
    scenes = [sc for sc in s["scenes"] if sc.get("animate") and (not only or sc["id"] in only)]
    if not scenes:
        print('No scenes with "animate": true')
        return
    client = genai.Client()
    style = style_text(s)

    for fmt in fmts:
        for sc in scenes:
            img = d / "images" / fmt / f"{sc['id']}.png"
            out = d / "clips" / fmt / f"{sc['id']}.mp4"
            if out.exists() and not a.force:
                continue
            if not img.exists():
                print(f"  skip {sc['id']} {fmt}: run gen_images.py first")
                continue
            prompt = (f"{style}. Animate this exact image with subtle, smooth, continuous motion: "
                      f"{sc.get('motion') or sc['visual']}. Keep characters, colours and composition identical. "
                      f"Slow gentle camera. {NO_TEXT}")
            print(f"  {sc['id']} {fmt}: requesting {VEO_MODEL} ...")
            op = client.models.generate_videos(
                model=VEO_MODEL,
                prompt=prompt,
                image=types.Image(image_bytes=img.read_bytes(), mime_type="image/png"),
                config=types.GenerateVideosConfig(aspect_ratio=FORMATS[fmt]["aspect"], negative_prompt=NEGATIVE),
            )
            while not op.done:
                time.sleep(10)
                op = client.operations.get(op)
            if op.error or not op.response or not op.response.generated_videos:
                print(f"  {sc['id']} {fmt}: failed ({op.error}) - renderer will use the still image")
                continue
            video = op.response.generated_videos[0]
            client.files.download(file=video.video)
            out.parent.mkdir(parents=True, exist_ok=True)
            video.video.save(str(out))
            print(f"  saved {out}")
    print("Done")


if __name__ == "__main__":
    main()
