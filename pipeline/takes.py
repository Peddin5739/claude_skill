"""Several lines in one voice recording, cut apart afterwards (used by gen_voice.py; free, no API calls).

Google allows 100 voice recordings a day; a 20 minute story has about 170 lines. With "voiceTake": 300 in story.json,
neighbouring lines with the same voice and the same direction are recorded together, up to 300 letters, with a long pause
between them. The voice also keeps its mood from line to line. Every line then gets its own file as if recorded alone.
"""
from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

HOP = 0.02  # seconds
# measured on 407 recordings of this repo: a "<long pause>" lasts 0.4-0.9 s, and a line can have one of 0.7 s inside.
# So the length of the lines decides together with the pauses, and an uncertain cut is not made.
MIN_GAP = 0.3
MARGIN = 0.25


def read(wav: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(wav)) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        return np.frombuffer(w.readframes(w.getnframes()), np.int16)[::ch], sr


def speech(pcm: np.ndarray, sr: int, join: int = 11) -> list[list[int]]:
    """Spoken stretches as [start, end) in 20 ms steps; pauses under 0.22 s do not split one."""
    hop = int(sr * HOP)
    n = len(pcm) // hop
    env = np.abs(pcm[:n * hop].reshape(n, hop).astype(np.int32)).max(1)
    top, floor = env.max(), np.sort(env)[n // 12]
    spans: list[list[int]] = []
    for i in np.flatnonzero(env > max(top * 0.012, min(floor * 3, top * 0.03))):
        if spans and i - spans[-1][1] < join:
            spans[-1][1] = int(i) + 1
        else:
            spans.append([int(i), int(i) + 1])
    return spans


def split(pcm: np.ndarray, sr: int, lines: list[str]) -> list[np.ndarray | None]:
    """The recording of every line; None for a line whose start or end is not certain (record it alone)."""
    spans, k = speech(pcm, sr), len(lines) - 1
    if not k:
        return [pcm]
    if len(spans) <= k:
        return [None] * len(lines)
    size = np.array([len(x.replace(" ", "")) for x in lines], float)
    want = np.cumsum(size)[:-1] / size.sum()
    talk = np.array([b - a for a, b in spans], float)
    done = np.cumsum(talk)[:-1] / talk.sum()  # share of the talking that is over at each pause
    gap = np.array([(spans[i + 1][0] - spans[i][1]) * HOP for i in range(len(spans) - 1)])
    score = np.minimum(gap, 1.5)[None, :] - 6 * np.abs(done[None, :] - want[:, None])
    g = score.shape[1]
    ahead, behind = np.full((k, g), -np.inf), np.full((k, g), -np.inf)  # best total up to / after a pause, in order
    ahead[0], behind[-1] = 0, 0
    for i in range(1, k):
        ahead[i, 1:] = np.maximum.accumulate(ahead[i - 1] + score[i - 1])[:-1]
    for i in range(k - 2, -1, -1):
        behind[i, :-1] = np.maximum.accumulate((behind[i + 1] + score[i + 1])[::-1])[::-1][1:]
    total = ahead + score + behind
    cut = [int(x) for x in total.argmax(1)]
    order = np.sort(total, 1)
    margin = order[:, -1] - order[:, -2] if g > 1 else np.full(k, 9.0)  # how much worse the next best place is
    sure = [True, *((margin >= MARGIN) & (gap[cut] >= MIN_GAP)), True]
    edges = [0, *[c + 1 for c in cut], len(spans)]
    secs = np.array([talk[a:b].sum() * HOP for a, b in zip(edges, edges[1:])])
    pace = (size / np.maximum(secs, 0.01)) / (size.sum() / secs.sum())  # a line far too short or long for its letters is cut wrong
    hop, out = int(sr * HOP), []
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        if not (sure[i] and sure[i + 1] and 0.6 <= pace[i] <= 1.65):
            out.append(None)
            continue
        lo = (spans[a - 1][1] + spans[a][0]) // 2 if a else 0
        hi = (spans[b - 1][1] + spans[b][0]) // 2 if b < len(spans) else len(pcm) // hop
        out.append(pcm[max(lo * hop, spans[a][0] * hop - sr // 2):min(hi * hop, spans[b - 1][1] * hop + sr // 2)])
    return out


def save(pcm: np.ndarray, sr: int, wav: Path) -> None:
    wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def group(lines: list[dict], letters: int) -> list[list[dict]]:
    """Neighbouring lines with the same voice and direction, up to so many letters together.
    A line: {"n": place in the story, "text", "voice", "style", ...}."""
    out: list[list[dict]] = []
    for x in lines:
        last = out[-1] if out else None
        if (last and last[-1]["n"] + 1 == x["n"] and (last[0]["voice"], last[0]["style"]) == (x["voice"], x["style"])
                and sum(len(y["text"]) for y in last) + len(x["text"]) <= letters):
            last.append(x)
        else:
            out.append([x])
    return out
