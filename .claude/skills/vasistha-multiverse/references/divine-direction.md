# Divine direction: voice, music, people, places

The owner's text (2026-12-30). The goal: the viewer feels real spiritual awe, as if sitting in ancient Ayodhya.
Read it before the first recording, song or picture of an episode, and go through the list in section 5.

**Where the text met something the owner had said earlier, the earlier wish stays:**

| The text says | What holds | The owner's own words |
|---|---|---|
| Vasistha has a small kumkum bottu in his ash lines | three vibhuti lines, **no bottu**; other rishis do have the small dot | "why vasista has bottu, only rama i said" |
| Rama has a chandan-kumkum tilak | exactly the tilak from the owner's picture, and blue skin | "rama has to be like this" |
| *damaru*, *mridangam*, *veena*, *sitar* | yes, but slow, soft and one note at a time | "that crap background noise, ta ta ta" |

Two things image models cannot do: Sanskrit letters in a mandala come out as fake letters, so mandalas and *yantras* have shapes only. And
Vasistha's eyes are never called "luminous" (they came out white and blind), but "dark brown with a small warm light".

## 1. Voices

Nobody sounds like a podcast, an advertisement or a YouTuber. Voice, speed and pitch are locked in `voices.json` and stay the same in every
intro, line and outro. How each one acts stands in `series.json`; a scene only adds its feeling with `emotion`.

| Who | Must feel like | Write the line so |
|---|---|---|
| **Rama** | *Narayana* speaking through a prince of 16: serene, soft yet commanding, never in a hurry, no teenage worry or excitement | short clauses, `...` between them (a breath of 0.4-0.6 s), one question that stays in the mind |
| **Vasistha** | a living *Brahmarishi* telling the *Ramayana*: rich baritone, grandfather's kindness, great power | flowing sentences with the rhythm of a *Purana*, Sanskrit words spelled so that they are spoken right |
| **Narrator** | deep, grounded, full of reverence and mystery | never sensational, no clickbait |
| **Kings, queens, sages** | royal calm, the feeling (*bhava*) carries the line | respectful forms, no slang, no street talk |

- Simple words, noble manner: everybody must understand the line, nobody may sound casual.
- **The voices are settled and stay exactly as in the trailer** (owner, 2026-12-30, after new directions, an echo and seven other speakers for Rama:
  "dont change any thing existing voices are good"): Rama `gemini:Achird`, Vasistha `gemini:Orus`, narrator `gemini:Algenib`, with the directions that
  stand in `series.json`, no echo. Do not try or offer other voices unless the owner brings it up. The table above is for writing the lines.
- Rama's voice is young and light (172 Hz). The direction "like a god speaking to his devotees" made him 115 Hz, like a grown man, so never write god,
  deep, low or powerful into his `emotion`; "softly and kindly, slow" works.

## 2. Music

It has to bring *bhakti*, wonder and goosebumps. Real recorded instruments only: no thin synthetic pads, stock loops or digital drums.
The rules in `SKILL.md` section 4 (clean, calm, nothing quick) stand above everything here.

- **Always underneath:** a warm *tanpura* in C as one smooth hum, never single plucks.
- **Melody:** *bansuri*, *esraj* or *sarangi* with long gliding notes. *Rudra veena* or *sitar* only as single slow notes that ring out.
- **Power:** temple gong, distant *shankha*, low male choir humming *Om*. *Damaru* or *pakhawaj* only as a slow heartbeat, at most one soft stroke a
  second, a few seconds long, never faster, never a roll.
- One song never plays over another: different keys sound sour.

| Moment | Sound | Song |
|---|---|---|
| Terrace, Rama and Vasistha talk, outro | tanpura hum, slow soulful bansuri, far night wind | `c.mp3` |
| The other world, danger | low dark strings | `b.mp3` |
| Going into an illusion | esraj swells, slow damaru heartbeat, then the Mandala Fracture: **one** clean glass break and one deep bass note | `darbari.mp3`, raga *Darbari Kanada* |
| Suffering, loss, the truth sinks in | one sarangi (or slow veena), no drums, much silence | `shivaranjani.mp3`, raga *Shivaranjani* |
| Divine reveal, title card | **1.0 second of complete silence**, one heavy temple gong, then a deep shankha and low brass swell | `reveal.mp3`: gong, conch, strings |

These songs are bought and free for every episode: `darbari.mp3`, `shivaranjani.mp3` and `reveal.mp3` in `stories/five-minute-life/music/`, plus
`life.mp3` for family and passing years. Their clean parts are listed in `SKILL.md`, section 4. For another song (`lyria-4`, $0.10, into the episode's quote)
write the cue like those in `make_music.py`: instrument, raga, "tanpura hum in C", long notes, then its `CLEAN` sentence; where a gong or choir is
wanted, take "no bells" and "no voices" out of that sentence. Listen to it from start to end and note its clean parts in `SKILL.md`.

**Levels:** music 20 dB below the voice while somebody speaks (18 to 22), rising smoothly to 10 dB below at crossings and the title: `UNDER, ALONE = -20, -10`
in `make_sound.py`. The loudest syllable of the finished video should lie around -3 to -1 dB; the trailer has -3, `gen_voice.py` brings every line there by itself.

## 3. People: as in the scriptures

*Valmiki Ramayana*, *Puranas* and *Yoga Vasistha* decide, not fantasy art. The viewer should feel respect at first sight.

**Forehead mark first**, within the first 25 words of `description` and in `mark`. No bare forehead, ever.

| Who | Mark | Dress and ornaments |
|---|---|---|
| Rama, Vasistha | see the table in `qa-guardrails.md` | fixed in `series.json` |
| Other rishis | horizontal vibhuti lines, small chandan-kumkum dot | bark-brown or ochre cotton, *yajnopavita* (sacred thread), *rudraksha* or *tulasi* mala, *jata* |
| Kings, warriors | bold royal kumkum-chandan tilak | silk *dhoti*, *uttariya*, *keyura* (armlets), *kundala* (earrings), a carved Indian *kiritam* for a ruling king |
| Queens | red bottu, *sindoor* when married | silk sari, gold and flowers in the hair |
| Goddesses | red bottu, signs from the table in `art-direction.md` | Saraswati: white sari, veena, swan, lotus |
| A king living another life (Lavana) | the same tilak, worn and faded | poor clean cotton, no gold |

- **Never:** European armour, leather straps, modern haircuts, typical anime clothes or hair.
- **Bearing:** upright, calm, kind eyes. *Jnana mudra* or *anjali mudra* where a hand is free; then count the fingers in the picture.
- **Tejas:** a soft natural golden light along head and shoulders for Rama, Vasistha and deities. Never neon, never a laser line, no ring like a lamp.

## 4. Places: a living sacred world

Put two or three of these into every `visual`, always with the light:

- **Ayodhya and palaces:** hand-carved sandstone pillars, open pillared courts above the *Sarayu*, brass *deepams*, thin sandalwood smoke, moonlight or golden hour.
- **Ashrams and forests:** old banyan trees, smoke of the *homa* fire rising into mist, stone river steps, warm morning sun rays through the leaves.
- **Other worlds, the cosmos:** strange but always Vedic: interlocking golden *yantras* without letters, floating temples in deep indigo nebulae, lotus petals, stardust. Never cyberpunk.
- **Light:** lamp fire, silver moon, saffron dawn or dusk; a few floating dust motes or embers. The other world keeps its own cold colours (`SKILL.md`,
  section 3), with one small warm light in it.

## 5. Before anything is paid

1. [ ] Rama's lines are calm and full of breath, Vasistha's have the rhythm of a rishi. No slang, no clickbait.
2. [ ] Every song: real Indian instruments, slow, nothing quick, clean parts noted.
3. [ ] Every person: mark in the first 25 words, dress from the table, bearing, soft golden light.
4. [ ] Every place: Indian architecture or nature by name, a warm light, no letters.
5. [ ] After the first recordings: listen to one line of Rama and one of Vasistha before the rest is made, then `voice_lock.py`.
