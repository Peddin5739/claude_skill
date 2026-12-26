#!/usr/bin/env python3
"""Choose a voice by ear: record the same line with many voices and compare them on one page.

  audition.py [--lang te] [--voices all|gemini|edge|Algenib,Kore,te-IN-MohanNeural] [--name narrator]
              [--text "..."] [--style "who speaks and how"] [--force]

  audition.py --name narrator        every voice reads the Telugu sample as a storyteller
  audition.py --name chintu --voices Puck,Kore,Leda --text "అమ్మా! నేను నిజమే చెప్తున్నా!"
              --style "cheeky 8-year-old Telugu boy, bright quick voice, natural everyday Telugu"

Writes voice-lab/<name>/<voice>.mp3 and voice-lab/<name>/index.html: open the page and listen.
Every take is also measured: pitch (low = deep voice), speed, and how exactly a transcription of the take matches
the line (swallowed or mispronounced words lower it). The numbers find faults; which voice sounds best is for a
native listener to decide. Put the winner in series.json / story.json as "gemini:<Name>" or the Edge name.

Edge voices are free. Gemini voices cost well under a cent a line but each take counts against the daily
voice-line limit, so audition a few at a time (--voices) on a day you also record an episode.
"""
from __future__ import annotations

import argparse
import asyncio
import difflib
import html
import json
import tempfile
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import edge_tts
import numpy as np

from check import NAMES, listen, plain
from common import LANGS, ROOT, die, stop_on_daily_limit, write_json
from gen_voice import PAUSE, gemini_job, job
from series import NARRATOR
from sync import ff

LAB = ROOT / "voice-lab"
# candidates: a name the current model does not know is reported and skipped
GEMINI_VOICES = ["Achernar", "Achird", "Algenib", "Algieba", "Alnilam", "Aoede", "Autonoe", "Callirrhoe", "Charon", "Despina",
                 "Enceladus", "Erinome", "Fenrir", "Gacrux", "Iapetus", "Kore", "Laomedeia", "Leda", "Orus", "Puck",
                 "Pulcherrima", "Rasalgethi", "Sadachbia", "Sadaltager", "Schedar", "Sulafat", "Umbriel", "Vindemiatrix",
                 "Zephyr", "Zubenelgenubi"]
SAMPLE = {"te": "ఒక్క నిమిషం… ఈ కథ వింటే మీరు నవ్వకుండా ఉండలేరు! [0.3s] అనగనగా ఒక ఊరిలో, చిట్టి అనే తెలివైన పిల్ల ఉండేది."}
STYLE = {"te": NARRATOR}


async def edge_voices(lang: str) -> list[str]:
    """Free voices that can read this language: its own Indian voices and the multilingual ones."""
    return sorted(v["ShortName"] for v in await edge_tts.list_voices()
                  if v["Locale"] == f"{lang}-IN" or "Multilingual" in v["ShortName"])


def pitch_hz(mp3: Path) -> float:
    """Median pitch of the voiced parts (autocorrelation, 70-400 Hz); 0 when nothing is voiced."""
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        ff("-i", mp3.resolve(), "-ac", 1, "-ar", 16000, wav)
        with wave.open(str(wav)) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64)
    n, lo, hi = 640, 16000 // 400, 16000 // 70
    frames = [x[i:i + n] - x[i:i + n].mean() for i in range(0, len(x) - n, n // 2)]
    rms = [float(np.sqrt((f * f).mean())) for f in frames]
    found = []
    for f, e in zip(frames, rms):
        if e < max(rms) * 0.1:
            continue
        ac = np.correlate(f, f, "full")[n - 1:]
        lag = lo + int(np.argmax(ac[lo:hi]))
        if ac[lag] > 0.5 * ac[0]:
            found.append(16000 / lag)
    return float(np.median(found)) if found else 0.0


async def take(sem, voice: str, text: str, style: str, lab: Path, force: bool) -> str | None:
    """Record one voice; returns the error text when that voice cannot read the line."""
    name = voice.split(":")[-1]
    try:
        if voice.startswith("gemini:"):
            await gemini_job(sem, text, name, style, lab, lab / name, force, name, 0)
        else:
            await job(sem, text, voice, "+0%", "+0Hz", lab / name, force, name)
    except SystemExit as e:
        return str(e)
    return None


def measure(lab: Path, voice: str, text: str, lang: str) -> dict:
    base = lab / voice.split(":")[-1]
    meta = json.loads(base.with_suffix(".json").read_text(encoding="utf-8"))
    mp3 = base.with_suffix(".mp3")
    pauses = sum(float(x) for x in PAUSE.findall(text))
    spoken = max(meta["words"][-1]["end"] - meta["words"][0]["start"] - pauses, 0.1)
    heard = listen(mp3.read_bytes(), "audio/mpeg",
                   f"Transcribe exactly what is spoken in {NAMES[lang]} script, including anything repeated "
                   "or any stage directions read aloud. Output only the transcript.").replace("\n", " ")
    score = None if heard.startswith("ERROR") else difflib.SequenceMatcher(None, plain(text), plain(heard)).ratio()
    return {"voice": voice, "file": mp3.name, "pitch": round(pitch_hz(mp3)), "speed": round(len(plain(text)) / spoken, 1),
            "score": None if score is None else round(score, 2), "heard": heard}


def page(lab: Path, lang: str, text: str, style: str, rows: list[dict], failed: dict) -> None:
    e = html.escape
    body = "".join(
        f"<tr><td><b>{e(r['voice'])}</b></td><td><audio controls preload='none' src='{e(r['file'])}'></audio></td>"
        f"<td>{r['pitch'] or '-'} Hz</td><td>{r['speed']}</td>"
        f"<td{' class=bad' if r['score'] is not None and r['score'] <= 0.9 else ''}>{'-' if r['score'] is None else r['score']}</td>"
        f"<td>{e(r['heard'])}</td></tr>" for r in rows)
    fails = "".join(f"<li>{e(v)}: {e(m[:200])}</li>" for v, m in failed.items())
    (lab / "index.html").write_text(
        f"<!doctype html><meta charset='utf-8'><title>Voice audition: {e(lab.name)}</title>"
        "<style>body{font:16px sans-serif;margin:2em}td,th{padding:6px 10px;border-bottom:1px solid #ddd;text-align:left}"
        ".bad{background:#fdd}audio{height:34px}</style>"
        f"<h2>Voice audition: {e(lab.name)} ({e(NAMES[lang])})</h2><p><b>Line:</b> {e(text)}</p><p><b>Direction:</b> {e(style)}</p>"
        "<p>Pitch: men usually speak around 85-155 Hz, women around 165-255 Hz, children higher. Speed: letters per second. "
        "Match: 1.0 = a transcription heard exactly the line; red = words were lost or changed, listen for the fault.</p>"
        f"<table><tr><th>Voice</th><th>Listen</th><th>Pitch</th><th>Speed</th><th>Match</th><th>Heard</th></tr>{body}</table>"
        + (f"<h3>Could not read the line</h3><ul>{fails}</ul>" if fails else ""), encoding="utf-8")


async def run(a) -> None:
    text = a.text or SAMPLE.get(a.lang) or die(f"no sample line for '{a.lang}': pass --text")
    style = a.style if a.style is not None else STYLE.get(a.lang, "")
    edge = await edge_voices(a.lang)
    gemini = [f"gemini:{v}" for v in GEMINI_VOICES]
    voices = {"all": gemini + edge, "gemini": gemini, "edge": edge}.get(a.voices) or [
        v if "-" in v or v.startswith("gemini:") else f"gemini:{v}" for v in a.voices.split(",") if v.strip()]
    lab = LAB / a.name
    print(f"{len(voices)} voices -> {lab}")
    sem = asyncio.Semaphore(2)
    errors = await asyncio.gather(*(take(sem, v, text, style, lab, a.force) for v in voices))
    failed = {v: err for v, err in zip(voices, errors) if err}
    with ThreadPoolExecutor(8) as ex:
        rows = list(ex.map(lambda v: measure(lab, v, text, a.lang), [v for v in voices if v not in failed]))
    write_json(lab / "results.json", {"lang": a.lang, "text": text, "style": style, "voices": rows, "failed": failed})
    page(lab, a.lang, text, style, rows, failed)
    for r in rows:
        print(f"  {r['voice']:34} pitch {r['pitch']:3} Hz  speed {r['speed']:4}  match {'-' if r['score'] is None else r['score']}")
    for v, err in failed.items():
        print(f"  {v:34} FAILED {err[:150]}")
    print(f"Listen: {lab / 'index.html'}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lang", default="te", choices=LANGS)
    ap.add_argument("--voices", default="all", help="all, gemini, edge, or names separated by commas")
    ap.add_argument("--name", default=None, help="folder in voice-lab/ (default: the language)")
    ap.add_argument("--text", default=None, help="the line to read (default: a Telugu storyteller sample)")
    ap.add_argument("--style", default=None, help="Gemini voice direction: who speaks and how")
    ap.add_argument("--force", action="store_true", help="record again even if a take exists")
    a = ap.parse_args()
    a.name = a.name or a.lang
    stop_on_daily_limit()
    asyncio.run(run(a))


if __name__ == "__main__":
    main()
