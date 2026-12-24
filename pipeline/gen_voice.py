"""Generate narration with Edge TTS (free) + word timings for karaoke captions.

A voice written as "gemini:<Name>" (e.g. "gemini:Algenib") uses the paid, more expressive Gemini TTS instead;
story.json "voiceStyle" (or a scene's own "voiceStyle") sets how it acts. Raw takes are kept in build/voice_raw.

python pipeline/gen_voice.py stories/<slug> [--lang en,hi,te,ta] [--only s01] [--force]
"""
from __future__ import annotations

import argparse
import array
import asyncio
import base64
import hashlib
import json
import math
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

import edge_tts
from mutagen.mp3 import MP3

from common import DEFAULT_VOICES, ENGINE_DIR, LANGS, load_story, parse_list, stop_on_daily_limit, story_dir, story_langs, write_json

TICKS = 10_000_000  # edge-tts offsets are in 100 ns units


def spread_words(text: str, duration: float) -> list[dict]:
    """Fallback timings when the voice returns no word boundaries."""
    words = text.split()
    total = sum(len(w) for w in words) or 1
    t, out = 0.05, []
    usable = max(duration - 0.1, 0.1)
    for w in words:
        dt = usable * len(w) / total
        out.append({"text": w, "start": round(t, 3), "end": round(t + dt, 3)})
        t += dt
    return out


async def synth(text: str, voice: str, rate: str, pitch: str, mp3: Path) -> list[dict]:
    try:
        comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    except TypeError:  # edge-tts < 7
        comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    words = []
    mp3.parent.mkdir(parents=True, exist_ok=True)
    with open(mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / TICKS
                words.append({"text": chunk["text"], "start": round(start, 3),
                              "end": round(start + chunk["duration"] / TICKS, 3)})
    return words


PAUSE = re.compile(r"\[(\d+(?:\.\d+)?)s\]")


MAX_GAP = 0.38  # fixed-slot scenes: longest automatic gap between words (scripted [1.5s] pauses are kept)


def ffmpeg_cmd() -> list[str]:
    return ["ffmpeg"] if shutil.which("ffmpeg") else [shutil.which("npx") or "npx", "remotion", "ffmpeg"]


async def synth_paused(text: str, voice: str, rate: str, pitch: str, mp3: Path) -> list[dict]:
    """Narration with [1.5s] markers: speak each part, then join them with exact silences."""
    parts = PAUSE.split(text)  # text, seconds, text, seconds, ...
    words, inputs, filters, labels, t = [], [], [], [], 0.0
    mp3.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(0, len(parts), 2):
            pause = float(parts[i + 1]) if i + 1 < len(parts) else 0.0
            piece = parts[i].strip()
            length = 0.0
            if piece:
                f = Path(tmp) / f"{i}.mp3"
                ws = await synth(piece, voice, rate, pitch, f)
                full = MP3(f).info.length
                ws = ws or spread_words(piece, full)
                # keep the voice at its natural speed but shorten the long gaps it leaves after full stops
                spans, begin = [], max(0.0, ws[0]["start"] - 0.05)
                for a, b in zip(ws, ws[1:]):
                    if b["start"] - a["end"] > MAX_GAP:
                        spans.append((begin, a["end"] + MAX_GAP - 0.08))
                        begin = b["start"] - 0.08
                spans.append((begin, min(full, ws[-1]["end"] + 0.15)))
                for j, (x, y) in enumerate(spans):
                    pad = pause if j == len(spans) - 1 else 0.0
                    k = len(labels)  # one input per span: Remotion's bundled ffmpeg has no asplit
                    inputs += ["-i", str(f)]
                    filters.append(f"[{k}:a]aresample=24000,atrim={x:.3f}:{y:.3f},asetpts=PTS-STARTPTS,"
                                   f"apad=whole_dur={y - x + pad:.3f}[a{k}]")
                    labels.append(f"[a{k}]")
                    words += [{**w, "start": round(w["start"] - x + t + length, 3),
                               "end": round(w["end"] - x + t + length, 3)}
                              for w in ws if x <= w["start"] + 0.06 and w["end"] <= y + 0.01]
                    length += y - x
            t += length + pause
        graph = ";".join(filters) + ";" + "".join(labels) + f"concat=n={len(labels)}:v=0:a=1[out]"
        cmd = [*ffmpeg_cmd(), "-y", "-v", "error", *inputs, "-filter_complex", graph, "-map", "[out]",
               "-b:a", "96k", str(mp3.resolve())]
        await asyncio.to_thread(subprocess.run, cmd, cwd=ENGINE_DIR, check=True)
    return words


GEMINI_TTS = "gemini-3.8-flash-tts"
SPEECH_DB = -18.0  # hushed Gemini takes are ~7 dB quieter than Edge voices; level them so music never covers them
MAX_TEMPO = 1.15  # fixed slots: beyond this a Gemini line sounds rushed - shorten the text instead


def gemini_raw(text: str, voice: str, style: str, wav: Path) -> None:
    from google import genai
    c = genai.Client(http_options={"api_version": "v1beta"})
    # directions go in the style annotation; anything in the text itself is read aloud
    r = c.interactions.create(
        model=GEMINI_TTS, response_format={"type": "audio"},
        input=[{"type": "user_input", "content": [{
            "type": "text", "text": PAUSE.sub("<long pause>", text),
            **({"annotations": [{"type": "speech_metadata", "style": style}]} if style else {})}]}],
        generation_config={"speech_config": [{"voice": voice}]})
    wav.parent.mkdir(parents=True, exist_ok=True)
    wav.write_bytes(base64.b64decode(r.output_audio.data))


def fit_gemini(text: str, wav: Path, mp3: Path, slot: float,
               effect: str = "") -> tuple[list[dict], float]:
    """Trim silences, set the scripted [1.5s] pauses exactly and fit the slot. Returns words and tempo."""
    with wave.open(str(wav)) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        pcm = array.array("h", w.readframes(w.getnframes()))[::ch]
    hop = sr // 50
    env = [max(map(abs, pcm[i:i + hop])) for i in range(0, len(pcm) - hop, hop)]
    loud = [e > max(env) * 0.03 for e in env]
    spans = []  # speech [start, end) in hops
    for i, on in enumerate(loud):
        if on and spans and i - spans[-1][1] < 9:
            spans[-1][1] = i + 1
        elif on:
            spans.append([i, i + 1])
    parts = PAUSE.split(text)
    said, pauses, n = [len(p.strip()) for p in parts[::2]], [float(x) for x in parts[1::2]], 0
    talk = [b - a for a, b in spans]
    scripted = {}  # gap index -> seconds: the long gap nearest to where the marker sits in the text
    for k, sec in enumerate(pauses):
        n += said[k]
        want = n / sum(said)
        free = [g for g in range(len(spans) - 1) if g not in scripted and (not scripted or g > max(scripted))]
        if free:
            best = max(free, key=lambda g: min((spans[g + 1][0] - spans[g][1]) / 50, 1.5)
                       - 6 * abs(sum(talk[:g + 1]) / sum(talk) - want))
            scripted[best] = sec
    limit, tempo = (slot - 0.65) if slot else 0, 1.0
    for cap in (0.6, 0.5, 0.42, 0.34):  # shorten pauses first, only then speed up
        gaps = [scripted.get(g, min(cap, (spans[g + 1][0] - spans[g][1]) / 50)) for g in range(len(spans) - 1)]
        total = sum(talk) / 50 + sum(gaps) + 0.1
        if not slot or total <= limit:
            break
    if slot and total > limit:
        fixed = sum(scripted.values())
        tempo = (total - fixed) / max(limit - fixed, 1)
    out = array.array("h")
    for g, (a, b) in enumerate(spans):
        x, y = max(0, a * hop - sr // 50), min(len(pcm), b * hop + sr // 25)
        seg = pcm[x:y]
        f = min(sr // 200, len(seg) // 2)
        for i in range(f):  # 5 ms fades: no clicks
            seg[i] = seg[i] * i // f
            seg[-1 - i] = seg[-1 - i] * i // f
        out.extend(seg)
        if g < len(gaps):
            sec = gaps[g] * (tempo if g in scripted else 1) - 0.06
            out.extend(array.array("h", bytes(2 * int(max(sec, 0) * sr))))
    win = sr // 20
    rms = [math.sqrt(sum(x * x for x in out[i:i + win]) / win) / 32768 for i in range(0, len(out) - win, win)]
    voiced = [x for x in rms if x > max(rms) * 0.08]
    gain = 10 ** (SPEECH_DB / 20) / math.sqrt(sum(x * x for x in voiced) / len(voiced))
    for i, x in enumerate(out):  # soft limit above 0.6 so loud syllables never clip
        v = abs(x) / 32768 * gain
        v = v if v <= 0.6 else 0.6 + 0.3 * math.tanh((v - 0.6) / 0.3)
        out[i] = int(math.copysign(v * 32767, x))
    spoken = len(out) / sr
    if effect == "glass":
        out = behind_glass(out, sr)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / "t.wav"
        with wave.open(str(t), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sr)
            w.writeframes(out.tobytes())
        mp3.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([*ffmpeg_cmd(), "-y", "-v", "error", "-i", str(t),
                        *(["-af", f"atempo={tempo:.4f}"] if tempo > 1.001 else []), "-b:a", "128k",
                        str(mp3.resolve())], cwd=ENGINE_DIR, check=True)
    return spread_words(PAUSE.sub(" ", text), spoken / tempo), tempo


def behind_glass(pcm: array.array, sr: int) -> array.array:
    """Muffled voice from outside a closed window: rolled-off highs, no deep lows, a short tight echo."""
    k, h = 1 - math.exp(-2 * math.pi * 2000 / sr), 1 - math.exp(-2 * math.pi * 160 / sr)
    a = b = low = 0.0
    wet = []
    for x in list(pcm) + [0] * int(0.25 * sr):
        a += k * (x - a)
        b += k * (a - b)
        low += h * (b - low)
        wet.append(b - low)
    for ms, g in ((31, 0.24), (57, 0.15)):
        n = int(sr * ms / 1000)
        for i in range(n, len(wet)):
            wet[i] += g * wet[i - n]
    gain = 0.75 * max(map(abs, pcm)) / max(map(abs, wet))
    return array.array("h", (int(max(-32767, min(32767, x * gain))) for x in wet))


async def gemini_job(sem, text, voice, style, d: Path, base: Path, force: bool, label: str, slot: float,
                     lead: float = 0, effect: str = "", pause: float | None = None) -> None:
    raw_key = hashlib.sha1(f"{GEMINI_TTS}|{text}|{voice}|{style}".encode()).hexdigest()[:12]
    raw = d / "build" / "voice_raw" / f"{label.replace('/', '_')}_{raw_key}.wav"
    async with sem:
        for attempt in range(4):
            if raw.exists() and not force:
                break
            try:
                await asyncio.to_thread(gemini_raw, text, voice, style, raw)
                break
            except Exception as e:
                if attempt == 3 or "per day" in str(e) or "PerDay" in str(e) or "credits" in str(e):
                    raise SystemExit(f"TTS failed for {label}: {str(e)[:400]}")
                await asyncio.sleep(15 * (attempt + 1))
        mp3 = base.with_suffix(".mp3")
        words, tempo = await asyncio.to_thread(
            fit_gemini, text if pause is None else PAUSE.sub(f"[{pause}s]", text), raw, mp3, slot, effect)
        if lead:  # drama: the line starts at a fixed moment inside its scene
            tmp = mp3.with_suffix(".dry.mp3")
            mp3.replace(tmp)
            await asyncio.to_thread(subprocess.run, [*ffmpeg_cmd(), "-y", "-v", "error", "-i", str(tmp.resolve()), "-af",
                                                     f"adelay={round(lead * 1000)}:all=1", "-b:a", "128k", str(mp3.resolve())],
                                    cwd=ENGINE_DIR, check=True)
            tmp.unlink()
            words = [{**w, "start": round(w["start"] + lead, 3), "end": round(w["end"] + lead, 3)} for w in words]
    duration = MP3(mp3).info.length
    write_json(base.with_suffix(".json"), {"key": raw_key, "voice": f"gemini:{voice}", "rate": f"{(tempo - 1) * 100:+.0f}%",
                                           "text": text, "duration": round(duration, 3),
                                           "speechEnd": round(min(duration, words[-1]["end"] + 0.25), 3), "words": words})
    note = "  <- TOO LONG: shorten this line" if tempo > MAX_TEMPO else ""
    print(f"  {label}: {duration:.1f}s, speed x{tempo:.2f}{note}", flush=True)


async def job(sem, text, voice, rate, pitch, base: Path, force: bool, label: str,
              slot: float = 0) -> None:
    key = hashlib.sha1(f"{text}|{voice}|{rate}|{pitch}{f'|{slot}' if slot else ''}{'|gap' if slot else ''}".encode()).hexdigest()[:12]
    meta_path, mp3 = base.with_suffix(".json"), base.with_suffix(".mp3")
    if not force and meta_path.exists() and mp3.exists():
        if json.loads(meta_path.read_text(encoding="utf-8")).get("key") == key:
            return
    async with sem:
        for attempt in range(6):
            try:
                speak = synth_paused if slot or PAUSE.search(text) else synth
                words = await speak(text, voice, rate, pitch, mp3)
                silence = sum(float(x) for x in PAUSE.findall(text))
                for _ in range(3):  # fixed slot: speed up only as much as the line needs to fit
                    if not slot or not words or words[-1]["end"] <= slot - 0.6:
                        break
                    now = 1 + int(rate.rstrip("%")) / 100
                    need = now * (words[-1]["end"] - silence) / (slot - 0.7 - silence)
                    rate = f"{min(40, round((need - 1) * 100) + 1):+d}%"
                    words = await speak(text, voice, rate, pitch, mp3)
                break
            except Exception as e:  # network hiccups are common
                if attempt == 5:
                    raise SystemExit(f"TTS failed for {label}: {e}")
                await asyncio.sleep(6 * (attempt + 1))
    duration = MP3(mp3).info.length
    if not words:
        words = spread_words(text, duration)
    # Edge TTS pads ~0.5-1s of silence at the end; time scenes on the last spoken word instead
    speech_end = min(duration, words[-1]["end"] + 0.25)
    write_json(meta_path, {"key": key, "voice": voice, "rate": rate, "text": text, "duration": round(duration, 3),
                           "speechEnd": round(speech_end, 3), "words": words})
    print(f"  {label}: {duration:.1f}s ({len(words)} words)")


async def run(a) -> None:
    d = story_dir(a.story)
    s = load_story(d)
    langs = parse_list(a.lang, LANGS, story_langs(s))
    only = set(a.only.split(",")) if a.only else None
    rate, pitch = s.get("voiceRate", "+0%"), s.get("voicePitch", "+0Hz")
    sem = asyncio.Semaphore(2)
    tasks = []
    for lang in langs:
        voice = s.get("voices", {}).get(lang) or DEFAULT_VOICES[lang]
        out = d / "audio" / lang
        gem = voice.split(":", 1)[1] if voice.startswith("gemini:") else None
        style = s.get("voiceStyle", "")
        for sc in s["scenes"]:
            if only and sc["id"] not in only:
                continue
            text = sc["narration"][lang].strip()
            sp = sc.get("speech")
            if sp:  # on-screen dialogue: the scene's own voice, spoken inside [at, end] seconds
                at = float(sp["at"])
                tasks.append(gemini_job(sem, text, sc.get("voice", voice).split(":", 1)[-1], sc.get("voiceStyle", style), d,
                                        out / sc["id"], a.force, f"{lang}/{sc['id']}", float(sp["end"]) - at + 0.65,
                                        max(0.0, at - 0.1), sc.get("voiceFilter", ""), sp.get("pause")))
                continue
            if gem:
                tasks.append(gemini_job(sem, text, gem, sc.get("voiceStyle", style), d, out / sc["id"], a.force,
                                        f"{lang}/{sc['id']}", float(sc.get("seconds") or 0)))
                continue
            tasks.append(job(sem, text, voice, rate, pitch, out / sc["id"], a.force, f"{lang}/{sc['id']}",
                             float(sc.get("seconds") or 0)))
        if not (s.get("moral") or {}).get(lang):
            continue
        if not only and gem:
            tasks.append(gemini_job(sem, s["moral"][lang].strip(), gem, s.get("moralStyle", style), d, out / "moral",
                                    a.force, f"{lang}/moral", 0))
        elif not only:
            tasks.append(job(sem, s["moral"][lang].strip(), voice, rate, pitch, out / "moral", a.force,
                             f"{lang}/moral"))
    await asyncio.gather(*tasks)
    print("Done")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--lang", default=None, help="comma-separated (default: story languages)")
    ap.add_argument("--only", default=None, help="comma-separated scene ids")
    ap.add_argument("--force", action="store_true")
    stop_on_daily_limit()
    asyncio.run(run(ap.parse_args()))


if __name__ == "__main__":
    main()
