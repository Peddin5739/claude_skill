#!/usr/bin/env bash
# One-time setup: Python venv for the pipeline + Remotion engine dependencies.
set -euo pipefail
cd "$(dirname "$0")"

command -v python3 >/dev/null || { echo "python3 is required"; exit 1; }
command -v npm >/dev/null || { echo "Node.js 18+ (npm) is required"; exit 1; }

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
.venv/bin/pip install --quiet --upgrade pip
.venv/bin/pip install --quiet -r requirements.txt

.venv/bin/python pipeline/depth.py --setup   # depth model for living pictures, 99 MB, once

(cd engine && npm install --no-fund --no-audit)

echo
echo "Setup complete. Next:"
echo "  source .venv/bin/activate"
echo "  export GEMINI_API_KEY=...   # and/or OPENAI_API_KEY=..."
echo "  python pipeline/new_story.py my-story"
