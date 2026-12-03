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
  50,000+ URLs from Google are not possible either: Google's index
  cannot be copied, and the free server cannot crawl or store that many
  pages (and the disk is wiped on restart). The real path is the seed
  list (~210 useful public sites) plus **Admin Bulk Add** — paste many
  URLs at once, one per line, and add them yourself.
- Each site is crawled up to **50 pages** on its own domain, depth 2
  (seed sites use a lower cap — 50 for the 3 priority seeds, 5 for the
  other ~207 — so the full background recrawl finishes in roughly
  10–15 minutes). There is **no limit on how many URLs** you can add.
  If the server ever runs out of storage, that is said plainly on the
  Admin page — nothing is silently capped.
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
- **Two tiers:** when the index HAS matching results, the AI Answer is
  grounded in the index (above) and the result list is below. When the
  index has NO matching results, the AI answers from its own general
  knowledge instead — clearly labelled at the top of the box:
  "Index-e kichu paini — AI bolche:", with the plain line underneath:
  "No results in your index — add the site in Admin to search it next
  time."
- Greetings and small talk ("hi", "hello", "kemon acho", "নমস্কার" …)
  get a brief friendly reply in the query's language — answered
  locally, no key needed, never "index-e paini" for a hello.
- Image search accepts JPG/PNG/WEBP up to ~5 MB; the image is downscaled
  before it is sent to Gemini.

## Home & results layout

The home screen is minimal and Brave-like (own branding): a clean
hero with the wordmark, one UNIQUE centered liquid-glass search box
(mic + camera buttons inside), three pills (AI Mode / voice / image),
one quiet stats line ("Your index: N sites · N pages"), and a feed of
the latest indexed pages below. The results page has filter tabs (AI
Mode / All / Sites / Pages / Newest / Web), the AI Answer box on top
as the first thing, and UNIQUE scannable result cards — one card per
result: a coloured favicon tile (colour hashed from the site name) +
site name + clean URL on top, a bold readable title, and ONE short
summary line under it. No dense paragraphs, no confusing extras. If a
query is mistyped and finds nothing, it offers a "did you mean"
correction ("These are results for … / Search instead for …"). There
are **no ads** — no Sponsored section, nothing fake.

All search modes are ON by default out of the box: AI Answer box,
voice search (mic), image search (camera), live suggestions, and all
result tabs. Each can still be turned off in Settings if wanted.

## Google Web tab (optional, Programmable Search)

The **Web** tab searches the whole web through Google Programmable
Search — it is the only feature that uses a third-party search API,
and only for that tab; the index, crawling and ranking never touch
Google. It needs two environment values (Render dashboard →
Environment, never in a file): `GOOGLE_CSE_CX` (the Programmable
Search Engine ID) and `GOOGLE_CSE_API_KEY` (a Google Cloud API key
with the Custom Search JSON API enabled). Free tier: 100 searches/day.
Until both are set, the Web tab shows a plain "not set up yet"
message and everything else keeps working. Web results render as the
same cards, labelled "Web results from Google."

## Customized search (Settings → Search)

Saved only in the visitor's own browser (localStorage — settings, not
history), applied immediately. Defaults are all ON:

- Results per page: 10 / 20 / 50
- Which indexed sites to search (toggle per site — off excludes it)
- Sort: Relevance / Newest first
- AI answer box: On / Off (same switch as the home "AI Mode" pill) — default **On**
- Live suggestions while typing: On / Off — default **On**
- Open results in new tab: On / Off — default **On**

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
- If the device/browser has no fingerprint sensor, the switch stays
  usable with a note ("Sensor check says unavailable — try anyway"):
  in an Android WebView the sensor check often returns false even when
  the phone HAS a sensor, so the switch is never hard-disabled. If
  registering the fingerprint fails, the real error (name + message,
  e.g. NotAllowedError) is shown, so the failure is diagnosable.
- "Remove fingerprint lock" needs a fresh fingerprint to confirm.
  There is no PIN/password fallback in the app. If the browser's data
  is cleared, the lock is removed too.
- This is a **local device lock, not a server login**: the fingerprint
  is checked by the phone itself. It cannot be tested in a sandbox —
  test it on a real phone (Chrome on Android/PC).

## Seed sites (crawled automatically on first start)

~210 useful public sites, in `web/app.py` (`SEED_SITES`): the owner's
3 sites first (Senori Web App, Senori, PhotoSheet — crawled up to 50
pages each), then Wikipedia + sisters, Britannica, Project Gutenberg,
MDN, Stack Overflow, GitHub, Khan Academy, BBC / Al Jazeera / NDTV /
Times of India / The Hindu / Indian Express, Bangla news (Anandabazar,
Prothom Alo, BBC Bangla, Ei Samay …), Hindi news (Aaj Tak, Jagran,
Amar Ujala …), WHO / CDC / NASA / Healthline, India govt sites,
food, travel, sports, finance, entertainment, education, jobs and
dictionaries. No YouTube / Facebook / Instagram / X (login or JS walls).

Crawl budget: 3 × 50 + 207 × 5 pages, 1s delay between requests, split
across 4 background worker threads — roughly 10–15 minutes wall time
for a full recrawl, inside the 30–45 minute budget. Search works
incrementally as pages land. A site that blocks the crawler or fails
robots.txt is simply skipped — the index is partial by design.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r web/requirements.txt
# Optional: export GEMINI_API_KEY=...   (AI Answer + image search)
python web/app.py        # http://localhost:5000
```

On first start the index is empty, so the seed sites are crawled in
the background by 4 worker threads (roughly 10–15 minutes for the full
~210-site list; search works while it runs). Add more sites from
**Admin** (URL + Name, or **Bulk Add** — paste many URLs, one per
line; names come from the page titles) or via
`POST /api/crawl {"url": ..., "name": ...}`. Local tests can skip the
seed crawl with `MURSHID_SKIP_SEED=1`.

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
