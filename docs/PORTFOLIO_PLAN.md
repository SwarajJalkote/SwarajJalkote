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
| Coffee jar shelf, one jar per employer | Experience | Thoughtworks, Pluralsight, Deloitte, TCS. Each opens a timeline card with highlights and metrics. |
| Glass food display case | Projects | Personal projects only, empty for now. Shows an empty-state ("fresh batch baking, open-source projects coming soon") until entries are added. |
| Framed certificates | Certifications | 4 Anthropic Claude certs (Credly), AWS Cloud Practitioner (Credly), API Designer (API Academy) |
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
- **Animated media:** the generated video ([cafe-master-v2-source.mp4](./reference/cafe-master-v2-source.mp4), processed into [reference/final/](./reference/final)) animates the whole scene, so it becomes the live background. See section 5 for the pipeline and the issues found. The HTML nav bar, hotspots, panels and audio sit on top of it.
- **Stack:** Vite + TypeScript, with plain DOM/CSS for the stage, nav, hotspots and panels (no PixiJS needed now that the video carries the animation). Add a small canvas layer only if extra petals or the day/night tint are wanted later.
- **Optional code-driven extras:** a few petals over the panels, hearts when a cat is clicked, hover pulses on hotspots.- **Audio:** the video's own audio track is stripped. Jazz is a separate royalty-free loop (verify the license) controlled by the nav Play/Pause button. Autoplay is blocked until a user gesture, so default to paused. Remember the choice in `localStorage`.
- **Interaction:** hover outline and cursor change on hotspots, click opens a panel, Esc closes it.
- **Accessibility and fallbacks:**
  - Keyboard-focusable hotspots, plus a hidden, semantic HTML list of all content for screen readers and SEO.
  - `prefers-reduced-motion` pauses animation and petals.
  - Phones in portrait get a "rotate your device" hint plus a simple 2D list fallback.
- **Content:** all text lives in a single `content.json`, separate from the scene code.
- **Hosting:** GitHub Pages from a separate repo, `SwarajJalkote.github.io`, first (free `github.io` address), then a custom domain later. See [BUILD_SPEC.md](./BUILD_SPEC.md) for the build contract and phases.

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
| Baked-in text | Signs and chalkboard are part of the video | Fixed in the final video by pasting clean text regions (see "Final video (v2, done)"). |

### Prepare the assets (first attempt, superseded by "Final video (v2, done)" below)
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
The commands above work on the current 720p video and stay as the fallback. The final video is regenerated (next section), so the crossfade should no longer be needed.

### Final video (v2, done)
The still was fixed ([cafe-master-v2.png](./reference/cafe-master-v2.png)) and a second video was generated from it ([cafe-master-v2-source.mp4](./reference/cafe-master-v2-source.mp4), still 1280×720 with audio). What I found, and what the pipeline does about it:

| Finding | Result |
|---|---|
| Still 720p | Upscaled 2× with Real-ESRGAN (`realesr-animevideov3`, runs locally in about 1 minute), then scaled to 1920×1080. Cleaner outlines than a plain Lanczos resize. |
| Small text is garbled by the video model ("EXFERIENEE", "Pyfhon", broken tags and board text). Upscaling can't recover it | Crisp regions of the clean still are pasted over every frame (chalkboard, Experience sign, tags and certificate frame, signpost, right-wall Projects board). The regions avoid anything that moves. No text overlay is needed in the page. |
| Gemini sparkle watermark, bottom right | Hidden with `delogo`. A faint smudge remains on the kerb, barely visible at full frame. A paid or watermark-free export would remove it completely. |
| Loop seam (first vs last frame SSIM 0.961) | 1 s crossfade of the tail into the head. SSIM 0.976 after, with only a faint cat-tail ghost mid-fade. |

Outputs in [reference/final/](./reference/final): `cafe-loop.mp4` (1.7 MB), `cafe-loop.webm` (1.6 MB), both 1920×1080, 24 fps, 9 s, no audio, and `cafe-poster.webp` (247 KB). Rebuild them with [pipeline/build-cafe-video.sh](./pipeline/build-cafe-video.sh), which needs ffmpeg and the Real-ESRGAN ncnn macOS build.

If the video is regenerated again, re-check the patch regions in that script, because they are tied to the positions in this composition.

### Using it in the page
- `<video autoplay muted loop playsinline preload="auto" poster="cafe-master.png">` with WebM first and MP4 as fallback. The poster gives an instant first paint and covers iOS Low Power Mode, where autoplay can be blocked.
- Stage: 16:9 container, `object-fit: contain`, letterboxed with a wall/pavement colour. No page scroll.
- Hotspots: absolutely positioned buttons using percentages from the table in section 3, with hover outline and a pixel-font label tooltip.
- When a tab screen opens, the video keeps playing behind it, slightly dimmed. The barista and cats stay alive.
- `prefers-reduced-motion`: show the poster only. Offer a "Pause scene" toggle.
- Quality: the final video is 1080p (decided), with a target of about 3–4 MB per encode. Until it's ready, the 720p version can stand in.

## 6. Tab screens and design language
Every tab opens a full-screen panel over the live cafe. The panel and the nav share one visual system, taken from the image.

- **Style tokens:** cream paper (nav bar and panel body), dark-wood frames and borders, teal for accents (noren, tiles), warm lantern gold for highlights, red (postbox) only for small emphasis. Sample the exact hex values from `cafe-master.png` when scaffolding and keep them in CSS variables.
- **Font:** Silkscreen everywhere (nav, panels, labels, buttons), as decided. It is built on an 8 px grid, so use sizes that are multiples of 8 (8, 16, 24) to keep it crisp, keep paragraphs short, and use letter-spacing and line-height generously. If long text turns out hard to read, we revisit the body font only.
- **Components:** wooden tab buttons with an active state, cream cards with a dark-wood border and hard pixel shadow, chalkboard-style blocks for skills, small pixel icons. No smooth gradients or rounded modern UI.
- **Behavior:** open with a short slide/fade, Esc or a close button returns to the cafe, tabs switch in place, URL hash per tab (`#experience`) so the browser back button and shared links work. The page itself never scrolls. Long content scrolls inside the panel.

### Content source
All text for the tabs lives in [content/content.draft.json](./content/content.draft.json): profile, UI strings, About, Skills (chalkboard and groups), Experience (companies and Thoughtworks stages), Projects (empty), Certifications and Links. It is first-pass copy marked `DRAFT`. Every section has a `_review` note saying what to revisit, and keys starting with an underscore are notes that the site must not render. When the copy is approved, rename it to `content.json` and drop the notes.

### Tabs
| Tab | Layout |
|---|---|
| **About** | Short bio card, "now" line (building and learning), languages, education (B.E. Information Technology, Prof. Ram Meghe Institute of Technology & Research, 2016–2019; Diploma in Information Technology, Government Polytechnic, Washim, 2013–2016), quick facts. |
| **Skills** | Chalkboard "menu" with grouped items (Backend, Data and Streaming, Cloud and DevOps, AI, Craft). Certifications sub-section (below). |
| **Experience** | Own full tab screen with a moving timeline (below). |
| **Projects** | Personal projects only, shown as a "display case" grid of dish cards (problem, approach, stack, repo link). Empty for now: the tab shows a pixel empty-state ("fresh batch baking, open-source projects coming soon"). Work highlights stay in Experience. Adding an entry to `projects.json` (name, summary, stack, repo URL, optional demo URL) makes it appear, with no code change. |
| **Links & Contact** | Link cards for the items in "Links" below (laptop and postbox hotspots open this). Resume download is the open book. |

### Experience timeline
- Horizontal wooden rail with a lantern or coffee-cup node per role, oldest to newest: TCS (2019) → Deloitte (2022) → Pluralsight (2023) → Thoughtworks (2025–26).
- It moves: drag, arrow keys, mouse wheel or prev/next buttons slide the rail, and the active node scales up and expands into a card. A small marker (a coffee drop or the cat) travels along the rail between nodes.
- Each card shows the role, dates, location, domain, 3–4 highlights with metrics, and skills tags.
- Thoughtworks is one node containing its engagements as a mini sub-timeline, with no client or product names (see "Thoughtworks engagements" below).
- On narrow screens, switch to a vertical timeline.

### Thoughtworks engagements (client-anonymous copy)
All client work appears under Thoughtworks. Never show the client or product name (including "MSP" and any client-specific project names). Describe it as a cloud management software provider ("Technology - Software and Infrastructure", as in the CV). The truncated CV sentences are simply dropped, so no information is guessed.

| Stage | Dates | Copy |
|---|---|---|
| **Platform Engineering Pods** | Sep–Dec 2026 | Scaled a cloud billing platform into a policy-driven billing management system (Python, SQLAlchemy, MySQL, AWS). Built the services behind pricing plans and pricing rules: CRUD APIs, discovery pipelines, service catalog synchronization, and asynchronous batch rule deployment with execution tracking, failure reporting and automated retries. Implemented pricing validations across multiple scopes (rate rounding, conflict detection, free-tier policies). |
| **AWS Platform Engineering Extension** | Apr–Sep 2026 | Delivered three zero-to-one capabilities for the platform: billing transfer, pricing plans and custom line items, covering the full backend lifecycle, event-driven discovery, cost summary APIs and automated account association. Extended the cost-reporting pipeline with 18 additional attributes, built aggregation for six AWS security posture metrics, and enabled customer-managed cost report integrations for enterprise onboarding. |
| **AWS Pod Extension** | Jan–Mar 2026 | Resolved a critical workload-execution bottleneck (33,000+ uncontrolled Lambda/ECS invocations, ~90% database CPU) with a queue-driven execution-control architecture: concurrency throttling, customer-level fairness, automated retries and failure recovery. Built foundational backend services, APIs and data models under strict TDD with AI-assisted workflows. |
| **AWS Pod** | Aug–Dec 2025 | Backend engineering on AWS (Python, SQLAlchemy, MySQL): event-driven microservices, application execution flows, API design, TDD and production release practices, laying the foundations for scalable multi-tenant workloads. (Merges the Developer, Infrastructure Engineer and "held for projects" entries, whose dates overlap.) |

Grade: Senior Consultant, Hyderabad, India, for all stages.

### Certifications
- Lives in the Skills tab as a sub-section, and the framed certificate on the wall deep-links to it (`#skills/certifications`).
- Source: the public Credly profile `https://www.credly.com/users/swaraj-jalkote.8e293837/badges/credly`. Its public JSON (`.../badges.json`) currently returns four badges, all issued by Anthropic:

  | Badge | Issued | Expires |
  |---|---|---|
  | Claude Certified Architect - Professional | 2026-11-01 | 2027-11-01 |
  | Claude Certified Architect - Foundations | 2026-11-14 | 2027-11-14 |
  | Claude Certified Developer - Foundations | 2026-11-15 | 2027-11-15 |
  | Claude Certified Developer - Professional | 2026-12-19 | 2027-12-19 |

  The CV says three Anthropic certifications, so the CV can be updated to four.
- A build-time script (for example `scripts/fetch-credly.mjs`) reads that JSON and writes the certification entries and downloads the badge images into the site's assets. Badge images are served locally rather than hotlinked, and no request to Credly is needed at page load. Each entry:
  ```json
  { "name": "Claude Certified Architect - Professional", "issuer": "Anthropic",
    "issued": "2026-11-01", "expires": "2027-11-01",
    "verifyUrl": "https://www.credly.com/badges/<id>/public_url", "badgeImage": "assets/badges/<id>.png" }
  ```
- Each badge image appears in a pixel-framed card with a "Verify" link, so the cards match the design (Credly's iframe embed wouldn't).
- AWS Cloud Practitioner is a separate public Credly badge: `https://www.credly.com/badges/0e00c231-66b3-40c4-a9c8-8b0a19faa9dd/public_url` (page confirmed live). Add it with the same card format. Its image can be taken from the page's `og:image` at build time.
- API Designer (API Academy, ID 155818569) has no Credly badge. Show it as a card with the ID and no "Verify" link, unless you have a public verify URL.

### Links
| Link | URL |
|---|---|
| GitHub | https://github.com/SwarajJalkote |
| LinkedIn | https://www.linkedin.com/in/swaraj-jalkote/ |
| X | https://twitter.com/JalkoteSwaraj |
| Credly profile | https://www.credly.com/users/swaraj-jalkote.8e293837/badges/credly |
| Email | swarajjalkote98@gmail.com (`mailto:` link; consider building the address in JS to reduce scraping) |
| Resume | `Swaraj_Shailesh_Jalkote_CV_2026-12-22.pdf` (Thoughtworks CV, decided). Copy it into the site's assets when scaffolding. |

The phone number in the old resume is not published.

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

## 8. Decisions and open questions

### Decided
- Regenerate the video with the same first and last frame (no crossfade).
- Final video at 1080p.
- Font: Silkscreen.
- Fix the "Experience" sign typo in the image and regenerate.
- Site lives in a separate repo (`SwarajJalkote.github.io`), hosted on GitHub Pages first, custom domain later. Vite + TypeScript, no UI framework.
- Certifications come from the public Credly profile, fetched at build time (AWS Cloud Practitioner has its own public Credly badge).
- Jazz: royalty-free track. Candidates are Pixabay Music or the Free Music Archive. Choose one when scaffolding and record its license and any required attribution in the repo.
- Projects: personal projects only. The tab ships empty with an empty-state and fills from `projects.json` once projects are open-sourced.
- Links and resume: listed in the "Links" table in section 6. Resume is the Thoughtworks CV only.
- Barista: generic character for now. It can be changed later by regenerating the image and video.
- Metrics: only high-level details, taken from the CV (already public). No client names or client-specific detail; client work is shown under Thoughtworks only.
- Truncated CV entries: no longer needed. The cut-off sentence fragments are dropped from the site copy.

### Still open
- Source of truth: the Thoughtworks CV (current) is used for content. The older personal resume (Jul 2025) says Bangalore, 6 years and Pluralsight "Present", so those details are not used. Only additions from it are used: education, 98% test coverage and Swagger docs at Pluralsight, and its extra tools in Skills. Confirm this is right.
- Pluralsight dates: the CV ends it on 8 Jul 2025, the old resume says "Present". The plan follows the CV.
- Public API Designer verify link, if you have one.
