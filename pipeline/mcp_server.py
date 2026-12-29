"""MCP server: lets Claude Desktop (or any MCP client) turn ANY story into finished videos.

Claude writes story.json from the user's story, this server saves it and runs the full pipeline
(images -> voice -> AI motion clips -> render) in the background. Register it in
~/.config/Claude/claude_desktop_config.json (see README "Claude Desktop").

python pipeline/mcp_server.py      # stdio transport; started by Claude Desktop, not by hand
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from mcp.server.fastmcp import FastMCP

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FORMATS, LANGS, ROOT, STORIES_DIR, STYLES, scene_shots  # noqa: E402

PIPE = ROOT / "pipeline"
SKILL = ROOT / ".claude" / "skills" / "indian-story-video"
SLUG_RE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
MAX_STORY_BYTES = 400_000

mcp = FastMCP(
    "indian-story-video",
    instructions=(
        "Makes high-quality animated story videos, vertical 9:16 by default or wide 16:9 on request, with real AI "
        "animation and narration in "
        "English, Hindi, Telugu and Tamil, for ANY story the user gives. Workflow: 1) call "
        "get_story_video_guide once and follow it exactly; 2) write the full story.json yourself from the "
        "user's story (do not ask the user to write JSON); 3) call create_story_video; 4) tell the user it "
        "runs in the background (about 20-40 min) and call video_status whenever they ask. To fix bad shots "
        "use redo_shots. Never invent file paths: report the paths video_status returns."
    ),
)


def _env() -> dict:
    """Claude Desktop starts servers with a minimal PATH; make sure node/npx (nvm) is reachable."""
    env = dict(os.environ)
    if not shutil.which("npx", path=env.get("PATH")):
        nvm = sorted(Path.home().glob(".nvm/versions/node/*/bin"), key=lambda p: p.stat().st_mtime)
        extra = [str(p) for p in nvm[-1:]] + ["/usr/local/bin", "/usr/bin", "/bin"]
        env["PATH"] = os.pathsep.join(extra + [env.get("PATH", "")])
    env["PYTHONUNBUFFERED"] = "1"
    return env


def _story_dir(slug: str) -> Path:
    if not SLUG_RE.fullmatch(slug or ""):
        raise ValueError("slug must be kebab-case: lowercase letters, digits and dashes, e.g. the-thirsty-crow")
    return STORIES_DIR / slug


def _job(d: Path) -> dict | None:
    p = d / "build" / "job.json"
    return json.loads(p.read_text()) if p.exists() else None


def _running(d: Path) -> bool:
    j = _job(d)
    if not j:
        return False
    try:
        cmd = Path(f"/proc/{j['pid']}/cmdline").read_bytes()
    except OSError:
        return False
    return b"make_video.py" in cmd and str(d).encode() in cmd


def _start(d: Path, captions: bool) -> str:
    if _running(d):
        return f"A video job for {d.name} is already running - call video_status."
    (d / "build").mkdir(parents=True, exist_ok=True)
    log = d / "build" / "make.log"
    cmd = [sys.executable, "-u", str(PIPE / "make_video.py"), str(d)]  # formats come from story.json
    if captions:
        cmd.append("--captions")
    with open(log, "w", encoding="utf-8") as f:
        p = subprocess.Popen(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             env=_env(), start_new_session=True)
    (d / "build" / "job.json").write_text(json.dumps({"pid": p.pid, "started": time.time(), "log": str(log)}))
    return f"Started video generation for '{d.name}' (log: {log})."


def _outputs(d: Path) -> list[str]:
    out = d / "out"
    if not out.is_dir():
        return []
    return [f"{f} ({f.stat().st_size / 1e6:.1f} MB)" for f in sorted(out.glob("*.mp4"))]


def _tail(log: Path, lines: int = 25) -> str:
    if not log.exists():
        return ""
    text = log.read_text(encoding="utf-8", errors="replace")[-20000:].splitlines()
    keep, last_progress = [], None
    for ln in text:  # collapse Remotion "Rendered n/m" spam to the latest line
        if ln.startswith(("Rendered ", "Encoded ", "Bundling ", "Getting composition")):
            last_progress = ln
            continue
        keep.append(ln)
    if last_progress:
        keep.append(last_progress)
    return "\n".join(keep[-lines:])


@mcp.tool()
def get_story_video_guide() -> str:
    """Rules, schema, style presets and a complete working example for writing story.json.
    Call this once before writing a new story."""
    parts = [
        "# How to write story.json for create_story_video\n",
        "Defaults for every new story (do not ask the user unless they specify otherwise):\n"
        '- "tier": "cinematic" (every shot is a real AI-animated clip), "formats": ["portrait"]\n'
        '  (["landscape"] when the user asks for a 16:9 / YouTube / wide video; both formats cost twice as much),\n'
        '  "languages": ["en","hi","te","ta"], style "anime-action" (premium anime film quality) or\n'
        '  "blockbuster-realistic" for live-action realism, or a custom style sentence.\n'
        "- 6-8 scenes, 100-115 English words of narration total (fits a 60 s Short); each scene has 1-2\n"
        '  `shots`. Every shot needs `visual` (the first frame) and `motion` (what the characters DO in the\n'
        "  next 3-8 s: run, leap, turn, grab, react - plus one camera move). Real acting, not just camera pans.\n"
        '- "effect": "none" on every scene. No magic/elemental swirls (fire, water, wind, lightning) unless\n'
        "  the story literally contains them - quality means fluid animation and great drawing, not effects.\n"
        "- Every recurring character goes in `characters` with a precise, unchanging visual description and\n"
        "  is referenced by id in each shot. Animals/people only - no copyrighted characters.\n"
        "- Narration: English first, then natural (not literal) Hindi, Telugu and Tamil in native script.\n"
        "- `moral` and `title` in all 4 languages. No on-screen text is rendered by default.\n"
        "- No gore or graphic violence (safety filters block clips): 'strikes', not 'kills'.\n",
        f"Style presets: {', '.join(STYLES)}\n",
    ]
    for name in ("story-schema.md", "story-craft.md", "art-direction.md", "languages.md"):
        p = SKILL / "references" / name
        if p.exists():
            parts.append(f"\n---\n# {name}\n" + p.read_text(encoding="utf-8"))
    ex = STORIES_DIR / "the-monkey-and-the-crocodile" / "story.json"
    if ex.exists():
        parts.append("\n---\n# Complete working example (story.json)\n" + ex.read_text(encoding="utf-8"))
    return "\n".join(parts)


@mcp.tool()
def create_story_video(slug: str, story: dict | str, overwrite: bool = False, captions: bool = False) -> str:
    """Save story.json for a NEW story and start generating its videos in the background.

    slug: kebab-case folder name, e.g. "the-thirsty-crow".
    story: the full story.json object (see get_story_video_guide).
    overwrite: replace an existing story with the same slug (its old images/clips are moved to build/old/).
    captions: burn subtitles/title/moral text into the video (default off).
    Output: one MP4 per language and format ("formats" in the story: portrait 9:16 by default, landscape 16:9),
    plus <slug>_multi_<format>.mp4 with switchable audio tracks when there is more than one language."""
    d = _story_dir(slug)
    data = json.loads(story) if isinstance(story, str) else story
    if not isinstance(data, dict) or not data.get("scenes"):
        return "ERROR: story must be a story.json object with scenes (call get_story_video_guide)."
    if (d / "story.json").exists() and not overwrite:
        return f"ERROR: story '{slug}' already exists. Use another slug, overwrite=true, or redo_shots."
    if _running(d):
        return f"ERROR: a job for '{slug}' is running - wait for it (video_status) before overwriting."
    data["slug"] = slug
    if not data.get("series"):  # an episode takes tier, languages and formats from series.json
        data.setdefault("tier", "cinematic")
        data.setdefault("languages", list(LANGS))
        data["formats"] = [f for f in data.get("formats") or [] if f in FORMATS] or ["portrait"]
    for sc in data["scenes"]:
        sc["effect"] = "none" if data.get("tier") == "cinematic" else sc.get("effect", "none")
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if len(text.encode()) > MAX_STORY_BYTES:
        return "ERROR: story.json is too large."
    if d.exists() and overwrite:  # keep old generated assets out of the way (recoverable)
        old = d / "build" / "old" / time.strftime("%Y%m%d-%H%M%S")
        for sub in ("characters", "images", "depth", "clips", "audio", "out"):
            if (d / sub).exists():
                old.mkdir(parents=True, exist_ok=True)
                shutil.move(str(d / sub), str(old / sub))
    d.mkdir(parents=True, exist_ok=True)
    (d / "story.json").write_text(text, encoding="utf-8")
    v = subprocess.run([sys.executable, str(PIPE / "validate.py"), str(d)], cwd=ROOT, capture_output=True,
                       text=True, timeout=120, env=_env())
    report = (v.stdout + v.stderr).strip()
    if v.returncode:
        return f"story.json saved but INVALID - fix and call again with overwrite=true:\n{report}"
    shots = sum(len(scene_shots(sc)) for sc in data["scenes"])
    return (f"{_start(d, captions)}\n{len(data['scenes'])} scenes, {shots} animated shots.\n"
            f"Validation:\n{report}\nCall video_status('{slug}') to follow progress.")


@mcp.tool()
def video_status(slug: str) -> str:
    """Progress of a story's video job: current step, recent log lines, finished video files."""
    d = _story_dir(slug)
    if not (d / "story.json").exists():
        return f"No story '{slug}'. Existing: {', '.join(list_story_videos_names()) or 'none'}"
    j = _job(d)
    log = Path(j["log"]) if j else d / "build" / "make.log"
    running = _running(d)
    tail = _tail(log)
    if running:
        state = "RUNNING"
    elif "Videos:" in tail:
        state = "DONE"
    elif j:
        state = "STOPPED (see log - fix the problem, then call resume_video)"
    else:
        state = "NOT STARTED (call resume_video)"
    outs = _outputs(d)
    elapsed = f", {int((time.time() - j['started']) / 60)} min since start" if j else ""
    return (f"{slug}: {state}{elapsed}\n\nFinished videos:\n" + ("\n".join(outs) or "(none yet)")
            + f"\n\nLog ({log}):\n{tail}")


@mcp.tool()
def resume_video(slug: str, captions: bool = False) -> str:
    """Restart/resume the pipeline for an existing story (finished images/clips are reused).
    Use after a stop (e.g. credits ran out) or after editing story.json narration."""
    d = _story_dir(slug)
    if not (d / "story.json").exists():
        return f"No story '{slug}'."
    return _start(d, captions)


@mcp.tool()
def redo_shots(slug: str, shots: list[str], new_image: bool = False) -> str:
    """Regenerate bad AI clips (e.g. ["s03_2", "s05_1"]) and re-render every language.
    new_image=true also redraws the keyframe images of those shots. Old files go to build/old/."""
    d = _story_dir(slug)
    if not (d / "story.json").exists():
        return f"No story '{slug}'."
    if _running(d):
        return "A job is running - wait for it to finish first."
    valid = {sh["id"] for sc in json.loads((d / "story.json").read_text())["scenes"] for sh in scene_shots(sc)}
    bad = [s for s in shots if s not in valid]
    if bad:
        return f"Unknown shot ids {bad}. Valid: {', '.join(sorted(valid))}"
    old = d / "build" / "old" / time.strftime("%Y%m%d-%H%M%S")
    old.mkdir(parents=True, exist_ok=True)
    kinds = ["clips"] + (["images"] if new_image else [])
    for sid in shots:
        for kind, ext in (("clips", "mp4"), ("images", "png")):
            for fmt in FORMATS:
                f = d / kind / fmt / f"{sid}.{ext}"
                if kind in kinds and f.exists():
                    shutil.move(str(f), str(old / f"{kind}_{fmt}_{sid}.{ext}"))
    return _start(d, captions=False)


def list_story_videos_names() -> list[str]:
    return sorted(p.parent.name for p in STORIES_DIR.glob("*/story.json"))


@mcp.tool()
def list_story_videos() -> str:
    """All stories with their status and finished video files."""
    rows = []
    for slug in list_story_videos_names():
        d = STORIES_DIR / slug
        state = "running" if _running(d) else ("done" if _outputs(d) else "not rendered")
        rows.append(f"- {slug}: {state}" + "".join(f"\n    {o}" for o in _outputs(d)))
    return "\n".join(rows) or "No stories yet."


if __name__ == "__main__":
    mcp.run()
