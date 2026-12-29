# Art Direction

## Style presets (`story.json > style`)

The style string is prepended to every image prompt (`STYLES` in `pipeline/common.py`). Use the preset id or write
a custom style sentence.

| id | Look | Best for |
|----|------|----------|
| `storybook-3d` (default) | Soft 3D animated-film look, expressive faces, warm rim light | Panchatantra, Jataka, kids |
| `indian-comic` | Bold ink outlines, flat vibrant colours, classic Indian comic-book panels (original art) | Epics, Tenali, Birbal |
| `miniature` | Mughal/Rajput miniature painting, gold borders, flat perspective, jewel tones | Akbar-Birbal, royal courts, history |
| `pattachitra` | Odisha Pattachitra: bold red/yellow, ornate borders, stylised eyes | Jagannath, Krishna lila |
| `madhubani` | Mithila painting: line-filled figures, fish/peacock motifs, no empty space | Folk tales, Sita |
| `watercolor` | Gentle watercolor, paper texture, pastel | Saints, poets, reflective stories |
| `cinematic` | Photoreal epic film still, volumetric light, 35mm | Long-form epics, historical figures |
| `blockbuster-realistic` | Photoreal live-action superhero-blockbuster frame, teal-orange grade, VFX-quality | `cinematic` tier: Mahabharata/Ramayana battles, avatars |
| `anime-action` | Premium Japanese action-anime feature frame, cel shading, painterly elemental effects | `cinematic` tier: action, youth audience, any fable |

Keep ONE style for the whole story. Do not put studio or franchise names in prompts — describe the look.

## Character sheets (consistency)

Each `characters[]` entry produces `characters/<id>.png`: a full-body reference on a plain background.
That image is passed with every scene that lists the character. Descriptions must be concrete:

```
"description": "young grey langur monkey, cream face, big amber eyes, long curled tail, small red cloth band on left wrist"
```

Include: species/age/build, skin or fur colour, face, hair, clothing colours, one unique prop or mark.
Never change these words between scenes.

## Deity and epic iconography (get these right)

| Figure | Must have |
|--------|-----------|
| Rama | Blue/dark skin, bow (Kodanda), quiver, yellow dhoti, crown, calm face |
| Sita | Red/yellow saree, gentle, jewellery, often with lotus |
| Lakshmana | Fair, bow, similar dress to Rama, younger |
| Hanuman | Vanara with monkey face, mace (gada), red/orange body or saffron dress, strong |
| Krishna | Blue skin, peacock feather in crown, flute, yellow pitambara |
| Shiva | Blue throat, crescent moon & Ganga in matted hair, trident, damaru, snake, tiger skin |
| Ganesha | Elephant head, one broken tusk, modak, mouse (Mushika), four arms |
| Durga | Lion/tiger mount, many arms with weapons, red saree |
| Saraswati | White saree, veena, swan, lotus |
| Lakshmi | Red saree, lotus, gold coins, elephants |
| Arjuna | Gandiva bow, chariot with Hanuman flag |
| Karna | Golden armour (kavacha) and earrings (kundala) |

## Scene prompt formula (`scenes[].visual`)

`[shot type] of [subject + action frozen in time], [setting with Indian specifics], [lighting/time of day], [mood]`

- Shot types: extreme wide, wide, medium, close-up, low angle, over-the-shoulder, bird's-eye.
- Indian specifics: banyan/peepal/jamun trees, lotus pond, ghats, temple gopuram, mandapa, village huts with
  thatched roofs, rangoli, diyas, marketplace, Vijayanagara stone ruins, Mughal arches, monsoon clouds.
- Vary shot types between consecutive scenes (wide → close-up → medium).
- Leave the lower third calm (captions sit there) — mention "subject in upper two-thirds of frame" for portrait.
- The generator automatically adds "no text, no letters, no watermark".

## Camera moves (`scenes[].camera`)

| camera | Feeling | Use for |
|--------|---------|---------|
| `zoom-in` | Focus, tension | Reveals, decisions, close-ups |
| `zoom-out` | Context, ending | Establishing, resolution |
| `pan-left` / `pan-right` | Travel, time passing | Journeys, wide landscapes |
| `pan-up` | Awe, divinity | Gods, mountains, temples |
| `pan-down` | Descent, sadness | Falling, loss |
| `push-in-left` / `push-in-right` | Dynamic, action | Chases, arguments |
| `static` | Calm (still breathes slightly) | Dialogue |

## Effects (`scenes[].effect`)

Procedural overlays rendered in Remotion (free, no API):

| effect | Look |
|--------|------|
| `none` | — |
| `fireflies` | Glowing drifting dots — night forest, magic |
| `petals` | Falling marigold/rose petals — celebration, divine blessing |
| `dust` | Floating golden motes — afternoon sun, memories |
| `rain` | Monsoon streaks — sadness, storms |
| `mist` | Drifting fog — river, mystery, dawn |
| `diya` | Warm flickering lamp glow — night, homes, temples |
| `divine` | Rotating light rays + glow — gods appearing, enlightenment |
| `embers` | Rising sparks — war, anger, fire |
| `water` | Shimmering ripple light — rivers, ponds |
| `smoke` | Slow rising smoke — fire, ash, battle |
| `light` | Sun rays from the top left — morning, temples |

With `"living": true` pictures have depth: `mist`, `smoke`, `rain` and `light` then lie behind the people, not over them.

## Transitions (`scenes[].transition`, into the NEXT scene)

`fade` (default), `slide` (time skip / place change), `wipe` (chapter change), `flip` (twist), `none` (hard cut for shock).

## Motion clips (Gemini Omni)

`motion-comic` tier: mark at most 1-3 scenes per Short with `"animate": true` plus a `motion` sentence.
Best: subtle, continuous motion. Avoid complex multi-step action and talking mouths.

## Cinematic shots (`tier: "cinematic"`)

Split each scene into `shots` (each becomes its own keyframe image + AI video clip, hard-cut in sequence):
- Calm/dialogue scene: 1 shot. Action, reveal or twist: 2-3 shots. Keep shots 3-8 s; longer shots
  drift off-model.
- Classic coverage pattern: wide/establishing → close-up reaction → action/impact.
- Shot `visual` = the FIRST frame. Shot `motion` = what happens in the next 3-8 s:
  `[subject action] + [secondary motion: hair, cloth, water, particles] + [camera move] + [pacing]`
  e.g. `"Hanuman crouches then launches into the sky, dust and stones blast outward, his tail streams behind, camera whips up following him, slow motion at the peak"`.
- One clear action per shot. No talking mouths, no on-screen text, no gore (safety filters block it).

Anime-action = top-tier anime film *production quality* (clean line art, fluid character animation,
painted backgrounds, cinematic lighting) - NOT a copy of any show's powers. Never add fire/water/wind
swirls, breathing-technique effects or magic unless the story literally contains them. Use: extreme eye
close-ups for shock, whip pans, low hero angles, slow-motion at the key moment, dramatic backlight.
In cinematic tier set every scene `"effect": "none"` (overlay particles are ignored on AI clips anyway).

Blockbuster-realistic techniques: slow-motion hero moments, shallow depth of field, practical fire and
dust, low-angle hero shots, sweeping crane and drone moves, sun flares, rain and sparks.
