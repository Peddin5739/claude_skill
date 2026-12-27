"""Build Remotion props and render final videos (+ .srt subtitles).

python pipeline/render.py stories/<slug> [--lang en,hi] [--format portrait,landscape]
       [--captions] [--music music.mp3] [--preview] [--audio-only] [--multi-audio] [--props-only]
       [--allow-stills]

By default the video has NO on-screen text (no subtitles, title or moral text); --captions adds them.
Each language is rendered as its own MP4 with that language's narration.
Cinematic stories refuse to render while any shot is missing its AI motion clip (--allow-stills overrides).

--multi-audio renders one MP4 per format with every language as a switchable audio track
(out/<slug>_multi_<format>.mp4). Visuals (title/moral text) use the first language.
Subtitles go to out/srt/ so video players don't load them automatically.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path

from common import (fixed_seconds, ENGINE_DIR, FORMATS, LANGS, MORAL_LABELS, die, load_story, parse_list, scene_animated, scene_shots,
                    story_dir, story_formats, story_langs, story_tier, write_json)

ISO639 = {"en": "eng", "hi": "hin", "te": "tel", "ta": "tam"}
LANG_NAMES = {"en": "English", "hi": "Hindi", "te": "Telugu", "ta": "Tamil"}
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


def shot_lengths(total: int, n: int, words: list[dict], audio_start: int, fps: int, cut_at: list[int] | None = None) -> list[int]:
    """Split a scene into n shots, moving each cut to the nearest pause between words so the picture
    changes with the narration instead of mid-word. cut_at: number of the word (0 = first) each next picture starts on."""
    if n == 1:
        return [total]
    if cut_at and len(cut_at) == n - 1 and max(cut_at) < len(words):
        edges = [0, *(max(1, audio_start + round(words[k]["start"] * fps) - 1) for k in cut_at), total]
        return [b - a for a, b in zip(edges, edges[1:])]
    gaps = [audio_start + round((a["end"] + b["start"]) / 2 * fps) for a, b in zip(words, words[1:])]
    cuts, prev = [], 0
    for k in range(1, n):
        ideal = round(total * k / n)
        near = [g for g in gaps if prev + fps < g < total - fps * (n - k)]
        cut = min(near, key=lambda g: abs(g - ideal)) if near else ideal
        if abs(cut - ideal) > fps * 1.2:  # no pause close by: keep the even split
            cut = ideal
        cuts.append(cut)
        prev = cut
    edges = [0, *cuts, total]
    return [b - a for a, b in zip(edges, edges[1:])]


def screen_text(sc: dict, lang: str) -> dict | None:
    """Optional scene "text": {"en": "...", "style": "bold"|"note", "position": top|middle|bottom, "at": seconds,
    "x", "y": note centre in % of the picture, "rotate": note tilt in degrees, "size": 1 = normal, 2 = twice as big, "until": seconds}."""
    t = sc.get("text") or {}
    if not t.get(lang):
        return None
    style = t.get("style", "bold")
    return {"text": t[lang], "style": style, "at": float(t.get("at", 0)),
            "position": t.get("position", "top"), "x": float(t.get("x", 50)), "y": float(t.get("y", 50)), "rotate": float(t.get("rotate", 0)),
            "size": float(t.get("size", 1)), "until": float(t.get("until", 0))}


def build(d: Path, s: dict, lang: str, fmt: str, captions: bool, music: str | None,
          sync_langs: list[str] | None = None) -> tuple[dict, str]:
    """sync_langs: languages whose narration sets scene length. A single-language video uses only its
    own narration (tight sync); multi-audio uses all, so every track fits the same picture."""
    fps = int(s.get("fps", 30))
    all_langs = sync_langs or [lang]
    acted = story_tier(s) in ("cinematic", "mixed")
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
        slot = max(fixed_seconds(sc, l) for l in all_langs)
        if slot:  # fixed slot
            dur = max(dur, round(slot * fps) + t_out)
        shot_list = scene_shots(sc)
        lengths = shot_lengths(dur, len(shot_list), meta["words"], audio_start, fps, (sc.get("cutAt") or {}).get(lang))
        shots = []
        for k, sh in enumerate(shot_list):
            image = f"images/{fmt}/{sh['id']}.png"
            if not (d / image).exists():
                die(f"missing {image} - run gen_images.py")
            clip = d / "clips" / fmt / f"{sh['id']}_{lang}.mp4"  # lips made for this language ("lines")
            if not clip.exists():
                clip = d / "clips" / fmt / f"{sh['id']}.mp4"
            skip = sh.get("clipFrom") or sc.get("clipFrom", 0)  # start the clip later (skips a slow beginning): seconds, or one per language
            skip = float(skip.get(lang, 0) if isinstance(skip, dict) else skip) if clip.exists() else 0.0
            shots.append({
                "id": sh["id"], "image": image,
                "clip": f"clips/{fmt}/{clip.name}" if clip.exists() else None,
                "clipDuration": clip_duration(clip) - skip if clip.exists() else 0, "clipFrom": skip,
                "durationInFrames": lengths[k],
            })
        scenes.append({
            "id": sc["id"], "shots": shots,
            # particle overlays (water/dust/fire...) only dress up stills; never on real animation
            "camera": sc.get("camera", "zoom-in"), "effect": "none" if acted and scene_animated(s, sc) else sc.get("effect", "none"),
            "transition": tr, "transitionFrames": t_out,
            "captionPosition": sc.get("captionPosition", "bottom"),
            "durationInFrames": dur, "audio": f"audio/{lang}/{sc['id']}.mp3",
            "audioStartFrame": audio_start, "words": meta["words"], "screenText": screen_text(sc, lang),
        })
        a0 = (start + audio_start) / fps
        for ch in caption_chunks(meta["words"], 7, 42):
            srt.append((a0 + ch[0]["start"], a0 + ch[-1]["end"], " ".join(w["text"] for w in ch)))
        start += dur - t_out
        prev_t = t_out

    has_moral = bool((s.get("moral") or {}).get(lang))  # songs have no closing line
    mm = audio_meta(d, lang, "moral") if has_moral else {"words": [], "duration": 0}
    if not mm:
        die(f"missing audio/{lang}/moral.json - run gen_voice.py")
    m_start = prev_t + 6
    moral = {
        "label": MORAL_LABELS[lang], "text": s["moral"][lang] if has_moral else "", "audio": f"audio/{lang}/moral.mp3",
        "image": None if s.get("endCard") == "black" else scenes[-1]["shots"][-1]["image"],
        "audioStartFrame": m_start, "words": mm["words"],
        "durationInFrames": m_start + math.ceil((synced_duration(d, all_langs, "moral") + MORAL_HOLD) * fps) if has_moral else 0,
    }
    a0 = (start + m_start) / fps
    if has_moral:
        srt.append((a0, a0 + mm["duration"], f"{MORAL_LABELS[lang]}: {s['moral'][lang]}"))
    total = start + moral["durationInFrames"]

    props = {
        "format": fmt, "lang": lang, "fps": fps, "accent": s.get("accent", "#FF9933"),
        "title": s["title"][lang], "source": s.get("source", ""), "captions": captions,
        "music": music, "musicVolume": float(s.get("musicVolume", 0.12)),
        "scenes": scenes, "moral": moral, "totalFrames": total,
    }
    black = s.get("blackAt")  # smash-cut to black: seconds, or one time per language {"te": 160.2, "hi": 158}
    black = black.get(lang) if isinstance(black, dict) else black
    if black:
        props["blackFrom"] = round(float(black) * fps)
    if s.get("look"):
        props["look"] = s["look"]
    srt_text = "\n".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n" for i, (a, b, t) in enumerate(srt, 1))
    if n and fmt == "portrait" and total / fps > 60:
        print(f"  WARNING {lang}/{fmt}: {total / fps:.1f}s is over 60s - trim narration for Shorts:")
        for sc in scenes:
            print(f"     {sc['id']}: {sc['durationInFrames'] / fps:.1f}s")
    return props, srt_text


def multi_audio(npx: str, d: Path, s: dict, out_dir: Path, build_dir: Path, langs: list[str], fmt: str,
                captions: bool, music: str | None) -> None:
    """Render the video once, every language's audio separately, then mux them as audio tracks."""
    tracks = []
    for i, lang in enumerate(langs):
        name = f"{s['slug']}_{lang}_{fmt}"
        props, srt = build(d, s, lang, fmt, captions and i == 0, music, langs)
        props_path = build_dir / f"{name}.props.json"
        write_json(props_path, props)
        (build_dir / "srt" / f"{name}.srt").write_text(srt, encoding="utf-8")
        target = (out_dir / f"{name}.mp4") if i == 0 else (build_dir / f"{name}.m4a")
        cmd = [npx, "remotion", "render", "src/index.ts", "Story", str(target),
               f"--props={props_path}", f"--public-dir={d}"]
        if i:
            cmd.append("--codec=aac")
        print(f"{name}: {props['totalFrames'] / props['fps']:.1f}s ({'video' if i == 0 else 'audio'})")
        subprocess.run(cmd, cwd=ENGINE_DIR, check=True)
        tracks.append(target)

    out = out_dir / f"{s['slug']}_multi_{fmt}.mp4"
    cmd = [npx, "remotion", "ffmpeg", "-y", "-v", "error"]
    for t in tracks:
        cmd += ["-i", str(t)]
    cmd += ["-map", "0:v"] + [x for k in range(len(tracks)) for x in ("-map", f"{k}:a")] + ["-c", "copy"]
    for k, lang in enumerate(langs):
        cmd += [f"-metadata:s:a:{k}", f"language={ISO639[lang]}",
                f"-metadata:s:a:{k}", f"title={LANG_NAMES[lang]}",
                f"-disposition:a:{k}", "default" if k == 0 else "0"]
    cmd += ["-movflags", "+faststart", str(out)]
    subprocess.run(cmd, cwd=ENGINE_DIR, check=True)
    print(f"  -> {out} (audio tracks: {', '.join(LANG_NAMES[l] for l in langs)})")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--lang", default=None)
    ap.add_argument("--format", default=None)
    ap.add_argument("--captions", action="store_true", help="burn in subtitles, title and moral text")
    ap.add_argument("--no-captions", action="store_true", help=argparse.SUPPRESS)  # default; kept for old commands
    ap.add_argument("--allow-stills", action="store_true", help="render cinematic stories with missing clips")
    ap.add_argument("--music", default=None, help="audio file (copied into the story folder)")
    ap.add_argument("--preview", action="store_true", help="open Remotion Studio instead of rendering")
    ap.add_argument("--audio-only", action="store_true", help="render narration+music track only (.m4a)")
    ap.add_argument("--multi-audio", action="store_true",
                    help="one MP4 per format with all languages as switchable audio tracks")
    ap.add_argument("--props-only", action="store_true", help="write props JSON without rendering")
    a = ap.parse_args()

    d = story_dir(a.story)
    s = load_story(d)
    langs = parse_list(a.lang, LANGS, story_langs(s))
    fmts = parse_list(a.format, list(FORMATS), story_formats(s))
    if not (ENGINE_DIR / "node_modules").exists():
        die("engine dependencies missing - run: bash setup.sh")
    captions = a.captions
    if story_tier(s) in ("cinematic", "mixed") and not (a.allow_stills or a.props_only or a.preview or a.audio_only):
        missing = [f"{fmt}/{sh['id']}" for fmt in fmts for sc in s["scenes"] if scene_animated(s, sc)
                   for sh in scene_shots(sc)
                   for name in ([f"{sh['id']}_{l}" for l in langs] if sc.get("lines") else [sh["id"]])
                   if not (d / "clips" / fmt / f"{name}.mp4").exists()]
        if missing:
            die(f"{len(missing)} shot(s) have no AI motion clip yet ({', '.join(missing[:6])}"
                f"{' ...' if len(missing) > 6 else ''}). Run gen_clips.py first, or pass --allow-stills.")

    music = None
    if a.music:
        src = Path(a.music).resolve()
        if not src.exists():
            die(f"music file not found: {src}")
        if src.is_relative_to(d.resolve()):  # already in the story folder: no shared copy, so languages can render in parallel
            music = src.relative_to(d.resolve()).as_posix()
        else:
            music = f"music{src.suffix}"
            shutil.copy(src, d / music)
    elif s.get("music") and (d / s["music"]).exists():
        music = s["music"]

    out_dir = d / "out"  # finished videos only
    build_dir = d / "build"  # props JSON, subtitles (.srt), intermediate audio
    (build_dir / "srt").mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(exist_ok=True)
    npx = shutil.which("npx") or die("npx not found - install Node.js 18+")
    if a.multi_audio:
        for fmt in fmts:
            multi_audio(npx, d, s, out_dir, build_dir, langs, fmt, captions, music)
        print("Done")
        return
    for fmt in fmts:
        for lang in langs:
            name = f"{s['slug']}_{lang}_{fmt}"
            props, srt = build(d, s, lang, fmt, captions, music)
            props_path = build_dir / f"{name}.props.json"
            write_json(props_path, props)
            (build_dir / "srt" / f"{name}.srt").write_text(srt, encoding="utf-8")
            secs = props["totalFrames"] / props["fps"]
            print(f"{name}: {secs:.1f}s, {len(props['scenes'])} scenes")
            if a.props_only:
                continue
            common = [f"--props={props_path}", f"--public-dir={d}"]
            if a.preview:
                subprocess.run([npx, "remotion", "studio", "src/index.ts", *common], cwd=ENGINE_DIR, check=True)
                return
            target = (build_dir / f"{name}.m4a") if a.audio_only else (out_dir / f"{name}.mp4")
            cmd = [npx, "remotion", "render", "src/index.ts", "Story", str(target), *common]
            if a.audio_only:
                cmd.append("--codec=aac")
            subprocess.run(cmd, cwd=ENGINE_DIR, check=True)
            print(f"  -> {target}")
    print("Done")


if __name__ == "__main__":
    main()
