"""Build Remotion props and render final videos (+ .srt subtitles).

python pipeline/render.py stories/<slug> [--lang en,hi] [--format portrait,landscape]
       [--captions] [--music music.mp3] [--preview] [--audio-only] [--multi-audio] [--props-only]
       [--allow-stills] [--chapter c1] [--jobs 2]

By default the video has NO on-screen text (no subtitles, title or moral text); --captions adds them.
Each language is rendered as its own MP4 with that language's narration.
Cinematic stories refuse to render while any shot is missing its AI motion clip (--allow-stills overrides).

--multi-audio renders one MP4 per format with every language as a switchable audio track
(out/<slug>_multi_<format>.mp4). Visuals (title/moral text) use the first language.
Subtitles go to build/srt/ so video players don't load them automatically.

A story with "chapters" is rendered chapter by chapter (build/chapters/) and joined without a second encode. Only chapters
that changed are rendered again, so a small repair in a 20 minute video takes minutes. --chapter c1 renders that part only,
to out/<slug>_<lang>_<format>_c1.mp4 (the sample to show first).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

import titles
from common import (fixed_seconds, ENGINE_DIR, FORMATS, LANGS, MORAL_LABELS, die, load_story, parse_list, scene_animated, scene_shots,
                    shot_animated, story_chapters, story_dir, story_formats, story_langs, story_tier, write_json)

ISO639 = {"en": "eng", "hi": "hin", "te": "tel", "ta": "tam"}
LANG_NAMES = {"en": "English", "hi": "Hindi", "te": "Telugu", "ta": "Tamil"}
TRANSITION_FRAMES = {"fade": 12, "slide": 15, "wipe": 15, "flip": 18, "none": 0}
MORAL_HOLD = 1.2  # seconds the moral card stays after narration
CHAPTER_FADE = 0.4  # seconds of fade to and from black between two chapters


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


def view_of(shot: dict) -> dict | None:
    """"view": {"x": 62, "y": 35, "zoom": 1.6} = the part of the picture that fills the frame (centre in %)."""
    v = shot.get("view")
    return {"x": float(v.get("x", 50)), "y": float(v.get("y", 50)), "zoom": float(v.get("zoom", 1.5))} if v else None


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
    titles.choose(s)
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
        if i == n - 1 and s.get("endPad") and not (s.get("moral") or {}).get(lang):  # the last word is never cut off
            dur = max(dur, audio_start + math.ceil((synced_duration(d, all_langs, sc["id"]) + float(s["endPad"])) * fps))
        shot_list = scene_shots(sc)
        lengths = shot_lengths(dur, len(shot_list), meta["words"], audio_start, fps, (sc.get("cutAt") or {}).get(lang))
        shots = []
        for k, sh in enumerate(shot_list):
            image = f"images/{fmt}/{sh['image']}.png"
            if not (d / image).exists():
                die(f"missing {image} - run gen_images.py")
            depth = d / "depth" / fmt / f"{sh['image']}.png"
            clip = d / "clips" / fmt / f"{sh['id']}_{lang}.mp4"  # lips made for this language ("lines")
            if not clip.exists():
                clip = d / "clips" / fmt / f"{sh['id']}.mp4"
            if not clip.exists() and depth.exists():
                with Image.open(depth) as m:
                    focus = float(m.info.get("focus", 0.4))
            else:
                depth = None
            skip = sh.get("clipFrom") or sc.get("clipFrom", 0)  # start the clip later (skips a slow beginning): seconds, or one per language
            skip = float(skip.get(lang, 0) if isinstance(skip, dict) else skip) if clip.exists() else 0.0
            shots.append({
                "id": sh["id"], "image": image,
                "clip": f"clips/{fmt}/{clip.name}" if clip.exists() else None,
                "clipDuration": clip_duration(clip) - skip if clip.exists() else 0, "clipFrom": skip,
                "durationInFrames": lengths[k], "view": view_of(sh), "camera": sh.get("camera"),
                **({"depth": f"depth/{fmt}/{depth.name}", "focus": focus} if depth else {}),
            })
        scenes.append({
            "id": sc["id"], "shots": shots,
            # particle overlays (water/dust/fire...) only dress up stills; never on real animation
            "camera": sc.get("camera", "zoom-in"), "effect": "none" if acted and scene_animated(s, sc) else sc.get("effect", "none"),
            "transition": tr, "transitionFrames": t_out,
            "captionPosition": sc.get("captionPosition", "bottom"),
            "durationInFrames": dur, "audio": f"audio/{lang}/{sc['id']}.mp3",
            "audioStartFrame": audio_start, "words": meta["words"], "screenText": screen_text(sc, lang) and {**screen_text(sc, lang), "image": titles.draw(d, sc, lang, fmt) if s.get("titleStyle") == "gold" else None},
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
    if s.get("endFade"):  # seconds of fade to black and to silence at the very end
        props["fadeOut"] = round(float(s["endFade"]) * fps)
    if s.get("look"):
        props["look"] = s["look"]
    srt_text = "\n".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n" for i, (a, b, t) in enumerate(srt, 1))
    if n and fmt == "portrait" and total / fps > 60:
        print(f"  WARNING {lang}/{fmt}: {total / fps:.1f}s is over 60s - trim narration for Shorts:")
        for sc in scenes:
            print(f"     {sc['id']}: {sc['durationInFrames'] / fps:.1f}s")
    return props, srt_text


def spans_of(props: dict, start: float = 0.0) -> list[tuple[float, float, dict]]:
    """(start, end, scene) in seconds for every scene of one set of props."""
    t, out = start, []
    for sc in props["scenes"]:
        out.append((t, t + sc["durationInFrames"] / props["fps"], sc))
        t += (sc["durationInFrames"] - sc["transitionFrames"]) / props["fps"]
    return out


def track_seconds(p: Path) -> float:
    if p.suffix == ".wav":
        with wave.open(str(p)) as w:
            return w.getnframes() / w.getframerate()
    from mutagen import File
    m = File(p)
    return m.info.length if m else 0.0


def chapter_made(d: Path, s: dict, chapter: dict, lang: str, fmt: str, music: str | None, last: bool) -> bool:
    """True when a chapter has its voices and pictures, so its length is known."""
    names = [sc["id"] for sc in chapter["scenes"]] + (["moral"] if last and (s.get("moral") or {}).get(lang) else [])
    return (all((d / "audio" / lang / f"{n}.json").exists() for n in names) and (not music or (d / music).exists())
            and all((d / "images" / fmt / f"{sh['image']}.png").exists() for sc in chapter["scenes"] for sh in scene_shots(sc)))


def build_chapters(d: Path, s: dict, lang: str, fmt: str, captions: bool, music: str | None,
                   only: set[str] | None = None) -> list[dict]:
    """One set of props per chapter: [{"id", "start", "props", "srt"}]. A chapter's own "music" plays under that chapter;
    a story track as long as the video runs on through all of them, a shorter one starts again in every chapter.
    only: these chapters; the others may not exist yet (a sample is made before the rest is paid)."""
    fps = int(s.get("fps", 30))
    chapters, out, frames = story_chapters(s), [], 0
    for i, c in enumerate(chapters):
        last = i == len(chapters) - 1
        own = c.get("music")
        own = own.replace("{lang}", lang) if own else None
        if only and c["id"] not in only and not chapter_made(d, s, c, lang, fmt, own, last):
            continue
        if own and not (d / own).exists():
            die(f"chapter {c['id']}: missing music file {own}")
        part = {**s, "scenes": c["scenes"], "moral": s.get("moral") if last else {}, "blackAt": None}
        if own and "musicVolume" in c:
            part["musicVolume"] = c["musicVolume"]
        props, srt = build(d, part, lang, fmt, captions, own or music)
        props["laterChapter"] = i > 0
        props["fadeIn"], props["fadeOut"] = (round(CHAPTER_FADE * fps) if x else 0 for x in (i > 0, not last))
        if last and s.get("endFade"):
            props["fadeOut"] = round(float(s["endFade"]) * fps)
        if not last and props.pop("look", None):
            props["look"] = s["look"]
            props["scenes"][-1]["transitionFrames"] = 0
        out.append({"id": c["id"], "start": frames / fps, "props": props, "srt": srt, "own": bool(own)})
        frames += props["totalFrames"]
    out = [c for c in out if not only or c["id"] in only]
    total = frames / fps
    long_track = music and track_seconds(d / music) >= total * 0.9
    for c in out:
        if long_track and not c["own"]:
            c["props"]["musicFrom"] = round(c["start"], 3)
    black = s.get("blackAt")
    black = black.get(lang) if isinstance(black, dict) else black
    if black:
        for c in out:
            at = round((float(black) - c["start"]) * fps)
            if at < c["props"]["totalFrames"]:
                c["props"]["blackFrom"] = max(1, at)
    return out


def timeline(d: Path, s: dict, lang: str, fmt: str, only: set[str] | None = None) -> list[tuple[float, float, dict]]:
    """(start, end, scene) of every scene in the finished video, with or without chapters. only: in the file of these chapters."""
    if s.get("chapters"):
        parts = build_chapters(d, s, lang, fmt, False, None, only)
        out, now = [], 0.0
        for c in parts:
            out += spans_of(c["props"], now)
            now += c["props"]["totalFrames"] / c["props"]["fps"]
        return out
    return spans_of(build(d, s, lang, fmt, False, None)[0])


def shift_srt(texts: list[tuple[float, str]]) -> str:
    """Subtitles of several chapters as one file."""
    import re

    def later(m, by):
        h, mi, sec, ms = map(int, m.groups())
        return srt_time(h * 3600 + mi * 60 + sec + ms / 1000 + by)
    out, n = [], 0
    for by, text in texts:
        for block in filter(None, text.split("\n\n")):
            _, times, *lines = block.strip().split("\n")
            n += 1
            out.append("\n".join([str(n), re.sub(r"(\d+):(\d+):(\d+),(\d+)", lambda m: later(m, by), times), *lines]) + "\n")
    return "\n".join(out)


def fingerprint(d: Path, props: dict) -> str:
    """Changes when anything a chapter is made of changes: timing, words, any file it uses, or the engine."""
    files = {sc["audio"] for sc in props["scenes"]} | {props["music"], props["moral"]["audio"], props["moral"]["image"]}
    files |= {x for sc in props["scenes"] for sh in sc["shots"] for x in (sh["image"], sh["clip"], sh.get("depth"))}
    files |= {(sc["screenText"] or {}).get("image") for sc in props["scenes"]}
    seen = [(f, (d / f).stat().st_mtime_ns, (d / f).stat().st_size) for f in sorted(filter(None, files)) if (d / f).exists()]
    code = [(p.name, p.read_text(encoding="utf-8")) for p in sorted((ENGINE_DIR / "src").glob("*.ts*"))]
    return hashlib.sha1(json.dumps([props, seen, code], sort_keys=True).encode()).hexdigest()


def gl_for(props: dict, safe: bool = False) -> list[str]:
    """Pictures with depth are drawn with WebGL: on the graphics chip when there is one, else (or after a failure) on the processor.
    Stories without depth maps need neither and render as they always did."""
    if not any(sh.get("depth") for sc in props["scenes"] for sh in sc["shots"]):
        return []
    chip = os.environ.get("RENDER_GL") or ("angle-egl" if any(Path("/dev/dri").glob("renderD*")) else "swangle")
    return [f"--gl={'swangle' if safe else chip}"]


def remotion(npx: str, d: Path, props: dict, props_path: Path, target: Path, *more: str, quiet: bool = False) -> None:
    for attempt in range(3):
        cmd = [npx, "remotion", "render", "src/index.ts", "Story", str(target), f"--props={props_path}", f"--public-dir={d}",
               *gl_for(props, safe=attempt > 0), *more]
        r = subprocess.run(cmd, cwd=ENGINE_DIR, capture_output=quiet, text=True)
        if not r.returncode:
            return
        text = ((r.stdout or "") + (r.stderr or ""))[-1500:]
        print(f"  render of {target.name} stopped{' - trying again' if attempt < 2 else ''}\n{text}", flush=True)
    die(f"could not render {target.name}")


def wav_exact(src: Path, frames: int, fps: int) -> bytes:
    """The sound of a chapter as 48 kHz stereo, cut or filled to the exact length of its picture."""
    with wave.open(str(src)) as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (48000, 2, 2):
            die(f"{src} has an unexpected sound format")
        data = w.readframes(w.getnframes())
    want = round(frames * 48000 / fps) * 4
    return data[:want] + bytes(max(0, want - len(data)))


def render_chapters(npx: str, d: Path, s: dict, lang: str, fmt: str, captions: bool, music: str | None, only: set[str] | None,
                    out_dir: Path, build_dir: Path, slots: ThreadPoolExecutor, share: str) -> None:
    name = f"{s['slug']}_{lang}_{fmt}"
    parts = build_chapters(d, s, lang, fmt, captions, music, only)
    folder = build_dir / "chapters"
    folder.mkdir(exist_ok=True)

    def one(c: dict) -> str:
        base = folder / f"{name}_{c['id']}"
        video, sound, mark, props_path = (Path(f"{base}{x}") for x in (".mov", ".wav", ".done", ".props.json"))
        key = fingerprint(d, c["props"])
        secs = c["props"]["totalFrames"] / c["props"]["fps"]
        if video.exists() and sound.exists() and mark.exists() and mark.read_text() == key:
            return f"  {name} {c['id']}: {secs:.1f}s, unchanged"
        mark.unlink(missing_ok=True)
        write_json(props_path, c["props"])
        # one pass: h264 picture with uncompressed sound, so joined chapters stay in sync to the sample
        remotion(npx, d, c["props"], props_path, video, "--codec=h264", "--audio-codec=pcm-16", share, quiet=True)
        subprocess.run([npx, "remotion", "ffmpeg", "-y", "-v", "error", "-i", str(video), "-vn", "-c:a", "pcm_s16le", str(sound)],
                       cwd=ENGINE_DIR, check=True)
        mark.write_text(key)
        return f"  {name} {c['id']}: {secs:.1f}s, rendered"

    for line in slots.map(one, parts):
        print(line, flush=True)
    target = out_dir / f"{name}{'_' + '-'.join(c['id'] for c in parts) if only else ''}.mp4"
    joined, listing = folder / f"{name}.wav", folder / f"{name}.txt"
    with wave.open(str(joined), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(48000)
        for c in parts:
            w.writeframes(wav_exact(folder / f"{name}_{c['id']}.wav", c["props"]["totalFrames"], c["props"]["fps"]))
    listing.write_text("".join(f"file '{folder / (name + '_' + c['id'] + '.mov')}'\n" for c in parts), encoding="utf-8")
    done = target.with_suffix(".part.mp4")
    subprocess.run([npx, "remotion", "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing), "-i", str(joined),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(done)],
                   cwd=ENGINE_DIR, check=True)
    done.replace(target)
    joined.unlink()
    first = parts[0]["start"]
    (build_dir / "srt" / f"{target.stem}.srt").write_text(shift_srt([(c["start"] - first, c["srt"]) for c in parts]), encoding="utf-8")
    secs = sum(c["props"]["totalFrames"] for c in parts) / parts[0]["props"]["fps"]
    print(f"  -> {target} ({int(secs // 60)}:{secs % 60:04.1f}, {len(parts)} chapters)", flush=True)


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
               f"--props={props_path}", f"--public-dir={d}", *gl_for(props)]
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
    ap.add_argument("--chapter", default=None, help="render only these chapters, e.g. c1 (a sample to show first)")
    ap.add_argument("--jobs", type=int, default=2, help="chapters rendered at the same time (default 2)")
    a = ap.parse_args()

    d = story_dir(a.story)
    s = load_story(d)
    langs = parse_list(a.lang, LANGS, story_langs(s))
    fmts = parse_list(a.format, list(FORMATS), story_formats(s))
    if not (ENGINE_DIR / "node_modules").exists():
        die("engine dependencies missing - run: bash setup.sh")
    captions = a.captions
    chapters = story_chapters(s)
    only = set(a.chapter.split(",")) if a.chapter else None
    if only and only - {c["id"] for c in chapters}:
        die(f"--chapter {a.chapter}: this story has {[c['id'] for c in chapters] or 'no chapters'}")
    wanted = [sc for c in chapters if c["id"] in only for sc in c["scenes"]] if only else s["scenes"]
    if story_tier(s) in ("cinematic", "mixed") and not (a.allow_stills or a.props_only or a.preview or a.audio_only):
        missing = [f"{fmt}/{sh['id']}" for fmt in fmts for sc in wanted if scene_animated(s, sc)
                   for sh in scene_shots(sc) if shot_animated(s, sc, sh)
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
    if chapters and not (a.preview or a.props_only or a.audio_only or a.multi_audio):
        jobs = max(1, a.jobs)
        share = f"--concurrency={max(2, (os.cpu_count() or 4) * 3 // 4 // jobs)}"
        with ThreadPoolExecutor(jobs) as slots:
            for fmt in fmts:
                for lang in langs:
                    render_chapters(npx, d, s, lang, fmt, captions, music, only, out_dir, build_dir, slots, share)
        print("Done")
        return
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
            common = [f"--props={props_path}", f"--public-dir={d}", *gl_for(props)]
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
