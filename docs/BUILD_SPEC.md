# Build Spec: Pixel-Art Cafe Portfolio

Instructions for building the site. [PORTFOLIO_PLAN.md](./PORTFOLIO_PLAN.md) explains the thinking and has the art and video pipeline. This file is the build contract. If they disagree, this file wins.

Read in this order: this file → [content/content.draft.json](./content/content.draft.json) → [content/hotspots.draft.json](./content/hotspots.draft.json) → [reference/cafe-master.png](./reference/cafe-master.png) (visual target).

## 1. Non-negotiables
- The page never scrolls on desktop. One 16:9 stage fills the viewport, letterboxed.
- The cafe video keeps playing behind every panel.
- Every piece of visible text comes from the content JSON, not from code.
- Never show client names or product names for Thoughtworks work. Never publish a phone number.
- One visual language everywhere (nav, panels, cards, buttons, tooltips): the tokens in section 4 and the Silkscreen font. No rounded, glossy or default browser UI.
- Keys starting with an underscore in the JSON files are notes. Never render them.
- No analytics, trackers or third-party scripts at runtime. The Credly badges are downloaded at build time, not at page load.

## 2. Stack and repo
- **Repo:** a new repo named `SwarajJalkote.github.io` (GitHub user site, served at `https://swarajjalkote.github.io/`). Later it moves to a custom domain with no code change. Copy `docs/` from the profile repo into it.
- **Stack:** Vite + TypeScript, no UI framework, plain CSS with custom properties. Node LTS. Tests with Playwright. Lint with ESLint and Prettier.
- **Vite `base`:** `/`.

```
index.html
vite.config.ts  package.json  tsconfig.json
public/            favicon, og-image.png, robots.txt, assets/Swaraj_Shailesh_Jalkote_CV_2026-12-22.pdf, CNAME (added later)
src/
  main.ts
  content/         content.json, hotspots.json
  media/           cafe-loop.webm, cafe-loop.mp4, cafe-poster.webp, jazz.mp3, badges/<credlyBadgeId>.png
  fonts/           Silkscreen (self-hosted, woff2)
  styles/          tokens.css, base.css, nav.css, stage.css, panel.css, timeline.css
  stage/           stage.ts (scaling, video), hotspots.ts, debug-overlay.ts
  ui/              nav.ts, panel.ts, router.ts, tabs/{about,skills,experience,projects,links}.ts
  audio/           jazz.ts
scripts/fetch-credly.mjs
tests/e2e/*.spec.ts
.github/workflows/deploy.yml
docs/              (copied from the profile repo)
```
- Import media from `src/media/` so Vite hashes the filenames. GitHub Pages sends short cache headers, and hashed names avoid stale files.
- Keep stable source filenames (`cafe-loop.webm`, `cafe-loop.mp4`, `cafe-poster.webp`). If the video is ever regenerated, overwrite those files.
- Rename `content.draft.json` → `content.json` and `hotspots.draft.json` → `hotspots.json` in `src/content/`. Keep the underscore notes until the copy is approved.

## 3. Assets
| Asset | Status |
|---|---|
| Video | **Ready.** `docs/reference/final/cafe-loop.mp4` and `cafe-loop.webm` (1920×1080, 9 s, no audio, seamless loop, clean text, watermark hidden). Copy into `src/media/`. Rebuild with `docs/pipeline/build-cafe-video.sh` if it is ever regenerated |
| Poster | **Ready.** `docs/reference/final/cafe-poster.webp` (1920×1080, 247 KB). Use it as the `<video poster>`, the reduced-motion image and the list-mode header |
| Visual target | `docs/reference/cafe-master-v2.png` (the fixed still). Hotspot percentages were measured on the earlier `cafe-master.png`, which has the same composition |
| Jazz | Royalty-free track, MP3, under 3 MB, looping. Record source, license and attribution in `docs/ASSET_LICENSES.md` |
| Font | Silkscreen from Google Fonts (OFL), self-hosted woff2 |
| Badges | `npm run fetch:badges` writes `src/media/badges/<credlyBadgeId>.png`. Run by hand and commit the result so builds stay deterministic. Read the IDs from `certifications.items[].credlyBadgeId`. Use the badge page's `og:image`, or the public JSON at `https://www.credly.com/users/swaraj-jalkote.8e293837/badges.json` for the Anthropic badges |

The text on signs, the chalkboard and boards is baked into the video and is correct, so the page needs no text overlays on the scene. The only text drawn in HTML is the nav bar, hotspot tooltips and panels.

## 4. Design tokens
Approximate values sampled from `cafe-master.png`. Define them once in `tokens.css`, and refine them against the image.

| Token | Value | Use |
|---|---|---|
| `--cream` | `#f9e5c9` | Nav bar, panel body |
| `--cream-light` | `#fcedd8` | Card highlight, active tab |
| `--tan` | `#dcbd99` | Inactive tab, card background |
| `--wood` | `#87583a` | Borders, buttons |
| `--wood-light` | `#986947` | Hover, bevels |
| `--wood-dark` | `#5a3927` | Panel frame, text on cream |
| `--ink` | `#472817` | Primary text, letterbox bars |
| `--teal` | `#37585f` | Accent (noren), links, timeline nodes |
| `--slate` | `#272a31` | Dark accent |
| `--gold` | `#f8de94` | Highlights, hover glow |
| `--red` | `#aa3c29` | Small emphasis only |

- **Font:** Silkscreen everywhere. Sizes are multiples of 8 px at 1920×1080 and scale with the stage (use a `--u` unit equal to `stage-width / 1920`). Keep paragraphs short.
- **Components:**
  - Hard 2-unit borders in `--ink`, a solid offset shadow, and no blur.
  - Buttons and tabs look like wooden tags. Active tab uses `--cream-light` with a `--wood` underline.
  - Hover uses `--gold` glow or outline. Focus uses a visible `--gold` outline with an `--ink` inner line.
  - No border-radius larger than 0 except where a pixel-stepped corner is drawn.
- **Motion:** panel open is a 160 ms slide-up with a fade, stepped (use `steps()`), and the dim layer fades to `rgba(71, 40, 23, 0.55)`.

## 5. Stage and nav
- `Stage`: a 16:9 box, the largest that fits in `100vw × 100dvh`, centered. Outside it, fill with `--ink`.
- The `<video>` fills the stage (`object-fit: cover`). Attributes: `autoplay muted loop playsinline preload="auto"`, `poster` set, WebM source first and MP4 second.
- Nav bar: real HTML, absolutely positioned at the top of the stage, height `navHeightPercent` (8.5%) from `hotspots.json`. It must fully cover the nav baked into the video. Left: brand tag (`ui.brand`) and the five tab tags (`ui.tabs`). Right: `Jazz BGM` label and a Play/Pause button. Match the look of the baked nav in `cafe-master.png`.
- Hotspots: `<button>` elements, positioned by the percentages in `hotspots.json`, transparent by default. On hover or focus show a `--gold` outline and a small tooltip with the label (pixel font). `?debug=hotspots` draws every box with its id.
- Hotspot actions: `tab` opens that tab (and scrolls to `section` inside the panel if given), `audio-toggle`, `download-resume` (downloads `links.resume.file`), `easter-egg` (`feed-cats`: hearts rise over the cats and a short pixel meow text bubble appears, no audio), `none` (tooltip only).
- First visit: briefly pulse all hotspot outlines once after the poster fades, with a one-line hint ("Click around the cafe"). Don't repeat after the first visit (use `localStorage`).

## 6. Routing and panels
- Hash routes: `#about`, `#skills`, `#skills/certifications`, `#experience`, `#projects`, `#links`, `#links/contact`. Opening a route sets the hash. Back and forward work. No hash means the plain cafe.
- A panel fills the stage below the nav, inset about 3% on each side, with `--wood-dark` frame, `--cream` body, a close button top right, and an `Esc` key close. Content scrolls inside the panel only.
- Switching tabs in the nav swaps panel content in place. Closing returns to the plain cafe.
- Accessibility: panel is `role="dialog"` with `aria-modal`, traps focus while open, returns focus to the opener on close. Tabs use `role="tablist"`.

## 7. Tab content
All from `content.json`.
- **About:** the paragraphs, `now` list, quick facts grid, languages, education. Sections have ids `quick-facts` and `now`.
- **Skills:** the chalkboard list at the top as a chalkboard-styled block, then the groups as cards of tag chips. Sub-section `certifications` below: one card per `certifications.items` with the badge image (from `src/media/badges/<credlyBadgeId>.png`, or a placeholder if missing), name, issuer, issued/expires, and a "Verify" link when `verifyUrl` exists (`rel="noopener noreferrer"`, new tab). Show the credential ID when there is no link.
- **Experience (timeline):**
  - Horizontal wooden rail with one node per company, oldest on the left. The view starts on the newest (Thoughtworks).
  - Controls: drag, arrow keys, mouse wheel (mapped to horizontal), and Prev/Next buttons. The active node scales up and its card expands below the rail with: role, dates, location, domain, highlights, skills chips.
  - A small marker (coffee drop) slides along the rail to the active node using stepped movement.
  - The Thoughtworks card shows `clientDescription` and its `stages` as a nested vertical mini-timeline (newest first) with dates and summaries.
  - Date format: `Mon YYYY – Mon YYYY` and `Present` when `end` is null.
  - Under 768 px wide the rail becomes vertical.
- **Projects:** if `projects.items` is empty, show the `ui.projectsEmpty` empty-state with a small pixel illustration (an empty tray). Otherwise a grid of cards (name, summary, stack chips, repo and optional demo links).
- **Links and Contact:** one link card per `links.items` (open in new tab, `mailto:` for email, built in JS rather than written in the HTML), the CV download button, and a `contact` section id for the postbox hotspot.

## 8. Audio
- `jazz.ts` owns a looping `<audio>`. Default is paused. The Play/Pause button and the record-player hotspot toggle it, and the label reflects the state.
- Remember the choice in `localStorage`. If the saved state is "on", start playing on the first user gesture, because browsers block autoplay.
- The video is always muted.

## 9. Mobile, reduced motion, fallbacks
- Viewport under 768 px wide, or portrait: **list mode**. Show the poster as a header image, the nav as a horizontally scrollable tab strip, and the tab content below. The page scrolls in this mode, and the video isn't loaded.
- `prefers-reduced-motion: reduce`: use the poster only (no video), no stepped motion, no first-visit pulse.
- If the video fails to load or autoplay is blocked, the poster remains visible and everything still works.
- Add a visually hidden `<main>` section containing all content as semantic HTML (headings, lists, links), for screen readers and search engines. Add `<title>`, meta description and Open Graph tags (use `og-image.png`, a crop of the poster).

## 10. Performance budgets
- Poster under 300 KB. Each video encode 3–4 MB at 1080p. Jazz under 3 MB. Total JS plus CSS under 150 KB gzipped.
- Load the poster first, then the video. The nav and hotspots must work before the video has loaded.
- Lighthouse (desktop): Performance 90+, Accessibility 95+, Best Practices 95+, SEO 95+.

## 11. Deploy (GitHub Pages)
- `.github/workflows/deploy.yml`, on push to `main`: install, lint, typecheck, build, run Playwright against the built output, then deploy with `actions/upload-pages-artifact` and `actions/deploy-pages`. Repo setting: Pages source = GitHub Actions.
- Custom domain later: add `public/CNAME` containing the domain, set DNS (apex A records to GitHub Pages and a `www` CNAME to `swarajjalkote.github.io`), enable "Enforce HTTPS", then update the canonical URL and Open Graph URLs. `base` stays `/`.
- After the site is live, link it from the profile README.

## 12. Build order and acceptance criteria
Stop after each phase, run the checks and show the results.

| # | Phase | Done when |
|---|---|---|
| 1 | Scaffold: Vite + TS, tokens, Silkscreen, stage with the poster, deploy workflow | `npm run build` passes, the stage fills any viewport at 16:9 with no scrollbars (checked at 1280×720, 1920×1080, 2560×1080, 1024×768), site deploys to github.io |
| 2 | Video, nav and hotspots | Video loops silently with the poster as fallback, HTML nav covers the baked nav, every hotspot in `hotspots.json` renders in the debug overlay, hover and focus show labels |
| 3 | Panels, routing and content | Every `tab` hotspot and nav tab opens the right panel, hash routes work with back and forward, `Esc` closes, focus is trapped and restored, no underscore keys rendered |
| 4 | Experience timeline | Rail moves by drag, keys, wheel and buttons, active node expands, Thoughtworks stages show, no client names anywhere in the built output |
| 5 | Certifications and links | `fetch:badges` writes the images, cards show badges and Verify links, links open safely, CV downloads |
| 6 | Audio and extras | Play/Pause and the record player toggle audio, preference persists, cats easter egg works, first-visit hint shows once |
| 7 | Fallbacks and polish | List mode under 768 px, reduced-motion mode, hidden semantic content, meta tags, Lighthouse targets met |

Playwright smoke tests to add along the way: no page scroll on desktop, every hotspot opens its target, hash routing, `Esc` closes the panel, timeline navigation, and a scan that fails the build if any client-name denylist entry or a phone-number pattern appears in the built output (keep the denylist itself out of the repo, for example in a CI secret or a git-ignored local file).

## 13. Confirmed decisions
- Framework is Vite + TypeScript with no UI framework, and hosting is GitHub Pages first (separate repo, GitHub free domain first).
- The Experience timeline starts on the newest role (Thoughtworks).
- The nav bar height of 8.5% is confirmed as the starting value. It and all hotspot boxes are estimates and will be adjusted once the final video exists.
- Certification badge images are downloaded by a script run by hand, and the result is committed.
