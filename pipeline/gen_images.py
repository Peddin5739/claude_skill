"""Generate character sheets and scene images.

python pipeline/gen_images.py stories/<slug> [--provider auto|gemini|openai|placeholder]
       [--format portrait,landscape] [--only s01,s03_2] [--characters-only] [--force]

One image per shot: images/<format>/<shot id>.png (shot id = scene id, or <scene>_<n> for multi-shot scenes).

Env: GEMINI_API_KEY (or GOOGLE_API_KEY), OPENAI_API_KEY,
     GEMINI_IMAGE_MODEL (default gemini-3.1-flash-image-preview), GEMINI_IMAGE_SIZE (default 2K),
     OPENAI_IMAGE_MODEL (default gpt-image-1), OPENAI_IMAGE_QUALITY (default medium)
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import os
import textwrap
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from common import (FORMATS, FULL_FRAME, NO_TEXT, die, load_story, parse_list, scene_animated, scene_shots, story_dir, story_formats,
                    story_tier, style_text)

GEMINI_MODEL = os.environ.get("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image-preview")
MIXED_MODEL = "gemini-nano-banana-2.1"  # tier "mixed": $0.05 per 2K image instead of $0.10
IMAGE_USD = {MIXED_MODEL: 0.05, "gemini-3.1-flash-image-preview": 0.10}  # per 2K image, Dec 2026
GEMINI_SIZE = os.environ.get("GEMINI_IMAGE_SIZE", "2K").upper()
OPENAI_MODEL = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-1")
OPENAI_QUALITY = os.environ.get("OPENAI_IMAGE_QUALITY", "medium")


def image_model(s: dict) -> str:
    return MIXED_MODEL if story_tier(s) == "mixed" and not os.environ.get("GEMINI_IMAGE_MODEL") else GEMINI_MODEL


class FatalError(Exception):
    """Errors that retrying will not fix (billing, auth, safety)."""


# ---------------------------------------------------------------- providers
def gemini_image(prompt: str, refs: list[Path], aspect: str) -> bytes:
    from google import genai
    from google.genai import types

    client = genai.Client()
    contents: list = [prompt] + [
        types.Part.from_bytes(data=r.read_bytes(), mime_type="image/png") for r in refs
    ]
    image_cfg = {"aspect_ratio": aspect}
    if "2.5" not in GEMINI_MODEL:
        image_cfg["image_size"] = GEMINI_SIZE
    cfg = types.GenerateContentConfig(
        response_modalities=["IMAGE"], image_config=types.ImageConfig(**image_cfg)
    )
    resp = client.models.generate_content(model=GEMINI_MODEL, contents=contents, config=cfg)
    cand = (resp.candidates or [None])[0]
    if cand is None:
        raise FatalError(f"Gemini returned no candidates (prompt feedback: {resp.prompt_feedback})")
    for part in (cand.content.parts if cand.content else []) or []:
        if part.inline_data and part.inline_data.data:
            return part.inline_data.data
    raise FatalError(f"Gemini returned no image (finish_reason={cand.finish_reason}) - rephrase the visual")


def openai_image(prompt: str, refs: list[Path], fmt: str | None) -> bytes:
    from openai import OpenAI

    client = OpenAI()
    size = FORMATS[fmt]["openai_size"] if fmt else "1024x1024"
    if refs:
        files = [open(r, "rb") for r in refs]
        try:
            r = client.images.edit(model=OPENAI_MODEL, image=files, prompt=prompt, size=size,
                                   quality=OPENAI_QUALITY)
        finally:
            for f in files:
                f.close()
    else:
        r = client.images.generate(model=OPENAI_MODEL, prompt=prompt, size=size, quality=OPENAI_QUALITY)
    return base64.b64decode(r.data[0].b64_json)


def placeholder_image(label: str, text: str, fmt: str | None) -> bytes:
    w, h = (FORMATS[fmt]["width"], FORMATS[fmt]["height"]) if fmt else (1024, 1024)
    hsh = hashlib.md5(label.encode()).digest()
    c1, c2 = (hsh[0], hsh[1] // 2, hsh[2]), (hsh[3] // 3, hsh[4], 255 - hsh[5] // 2)
    mask = Image.linear_gradient("L").resize((w, h))
    img = Image.composite(Image.new("RGB", (w, h), c2), Image.new("RGB", (w, h), c1), mask)
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", w // 22)
    except OSError:
        font = ImageFont.load_default()
    for i in range(0, w, w // 12):  # grid so camera motion is visible
        d.line([(i, 0), (i, h)], fill=(200, 200, 200), width=1)
    body = label + "\n\n" + "\n".join(textwrap.wrap(text, 34)[:10])
    d.multiline_text((w * 0.08, h * 0.15), body, fill=(255, 255, 255), font=font, spacing=12)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def generate(provider: str, prompt: str, refs: list[Path], fmt: str | None, label: str) -> bytes:
    if provider == "placeholder":
        return placeholder_image(label, prompt.split("Scene: ")[-1], fmt)
    has_gemini = bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
    has_openai = bool(os.environ.get("OPENAI_API_KEY"))
    order = {"gemini": ["gemini"], "openai": ["openai"],
             "auto": [p for p, ok in (("gemini", has_gemini), ("openai", has_openai)) if ok]}[provider]
    if not order:
        die("no API key: set GEMINI_API_KEY and/or OPENAI_API_KEY (or use --provider placeholder)")
    aspect = FORMATS[fmt]["aspect"] if fmt else "1:1"
    last: Exception | None = None
    for p in order:
        for attempt in range(3):
            try:
                if p == "gemini":
                    return gemini_image(prompt, refs, aspect)
                return openai_image(prompt, refs, fmt)
            except FatalError as e:
                last = e
                break
            except Exception as e:  # network / rate limit / provider errors
                last = e
                msg = str(e)
                if "FAILED_PRECONDITION" in msg or "billing" in msg.lower():
                    print(f"  {p}: billing is not enabled for this API key")
                    break
                if any(k in msg for k in ("401", "403", "404", "invalid_api_key", "NOT_FOUND")):
                    break
                wait = 2 ** (attempt + 1)
                print(f"  {p} attempt {attempt + 1} failed: {msg[:160]} - retrying in {wait}s")
                time.sleep(wait)
        print(f"  {p} failed: {str(last)[:200]}")
    raise SystemExit(f"Image generation failed for {label}: {last}")


def save_png(data: bytes, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.open(io.BytesIO(data)).convert("RGB").save(path, "PNG")
    print(f"  saved {path}")


# ---------------------------------------------------------------- prompts
def character_prompt(style: str, desc: str) -> str:
    return (f"Character reference image of {desc}. Exactly ONE full-body figure, front three-quarter view, "
            f"neutral standing pose, centred, on a plain empty soft cream background with even studio lighting. "
            f"Rendering look only (ignore any scene, action or effects in it): {style}. "
            f"No other figures, no multiple views or panels, no close-up insets, no labels, no visual effects, "
            f"no fire, water, lightning or particles, no scenery, no props not in the description. {NO_TEXT}")


def scene_prompt(style: str, shot: dict, chars: list[dict], fmt: str, recompose: bool, cinematic: bool, like: int = 0) -> str:
    lines = [f"{style}.", f"Scene: {shot['visual']}."]
    if cinematic:
        lines.append("This is the first frame of an animated shot: cinematic keyframe, characters mid-action with "
                     "clear readable poses and faces, strong foreground/background depth, room for camera motion.")
    if chars:
        refs = "; ".join(f"reference image {i + 1} = {c['id']}: {c['description']}" for i, c in enumerate(chars))
        lines.append(f"Characters must match their reference images exactly ({refs}).")
    if like:
        nums = " and ".join(str(len(chars) + i + 1) for i in range(like))
        lines.append(f"Reference image {nums}: the same place and objects as in this new picture. Copy the location, "
                     "architecture, colours, light and objects from it, but show the new moment and framing described above.")
    if recompose:
        lines.append("The last reference image is this same scene in a vertical frame: keep identical characters, "
                     "colours, lighting and setting, recomposed as a wide 16:9 cinematic frame.")
    if fmt == "portrait":
        lines.append("Vertical 9:16 composition, main subject in the upper two-thirds, calm lower third.")
    else:
        lines.append("Wide 16:9 cinematic composition, subject slightly off-centre, calm bottom strip.")
    lines.append(FULL_FRAME[fmt])
    lines.append(NO_TEXT)
    return " ".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--provider", default="auto", choices=["auto", "gemini", "openai", "placeholder"])
    ap.add_argument("--format", default=None, help="portrait,landscape (default: story formats)")
    ap.add_argument("--only", default=None, help="comma-separated scene ids")
    ap.add_argument("--characters-only", action="store_true")
    ap.add_argument("--force", action="store_true", help="overwrite existing images")
    a = ap.parse_args()

    d = story_dir(a.story)
    s = load_story(d)
    global GEMINI_MODEL
    GEMINI_MODEL = image_model(s)
    style = style_text(s)
    fmts = parse_list(a.format, list(FORMATS), story_formats(s))
    # portrait first so landscape can be recomposed from it
    fmts.sort(key=lambda f: f != "portrait")
    chars = {c["id"]: c for c in s.get("characters", [])}

    print("Character sheets")
    for cid, c in chars.items():
        out = Path(c["sheet"])
        if out.exists() and c.get("shared") and a.force:
            print(f"  kept series sheet {out} (every episode uses it; delete the file to redraw it)")
        if out.exists() and (c.get("shared") or not a.force or (a.only and not a.characters_only)):  # --only s03 --force pays for that picture, not for every sheet again
            continue
        save_png(generate(a.provider, character_prompt(style, c["description"]), [], None, f"char {cid}"), out)
    if a.characters_only:
        return

    only = set(a.only.split(",")) if a.only else None
    for fmt in fmts:
        print(f"Shots ({fmt})")
        for sc in s["scenes"]:
            for shot in scene_shots(sc):
                if only and sc["id"] not in only and shot["id"] not in only:
                    continue
                out = d / "images" / fmt / f"{shot['id']}.png"
                if out.exists() and not a.force:
                    continue
                sh_chars = [chars[c] for c in shot["characters"] if c in chars]
                refs = [Path(c["sheet"]) for c in sh_chars]
                like = [d / "images" / fmt / f"{p}.png" for p in shot.get("like", [])]
                like = [p for p in like if p.exists() and p != out]
                refs += like
                portrait = d / "images" / "portrait" / f"{shot['id']}.png"
                recompose = fmt == "landscape" and portrait.exists()
                if recompose:
                    refs.append(portrait)
                prompt = scene_prompt(style, shot, sh_chars, fmt, recompose,
                                      story_tier(s) != "motion-comic" and scene_animated(s, sc), len(like))
                save_png(generate(a.provider, prompt, refs, fmt, f"{shot['id']} {fmt}"), out)
    print("Done")


if __name__ == "__main__":
    main()
