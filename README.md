# Murshid Search

Your own small search engine. It crawls and indexes **only the sites you
add** — with its own crawler, its own SQLite FTS5 index and its own
ranking. **No third-party search API is used anywhere** for crawling,
indexing or ranking.

## Honest scope

- It searches **only the sites in its index** (the seed sites below, plus
  any URL added from the **Admin** page). It does **not** search the whole
  web. Google took 25+ years and thousands of engineers to index the
  whole web — this engine is a personal search over *your* sites.
- Each site is crawled up to **50 pages** on its own domain, depth 2.
  There is **no limit on how many URLs** you can add. If the server ever
  runs out of storage, that is said plainly on the Admin page — nothing
  is silently capped.
- Search is **partial-word aware**: typing a few letters is enough.
  "sen" finds Senori, "photo" finds PhotoSheet. Ranking: **Name first**
  (the name you give a site in Admin), then page title, then URL, then
  page text.
- Live suggestions appear as you type (2+ characters); tapping one opens
  that page in a new tab. Every result link opens in a new tab.
- Voice search (mic button, English / हिन्दी / বাংলা — defaults to বাংলা)
  works in Chrome on Android/PC via the Web Speech API.
- **No login**: search works fully without any sign-in, and sign-in is
  never forced. No Register / Login / Sign Up / Google Sign-In in v1.

## Privacy — plain words

- **No user data is saved on the server, anywhere.** Search queries are
  never logged, search history is never stored, no tracking cookies are
  set, no analytics are sent. Each search is processed in memory and
  forgotten.
- **No history at all** — not on the server, not even in your browser.
  There is no history list and no history feature. The search box clears
  when the page is left or refreshed.
- The **only** data stored on the server is the engine's own index (the
  titles/text of the public pages the Admin added) plus the Admin's URL
  list. The only thing stored in a visitor's browser is their theme
  choice (Light/Dark).
- See the in-app **Policy** page for the full privacy policy.

## Optional AI features (Gemini)

Image search (camera button — upload a photo, the engine searches with
it) and the **AI Answer** box at the top of results use Google Gemini
(`gemini-flash-latest`). Both are **optional**:

- Set `GEMINI_API_KEY` in the environment (Render dashboard → Environment,
  or `export GEMINI_API_KEY=...` locally). Get a **free** key from
  [Google AI Studio](https://aistudio.google.com/apikey) — no billing.
- **No key = search still works.** The AI box and image search simply
  stay off, with a clear one-line note instead of a silent failure.
- The AI Answer is grounded **only** in the indexed pages (the top
  results' snippets are passed as context). If the answer is not in the
  index, it says so plainly: "Ei bisoye index-e kichu paini". It never
  invents facts outside the index.
- Image search accepts JPG/PNG/WEBP up to ~5 MB; the image is downscaled
  before it is sent to Gemini.

## Home & results layout

The home screen mirrors a familiar search-app layout (own branding):
top bar with menu + activity bell, big logo, the liquid-glass search
box, three pills (AI Mode / voice / image), horizontal info cards
(index stats, today, AI state), and a feed of the latest indexed
pages. The results page has filter tabs (AI Mode / All / Sites /
Pages / Newest), the AI Answer box on top, and Google-style result
rows (site icon + name, title, snippet). If a query is mistyped and
finds nothing, it offers a "did you mean" correction ("These are
results for … / Search instead for …"). There are **no ads** — no
Sponsored section, nothing fake.

## Customized search (Settings → Search)

Saved only in the visitor's own browser (localStorage — settings, not
history), applied immediately:

- Results per page: 10 / 20 / 50
- Which indexed sites to search (toggle per site — off excludes it)
- Sort: Relevance / Newest first
- AI answer box: On / Off (same switch as the home "AI Mode" pill)
- Live suggestions while typing: On / Off
- Open results in new tab: On / Off

The Settings page shows the current setup in plain words.

## Language & theme

Settings (and the header menu) switch the UI language: English,
বাংলা, हिन्दी — default English. Translation uses a small built-in
dictionary in the frontend JS (no external translation API). Theme:
Light / Dark, saved only in the visitor's browser.

## AppLock — Fingerprint only (Settings)

Optional, off by default. Turning it on registers the device
fingerprint via WebAuthn (platform authenticator, user verification
required). The credential id is stored **only** in the owner's own
browser (localStorage) — no biometric data and no credential ever go
to the server; the fingerprint itself never leaves the phone.

- Scope: "Admin panel only" (default) or "Whole app".
- The lock applies **immediately**: closing the app or sending it to
  background locks at once (no grace period). The "unlocked" state
  lives only in memory — every page load and every return from
  background asks for the fingerprint again.
- Background privacy: when the app goes to background, the screen
  turns solid **black** instantly, so the app-switcher snapshot shows
  nothing. The black cover stays until the fingerprint unlock
  succeeds. This applies in both lock scopes.
- If the device/browser has no fingerprint sensor, the switch shows
  "Your phone/browser has no fingerprint sensor available" and cannot
  be turned on — never a fake lock.
- "Remove fingerprint lock" needs a fresh fingerprint to confirm.
  There is no PIN/password fallback in the app. If the browser's data
  is cleared, the lock is removed too.
- This is a **local device lock, not a server login**: the fingerprint
  is checked by the phone itself. It cannot be tested in a sandbox —
  test it on a real phone (Chrome on Android/PC).

## Seed sites (crawled automatically on first start)

- https://senori.web.app — "Senori Web App"
- https://senori.isroot.in — "Senori"
- https://photosheet-studio.onrender.com — "PhotoSheet"

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r web/requirements.txt
# Optional: export GEMINI_API_KEY=...   (AI Answer + image search)
python web/app.py        # http://localhost:5000
```

On first start the index is empty, so the three seed sites are crawled
in the background (a few seconds to a minute). Add more sites from
**Admin** (URL + Name) or via `POST /api/crawl {"url": ..., "name": ...}`.

## Deploy on Render (free)

The repo has a `render.yaml` Blueprint: free Python web service
`murshid-search`, `pip install -r web/requirements.txt`,
`gunicorn web.app:app --bind 0.0.0.0:$PORT`. Create it from the repo
in the Render dashboard; set `GEMINI_API_KEY` in the dashboard
Environment if you want the AI features (optional, `sync: false` —
the key is never in the repo).

**Note:** Render's free disk is ephemeral — on restart the index is
rebuilt by re-crawling the seed sites automatically. Free instances
also sleep after idle, so the first request after idle can take ~50s.

## API

- `GET /health` → `{"status":"ok"}`
- `GET /api/stats` → `{"total_pages": N, "total_sites": N}`
- `GET /api/suggest?q=...` → top 8 `{title, url}` matches (2+ chars)
- `POST /api/crawl` `{"url": ..., "name": ...}` → adds a site, starts a crawl
- `POST /api/recrawl/<site_id>` → re-crawls a site
- `POST /image-search` (multipart `image`) → searches with a photo

## Files

- `web/app.py` — Flask routes
- `web/search.py` — FTS5 engine + ranking
- `web/crawler.py` — polite same-domain crawler
- `web/ai.py` — optional Gemini image description + AI Answer
- `web/templates/` + `web/static/` — liquid-glass UI, voice search,
  live suggestions, Light/Dark theme
