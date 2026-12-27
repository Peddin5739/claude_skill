#!/bin/bash
# record.sh : all voices, both languages, eight workers (finished takes are kept in build/voice_raw and cost nothing again)
cd "$(dirname "$0")/../.."; S=stories/the-last-over
.venv/bin/python - > $S/build/groups.txt <<'P'
import json
i=[x["id"] for x in json.load(open("stories/the-last-over/story.json"))["scenes"]]
for k in range(4): print(",".join(i[k::4]))
P
for l in te hi; do n=0; while read -r g; do n=$((n+1)); .venv/bin/python pipeline/gen_voice.py $S --lang $l --only "$g" > $S/build/rec_${l}_$n.log 2>&1 & done < $S/build/groups.txt; done; wait
grep -hE "failed|ERROR|limit" $S/build/rec_*.log; ls $S/audio/te/*.json $S/audio/hi/*.json | wc -l
