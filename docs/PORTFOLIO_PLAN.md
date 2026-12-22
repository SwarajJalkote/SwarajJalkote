# Portfolio Website Plan: Pixel-Art Japanese Cafe (2D, Single Screen)

## 1. Concept
A non-scrollable, full-viewport, 2D pixel-art Japanese cafe seen from the front. The whole cafe is visible at once. A barista brews coffee in a continuous loop while lo-fi jazz plays (the visitor can play or pause it). Cherry blossom petals fall slowly and one or two cats wander or wait by the pavement. Everything meaningful is clickable and opens a pixel-styled panel.

Style reference: [cafe-v1-isometric.png](./reference/cafe-v1-isometric.png). Use it for palette, props and mood only. The final layout is a flat front view, not isometric.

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

## 4. Tech plan
- **Rendering:** fixed low-res internal canvas (for example 480×270) scaled by integer factors to fit the viewport, letterboxed, with `image-rendering: pixelated`. `overflow: hidden`, no scroll. Hotspots are positioned in internal coordinates so they scale with the art.
- **Stack:** Vite + TypeScript. PixiJS for layers, sprites and particles. Alternatively plain DOM with CSS `steps()` sprite animations if PixiJS feels heavy. Panels are HTML overlays styled with a pixel font.
- **Animation:**
  - Barista pour loop, steam, a waving cat paw, a spinning record and flickering lanterns, all as sprite sheets.
  - Petals as a particle system with parallax, drawn above all layers.
  - Cats as a small state machine: walk, sit, sleep, meow.
  - Day/night as a palette swap or tint.
- **Audio:** royalty-free lo-fi jazz loop (verify the license). Autoplay is blocked until a user gesture, so default to paused with a clear play button. Remember the choice in `localStorage`.
- **Interaction:** hover outline and cursor change on hotspots, click opens a panel, Esc closes it.
- **Accessibility and fallbacks:**
  - Keyboard-focusable hotspots, plus a hidden, semantic HTML list of all content for screen readers and SEO.
  - `prefers-reduced-motion` pauses animation and petals.
  - Phones in portrait get a "rotate your device" hint plus a simple 2D list fallback.
- **Content:** all text lives in a single `content.json`, separate from the scene code.
- **Hosting:** Vercel or GitHub Pages.

### Phases
1. Lock the art: generate the master scene, split it into layers, pick a palette and font.
2. Static scene with hotspots and panels (no animation).
3. Animation: barista loop, petals, cats, steam.
4. Audio, day/night toggle, polish.
5. Accessibility, performance and deploy.

## 5. Image-generation prompts

### 5a. Master scene (front view, flat 2D)
> Pixel art scene, 16-bit style, flat front-facing side view (no isometric, no perspective), a cozy Japanese kissaten cafe filling the whole frame, 16:9. Four horizontal bands. Top: a slim dark-wood navigation bar. Upper cafe wall: cream plaster with dark timber beams, a black chalkboard menu with tech skills written in chalk (Python, AWS, Kafka, Terraform, Docker, Git), a wooden shelf of labeled coffee bean jars, framed certificates, a small wooden board reading "Links & Socials", paper lanterns, a teal noren curtain, hanging plants, a large window showing a pink sakura and Tokyo Tower skyline. Middle: a wooden counter spanning the full width of the screen, with a commercial espresso machine and grinder, a bearded barista in a cap and black apron pouring water over a pour-over dripper, cups and coffee gear, burlap bean bags, a vinyl record player, a maneki-neko lucky cat, and a glass display case on the counter filled with cakes and pastries. Bottom: a stone pavement and a road, a red Japanese postbox, a small A-frame chalkboard sign, a bonsai, and two cats (one walking, one sitting and waiting for food). Cherry blossom petals falling softly across the whole scene. Warm golden-hour palette with teal accents, limited color palette, crisp hard pixel edges, no anti-aliasing, no blur, no real brand logos.

### 5b. Layer and sprite prompts (generate separately, flat color background for easy cutouts)
- **Back wall only:** same style, wall, shelves, chalkboard, window, no counter, no barista.
- **Counter only:** full-width wooden counter with espresso machine, grinder, cups, bean bags, display case, empty space for the barista.
- **Street only:** stone pavement, road, postbox, A-frame sign, bonsai, no cats.
- **Barista sprite sheet:** "Pixel art sprite sheet, 8 frames, side-on bearded barista in a cap and black apron pouring water from a gooseneck kettle into a pour-over dripper, loopable, identical canvas size per frame, flat green background."
- **Cat sprite sheet:** "Pixel art sprite sheet, orange-and-white cat, rows: walk cycle (6 frames), sit and tail swish (4 frames), sleep (2 frames), meow (3 frames), flat green background."
- **Petals:** a small sheet of 3 petal sprites in 4 rotation frames.

Negative prompt, if supported: photorealistic, 3D render, perspective, anti-aliased blur, watermark, clutter, extra text.

### 5c. Optional loop video (reference only)
> "Seamless 8-second loop, locked camera, barista slowly pours water over a pour-over dripper, steam rising, petals drifting past the window, lanterns flickering softly, no camera movement, no cuts."

## 6. Open questions
- Personal or open-source projects to feature (the CV lists work highlights only)?
- Preferred links: GitHub, LinkedIn, email, resume PDF.
- Barista: resemble the owner or a generic character?
- Are the employer and client metrics cleared for public display?
- Two CV entries are truncated (MontyCloud Pod Clusters 1 and 2, and T-M Extn 2). Provide the full text.
- Jazz track source: your own pick or a royalty-free library?
