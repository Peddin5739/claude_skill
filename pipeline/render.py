"""Build Remotion props and render final videos (+ .srt subtitles).

python pipeline/render.py stories/<slug> [--lang en,hi] [--format portrait,landscape]
       [--no-captions] [--music music.mp3] [--preview] [--audio-only] [--props-only]
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path

from common import (ENGINE_DIR, FORMATS, LANGS, MORAL_LABELS, die, load_story, parse_list, scene_shots,
                    story_dir, story_formats, story_langs, write_json)

TRANSITION_FRAMES = {"fade": 12, "slide": 15, "wipe": 15, "flip": 18, "none": 0}
MORAL_HOLD = 1.2  # seconds the moral card stays after narration


def audio_meta(d: Path, lang: str, name: str) -> dict | None:
    p = d / "audio" / lang / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def clip_duration(p: Path) -> float:
    from mutagen.mp4 import MP4
    return MP4(p).info.length


def synced_duration(d: Path, langs: list[str], name: str) -> float:
    """Longest narration across all languages keeps every language version in sync."""
    durs = [m.get("speechEnd", m["duration"]) for l in langs if (m := audio_meta(d, l, name))]
    return max(durs) if durs else 3.0


def caption_chunks(words: list[dict], max_words: int, max_chars: int) -> list[list[dict]]:
    chunks, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or sum(len(x["text"]) + 1 for x in cur) + len(w["text"]) > max_chars):
            chunks.append(cur)
            cur = []
        cur.append(w)
        if w["text"][-1:] in ".!?,;।॥:":
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build(d: Path, s: dict, lang: str, fmt: str, captions: bool, music: str | None) -> tuple[dict, str]:
    fps = int(s.get("fps", 30))
    all_langs = story_langs(s)
    scenes, srt, start = [], [], 0
    n = len(s["scenes"])
    prev_t = 0
    for i, sc in enumerate(s["scenes"]):
        tr = sc.get("transition", "fade")
        t_out = TRANSITION_FRAMES.get(tr, 15)
        meta = audio_meta(d, lang, sc["id"])
        if not meta:
            die(f"missing audio/{lang}/{sc['id']}.json - run gen_voice.py")
        audio_start = prev_t + (4 if i == 0 else 3)
        dur = audio_start + math.ceil(synced_duration(d, all_langs, sc["id"]) * fps) + t_out + 5
        shot_list = scene_shots(sc)
        base, extra = divmod(dur, len(shot_list))
        shots = []
        for k, sh in enumerate(shot_list):
            image = f"images/{fmt}/{sh['id']}.png"
            if not (d / image).exists():
                die(f"missing {image} - run gen_images.py")
            clip = d / "clips" / fmt / f"{sh['id']}.mp4"
            shots.append({
                "id": sh["id"], "image": image,
                "clip": f"clips/{fmt}/{sh['id']}.mp4" if clip.exists() else None,
                "clipDuration": clip_duration(clip) if clip.exists() else 0,
                "durationInFrames": base + (1 if k < extra else 0),
            })
        scenes.append({
            "id": sc["id"], "shots": shots,
            "camera": sc.get("camera", "zoom-in"), "effect": sc.get("effect", "none"),
            "transition": tr, "transitionFrames": t_out,
            "captionPosition": sc.get("captionPosition", "bottom"),
            "durationInFrames": dur, "audio": f"audio/{lang}/{sc['id']}.mp3",
            "audioStartFrame": audio_start, "words": meta["words"],
        })
        a0 = (start + audio_start) / fps
        for ch in caption_chunks(meta["words"], 7, 42):
            srt.append((a0 + ch[0]["start"], a0 + ch[-1]["end"], " ".join(w["text"] for w in ch)))
        start += dur - t_out
        prev_t = t_out

    mm = audio_meta(d, lang, "moral")
    if not mm:
        die(f"missing audio/{lang}/moral.json - run gen_voice.py")
    m_start = prev_t + 6
    moral = {
        "label": MORAL_LABELS[lang], "text": s["moral"][lang], "audio": f"audio/{lang}/moral.mp3",
        "image": scenes[-1]["shots"][-1]["image"], "audioStartFrame": m_start, "words": mm["words"],
        "durationInFrames": m_start + math.ceil((synced_duration(d, all_langs, "moral") + MORAL_HOLD) * fps),
    }
    a0 = (start + m_start) / fps
    srt.append((a0, a0 + mm["duration"], f"{MORAL_LABELS[lang]}: {s['moral'][lang]}"))
    total = start + moral["durationInFrames"]

    props = {
        "format": fmt, "lang": lang, "fps": fps, "accent": s.get("accent", "#FF9933"),
        "title": s["title"][lang], "source": s.get("source", ""), "captions": captions,
        "music": music, "musicVolume": float(s.get("musicVolume", 0.12)),
        "scenes": scenes, "moral": moral, "totalFrames": total,
    }
    srt_text = "\n".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n" for i, (a, b, t) in enumerate(srt, 1))
    if n and fmt == "portrait" and total / fps > 60:
        print(f"  WARNING {lang}/{fmt}: {total / fps:.1f}s is over 60s - trim narration for Shorts:")
        for sc in scenes:
            print(f"     {sc['id']}: {sc['durationInFrames'] / fps:.1f}s")
    return props, srt_text


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--lang", default=None)
    ap.add_argument("--format", default=None)
    ap.add_argument("--no-captions", action="store_true")
    ap.add_argument("--music", default=None, help="audio file (copied into the story folder)")
    ap.add_argument("--preview", action="store_true", help="open Remotion Studio instead of rendering")
    ap.add_argument("--audio-only", action="store_true", help="render narration+music track only (.m4a)")
    ap.add_argument("--props-only", action="store_true", help="write props JSON without rendering")
    a = ap.parse_args()

    d = story_dir(a.story)
    s = load_story(d)
    langs = parse_list(a.lang, LANGS, story_langs(s))
    fmts = parse_list(a.format, list(FORMATS), story_formats(s))
    if not (ENGINE_DIR / "node_modules").exists():
        die("engine dependencies missing - run: bash setup.sh")

    music = None
    if a.music:
        src = Path(a.music).resolve()
        if not src.exists():
            die(f"music file not found: {src}")
        dst = d / f"music{src.suffix}"
        if src != dst:
            shutil.copy(src, dst)
        music = dst.name
    elif s.get("music") and (d / s["music"]).exists():
        music = s["music"]

    out_dir = d / "out"
    out_dir.mkdir(exist_ok=True)
    npx = shutil.which("npx") or die("npx not found - install Node.js 18+")
    for fmt in fmts:
        for lang in langs:
            name = f"{s['slug']}_{lang}_{fmt}"
            props, srt = build(d, s, lang, fmt, not a.no_captions, music)
            props_path = out_dir / f"{name}.props.json"
            write_json(props_path, props)
            (out_dir / f"{name}.srt").write_text(srt, encoding="utf-8")
            secs = props["totalFrames"] / props["fps"]
            print(f"{name}: {secs:.1f}s, {len(props['scenes'])} scenes")
            if a.props_only:
                continue
            common = [f"--props={props_path}", f"--public-dir={d}"]
            if a.preview:
                subprocess.run([npx, "remotion", "studio", "src/index.ts", *common], cwd=ENGINE_DIR, check=True)
                return
            target = out_dir / (f"{name}.m4a" if a.audio_only else f"{name}.mp4")
            cmd = [npx, "remotion", "render", "src/index.ts", "Story", str(target), *common]
            if a.audio_only:
                cmd.append("--codec=aac")
            subprocess.run(cmd, cwd=ENGINE_DIR, check=True)
            print(f"  -> {target}")
    print("Done")


if __name__ == "__main__":
    main()
