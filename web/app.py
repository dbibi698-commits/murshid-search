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
import sys
import threading

from flask import Flask, jsonify, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai as ai_features  # noqa: E402
from crawler import normalize_url, start_crawl  # noqa: E402
from search import SearchEngine  # noqa: E402

# Never log search queries (they travel in the URL). Werkzeug's access
# log is off; the app never logs a query anywhere.
logging.getLogger("werkzeug").setLevel(logging.ERROR)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("SEARCH_DB_PATH") or os.path.join(BASE_DIR, "index.db")

SEED_SITES = [
    ("https://senori.web.app", "Senori Web App"),
    ("https://senori.isroot.in", "Senori"),
    ("https://photosheet-studio.onrender.com", "PhotoSheet"),
]

MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024  # image (5 MB) + overhead
app.config["JSON_AS_ASCII"] = False
engine = SearchEngine(DB_PATH)

_seed_lock = threading.Lock()
_seeded = False


def _seed_if_empty():
    """On first start (empty index), crawl the owner's seed sites."""
    global _seeded
    with _seed_lock:
        if _seeded:
            return
        _seeded = True
        if engine.stats()["total_sites"] == 0:
            for url, name in SEED_SITES:
                site_id, _created = engine.add_site(url, name)
                start_crawl(engine, site_id, url)


_seed_if_empty()


# -- pages ---------------------------------------------------------------
@app.route("/")
def home():
    error = request.args.get("error")
    return render_template("index.html", error=error,
                           ai_on=ai_features.key_is_set())


@app.route("/search")
def search_page():
    query = (request.args.get("q") or "").strip()
    # Visitor's search settings, passed in the URL by the search form:
    # results per page (10/20/50), sort, excluded site ids.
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
    if tab not in ("all", "site", "page"):
        tab = "all"
    results = []
    corrected_query = None
    ai_text = None
    ai_note = None
    if query:
        results = engine.search(query, limit=limit,
                                exclude_site_ids=exclude, sort=sort)
        if tab == "site":
            results = [r for r in results if r.get("kind") == "site"]
        elif tab == "page":
            results = [r for r in results if r.get("kind") != "site"]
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
        if ai_features.key_is_set():
            if results:
                ai_text = ai_features.ai_answer(query, results[:5])
                if ai_text is None:
                    ai_note = "AI Answer is unavailable right now."
            else:
                ai_text = "Ei bisoye index-e kichu paini"
        else:
            ai_note = "AI Answer needs the AI key — text search works without it."
    return render_template(
        "results.html", query=query, results=results,
        ai_text=ai_text, ai_note=ai_note,
        ai_on=ai_features.key_is_set(),
        from_image=request.args.get("from") == "image",
        tab=tab, sort=sort, limit=limit, exclude=",".join(exclude),
        corrected_query=corrected_query,
    )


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
    return render_template("admin.html", sites=engine.get_sites())


@app.route("/sites")
def sites_redirect():
    return redirect(url_for("admin"))


@app.route("/admin/<int:site_id>/recrawl", methods=["POST"])
def admin_recrawl(site_id):
    site = engine.get_site(site_id)
    if site:
        engine.set_site_status(site_id, "pending", 0)
        with engine._write_lock, engine._connect() as conn:
            conn.execute("DELETE FROM pages WHERE site_id = ?", (site_id,))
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


@app.route("/api/stats")
def api_stats():
    return jsonify(engine.stats())


@app.route("/api/sites")
def api_sites():
    return jsonify(engine.get_sites())


@app.route("/api/feed")
def api_feed():
    """Latest indexed pages, for the home feed."""
    with engine._connect() as conn:
        rows = conn.execute(
            "SELECT url, title, text, site, crawled_at FROM pages "
            "ORDER BY crawled_at DESC, id DESC LIMIT 8"
        ).fetchall()
    items = []
    for r in rows:
        text = " ".join((r["text"] or "").split())
        items.append({
            "url": r["url"],
            "title": r["title"] or r["url"],
            "snippet": text[:160] + ("…" if len(text) > 160 else ""),
            "site": r["site"] or "",
            "crawled_at": r["crawled_at"] or "",
        })
    return jsonify(items)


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
    with engine._write_lock, engine._connect() as conn:
        conn.execute("DELETE FROM pages WHERE site_id = ?", (site_id,))
    start_crawl(engine, site_id, site["url"])
    return jsonify({"ok": True, "status": "crawling"})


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
