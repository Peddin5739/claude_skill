"""Background music for every video, from one model. The owner chose lyria-4 on 2026-12-31: change it only here.

A story's make_music.py holds its cues (name -> description) and calls  music.main(D / "music", CUES).
$0.10 a song, about 45 seconds to 5 minutes long (say the length in the cue). Finished songs are kept and cost nothing."""
from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import common  # noqa: F401  (loads the key)

MODEL = "lyria-4"
USD = 0.10


def make(out: Path, name: str, cue: str) -> str:
    if list(out.glob(name + ".*")):
        return f"{name}: already there, free"
    from google import genai
    try:
        # music lives on v1beta only; a five-minute song takes a while
        client = genai.Client(http_options={"api_version": "v1beta", "timeout": 300_000})
        r = client.models.generate_content(model=MODEL, contents=cue)
        parts = (r.candidates[0].content.parts or []) if r.candidates and r.candidates[0].content else []
        for p in parts:
            if p.inline_data and p.inline_data.data:
                f = out / (name + (".wav" if "wav" in (p.inline_data.mime_type or "") else ".mp3"))
                f.write_bytes(p.inline_data.data)
                return f"{f.name}: {len(p.inline_data.data) // 1024} KB, {MODEL}, ${USD:.2f}"
        return f"{name}: FAILED, no music came back"
    except Exception as x:
        return f"{name}: FAILED, {str(x)[:250]}"


def main(out: Path, cues: dict[str, str]) -> None:
    names = sys.argv[1:] or list(cues)
    if wrong := [n for n in names if n not in cues]:
        sys.exit(f"no such cue: {', '.join(wrong)} (there are: {', '.join(cues)})")
    out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as ex:
        said = list(ex.map(lambda n: make(out, n, cues[n]), names))
    print("\n".join(said))
    if any("FAILED" in x for x in said):
        sys.exit(1)
