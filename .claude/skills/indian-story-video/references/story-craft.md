# Story Craft — Indian Stories, Mythology & Life Lessons

## Formats

| Format | Length | Scenes | English words | Seconds per scene |
|--------|--------|--------|---------------|-------------------|
| Short / Reel (9:16) | 45-60 s | 6-8 | 100-115 | 5-8 |
| YouTube (16:9) | 3-8 min | 25-60 | 450-1200 | 6-10 |

Edge TTS at `voiceRate: +8%` speaks ~2.6 English words/second. Hindi/Telugu/Tamil usually run
15-30% longer than English, and scene timing follows the **longest** language — so keep English tight
(≤ 115 words for a Short). render.py prints per-scene seconds when a Short exceeds 60 s.

## Short structure (60 seconds)

1. **Hook (scene 1, 0-3 s)** — open on conflict or a question, never on "Once upon a time".
   - "A crocodile wanted to eat his best friend's heart."
   - "Why did a tribal boy cut off his own thumb for a teacher who rejected him?"
2. **Setup (1-2 scenes)** — who, where, what they want.
3. **Turn (2-3 scenes)** — the problem, trick, test or betrayal.
4. **Climax (1 scene)** — the clever answer, sacrifice or reveal. Strongest image of the video.
5. **Resolution (1 scene)** — consequence in one line.
6. **Moral (end card)** — one short sentence, universal, positive phrasing where possible.

Long form adds: a cold-open hook, chapter beats, one line of context (source, era) and a
closing reflection that connects the lesson to modern life.

## Narration style

- Spoken, warm, grandparent-storyteller voice. Short sentences (≤ 14 words). Present tense works well.
- One idea per scene. Narration describes what the viewer sees *now*.
- Use names sparingly; prefer "the monkey", "the king" after the first mention.
- Dialogue in quotes is fine — keep it to one line.
- No filler ("In this video..."). No "Like and subscribe" inside the story.

## Story sources (pick authentic versions)

| Collection | Notes |
|------------|-------|
| Panchatantra (Vishnu Sharma) | 5 books: Mitra-bheda, Mitra-labha, Kakolukiya, Labdhapranasham, Apareekshitakarakam. Animal fables with nested tales. |
| Hitopadesha (Narayana) | Panchatantra-like, more explicit morals. |
| Jataka tales | Past lives of the Buddha; often animal heroes (monkey king, golden deer, hare in the moon). |
| Tenali Rama | Wit at Krishnadevaraya's court, Vijayanagara (16th c.). |
| Akbar-Birbal | Wit at the Mughal court (16th c.). |
| Vikram-Betaal (Baital Pachisi) | 25 riddle stories; end each with the riddle. |
| Ramayana (Valmiki) | Use Valmiki for core events; mention regional versions when they differ. |
| Mahabharata (Vyasa) | Ekalavya, Karna, Abhimanyu, Yaksha Prashna, Bhishma's vow, etc. |
| Puranas | Ganesha, Prahlada, Dhruva, Markandeya, Samudra Manthan. |
| Saints & poets | Kabir, Tulsidas, Meera, Thiruvalluvar (Thirukkural), Annamacharya, Vemana. |
| Historical figures | Ashoka, Chanakya, Shivaji, Rani Lakshmibai, APJ Abdul Kalam, Vivekananda. Facts must be verifiable. |

## Accuracy and respect (non-negotiable)

- Mythology: keep canonical events, names and relationships. If unsure of a detail, say "In one version...".
- Deities are shown with reverence: correct iconography (see art-direction.md), never comic, never harmed on screen.
- Historical figures: no invented quotes presented as real. Dates/places must be correct.
- Avoid caste, regional or religious stereotyping. Present all traditions respectfully.
- Kid-safe: violence is implied, not shown (Ravana's fall = arrow of light, not gore).
- Public domain: the ancient texts are public domain; specific modern translations, comics
  (e.g. Amar Chitra Katha artwork) and films are not — retell in your own words and own visuals.

## Morals

Good morals are short, active and universal:
- "Presence of mind can save you from any danger."
- "A true student's devotion is the greatest gift."
- "Choose friends wisely; trust is earned."
Avoid preachy or fear-based morals.

## Hook bank

- "What would you do if [dilemma]?"
- "This [animal] fooled a [stronger animal] with just one sentence."
- "[Hero] had one chance to [goal]. He failed — on purpose."
- "5,000 years ago, a [person] asked a question nobody could answer."
- "The smallest [creature] in the forest defeated the [biggest]."

## Titles and metadata (tell the user after rendering)

- Title ≤ 60 chars, curiosity + source: "The Crocodile Who Wanted a Monkey's Heart | Panchatantra"
- Localised titles in hi/te/ta from `story.json > title`.
- Hashtags: #Panchatantra #MoralStories #IndianMythology #KidsStories #Shorts
