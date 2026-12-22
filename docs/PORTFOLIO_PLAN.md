# Portfolio Website Plan: Pixel-Art Japanese Cafe (2D, Single Screen)

## 1. Concept
A non-scrollable, full-viewport, 2D pixel-art Japanese cafe seen from the front. The whole cafe is visible at once. A barista brews coffee in a continuous loop while lo-fi jazz plays (the visitor can play or pause it). Cherry blossom petals fall slowly and one or two cats wander or wait by the pavement. Everything meaningful is clickable and opens a pixel-styled panel.

**Master image (the layout to follow):** [cafe-master.png](./reference/cafe-master.png) (1365×768). The earlier [cafe-v1-isometric.png](./reference/cafe-v1-isometric.png) is superseded and kept only as a style reference.

![Master cafe scene](./reference/cafe-master.png)

## 2. Screen layout (four horizontal layers, back to front)

| Layer | Contents |
|---|---|
| **1. Nav bar** (top) | Pixel-styled bar: About, Skills, Experience, Projects, Links, plus the jazz play/pause button. Mirrors the clickable objects in the scene. |
| **2. Back wall** (top layer of the cafe) | Chalkboard menu (Skills), framed certificates and "Experience" sign, coffee jar shelf, "Links & Socials" board, window with Tokyo Tower and sakura (day/night toggle), paper lanterns, noren curtain, hanging plants. |
| **3. Counter** (middle layer) | Commercial espresso machine, grinder, the barista in a continuous pour-over loop, cups and coffee gear, bean bags, record player, maneki-neko. The tabletop spans the full screen width, with a glass display case of food on it ("desserts" = projects). |
| **4. Street** (bottom layer) | Pavement and road, falling petals (drawn across all layers), red postbox (Contact), A-frame sign, bonsai, 1–2 cats that walk by, sit, or wait for food. |

## 3. Hotspot map (CV content → objects)

| Object | Section | Content |
|---|---|---|
| Barista (stylized, bearded, cap) | About Me | Senior Consultant, 7 yrs, backend, event-driven, cloud-native. Moving toward AI architecture and Evals. |
| Chalkboard menu | Skills | "Menu" categories: Backend (Python, FastAPI, Flask, Django), Data and Streaming (Kafka, Postgres, MySQL, Redis, Snowflake), Cloud and DevOps (AWS, Terraform, Docker, CI/CD), AI (Claude, Evals, Agentic, Context Engineering) |
| Coffee jar shelf, one jar per employer | Experience | Thoughtworks/MontyCloud, Pluralsight, Deloitte, TCS. Each opens a timeline card with highlights and metrics. |
| Glass food display case | Projects | One dish per project: MSP Billing Platform (Pricing Plans, Billing Transfer), WAFR queue-driven execution control (33k+ invocations, ~90% DB CPU), FIX→Protobuf Kafka services, Pluralsight Reporting APIs, CUR/Redshift pipeline |
| Framed certificates | Certifications | AWS Cloud Practitioner, Certified API Designer, 3 Anthropic Claude certs |
| Maneki-neko | Impact stats | 90%+, 75%, 60%→95% coverage, 30+ APIs, as a count-up |
| "Links & Socials" board | Links | LinkedIn, X, Credly, GitHub, resume download |
| Red postbox / A-frame sign | Contact | Email and message links |
| Window | Easter egg | Day/night toggle |
| Noren curtain | Languages | Hindi, English, Marathi |
| Cats | Easter egg | Click or tap to "feed" them (hearts and a meow) |
| Record player / nav button | Audio | Play/pause jazz |

### Master image hotspot map
Approximate boxes in the 1365×768 master image (x1,y1 → x2,y2). Store them as percentages so they scale. Refine them once the layers are cut.

| Hotspot | Box | Opens |
|---|---|---|
| Nav tabs: About / Skills / Experience / Projects / Links & Contact | y 15–55; x 238–886 | Same panels as the objects below |
| Jazz BGM play/pause | 1050,15 → 1340,55 | Toggles audio |
| "About Me" sign and entrance | 108,218 → 285,260 (sign), 40,190 → 400,600 (door) | About Me |
| Barista | 590,310 → 705,470 | About Me (short bio) |
| Skills chalkboard | 428,213 → 538,372 | Skills |
| Experience sign and certificate frame | 565,235 → 680,340 | Experience timeline and certifications |
| Coffee jar shelf | 690,235 → 885,340 | Experience (one jar per employer) |
| Maneki-neko | 535,415 → 590,495 | Impact stats |
| Record player | 893,355 → 975,430 | Jazz play/pause |
| Glass food case | 755,472 → 975,578 | Projects ("dishes") |
| Projects notice board (right wall) | 1245,283 → 1330,440 | Projects |
| Projects stand (street) | 415,510 → 555,675 | Projects |
| Laptop on counter | 1105,430 → 1195,495 | Links (GitHub, LinkedIn, X, Credly) |
| Open book | 1200,465 → 1255,498 | Resume / CV download |
| Red postbox | 320,435 → 395,665 | Contact (email) |
| Signpost | 90,500 → 170,680 | Quick nav |
| Lounge area with bean bags | 1000,190 → 1240,440 | Languages and "Now" (currently building/learning) |
| Cats | 835,585 → 1050,680 | Easter egg: feed them (hearts, meow) |

### Fixes needed in the master image
- The Experience wall sign reads "Expensse" and "Certificate" is cut off. Fix them in the image or overlay real text.
- The chalkboard lists only six skills. The full list goes in the panel.
- There is no "Links & Socials" board in this version, so Links live on the laptop and the nav.

## 4. Tech plan
- **Rendering:** the master image is AI-generated pixel art, so it is not on a true pixel grid. Don't use integer-scale rendering. Use a 16:9 stage (`object-fit: contain`, letterboxed with the wall/pavement colour) scaled to the viewport with `image-rendering: pixelated` or smooth scaling, whichever looks better. `overflow: hidden`, no scroll. Hotspots are percentage-positioned over the stage.
- **Animated media:** the generated video ([cafe-master-source.mp4](./reference/cafe-master-source.mp4)) animates the whole scene, so it becomes the live background. See section 5 for the pipeline and the issues found. The HTML nav bar, hotspots, panels and audio sit on top of it.
- **Stack:** Vite + TypeScript, with plain DOM/CSS for the stage, nav, hotspots and panels (no PixiJS needed now that the video carries the animation). Add a small canvas layer only if extra petals or the day/night tint are wanted later.
- **Optional code-driven extras:** a few petals over the panels, hearts when a cat is clicked, hover pulses on hotspots.- **Audio:** the video's own audio track is stripped. Jazz is a separate royalty-free loop (verify the license) controlled by the nav Play/Pause button. Autoplay is blocked until a user gesture, so default to paused. Remember the choice in `localStorage`.
- **Interaction:** hover outline and cursor change on hotspots, click opens a panel, Esc closes it.
- **Accessibility and fallbacks:**
  - Keyboard-focusable hotspots, plus a hidden, semantic HTML list of all content for screen readers and SEO.
  - `prefers-reduced-motion` pauses animation and petals.
  - Phones in portrait get a "rotate your device" hint plus a simple 2D list fallback.
- **Content:** all text lives in a single `content.json`, separate from the scene code.
- **Hosting:** Vercel or GitHub Pages.

### Phases
1. Prepare the video: loop fix, watermark removal, web encodes, poster (section 5).
2. Scaffold the stage: video background, real HTML nav, percentage hotspots with hover labels.
3. Tab screens in the shared design language (section 6), starting with Experience timeline.
4. Audio, certifications with Credly badges, deep links, polish.
5. Accessibility, mobile fallback, performance and deploy.

## 5. Video → website pipeline

### What the video contains (checked)
| Property | Finding | Consequence |
|---|---|---|
| Format | 1280×720, 24 fps, 10.03 s, H.264, 4.4 MB | Same 16:9 aspect as the master image, so the hotspot percentages carry over. 720p will look soft on large screens. |
| Loop | First and last frames differ (SSIM 0.948: cats and petals move) | A plain `loop` attribute pops at the seam. Fix with a crossfade (below). |
| Baked-in UI | The nav bar is part of the video | Cover it with a real HTML nav bar (crisp text, working links) of the same look. |
| Watermark | Gemini sparkle at the bottom right of the road | Remove with `delogo` or crop slightly. Verify on the final export. |
| Audio | Has a stereo AAC track | Strip it. Use a separate jazz file with the Play/Pause button. |
| Camera | Small drift between frames | Keep hotspot boxes a bit generous, and don't align tiny targets pixel-exactly. |
| Cats | They move around | Use one wide cat hotspot (835–1050 × 585–680 in master coordinates). |
| Baked-in text | Signs and chalkboard are part of the video | Check the Experience sign typo ("Expensse") in the video. If it's there, regenerate or cover it with a plate. |

### Prepare the assets
Seamless 9 s loop (1 s crossfade of the tail into the head), no audio, plus web encodes. Tested with a static ffmpeg build: about 1.1 MB MP4 and 0.9 MB WebM, loop-seam SSIM improved to 0.969.
```bash
ffmpeg -i cafe-master-source.mp4 -an -filter_complex \
"[0:v]delogo=x=1200:y=655:w=70:h=50,split=3[a][b][c];\
[a]trim=1:9,setpts=PTS-STARTPTS[m];\
[b]trim=9:10,setpts=PTS-STARTPTS[t];\
[c]trim=0:1,setpts=PTS-STARTPTS[h];\
[t][h]xfade=transition=fade:duration=1:offset=0[x];\
[m][x]concat=n=2:v=1:a=0[v]" -map "[v]" \
-c:v libx264 -crf 24 -preset slow -pix_fmt yuv420p -movflags +faststart cafe-loop.mp4
ffmpeg -i cafe-loop.mp4 -c:v libvpx-vp9 -crf 34 -b:v 0 -row-mt 1 cafe-loop.webm
```
If the crossfade ghosts the cats too much, regenerate the video using the same image as both first and last frame.

### Using it in the page
- `<video autoplay muted loop playsinline preload="auto" poster="cafe-master.png">` with WebM first and MP4 as fallback. The poster gives an instant first paint and covers iOS Low Power Mode, where autoplay can be blocked.
- Stage: 16:9 container, `object-fit: contain`, letterboxed with a wall/pavement colour. No page scroll.
- Hotspots: absolutely positioned buttons using percentages from the table in section 3, with hover outline and a pixel-font label tooltip.
- When a tab screen opens, the video keeps playing behind it, slightly dimmed. The barista and cats stay alive.
- `prefers-reduced-motion`: show the poster only. Offer a "Pause scene" toggle.
- Quality: for large monitors, upscale to 1080p (for example Real-ESRGAN) or regenerate at 1080p. Keep the file under about 3 MB.

## 6. Tab screens and design language
Every tab opens a full-screen panel over the live cafe. The panel and the nav share one visual system, taken from the image.

- **Style tokens:** cream paper (nav bar and panel body), dark-wood frames and borders, teal for accents (noren, tiles), warm lantern gold for highlights, red (postbox) only for small emphasis. Sample the exact hex values from `cafe-master.png` when scaffolding and keep them in CSS variables.
- **Font:** one pixel/bitmap font everywhere (nav, panels, labels, buttons). Candidates: Pixelify Sans or Silkscreen. Pick the one closest to the nav text in the image. Body text must stay readable (about 16 px or larger).
- **Components:** wooden tab buttons with an active state, cream cards with a dark-wood border and hard pixel shadow, chalkboard-style blocks for skills, small pixel icons. No smooth gradients or rounded modern UI.
- **Behavior:** open with a short slide/fade, Esc or a close button returns to the cafe, tabs switch in place, URL hash per tab (`#experience`) so the browser back button and shared links work. The page itself never scrolls. Long content scrolls inside the panel.

### Tabs
| Tab | Layout |
|---|---|
| **About** | Short bio card, "now" line (building and learning), languages, quick facts. |
| **Skills** | Chalkboard "menu" with grouped items (Backend, Data and Streaming, Cloud and DevOps, AI, Craft). Certifications sub-section (below). |
| **Experience** | Own full tab screen with a moving timeline (below). |
| **Projects** | A "display case" grid of dish cards, one per project: problem, approach, stack, impact. |
| **Links & Contact** | LinkedIn, X, Credly, GitHub, email and resume download as link cards (laptop and postbox hotspots open this). |

### Experience timeline
- Horizontal wooden rail with a lantern or coffee-cup node per role, oldest to newest: TCS (2019) → Deloitte (2022) → Pluralsight (2023) → Thoughtworks/MontyCloud (2025–26).
- It moves: drag, arrow keys, mouse wheel or prev/next buttons slide the rail, and the active node scales up and expands into a card. A small marker (a coffee drop or the cat) travels along the rail between nodes.
- Each card shows the role, dates, location, domain, 3–4 highlights with metrics, and skills tags.
- Thoughtworks is one node containing its engagements as a mini sub-timeline (AWS Pod, Extn 1 FY26, T-M Extn 2, Pod Clusters 1 and 2).
- On narrow screens, switch to a vertical timeline.

### Certifications
- Lives in the Skills tab as a sub-section, and the framed certificate on the wall deep-links to it (`#skills/certifications`).
- Data per certificate in `content.json`:
  ```json
  { "name": "AWS Certified Cloud Practitioner", "issuer": "AWS", "issued": "2022-10-15",
    "verifyUrl": "https://www.credly.com/badges/<id>", "badgeImage": "assets/badges/<file>.png" }
  ```
- Show each badge image in a pixel-framed card with a "Verify" link to Credly, so the cards match the design. Use Credly's iframe embed only if you prefer it, since it won't match the pixel style.
- Only certificates with a link go in. Planned: AWS Cloud Practitioner, Certified API Designer, three Anthropic Claude certifications.

## 7. Image-generation prompts

### 7a. Master scene (front view, flat 2D)
> Pixel art scene, 16-bit style, flat front-facing side view (no isometric, no perspective), a cozy Japanese kissaten cafe filling the whole frame, 16:9. Four horizontal bands. Top: a slim dark-wood navigation bar. Upper cafe wall: cream plaster with dark timber beams, a black chalkboard menu with tech skills written in chalk (Python, AWS, Kafka, Terraform, Docker, Git), a wooden shelf of labeled coffee bean jars, framed certificates, a small wooden board reading "Links & Socials", paper lanterns, a teal noren curtain, hanging plants, a large window showing a pink sakura and Tokyo Tower skyline. Middle: a wooden counter spanning the full width of the screen, with a commercial espresso machine and grinder, a bearded barista in a cap and black apron pouring water over a pour-over dripper, cups and coffee gear, burlap bean bags, a vinyl record player, a maneki-neko lucky cat, and a glass display case on the counter filled with cakes and pastries. Bottom: a stone pavement and a road, a red Japanese postbox, a small A-frame chalkboard sign, a bonsai, and two cats (one walking, one sitting and waiting for food). Cherry blossom petals falling softly across the whole scene. Warm golden-hour palette with teal accents, limited color palette, crisp hard pixel edges, no anti-aliasing, no blur, no real brand logos.

### 7b. Layer and sprite prompts (fallback only, if the full-scene video doesn't work out)
- **Back wall only:** same style, wall, shelves, chalkboard, window, no counter, no barista.
- **Counter only:** full-width wooden counter with espresso machine, grinder, cups, bean bags, display case, empty space for the barista.
- **Street only:** stone pavement, road, postbox, A-frame sign, bonsai, no cats.
- **Barista sprite sheet:** "Pixel art sprite sheet, 8 frames, side-on bearded barista in a cap and black apron pouring water from a gooseneck kettle into a pour-over dripper, loopable, identical canvas size per frame, flat green background."
- **Cat sprite sheet:** "Pixel art sprite sheet, orange-and-white cat, rows: walk cycle (6 frames), sit and tail swish (4 frames), sleep (2 frames), meow (3 frames), flat green background."
- **Petals:** a small sheet of 3 petal sprites in 4 rotation frames.

Negative prompt, if supported: photorealistic, 3D render, perspective, anti-aliased blur, watermark, clutter, extra text.

### 7c. Loop video prompts (used for the generated video)
Use `cafe-master.png` as the first frame and ask for one region at a time, with a locked camera and a seamless loop.
- **Barista:** "Seamless 6-second loop, locked camera, pixel art, the bearded barista slowly pours water from the gooseneck kettle over the pour-over dripper, steam rising from the espresso machine, nothing else moves."
- **Cats:** "Seamless loop, locked camera, the calico cat sits and swishes its tail, the orange cat on the right breathes and blinks, nothing else moves."
- **Ambience:** "Seamless loop, locked camera, cherry blossom petals falling slowly, lanterns flicker softly, the record player spins, nothing else moves."
- Export on a flat or transparent background if the model allows it, otherwise crop to the region boxes above.

## 8. Open questions
- Personal or open-source projects to feature (the CV lists work highlights only)?
- Preferred links: GitHub, LinkedIn, email, resume PDF.
- Barista: resemble the owner or a generic character?
- Are the employer and client metrics cleared for public display?
- Two CV entries are truncated (MontyCloud Pod Clusters 1 and 2, and T-M Extn 2). Provide the full text.
- Jazz track source: your own pick or a royalty-free library? (The video's own audio is stripped.)
- Certifications: the Credly badge URLs or IDs and badge images for each certificate you want to link.
- Should the video be regenerated with a matching first and last frame, to avoid the crossfade ghosting?
- Is 720p acceptable, or should it be upscaled or regenerated at 1080p?
- Which pixel font matches the nav text best (Pixelify Sans or Silkscreen)?
