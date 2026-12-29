# Series: the same cast, look and voices in every episode

Use this when the owner wants episodes with recurring characters. A series keeps what never changes in one file,
`series/<name>/series.json`; an episode is a normal story (`stories/<slug>/story.json`) with `"series": "<name>"`
that holds only what is new. Episodes are made with [shorts-workflow.md](shorts-workflow.md).

## 1. Series bible (once)

`python pipeline/series.py new <name> [--format portrait|landscape|portrait,landscape]`, then fill in:

| Field | Write |
|-------|-------|
| `style` | one full sentence for the look; it never changes after episode 1 |
| `tier`, `languages`, `formats`, `budgetUsd` | `mixed`, `["te"]`, see Formats below, dollars per episode |
| `voices`, `voiceStyle` | the narrator: voice per language and who he or she is (no emotion here) |
| `characters` | the cast: `id`, `description` (exact, as in art-direction.md), `voice`, `voiceStyle` |

A cast member's `voiceStyle` says who is speaking and never changes: age, temperament, kind of voice, "natural
everyday Telugu". Show the owner the bible (cast table, look, formats, budget) and wait for a yes before drawing.

## 2. Voices, chosen by ear (once per role)

```bash
python pipeline/audition.py --name narrator                      # every voice reads a Telugu storyteller line
python pipeline/audition.py --name chintu --voices Puck,Kore,Leda,te-IN-MohanNeural \
    --text "<a real line of this character>" --style "<the character's voiceStyle>"
```

- Give the owner `voice-lab/<name>/index.html` to open and listen. The owner picks; you cannot hear.
- The page also shows measurements: pitch (low = deep), speed, and "match" (how exactly a transcription of the take
  equals the line). A red match means words were swallowed or changed. These numbers find faults, not the best voice.
- Gemini voices (`gemini:<Name>`) act: they follow `voiceStyle` and `emotion`. Edge voices (`te-IN-MohanNeural`,
  `te-IN-ShrutiNeural`, the multilingual ones) are free and clear but read every line the same way.
- Each Gemini take counts against the daily voice-line limit: audition 4-8 voices per role, not all 30.
- Audition with a line the character would really say, in the emotion that matters most for the role.
- Write the winner into `series.json`. After episode 1 a cast voice never changes.

## 3. Cast sheets (once)

`python pipeline/gen_images.py stories/<episode-1> --characters-only` draws the cast into
`series/<name>/characters/`. Look at every sheet and get the owner's yes. Every later episode, in either format,
uses these files: the same face each time and nothing more to pay. `--force` never redraws them; to redo one, delete
its file (and expect the character to look a little different from older episodes).

## 4. Each episode

`python pipeline/series.py episode <name> <slug> [--scenes 24]` creates the next numbered episode. Write only the
title, the scenes and guest characters (people who appear in this episode only).

- Narrator scene: `"emotion": "low and gripping, then amazed"`. The series `voiceStyle` is put in front of it.
- A cast member speaks: `"speaker": "chintu", "emotion": "panicked whisper"`. Voice and base style come from the cast.
  If the speaker is seen talking, the scene also needs `"animate": true`, the line in `motion` and a `speech` window,
  exactly as in shorts-workflow.md.
- A scene's own `voiceStyle` still replaces everything (for a one-off voice).
- `python pipeline/series.py status <name>` lists cast, voices, sheets and episodes.

## 5. Formats: portrait and landscape

| | `portrait` (9:16) | `landscape` (16:9) |
|---|---|---|
| For | Shorts, Reels | normal YouTube videos, TV |
| Length | up to 60 s, 10-12 scenes | any; about 10 scenes per minute |
| Picture | subject in the upper two-thirds | subject off-centre, room on both sides, wide establishing shots |

- Set `"formats"` in `series.json`; one episode can differ with its own `"formats"` (a long 16:9 special).
- Every script takes the formats from there. `make_video.py` renders all of them; `thumbnail.py`, `check.py video`
  and, when a story has both formats, `sync.py` need `--format landscape` for the wide version.
- Pictures and clips are made per format, so both formats cost about twice one. With both, the landscape picture is
  redrawn from the portrait one, so the two versions show the same moment.
- Cheapest: one format per episode. Offer both only when the owner asks, and quote `cost.py` first.

## 6. Keeping an episode cheap

About four fifths of the money is AI clips ($0.07 per second at 720p, per format); pictures are $0.05 each.

- `python pipeline/cost.py stories/<slug>` before every paid step: price of the whole episode, what is still to pay,
  and each clip from most to least expensive. Over `budgetUsd` it fails, and `make_video.py` stops before paying.
- A clip is as long as its scene's voice plus 1.5 s, at least 4 s. Keep the line of an animated scene short (about
  35 Telugu letters gives a 6 s clip) and put long narration on stills.
- Animate only what must move: every on-screen speaker and the 2-3 key actions. Four clips carry a 60 s episode.
- Guests cost a sheet each; use the cast where the story allows.
- Look at every picture before animating it: a clip made from a faulty picture is paid twice.
- Redone pictures and clips are not in the estimate. Say so when quoting.
