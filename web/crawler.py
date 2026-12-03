"""Murshid Search — the crawler.

Polite, small, own code: fetches only pages on the seed URL's own host,
max 50 pages per site by default (seed sites may pass a lower cap),
max depth 2, 1 second between requests, 10 second timeout per request
(one retry at 30s if a wake-up-slow host times out), respects robots.txt,
skips non-HTML and binary URLs.
Runs in background threads so the UI never freezes.
"""

import re
import threading
import time
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

MAX_PAGES_PER_SITE = 50
MAX_DEPTH = 2
REQUEST_DELAY = 1.0
TIMEOUT = 10
RETRY_TIMEOUT = 30
USER_AGENT = "MurshidSearchBot/1.0 (+https://murshid-search.onrender.com)"

SKIP_EXTENSIONS = {
    ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico",
    ".mp3", ".mp4", ".webm", ".zip", ".gz", ".rar", ".exe", ".apk",
    ".css", ".js", ".json", ".xml", ".woff", ".woff2", ".ttf", ".otf",
    ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
}

_active = {}
_active_lock = threading.Lock()


def normalize_url(url):
    url = (url or "").strip()
    if not url:
        return None
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    parsed = urlparse(url)
    if not parsed.netloc:
        return None
    # Drop the fragment; keep path + query.
    clean = parsed._replace(fragment="").geturl()
    return clean.rstrip("/") or clean


def _is_binary(url):
    path = urlparse(url).path.lower()
    return any(path.endswith(ext) for ext in SKIP_EXTENSIONS)


def _robots_allowed(session, base_url):
    parsed = urlparse(base_url)
    robots_url = "%s://%s/robots.txt" % (parsed.scheme, parsed.netloc)
    rp = RobotFileParser()
    rp.set_url(robots_url)
    try:
        rp.read()
    except Exception:
        return lambda u: True  # no robots.txt -> everything allowed
    return lambda u: rp.can_fetch(USER_AGENT, u)


def _fetch(session, url):
    try:
        resp = session.get(url, timeout=TIMEOUT)
    except requests.Timeout:
        # Slow hosts (e.g. a sleeping free Render service) get one retry.
        resp = session.get(url, timeout=RETRY_TIMEOUT)
    return resp


def _extract_text(soup):
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header"]):
        tag.decompose()
    text = soup.get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text)
    return text[:20000]


def crawl_site(engine, site_id, seed_url, max_pages=MAX_PAGES_PER_SITE):
    """Crawl one site in this thread. Updates the site's progress as it goes."""
    with _active_lock:
        if site_id in _active:
            return
        _active[site_id] = True
    try:
        _crawl(engine, site_id, seed_url, max_pages)
    finally:
        with _active_lock:
            _active.pop(site_id, None)


def _crawl(engine, site_id, seed_url, max_pages):
    seed = normalize_url(seed_url)
    if not seed:
        engine.set_site_status(site_id, "error")
        return
    host = urlparse(seed).netloc
    scheme = urlparse(seed).scheme
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    allowed = _robots_allowed(session, seed)

    engine.set_site_status(site_id, "crawling", 0)
    queue = [(seed, 0)]
    visited = set()
    indexed = 0
    try:
        while queue and indexed < max_pages:
            url, depth = queue.pop(0)
            if url in visited:
                continue
            visited.add(url)
            if _is_binary(url) or not allowed(url):
                continue
            try:
                resp = _fetch(session, url)
            except Exception:
                continue
            ctype = resp.headers.get("Content-Type", "")
            if resp.status_code != 200 or "text/html" not in ctype:
                continue
            try:
                soup = BeautifulSoup(resp.text, "html.parser")
            except Exception:
                continue
            title = ""
            if soup.title and soup.title.string:
                title = soup.title.string.strip()
            if not title:
                title = url
            text = _extract_text(soup)
            if text:
                engine.upsert_page(url, title, text, seed, site_id)
                indexed += 1
                engine.set_site_status(site_id, "crawling", indexed)
            if depth < MAX_DEPTH:
                for a in soup.find_all("a", href=True):
                    link = urljoin(url, a["href"])
                    link = normalize_url(link)
                    if not link:
                        continue
                    p = urlparse(link)
                    if p.scheme not in ("http", "https"):
                        continue
                    if p.netloc != host:
                        continue
                    if link not in visited and not _is_binary(link):
                        queue.append((link, depth + 1))
            time.sleep(REQUEST_DELAY)
        engine.set_site_status(site_id, "done", indexed)
    except Exception:
        engine.set_site_status(
            site_id, "done" if indexed else "error", indexed
        )


def start_crawl(engine, site_id, seed_url, max_pages=MAX_PAGES_PER_SITE):
    t = threading.Thread(
        target=crawl_site, args=(engine, site_id, seed_url, max_pages),
        daemon=True
    )
    t.start()
    return t
