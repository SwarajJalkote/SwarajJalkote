# Portfolio Website Plan: Japanese Cafe (3D, Single Page)

## 1. Concept
A single-page, isometric cutaway diorama of a small Tokyo-style kissaten (cafe), built in three.js. The camera is locked to a gentle orbit and the scene has soft, warm lighting. Hovering highlights an object. Clicking zooms the camera to it and opens a small overlay panel with the content. The cafe is a "menu" for the career.

## 2. Hotspot map (CV content → cafe objects)

| Cafe object | Section | Content |
|---|---|---|
| Barista behind the counter (stylized self) | About Me | Senior Consultant, 7 yrs, backend, event-driven, cloud-native. Moving toward AI architecture and Evals. |
| Chalkboard menu on the wall | Skills | "Menu" categories: Backend (Python, FastAPI, Flask, Django), Data and Streaming (Kafka, Postgres, MySQL, Redis, Snowflake), Cloud and DevOps (AWS, Terraform, Docker, CI/CD), AI (Claude, Evals, Agentic, Context Engineering) |
| Shelf of coffee jars, one per employer | Experience | Thoughtworks/MontyCloud, Pluralsight, Deloitte, TCS. Each opens a timeline card with highlights and metrics. |
| Glass pastry display case | Projects | One "dessert" per project: MSP Billing Platform (Pricing Plans, Billing Transfer), WAFR queue-driven execution control (33k+ invocations, ~90% DB CPU), FIX→Protobuf Kafka services, Pluralsight Reporting APIs, CUR/Redshift pipeline |
| Wall of framed certificates | Certifications | AWS Cloud Practitioner, Certified API Designer, 3 Anthropic Claude certs |
| Maneki-neko by the register | Impact stats | 90%+, 75%, 60%→95% coverage, 30+ APIs, as a count-up animation |
| Wooden *ema* plaques / red Japanese postbox at the entrance | Links and Contact | LinkedIn, X, Credly, GitHub, email, resume download |
| Window | Easter egg | Day/night toggle. Optionally a Hyderabad ↔ Tokyo skyline. |
| *Noren* curtain sign | Languages | Hindi, English, Marathi |

## 3. Tech plan
- **Stack:** Vite + React + React Three Fiber + drei, GSAP for camera moves, Zustand for state. Hosting on Vercel or GitHub Pages.
- **Assets:** Blender scene exported as an optimized `.glb` (Draco, baked lighting, under 5 MB). Alternatively, start with a low-poly scene built in code and swap in the model later.
- **Interaction:** raycast hover (outline glow and cursor change), click to fly the camera to the hotspot, then an HTML overlay panel (Esc or back to return).
- **Quality:**
  - A 2D fallback list for mobile and low-power devices, and for SEO and accessibility.
  - Keyboard navigation with a "Tab through hotspots" mode.
  - A loading screen styled as a cafe door sign.
- **Content:** kept in a single `content.json`, separate from the scene code.

### Phases
1. Reference image and art direction.
2. Blockout scene with hotspots.
3. Content panels.
4. Polish (lighting, audio toggle with soft lo-fi, day/night).
5. Performance, accessibility and deploy.

## 4. Reference image prompt

> Isometric 3D cutaway diorama of a cozy small Japanese kissaten cafe in Tokyo, stylized soft-clay / Blender render, warm golden-hour lighting, tilt-shift depth of field, pastel and wood-tone palette with teal accents. Warm wooden interior, paper lanterns, a *noren* curtain at the entrance, a red Japanese postbox by the door with small wooden *ema* plaques hanging beside it. Behind the counter stands a friendly stylized barista with short dark hair, a full beard, wearing a black graphic t-shirt and apron, pouring pour-over coffee. A black chalkboard menu on the wall lists tech skills in a menu style (Python, AWS, Kafka, Terraform) with small doodles. A glass pastry display case with beautifully presented desserts, each with a tiny label card. A tall wooden shelf of labeled coffee bean jars, four prominent jars each with a different colored label. A wall of framed certificates with a few small golden seals. A maneki-neko lucky cat beside the vintage register. A laptop on a window-seat table by a large window showing a soft city skyline with cherry blossom petals drifting. Small plants, steam rising from cups, vinyl record player, subtle glow outlines suggesting clickable objects. Clean composition with generous space around objects for UI overlays, no readable brand logos, no real text beyond simple menu words, 16:9, high detail, ultra-clean render, Studio Ghibli–meets–Monument Valley mood.

**Negative prompt (if supported):** photorealistic people, distorted hands, watermark, blurry text, clutter, dark horror mood.

**Variants**
- *Night:* replace "golden-hour lighting" with "night, neon-sign glow, rain outside, warm interior lamps".
- *Video model:* append "slow 8-second camera orbit, steam and petals animating, no cuts."

## 5. Open questions
- Personal or open-source projects to feature (the CV lists work highlights only)?
- Preferred links: GitHub, LinkedIn, email, resume PDF.
- Barista: resemble the owner or a generic character?
- Are the employer and client metrics cleared for public display?
- Art style: stylized clay or low-poly?
- Two CV entries are truncated (MontyCloud Pod Clusters 1 and 2, and T-M Extn 2). Provide the full text.
