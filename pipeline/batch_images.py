"""Pictures through Google's batch service: half the price, ready in minutes to hours (target: within 24 h).

Used by gen_images.py for stories with "batchImages": true. A picture that needs another one first (a character sheet, or
"like") waits for the next round. The running batch is remembered in build/picture_batch.json, so stopping the script
costs nothing: the next run collects the finished pictures instead of ordering them again.
"""
from __future__ import annotations

import base64
import json
import sys
import tempfile
import time
from pathlib import Path

from common import write_json

ENDED = {"JOB_STATE_SUCCEEDED", "JOB_STATE_PARTIALLY_SUCCEEDED", "JOB_STATE_FAILED", "JOB_STATE_CANCELLED", "JOB_STATE_EXPIRED"}
POLL = 30  # seconds
CHUNK = 40  # pictures per batch: the answer of a batch is one file with all its pictures, about 6 MB each


def picture_of(line: dict) -> bytes | str:
    """The picture in one result line, or the reason why there is none."""
    r = line.get("response") or {}
    cand = (r.get("candidates") or [{}])[0]
    for part in (cand.get("content") or {}).get("parts") or []:
        data = (part.get("inlineData") or part.get("inline_data") or {}).get("data")
        if data and not part.get("thought"):
            return base64.b64decode(data)
    why = line.get("error") or cand.get("finishReason") or cand.get("finish_reason") or r.get("promptFeedback") or "no picture"
    return str(why.get("message", why) if isinstance(why, dict) else why)[:200]


class Batch:
    def __init__(self, d: Path, model: str, save):
        from google import genai
        self.client, self.d, self.model, self.save = genai.Client(), d, model, save
        self.state = d / "build" / "picture_batch.json"
        self.uploaded: dict[str, str] = {}

    def upload(self, ref: Path) -> str:
        key = f"{ref}|{ref.stat().st_mtime_ns}"
        if key not in self.uploaded:
            self.uploaded[key] = self.client.files.upload(file=str(ref), config={"mime_type": "image/png"}).uri
        return self.uploaded[key]

    def order(self, jobs: list[dict]) -> None:
        for i in range(0, len(jobs), CHUNK):
            self.order_one(jobs[i:i + CHUNK])

    def order_one(self, jobs: list[dict]) -> None:
        lines = []
        for j in jobs:
            parts = [{"text": j["prompt"]()}] + [{"fileData": {"fileUri": self.upload(r), "mimeType": "image/png"}} for r in j["refs"]()]
            lines.append({"key": j["id"], "request": {
                "contents": [{"role": "user", "parts": parts}],
                "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": j["aspect"], "imageSize": j["size"]}}}})
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "pictures.jsonl"
            f.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in lines), encoding="utf-8")
            src = self.client.files.upload(file=str(f), config={"mime_type": "jsonl", "display_name": "pictures"})
        job = self.client.batches.create(model=self.model, src=src.name, config={"display_name": "pictures"})
        # written at once: from here on the pictures are ordered, and a second order would be paid twice
        st = json.loads(self.state.read_text(encoding="utf-8")) if self.state.exists() else {"batches": []}
        st["batches"].append({"name": job.name, "started": time.time(), "jobs": {j["id"]: str(j["out"]) for j in jobs}})
        write_json(self.state, st)
        print(f"  ordered {len(jobs)} pictures as one batch ({job.name})", flush=True)

    def collect(self, wait: bool) -> tuple[set[str], dict[str, str]]:
        """Wait for the remembered batches and save their pictures: (made, {id: reason} for the others)."""
        made, failed = set(), {}
        while True:
            batches = json.loads(self.state.read_text(encoding="utf-8"))["batches"]
            if not batches:
                self.state.unlink()
                return made, failed
            m, f = self.collect_one(batches[0], wait)
            made |= m
            failed |= f
            write_json(self.state, {"batches": batches[1:]})  # its pictures are on disk now

    def collect_one(self, st: dict, wait: bool) -> tuple[set[str], dict[str, str]]:
        said, misses = None, 0
        while True:
            try:
                job = self.client.batches.get(name=st["name"])
                misses = 0
            except Exception as e:  # network hiccup: the batch goes on without us
                misses += 1
                if misses > 20:
                    raise
                print(f"  no answer about the batch ({str(e)[:100]}) - asking again", flush=True)
                time.sleep(POLL)
                continue
            state = getattr(job.state, "name", str(job.state))
            if state in ENDED:
                break
            if not wait:
                sys.exit(f"Batch {state}. Run the same command later to collect the pictures; nothing is paid twice.")
            if state != said:
                print(f"  batch {state} (stopping this script is safe, the next run collects the pictures)", flush=True)
                said = state
            time.sleep(POLL)
        made, failed = set(), {}
        name = getattr(job.dest, "file_name", None) if job.dest else None
        if name:
            for raw in self.client.files.download(file=name).decode("utf-8").splitlines():
                line = json.loads(raw) if raw.strip() else {}
                sid = line.get("key")
                if sid not in st["jobs"]:
                    continue
                got = picture_of(line)
                if isinstance(got, bytes):
                    self.save(got, Path(st["jobs"][sid]))
                    made.add(sid)
                else:
                    failed[sid] = got
        for sid in st["jobs"]:
            if sid not in made:
                failed.setdefault(sid, state)
        print(f"  batch {state}: {len(made)} pictures after {(time.time() - st['started']) / 60:.0f} min"
              + (f", {len(failed)} without a picture" if failed else ""), flush=True)
        return made, failed


def run(d: Path, model: str, todo: list[dict], save, wait: bool = True) -> dict[str, str]:
    """Draw everything in todo: [{"id", "out", "prompt"(), "refs"(), "needs": {ids}, "aspect", "size"}]. Returns the failures."""
    b = Batch(d, model, save)
    done: set[str] = set()
    failed: dict[str, str] = {}
    if b.state.exists():
        print("Pictures: collecting the batch that is already ordered")
        made, _ = b.collect(wait)  # what failed there is ordered again below
        done |= made
    tries: dict[str, int] = {}
    ids = {j["id"] for j in todo}
    while True:
        left = [j for j in todo if j["id"] not in done and j["id"] not in failed]
        for j in left:
            bad = j["needs"] & set(failed)
            if bad:
                failed[j["id"]] = f"needs {', '.join(sorted(bad))} first"
        left = [j for j in left if j["id"] not in failed]
        if not left:
            return failed
        ready = [j for j in left if not (j["needs"] & ids) - done]
        if not ready:  # pictures that copy each other in a circle
            ready = left[:1]
        b.order(ready)
        made, bad = b.collect(wait)
        done |= made
        for sid, why in bad.items():
            tries[sid] = tries.get(sid, 0) + 1
            if tries[sid] >= 2 or why.startswith("JOB_STATE"):
                failed[sid] = why
