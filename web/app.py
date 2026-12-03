"""Murshid Search — own small search engine (Flask).

Searches ONLY the sites the owner added (seeds + Admin URLs). No
third-party search API is used for crawling, indexing or ranking.

Privacy: no user data is saved on the server, anywhere. Search queries
are never logged (werkzeug access logging is off; gunicorn's default
start command writes no access log), no search history is stored, no
tracking cookies are set, no analytics are sent. Each search is
processed in memory and forgotten. The ONLY data stored on the server
is the engine's own index (titles/text of the public pages the Admin
added) plus the Admin's URL list.

No login: search works fully without any sign-in, and sign-in is
never forced. No Register / Login / Sign Up / Google Sign-In in v1.

Optional AI features (image search + AI Answer) use GEMINI_API_KEY
from the environment (free key from Google AI Studio). No key = both
stay off; plain text search keeps working.
"""

import logging
import os
import queue
import sys
import threading
import time

import requests
from flask import Flask, jsonify, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai as ai_features  # noqa: E402
from crawler import crawl_site, normalize_url, start_crawl  # noqa: E402
from search import SearchEngine, db_file_lock  # noqa: E402

# Never log search queries (they travel in the URL). Werkzeug's access
# log is off; the app never logs a query anywhere.
logging.getLogger("werkzeug").setLevel(logging.ERROR)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("SEARCH_DB_PATH") or os.path.join(BASE_DIR, "index.db")

# Google Programmable Search — the optional "Web" tab. The engine id
# (cx) and the API key come from the environment, never from a file.
# Free tier: 100 searches/day. When the JSON API is unusable for any
# reason (no key/cx, 403, timeout), the Web tab falls back to Google's
# free cse.js widget, which needs only the public engine id (cx) —
# GOOGLE_CSE_WIDGET_CX below is a public search-engine ID, not a secret.
GOOGLE_CSE_CX = os.environ.get("GOOGLE_CSE_CX")
GOOGLE_CSE_API_KEY = os.environ.get("GOOGLE_CSE_API_KEY")
GOOGLE_CSE_URL = "https://www.googleapis.com/customsearch/v1"
GOOGLE_CSE_WIDGET_CX = "412f83202f71b4940"

# Admin API (for a separate admin service): shared secret from the
# environment. Unset = every /api/admin/* returns 503. The key is
# never logged anywhere. The guard itself is registered just after
# the Flask app is created below (it needs `app` to exist).
ADMIN_API_KEY = os.environ.get("ADMIN_API_KEY")


def google_web_search(query, limit=10):
    """Google Programmable Search (JSON API) for the Web tab.

    Returns (results, error): results is None when the engine is not
    configured (no cx / no API key); a list (possibly empty) when it
    is; error is a plain-words message when the call itself failed.
    Each result matches the index shape: title, url, snippet, kind.
    """
    if not GOOGLE_CSE_CX or not GOOGLE_CSE_API_KEY:
        return None, None
    try:
        resp = requests.get(GOOGLE_CSE_URL, params={
            "key": GOOGLE_CSE_API_KEY, "cx": GOOGLE_CSE_CX,
            "q": query, "num": max(1, min(int(limit or 10), 10)),
        }, timeout=15)
        resp.raise_for_status()
        items = (resp.json() or {}).get("items") or []
        out = []
        for it in items:
            out.append({
                "title": it.get("title") or it.get("displayLink") or it.get("link", ""),
                "url": it.get("link", ""),
                "snippet": it.get("snippet", ""),
                "kind": "web", "score": 0, "crawled_at": None,
            })
        return out, None
    except Exception as e:
        return [], "Web search did not work this time (%s)." % type(e).__name__

SEED_SITES = [
    # Priority seeds (the owner's own sites) — crawled up to 50 pages.
    ("https://senori.web.app", "Senori Web App"),
    ("https://senori.isroot.in", "Senori"),
    ("https://photosheet-studio.onrender.com", "PhotoSheet"),
    # Wikipedia & sisters — free reference, plain readable HTML.
    ("https://en.wikipedia.org", "Wikipedia"),
    ("https://bn.wikipedia.org", "Wikipedia Bangla"),
    ("https://hi.wikipedia.org", "Wikipedia Hindi"),
    ("https://simple.wikipedia.org", "Simple English Wikipedia"),
    ("https://en.wiktionary.org", "Wiktionary"),
    ("https://en.wikiquote.org", "Wikiquote"),
    ("https://en.wikibooks.org", "Wikibooks"),
    ("https://en.wikivoyage.org", "Wikivoyage"),
    ("https://en.wikisource.org", "Wikisource"),
    ("https://species.wikimedia.org", "Wikispecies"),
    # Reference.
    ("https://www.britannica.com", "Britannica"),
    ("https://www.gutenberg.org", "Project Gutenberg"),
    ("https://www.poetryfoundation.org", "Poetry Foundation"),
    ("https://arxiv.org", "arXiv"),
    ("https://www.sciencedaily.com", "ScienceDaily"),
    ("https://www.howstuffworks.com", "HowStuffWorks"),
    ("https://www.thoughtco.com", "ThoughtCo"),
    ("https://www.sparknotes.com", "SparkNotes"),
    ("https://www.cliffsnotes.com", "CliffsNotes"),
    ("https://standardebooks.org", "Standard Ebooks"),
    ("https://openlibrary.org", "Open Library"),
    ("https://www.loc.gov", "Library of Congress"),
    # Learning & tech docs.
    ("https://developer.mozilla.org", "MDN Web Docs"),
    ("https://stackoverflow.com", "Stack Overflow"),
    ("https://superuser.com", "Super User"),
    ("https://serverfault.com", "Server Fault"),
    ("https://askubuntu.com", "Ask Ubuntu"),
    ("https://math.stackexchange.com", "Mathematics Stack Exchange"),
    ("https://github.com", "GitHub"),
    ("https://www.w3schools.com", "W3Schools"),
    ("https://www.geeksforgeeks.org", "GeeksforGeeks"),
    ("https://www.tutorialspoint.com", "TutorialsPoint"),
    ("https://www.javatpoint.com", "Javatpoint"),
    ("https://www.programiz.com", "Programiz"),
    ("https://www.freecodecamp.org", "freeCodeCamp"),
    ("https://www.khanacademy.org", "Khan Academy"),
    ("https://www.coursera.org", "Coursera"),
    ("https://www.edx.org", "edX"),
    ("https://www.ted.com", "TED"),
    ("https://www.investopedia.com", "Investopedia"),
    ("https://www.zerodha.com/varsity", "Zerodha Varsity"),
    ("https://code.org", "Code.org"),
    # News — English.
    ("https://www.bbc.com/news", "BBC News"),
    ("https://www.aljazeera.com", "Al Jazeera"),
    ("https://www.ndtv.com", "NDTV"),
    ("https://timesofindia.indiatimes.com", "Times of India"),
    ("https://www.thehindu.com", "The Hindu"),
    ("https://indianexpress.com", "Indian Express"),
    ("https://www.hindustantimes.com", "Hindustan Times"),
    ("https://www.reuters.com", "Reuters"),
    ("https://www.dw.com", "Deutsche Welle"),
    ("https://www.theguardian.com", "The Guardian"),
    ("https://economictimes.indiatimes.com", "Economic Times"),
    ("https://www.news18.com", "News18"),
    ("https://www.firstpost.com", "Firstpost"),
    ("https://thewire.in", "The Wire"),
    ("https://scroll.in", "Scroll"),
    ("https://www.livemint.com", "Mint"),
    ("https://www.business-standard.com", "Business Standard"),
    ("https://www.deccanherald.com", "Deccan Herald"),
    ("https://www.telegraphindia.com", "The Telegraph"),
    ("https://www.moneycontrol.com", "Moneycontrol"),
    ("https://www.thedailystar.net", "The Daily Star"),
    ("https://bdnews24.com", "Bdnews24"),
    ("https://www.espncricinfo.com", "ESPNcricinfo"),
    ("https://www.cricbuzz.com", "Cricbuzz"),
    ("https://www.goal.com", "Goal"),
    ("https://www.theverge.com", "The Verge"),
    ("https://techcrunch.com", "TechCrunch"),
    ("https://arstechnica.com", "Ars Technica"),
    ("https://www.cnet.com", "CNET"),
    ("https://www.tomsguide.com", "Tom's Guide"),
    ("https://www.gsmarena.com", "GSMArena"),
    ("https://www.imdb.com", "IMDb"),
    ("https://www.rottentomatoes.com", "Rotten Tomatoes"),
    ("https://theprint.in", "ThePrint"),
    ("https://www.opindia.com", "OpIndia"),
    ("https://swarajyamag.com", "Swarajya"),
    ("https://www.indiatoday.in", "India Today"),
    ("https://www.outlookindia.com", "Outlook India"),
    ("https://www.theweek.in", "The Week"),
    ("https://www.dnaindia.com", "DNA India"),
    # News — Bangla.
    ("https://www.anandabazar.com", "Anandabazar Patrika"),
    ("https://www.prothomalo.com", "Prothom Alo"),
    ("https://www.bbc.com/bengali", "BBC Bangla"),
    ("https://eisamay.com", "Ei Samay"),
    ("https://bartamanpatrika.com", "Bartaman"),
    ("https://www.sangbadpratidin.in", "Sangbad Pratidin"),
    ("https://www.banglanews24.com", "BanglaNews24"),
    ("https://www.jugantor.com", "Jugantor"),
    ("https://www.kalerkantho.com", "Kaler Kantho"),
    ("https://samakal.com", "Samakal"),
    ("https://www.ittefaq.com.bd", "Ittefaq"),
    ("https://mzamin.com", "Manab Zamin"),
    ("https://www.bd-pratidin.com", "Bangladesh Pratidin"),
    ("https://dhakapost.com", "Dhaka Post"),
    # News — Hindi.
    ("https://www.bbc.com/hindi", "BBC Hindi"),
    ("https://www.aajtak.in", "Aaj Tak"),
    ("https://www.jagran.com", "Dainik Jagran"),
    ("https://www.livehindustan.com", "Live Hindustan"),
    ("https://www.amarujala.com", "Amar Ujala"),
    ("https://www.bhaskar.com", "Dainik Bhaskar"),
    ("https://www.patrika.com", "Patrika"),
    ("https://hindi.news18.com", "News18 Hindi"),
    ("https://www.abplive.com", "ABP Live"),
    ("https://zeenews.india.com", "Zee News"),
    ("https://www.oneindia.com", "Oneindia"),
    ("https://www.ndtv.in", "NDTV Hindi"),
    # Health & science.
    ("https://www.who.int", "WHO"),
    ("https://www.cdc.gov", "CDC"),
    ("https://www.nih.gov", "NIH"),
    ("https://www.nasa.gov", "NASA"),
    ("https://www.healthline.com", "Healthline"),
    ("https://www.mayoclinic.org", "Mayo Clinic"),
    ("https://www.webmd.com", "WebMD"),
    ("https://www.medicalnewstoday.com", "Medical News Today"),
    ("https://www.verywellhealth.com", "Verywell Health"),
    ("https://www.drugs.com", "Drugs.com"),
    ("https://www.livescience.com", "Live Science"),
    ("https://www.space.com", "Space.com"),
    # Govt & civic — India.
    ("https://www.india.gov.in", "India.gov.in"),
    ("https://www.pib.gov.in", "PIB India"),
    ("https://www.rbi.org.in", "RBI"),
    ("https://www.sebi.gov.in", "SEBI"),
    ("https://www.incometax.gov.in", "Income Tax India"),
    ("https://www.uidai.gov.in", "UIDAI Aadhaar"),
    ("https://passportindia.gov.in", "Passport India"),
    ("https://wb.gov.in", "West Bengal Govt"),
    ("https://www.upsc.gov.in", "UPSC"),
    ("https://www.ssc.gov.in", "SSC"),
    ("https://www.digitalindia.gov.in", "Digital India"),
    ("https://www.mygov.in", "MyGov India"),
    # Food & recipes.
    ("https://www.allrecipes.com", "Allrecipes"),
    ("https://www.tarladalal.com", "Tarla Dalal"),
    ("https://www.vegrecipesofindia.com", "Veg Recipes of India"),
    ("https://www.indianhealthyrecipes.com", "Swasthi's Recipes"),
    ("https://www.hebbarskitchen.com", "Hebbars Kitchen"),
    ("https://www.food.com", "Food.com"),
    ("https://www.bbcgoodfood.com", "BBC Good Food"),
    ("https://www.simplyrecipes.com", "Simply Recipes"),
    # Travel.
    ("https://www.lonelyplanet.com", "Lonely Planet"),
    ("https://wikitravel.org", "Wikitravel"),
    ("https://www.roughguides.com", "Rough Guides"),
    ("https://www.fodors.com", "Fodor's Travel"),
    ("https://www.frommers.com", "Frommer's"),
    ("https://www.tourism.gov.in", "Incredible India"),
    ("https://www.worldtravelguide.net", "World Travel Guide"),
    # Sports.
    ("https://www.espn.com", "ESPN"),
    ("https://www.skysports.com", "Sky Sports"),
    ("https://www.foxsports.com", "Fox Sports"),
    ("https://www.olympics.com", "Olympics"),
    ("https://www.fifa.com", "FIFA"),
    ("https://www.icc-cricket.com", "ICC Cricket"),
    # Finance.
    ("https://www.bankbazaar.com", "BankBazaar"),
    ("https://www.paisabazaar.com", "PaisaBazaar"),
    ("https://cleartax.in", "ClearTax"),
    ("https://groww.in", "Groww"),
    ("https://www.etmoney.com", "ET Money"),
    ("https://www.valueresearchonline.com", "Value Research"),
    ("https://www.morningstar.com", "Morningstar"),
    ("https://www.fool.com", "Motley Fool"),
    # Entertainment & lifestyle.
    ("https://www.bollywoodhungama.com", "Bollywood Hungama"),
    ("https://www.pinkvilla.com", "Pinkvilla"),
    ("https://www.filmfare.com", "Filmfare"),
    ("https://www.koimoi.com", "Koimoi"),
    ("https://www.vogue.in", "Vogue India"),
    ("https://www.elle.in", "Elle India"),
    ("https://www.femina.in", "Femina"),
    ("https://www.mensxp.com", "MensXP"),
    ("https://www.yourstory.com", "YourStory"),
    ("https://www.inc42.com", "Inc42"),
    # Education & exams.
    ("https://www.byjus.com", "BYJU'S"),
    ("https://www.unacademy.com", "Unacademy"),
    ("https://www.vedantu.com", "Vedantu"),
    ("https://www.embibe.com", "Embibe"),
    ("https://www.careers360.com", "Careers360"),
    ("https://www.jagranjosh.com", "Jagran Josh"),
    ("https://www.successcds.net", "SuccessCDs"),
    ("https://www.freshersworld.com", "Freshersworld"),
    ("https://www.sarkariresult.com", "Sarkari Result"),
    ("https://www.testbook.com", "Testbook"),
    # Jobs.
    ("https://www.monsterindia.com", "Monster India"),
    ("https://www.shine.com", "Shine.com"),
    ("https://www.timesjobs.com", "TimesJobs"),
    ("https://www.naukri.com", "Naukri"),
    ("https://www.indeed.co.in", "Indeed India"),
    # Religion & culture.
    ("https://www.iskcon.org", "ISKCON"),
    ("https://www.vedabase.io", "Vedabase"),
    ("https://www.hinduismtoday.com", "Hinduism Today"),
    ("https://www.speakingtree.in", "Speaking Tree"),
    ("https://www.sadhguru.org", "Sadhguru"),
    ("https://www.artofliving.org", "Art of Living"),
    # Weather & utilities.
    ("https://www.timeanddate.com", "Time and Date"),
    ("https://www.accuweather.com", "AccuWeather"),
    ("https://www.weather.gov", "weather.gov"),
    ("https://www.imd.gov.in", "IMD India"),
    ("https://www.rapidtables.com", "RapidTables"),
    # Dictionaries & books.
    ("https://www.dictionary.com", "Dictionary.com"),
    ("https://www.thesaurus.com", "Thesaurus.com"),
    ("https://www.collinsdictionary.com", "Collins Dictionary"),
    ("https://www.merriam-webster.com", "Merriam-Webster"),
    ("https://dictionary.cambridge.org", "Cambridge Dictionary"),
    ("https://www.urbandictionary.com", "Urban Dictionary"),
    ("https://www.goodreads.com", "Goodreads"),
    ("https://archive.org", "Internet Archive"),
    ("https://www.manybooks.net", "ManyBooks"),
    ("https://librivox.org", "LibriVox"),
]

# Crawl budget for the seed recrawl (background, never blocks a search):
# 3 priority seeds x 50 pages x 1s = 150s of delay;
# 207 extra seeds x 5 pages x 1s = 1035s of delay;
# total ~1185s of delay + fetch/parse overhead, split across
# SEED_WORKERS threads -> roughly 10-15 minutes wall time, inside
# the 30-45 minute budget. Search works incrementally as pages land.
PRIORITY_SEED_COUNT = 3
PRIORITY_SEED_CAP = 50
EXTRA_SEED_CAP = 5
SEED_WORKERS = 4

MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024  # image (5 MB) + overhead
app.config["JSON_AS_ASCII"] = False
engine = SearchEngine(DB_PATH)


@app.before_request
def _guard_admin_api():
    """Shared-secret guard for /api/admin/* only. Never logs the key."""
    if request.path.startswith("/api/admin/"):
        if not ADMIN_API_KEY:
            return jsonify({"error": "admin api not configured"}), 503
        if request.headers.get("X-Admin-Key") != ADMIN_API_KEY:
            return jsonify({"error": "unauthorized"}), 401

_seed_lock = threading.Lock()
_seed_state = {"running": False}


def _seed_worker(work_q):
    """One seeder thread: crawl seeds from the queue, one at a time."""
    while True:
        try:
            url, name, cap = work_q.get_nowait()
        except queue.Empty:
            return
        try:
            site_id, _created = engine.add_site(url, name)
            crawl_site(engine, site_id, url, max_pages=cap)
        except Exception:
            pass
        finally:
            work_q.task_done()


def _seed_watcher(work_q):
    """When the queue drains, mark the crawl finished so a later
    empty index (e.g. after a corrupt-DB rebuild) can start a fresh
    crawl instead of being blocked forever by a stale flag."""
    work_q.join()
    with _seed_lock:
        _seed_state["running"] = False


def _seed_if_empty():
    """On first start (empty index), crawl the seed sites in the
    background — a small pool of worker threads, never blocking the
    home page or a search. Search works incrementally as pages land.
    Set MURSHID_SKIP_SEED=1 to skip seeding (local tests only).

    Re-runnable: it starts a crawl whenever the index is empty and
    no crawl is running — including after a corrupt-DB rebuild wiped
    the index. The start decision is taken under the DB file lock so
    two processes (old + new container during a deploy) can never
    start competing crawls on the same DB; if the lock cannot be
    taken, this process simply skips and keeps serving.
    """
    with _seed_lock:
        if _seed_state["running"]:
            return
        if os.environ.get("MURSHID_SKIP_SEED") == "1":
            return
        if engine.stats()["total_sites"] == 0:
            with db_file_lock(DB_PATH, timeout=2.0) as locked:
                if not locked:
                    return
                # Re-check under the file lock: another process may
                # have seeded already while we waited.
                if engine.stats()["total_sites"] != 0:
                    return
                _seed_state["running"] = True
                work_q = queue.Queue()
                for i, (url, name) in enumerate(SEED_SITES):
                    cap = (PRIORITY_SEED_CAP if i < PRIORITY_SEED_COUNT
                           else EXTRA_SEED_CAP)
                    work_q.put((url, name, cap))
                for _ in range(SEED_WORKERS):
                    t = threading.Thread(target=_seed_worker,
                                         args=(work_q,), daemon=True)
                    t.start()
                threading.Thread(target=_seed_watcher, args=(work_q,),
                                 daemon=True).start()


def _on_db_healed():
    """The engine rebuilt a corrupt DB, so the index is empty — clear
    the stale "crawl running" flag (the old crawl's workers keep
    finishing their queue, but a fresh full crawl is needed) and
    restart the seed crawl so results refill on their own."""
    with _seed_lock:
        _seed_state["running"] = False
    _seed_if_empty()


engine.on_heal = _on_db_healed


_seed_if_empty()


# -- pages ---------------------------------------------------------------
@app.route("/")
def home():
    error = request.args.get("error")
    return render_template("index.html", error=error,
                           ai_on=ai_features.key_is_set())


def _parse_search_args():
    """Shared query parsing for /search, /api/search and /api/ai."""
    query = (request.args.get("q") or "").strip()
    try:
        limit = int(request.args.get("limit", "20"))
    except ValueError:
        limit = 20
    limit = 10 if limit <= 10 else (50 if limit >= 50 else 20)
    sort = request.args.get("sort", "relevance")
    if sort not in ("relevance", "newest"):
        sort = "relevance"
    exclude = [
        x for x in (request.args.get("exclude", "") or "").split(",") if x
    ]
    tab = request.args.get("filter", "all")
    if tab not in ("all", "site", "page", "web"):
        tab = "all"
    return query, limit, sort, exclude, tab


def _run_index_search(query, tab, limit, sort, exclude):
    """Index search only (no AI). Returns {results, corrected_query}."""
    results = engine.search(query, limit=limit,
                            exclude_site_ids=exclude, sort=sort)
    if tab == "site":
        results = [r for r in results if r.get("kind") == "site"]
    elif tab == "page":
        results = [r for r in results if r.get("kind") != "site"]
    corrected_query = None
    if not results:
        # Did-you-mean: try the closest indexed words.
        corrected_query = engine.suggest_correction(query)
        if corrected_query:
            alt = engine.search(corrected_query, limit=limit,
                                exclude_site_ids=exclude, sort=sort)
            if tab == "site":
                alt = [r for r in alt if r.get("kind") == "site"]
            elif tab == "page":
                alt = [r for r in alt if r.get("kind") != "site"]
            if alt:
                results = alt
            else:
                corrected_query = None
    return {"results": results, "corrected_query": corrected_query}


def _run_ai(query, results):
    """AI Answer for a query + its index results.

    Returns {ai_text, ai_general, ai_note}. Greetings / small talk get
    a friendly reply (local, no key needed) — never "index-e paini"
    for a hello. Tier 1: index HAS matches — grounded in snippets.
    Tier 2: index has NOTHING — general knowledge, clearly labelled.
    """
    greet = ai_features.greeting_reply(query)
    if greet:
        return {"ai_text": greet, "ai_general": False, "ai_note": None}
    if not ai_features.key_is_set():
        return {"ai_text": None, "ai_general": False,
                "ai_note": "AI Answer needs the AI key — text search works without it."}
    if results:
        ai_text = ai_features.ai_answer(query, results[:5])
        if ai_text is None:
            return {"ai_text": None, "ai_general": False,
                    "ai_note": "AI Answer is unavailable right now."}
        return {"ai_text": ai_text, "ai_general": False, "ai_note": None}
    general = ai_features.ai_answer_general(query)
    if general:
        return {"ai_text": general, "ai_general": True, "ai_note": None}
    return {"ai_text": None, "ai_general": False,
            "ai_note": "AI Answer is unavailable right now."}


def _do_search(query, tab, limit, sort, exclude):
    """Full search for the results page: index + AI, or the Web tab.

    Web tab: the JSON API is primary (unique cards). If it is unusable
    for any reason — not configured, 403, timeout — web_fallback is set
    and the page renders Google's free cse.js widget instead, so real
    Google results still appear and the tab never shows an empty/error
    state because of the API.
    """
    out = {"results": [], "corrected_query": None, "ai_text": None,
           "ai_note": None, "ai_general": False,
           "web_unconfigured": False, "web_fallback": False}
    if not query:
        return out
    if tab == "web":
        web_results, web_error = google_web_search(query, limit)
        if web_results is None or web_error:
            out["web_fallback"] = True
            out["ai_note"] = "Web results from Google."
        else:
            out["results"] = web_results
            out["ai_note"] = "Web results from Google."
        return out
    found = _run_index_search(query, tab, limit, sort, exclude)
    out.update(found)
    out.update(_run_ai(query, out["results"]))
    return out


@app.route("/search")
def search_page():
    query, limit, sort, exclude, tab = _parse_search_args()
    out = _do_search(query, tab, limit, sort, exclude)
    return render_template(
        "results.html", query=query, results=out["results"],
        ai_text=out["ai_text"], ai_note=out["ai_note"],
        ai_general=out["ai_general"],
        web_unconfigured=out["web_unconfigured"],
        web_fallback=out["web_fallback"],
        google_cx=GOOGLE_CSE_WIDGET_CX,
        ai_on=ai_features.key_is_set(),
        from_image=request.args.get("from") == "image",
        tab=tab, sort=sort, limit=limit, exclude=",".join(exclude),
        corrected_query=out["corrected_query"],
    )


def _bulk_add_urls(urls):
    """Shared by the /admin/bulk form and the /api/admin/bulk API:
    add each URL (domain name first, title refreshed from the page in
    the background) and start its crawl. Returns [(site_id, url)]."""
    added = []
    for url in urls:
        site_id, _created = engine.add_site(url, _default_name(url))
        start_crawl(engine, site_id, url)
        added.append((site_id, url))
    if urls:
        t = threading.Thread(target=_refresh_titles, args=(urls,),
                             daemon=True)
        t.start()
    return added


@app.route("/admin/bulk", methods=["POST"])
def admin_bulk():
    """Bulk add: paste many URLs (one per line). Each is added with a
    domain-derived name and crawled; a background thread refreshes the
    name from the page title when it can be fetched."""
    raw = request.form.get("urls", "") or ""
    urls = []
    seen = set()
    for line in raw.splitlines():
        url = normalize_url(line)
        if url and url not in seen:
            seen.add(url)
            urls.append(url)
    _bulk_add_urls(urls)
    return redirect(url_for("admin", added=len(urls)))


def _refresh_titles(urls):
    """Fetch each added URL's <title> once and refresh the site name
    (the name is the primary search key). Falls back to the domain
    when the title cannot be fetched."""
    import requests
    from bs4 import BeautifulSoup
    for url in urls:
        try:
            resp = requests.get(
                url, timeout=10,
                headers={"User-Agent": "MurshidSearchBot/1.0"},
            )
            if resp.status_code == 200 and "text/html" in resp.headers.get(
                    "Content-Type", ""):
                soup = BeautifulSoup(resp.text, "html.parser")
                if soup.title and soup.title.string:
                    title = soup.title.string.strip()
                    if title:
                        engine.add_site(url, title[:120])
        except Exception:
            pass
        time.sleep(1)


@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        url = normalize_url(request.form.get("url", ""))
        name = (request.form.get("name", "") or "").strip()
        if url:
            if not name:
                name = _default_name(url)
            site_id, _created = engine.add_site(url, name)
            start_crawl(engine, site_id, url)
        return redirect(url_for("admin"))
    return render_template("admin.html", sites=engine.get_sites(),
                           added=request.args.get("added"))


@app.route("/sites")
def sites_redirect():
    return redirect(url_for("admin"))


@app.route("/admin/<int:site_id>/recrawl", methods=["POST"])
def admin_recrawl(site_id):
    site = engine.get_site(site_id)
    if site:
        engine.set_site_status(site_id, "pending", 0)
        engine.clear_site_pages(site_id)
        start_crawl(engine, site_id, site["url"])
    return redirect(url_for("admin"))


@app.route("/admin/<int:site_id>/delete", methods=["POST"])
def admin_delete(site_id):
    engine.delete_site(site_id)
    return redirect(url_for("admin"))


@app.route("/settings")
def settings():
    return render_template("settings.html")


@app.route("/policy")
def policy():
    return render_template("policy.html")


# -- image search (Google Lens-style, optional) ---------------------------
@app.route("/image-search", methods=["POST"])
def image_search():
    if not ai_features.key_is_set():
        return redirect(url_for("home", error="image_key"))
    f = request.files.get("image")
    if not f or not f.filename:
        return redirect(url_for("home", error="image_type"))
    if f.mimetype not in ALLOWED_IMAGE_TYPES:
        return redirect(url_for("home", error="image_type"))
    data = f.read()
    if len(data) > MAX_IMAGE_BYTES:
        return redirect(url_for("home", error="image_type"))
    keywords = ai_features.describe_image(data)
    if not keywords:
        return redirect(url_for("home", error="image_failed"))
    return redirect(url_for("search_page", q=keywords, **{"from": "image"}))


# -- API ------------------------------------------------------------------
@app.route("/api/suggest")
def api_suggest():
    q = (request.args.get("q") or "").strip()
    exclude = [
        x for x in (request.args.get("exclude", "") or "").split(",") if x
    ]
    return jsonify(engine.suggest(q, exclude_site_ids=exclude))


@app.route("/api/search")
def api_search():
    """Instant search (live, no page reload): results only, no AI —
    fast by design. The AI box is fetched separately via /api/ai so a
    slow AI call never holds the results back."""
    from urllib.parse import quote as _quote
    query, limit, sort, exclude, tab = _parse_search_args()
    if not query:
        return jsonify({"query": "", "results": [], "corrected_query": None,
                        "web_fallback": False, "tab": tab})
    if tab == "web":
        web_results, web_error = google_web_search(query, limit)
        if web_results is None or web_error:
            return jsonify({
                "query": query, "results": [], "corrected_query": None,
                "web_fallback": True, "tab": tab,
                "web_url": "/search?q=" + _quote(query) + "&filter=web",
            })
        return jsonify({"query": query, "results": web_results,
                        "corrected_query": None, "web_fallback": False,
                        "tab": tab})
    found = _run_index_search(query, tab, limit, sort, exclude)
    return jsonify({"query": query, "results": found["results"],
                    "corrected_query": found["corrected_query"],
                    "web_fallback": False, "tab": tab})


@app.route("/api/ai")
def api_ai():
    """AI Answer for the live search (fetched in parallel with
    /api/search so it appears when ready, above the results)."""
    query, limit, sort, exclude, tab = _parse_search_args()
    if not query:
        return jsonify({"ai_text": None, "ai_general": False,
                        "ai_note": None})
    if tab == "web":
        return jsonify({"ai_text": None, "ai_general": False,
                        "ai_note": "Web results from Google."})
    found = _run_index_search(query, tab, limit, sort, exclude)
    return jsonify(_run_ai(query, found["results"]))


@app.route("/api/stats")
def api_stats():
    return jsonify(engine.stats())


@app.route("/api/sites")
def api_sites():
    return jsonify(engine.get_sites())


@app.route("/api/feed")
def api_feed():
    """Latest indexed pages, for the home feed."""
    return jsonify(engine.feed())


@app.route("/api/crawl", methods=["POST"])
def api_crawl():
    body = request.get_json(silent=True) or {}
    url = normalize_url(body.get("url", ""))
    name = (body.get("name", "") or "").strip()
    if not url:
        return jsonify({"error": "URL is required"}), 400
    if not name:
        name = _default_name(url)
    site_id, created = engine.add_site(url, name)
    start_crawl(engine, site_id, url)
    return jsonify({"site_id": site_id, "url": url, "name": name,
                    "created": created, "status": "crawling"})


@app.route("/api/recrawl/<int:site_id>", methods=["POST"])
def api_recrawl(site_id):
    site = engine.get_site(site_id)
    if not site:
        return jsonify({"error": "site not found"}), 404
    engine.set_site_status(site_id, "pending", 0)
    engine.clear_site_pages(site_id)
    start_crawl(engine, site_id, site["url"])
    return jsonify({"ok": True, "status": "crawling"})


# -- Admin API (for a separate admin service) ---------------------------
# Guarded by _guard_admin_api above: ADMIN_API_KEY unset -> 503 for
# every /api/admin/*; wrong X-Admin-Key header -> 401. Reuses the
# existing engine methods — no new storage, no history logging.
@app.route("/api/admin/stats")
def api_admin_stats():
    return jsonify(engine.stats())


@app.route("/api/admin/sites")
def api_admin_sites():
    out = []
    for s in engine.get_sites():
        out.append({
            "id": s["id"], "url": s["url"], "name": s["name"],
            "status": s["status"],
            "pages_indexed": s.get("page_count", 0),
            "created_at": s.get("created_at"),
            "last_crawled": s.get("last_crawled"),
        })
    return jsonify(out)


@app.route("/api/admin/add", methods=["POST"])
def api_admin_add():
    body = request.get_json(silent=True) or {}
    url = normalize_url(body.get("url", ""))
    name = (body.get("name", "") or "").strip()
    if not url:
        return jsonify({"error": "URL is required"}), 400
    if not name:
        name = _default_name(url)
    site_id, created = engine.add_site(url, name)
    start_crawl(engine, site_id, url)
    threading.Thread(target=_refresh_titles, args=([url],),
                     daemon=True).start()
    return jsonify({"site_id": site_id, "url": url, "name": name,
                    "created": created, "status": "crawling"})


@app.route("/api/admin/bulk", methods=["POST"])
def api_admin_bulk():
    body = request.get_json(silent=True) or {}
    raw = body.get("urls") or []
    urls = []
    seen = set()
    for line in raw:
        url = normalize_url(str(line))
        if url and url not in seen:
            seen.add(url)
            urls.append(url)
    added = _bulk_add_urls(urls)
    return jsonify({"added": len(added),
                    "site_ids": [sid for sid, _u in added]})


@app.route("/api/admin/recrawl", methods=["POST"])
def api_admin_recrawl():
    body = request.get_json(silent=True) or {}
    try:
        site_id = int(body.get("id"))
    except (TypeError, ValueError):
        return jsonify({"error": "id is required"}), 400
    site = engine.get_site(site_id)
    if not site:
        return jsonify({"error": "site not found"}), 404
    engine.set_site_status(site_id, "pending", 0)
    engine.clear_site_pages(site_id)
    start_crawl(engine, site_id, site["url"])
    return jsonify({"ok": True, "status": "crawling"})


@app.route("/api/admin/delete", methods=["POST"])
def api_admin_delete():
    body = request.get_json(silent=True) or {}
    try:
        site_id = int(body.get("id"))
    except (TypeError, ValueError):
        return jsonify({"error": "id is required"}), 400
    if not engine.get_site(site_id):
        return jsonify({"error": "site not found"}), 404
    engine.delete_site(site_id)
    return jsonify({"ok": True})


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


def _default_name(url):
    from urllib.parse import urlparse
    host = urlparse(url).netloc
    return host.replace("www.", "") or url


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")),
            threaded=True)
