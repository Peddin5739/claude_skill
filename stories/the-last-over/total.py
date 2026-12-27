import json
from pathlib import Path
D=Path(__file__).resolve().parent; s=json.load(open(D/"story.json")); o={}
for l in ("te","hi"):
    t=0
    for x in s["scenes"]:
        f=D/f"audio/{l}/{x['id']}.json"
        if not f.exists(): print("missing",l,x["id"]); continue
        m=json.loads(f.read_text()); v=m.get("voiceEnd",m["speechEnd"]); d=max(x.get("seconds",0),v+x.get("tail",0)+.33); t+=d; o.setdefault(x["id"],[]).append(round(d,1))
    print(l,f"{int(t//60)}:{t%60:04.1f}")
print(o)
