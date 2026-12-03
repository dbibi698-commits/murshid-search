"""Murshid Search — the engine.

Own index, own ranking, no third-party search API anywhere.
SQLite FTS5 stores the titles/text of the public pages the Admin added.
Each search is processed in memory and forgotten — nothing about a
visitor's searches is ever stored or logged.

Ranking (highest first): site Name > page title > page URL > page text.
Partial words match: FTS5 prefix matching ("sen" matches "senori",
"photo" matches "PhotoSheet") plus a substring fallback on title/URL.
Sort can be Relevance (default) or Newest first. Sites can be excluded
per search (the visitor's own choice, passed in by the caller).
"""

import difflib
import fcntl
import functools
import os
import re
import sqlite3
import threading
import time
from contextlib import contextmanager

_WORD_RE = re.compile(r"\w+", re.UNICODE)

SCHEMA = """
CREATE TABLE IF NOT EXISTS sites(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  url TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  status TEXT DEFAULT 'pending',
  pages_indexed INTEGER DEFAULT 0,
  created_at TEXT,
  last_crawled TEXT
);

CREATE TABLE IF NOT EXISTS pages(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  url TEXT UNIQUE NOT NULL,
  title TEXT,
  text TEXT,
  site TEXT,
  site_id INTEGER,
  crawled_at TEXT
);

CREATE VIRTUAL TABLE IF NOT EXISTS pages_fts
USING fts5(title, text, content='pages', content_rowid='id');

CREATE TRIGGER IF NOT EXISTS pages_ai AFTER INSERT ON pages BEGIN
  INSERT INTO pages_fts(rowid, title, text)
  VALUES (new.id, new.title, new.text);
END;

CREATE TRIGGER IF NOT EXISTS pages_ad AFTER DELETE ON pages BEGIN
  INSERT INTO pages_fts(pages_fts, rowid, title, text)
  VALUES ('delete', old.id, old.title, old.text);
END;

CREATE TRIGGER IF NOT EXISTS pages_au AFTER UPDATE ON pages BEGIN
  INSERT INTO pages_fts(pages_fts, rowid, title, text)
  VALUES ('delete', old.id, old.title, old.text);
  INSERT INTO pages_fts(rowid, title, text)
  VALUES (new.id, new.title, new.text);
END;
"""


def _is_healable(exc):
    """Is this SQLite error one a rebuild can fix? A malformed
    database (DatabaseError) — and "no such table", which is what a
    query sees when another process deleted the DB file mid-rebuild
    and this connection still points at the old (empty) inode."""
    if isinstance(exc, sqlite3.DatabaseError):
        return True
    return (isinstance(exc, sqlite3.OperationalError)
            and "no such table" in str(exc).lower())


@contextmanager
def db_file_lock(db_path, timeout=5.0):
    """Exclusive flock on <db>.lock, non-blocking with a short
    timeout. Yields True when the lock was taken, False when another
    process holds it (caller must then skip its heal/crawl attempt
    and carry on serving — never block a request on the lock).
    The lock releases automatically if the holder process dies."""
    fd = None
    try:
        fd = os.open(db_path + ".lock", os.O_CREAT | os.O_RDWR, 0o644)
        deadline = time.monotonic() + timeout
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    os.close(fd)
                    fd = None
                    break
                time.sleep(0.05)
        yield fd is not None
    finally:
        if fd is not None:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
            os.close(fd)


def tokenize(query):
    """Split a query into plain word tokens (any script: Latin, Bengali, Hindi)."""
    return _WORD_RE.findall((query or "").lower())


def _matched_tokens(tokens, *texts):
    """Which query tokens match any of the given texts — by substring
    or by word-prefix. Used to rank by HOW MANY words matched: a page
    matching three query words outranks one matching a single word,
    whatever the tier. Any single word (even from the middle of a
    name/URL) counts as a match."""
    hay = " ".join(t or "" for t in texts).lower()
    if not hay:
        return set()
    hay_words = _WORD_RE.findall(hay)
    out = set()
    for tok in tokens:
        if tok in hay:
            out.add(tok)
            continue
        for w in hay_words:
            if w.startswith(tok):
                out.add(tok)
                break
    return out


def _heal_guard(method):
    """Per-query self-healing for every public engine method.

    If a query hits a corrupt database (DatabaseError, or "no such
    table" from a mid-rebuild race), rebuild the DB once and retry
    the query once before giving up — a corrupt DB must never
    produce a permanent 500 again; the next request heals it.
    Re-entrant calls (e.g. search() -> get_sites()) pass straight
    through, so the heal + retry happen exactly once, at the
    outermost call, with fresh connections. A transient
    "database is locked" is retried once after a short sleep.
    """
    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        if getattr(self._guard, "active", False):
            return method(self, *args, **kwargs)
        self._guard.active = True
        try:
            return method(self, *args, **kwargs)
        except Exception as exc:
            if _is_healable(exc):
                self._heal_once()
                return method(self, *args, **kwargs)
            if (isinstance(exc, sqlite3.OperationalError)
                    and "database is locked" in str(exc).lower()):
                time.sleep(0.5)
                return method(self, *args, **kwargs)
            raise
        finally:
            self._guard.active = False
    return wrapper


class SearchEngine:
    def __init__(self, db_path):
        self.db_path = db_path
        self._write_lock = threading.RLock()
        self._heal_lock = threading.Lock()
        self._guard = threading.local()
        self.heal_count = 0
        # Optional callback fired (after the locks release) whenever a
        # rebuild actually happens — app.py uses it to restart the
        # seed crawl so the fresh index refills on its own.
        self.on_heal = None
        try:
            with self._connect() as conn:
                # DELETE journal (not WAL): no -shm/-wal files, so a
                # deploy can never leave torn shared-memory files
                # behind. FULL sync so a killed process cannot leave
                # a half-written transaction.
                conn.execute("PRAGMA journal_mode=DELETE")
                conn.execute("PRAGMA synchronous=FULL")
                conn.executescript(SCHEMA)
                # A corrupt database still opens but fails on read, so
                # verify integrity on every boot. "ok" = healthy.
                row = conn.execute("PRAGMA integrity_check").fetchone()
                if row is None or (row[0] or "").strip().lower() != "ok":
                    raise sqlite3.DatabaseError(
                        "integrity_check failed: %s"
                        % (row[0] if row else "no result")
                    )
        except sqlite3.DatabaseError:
            self._heal_once()
            with self._connect() as conn:
                conn.execute("PRAGMA journal_mode=DELETE")
                conn.execute("PRAGMA synchronous=FULL")
                conn.executescript(SCHEMA)

    def _heal_once(self):
        """Rebuild a corrupt database exactly once, file-locked so
        two processes (e.g. old + new container during a deploy) can
        never rebuild the same DB at the same time. If the lock
        cannot be taken, another process is already rebuilding — skip
        and let the retry hit the fixed DB. Only called when a query
        or the boot check actually fails; a healthy DB is never
        touched."""
        with self._heal_lock:
            healed = False
            with db_file_lock(self.db_path, timeout=5.0) as locked:
                if locked:
                    print("DB corrupt — rebuilding fresh index", flush=True)
                    for suffix in ("", "-shm", "-wal", "-journal"):
                        try:
                            os.remove(self.db_path + suffix)
                        except FileNotFoundError:
                            pass
                        except OSError:
                            pass
                    with self._connect() as conn:
                        conn.execute("PRAGMA journal_mode=DELETE")
                        conn.execute("PRAGMA synchronous=FULL")
                        conn.executescript(SCHEMA)
                    self.heal_count += 1
                    healed = True
                else:
                    print("DB heal skipped — another process is "
                          "rebuilding; retrying query", flush=True)
            # Fire the callback only after every lock is released, so
            # a reseed can take the file lock itself if it needs to.
            if healed and callable(getattr(self, "on_heal", None)):
                try:
                    self.on_heal()
                except Exception:
                    pass

    def _connect(self):
        conn = sqlite3.connect(self.db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        # synchronous is per-connection; FULL on every connection so
        # no process can leave a half-written transaction behind.
        conn.execute("PRAGMA synchronous=FULL")
        return conn

    # -- sites (the Admin's URL list) ------------------------------------
    @_heal_guard
    def add_site(self, url, name):
        with self._write_lock, self._connect() as conn:
            cur = conn.execute(
                "INSERT OR IGNORE INTO sites(url, name, created_at) "
                "VALUES (?, ?, datetime('now'))",
                (url, name),
            )
            if cur.rowcount == 0:
                row = conn.execute(
                    "SELECT id FROM sites WHERE url = ?", (url,)
                ).fetchone()
                # Name is the primary search key — keep it fresh.
                conn.execute(
                    "UPDATE sites SET name = ? WHERE url = ?", (name, url)
                )
                return row["id"], False
            return cur.lastrowid, True

    @_heal_guard
    def get_sites(self):
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT s.id, s.url, s.name, s.status, s.created_at, "
                "s.last_crawled, "
                "(SELECT COUNT(*) FROM pages p WHERE p.site_id = s.id) "
                "AS page_count "
                "FROM sites s ORDER BY s.created_at DESC, s.id DESC"
            ).fetchall()
            return [dict(r) for r in rows]

    @_heal_guard
    def get_site(self, site_id):
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM sites WHERE id = ?", (site_id,)
            ).fetchone()
            return dict(row) if row else None

    @_heal_guard
    def delete_site(self, site_id):
        with self._write_lock, self._connect() as conn:
            conn.execute("DELETE FROM pages WHERE site_id = ?", (site_id,))
            conn.execute("DELETE FROM sites WHERE id = ?", (site_id,))

    @_heal_guard
    def clear_site_pages(self, site_id):
        """Delete a site's indexed pages only (recrawl): the site row
        stays, so the crawl can refill it."""
        with self._write_lock, self._connect() as conn:
            conn.execute("DELETE FROM pages WHERE site_id = ?", (site_id,))

    @_heal_guard
    def set_site_status(self, site_id, status, pages_indexed=None):
        with self._write_lock, self._connect() as conn:
            if pages_indexed is None:
                conn.execute(
                    "UPDATE sites SET status = ?, "
                    "last_crawled = datetime('now') WHERE id = ?",
                    (status, site_id),
                )
            else:
                conn.execute(
                    "UPDATE sites SET status = ?, pages_indexed = ? "
                    "WHERE id = ?",
                    (status, pages_indexed, site_id),
                )

    # -- pages ------------------------------------------------------------
    @_heal_guard
    def upsert_page(self, url, title, text, site_url, site_id):
        with self._write_lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO pages(url, title, text, site, site_id, crawled_at) "
                "VALUES (?, ?, ?, ?, ?, datetime('now')) "
                "ON CONFLICT(url) DO UPDATE SET "
                "title = excluded.title, text = excluded.text, "
                "site = excluded.site, site_id = excluded.site_id, "
                "crawled_at = datetime('now')",
                (url, title, text, site_url, site_id),
            )

    @_heal_guard
    def page_count(self):
        with self._connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0]

    @_heal_guard
    def stats(self):
        with self._connect() as conn:
            total_pages = conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0]
            total_sites = conn.execute("SELECT COUNT(*) FROM sites").fetchone()[0]
            return {"total_pages": total_pages, "total_sites": total_sites}

    @_heal_guard
    def feed(self, limit=8):
        """Latest indexed pages, for the home feed."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT url, title, text, site, crawled_at FROM pages "
                "ORDER BY crawled_at DESC, id DESC LIMIT ?",
                (max(1, min(int(limit or 8), 50)),),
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
        return items

    # -- search -----------------------------------------------------------
    @_heal_guard
    def search(self, query, limit=20, exclude_site_ids=None, sort="relevance"):
        """Ranked results. Each result: url, title, snippet, score, crawled_at.

        exclude_site_ids: site ids whose pages are left out entirely.
        sort: 'relevance' (Name > title > URL > text) or 'newest'.
        """
        tokens = tokenize(query)
        if not tokens:
            return []
        exclude = set()
        for x in (exclude_site_ids or []):
            try:
                exclude.add(int(x))
            except (TypeError, ValueError):
                continue
        limit = max(1, min(int(limit or 20), 50))
        found = {}

        def put(url, title, snippet, score, fts_rank=0.0, crawled_at="",
                kind="page", matched=None):
            cur = found.get(url)
            if cur is None:
                found[url] = {
                    "url": url,
                    "title": title or url,
                    "snippet": snippet or "",
                    "score": score,
                    "fts_rank": fts_rank,
                    "crawled_at": crawled_at or "",
                    "kind": kind,
                    "matched": set(matched or ()),
                }
            else:
                if score > cur["score"]:
                    cur["score"] = score
                    cur["fts_rank"] = fts_rank
                cur["matched"] |= set(matched or ())

        excl_sql = ""
        excl_params = []
        if exclude:
            excl_sql = " AND p.site_id NOT IN (%s)" % ",".join(
                "?" * len(exclude)
            )
            excl_params = list(exclude)

        with self._connect() as conn:
            # Tier 1 — site Name (the primary search key): 100.
            # Prefix match on any word of the name, or substring.
            for site in self.get_sites():
                if site["id"] in exclude:
                    continue
                name = (site["name"] or "").strip()
                if not name:
                    continue
                name_l = name.lower()
                name_words = _WORD_RE.findall(name_l)
                hit = False
                for tok in tokens:
                    if tok in name_l:
                        hit = True
                        break
                    for w in name_words:
                        if w.startswith(tok):
                            hit = True
                            break
                    if hit:
                        break
                if hit:
                    put(site["url"], name, site["url"], 100,
                        crawled_at=site.get("last_crawled")
                        or site.get("created_at") or "", kind="site",
                        matched=_matched_tokens(tokens, name))

            # Tier 2 — title prefix (FTS5 column filter): 50.
            fts_title = " OR ".join('{title} : "%s"*' % t for t in tokens)
            rows = conn.execute(
                "SELECT p.url, p.title, p.text, p.crawled_at, "
                "snippet(pages_fts, 1, '<mark>', '</mark>', '…', 24) AS snip, "
                "bm25(pages_fts, 5.0, 1.0) AS rank "
                "FROM pages p JOIN pages_fts ON p.id = pages_fts.rowid "
                "WHERE pages_fts MATCH ?" + excl_sql + " LIMIT 50",
                (fts_title,) + tuple(excl_params),
            ).fetchall()
            for r in rows:
                put(r["url"], r["title"], r["snip"] or _plain_snippet(r["text"]),
                    50, r["rank"], r["crawled_at"],
                    matched=_matched_tokens(tokens, r["title"]))

            # Tier 3 — URL substring: 30.
            for tok in tokens:
                like = "%" + tok + "%"
                rows = conn.execute(
                    "SELECT url, title, text, crawled_at FROM pages "
                    "WHERE lower(url) LIKE ?"
                    + (" AND site_id NOT IN (%s)" % ",".join("?" * len(exclude))
                       if exclude else "")
                    + " LIMIT 50",
                    (like,) + tuple(excl_params),
                ).fetchall()
                for r in rows:
                    put(r["url"], r["title"], _plain_snippet(r["text"]), 30,
                        crawled_at=r["crawled_at"], matched={tok})

            # Tier 4 — page text prefix (FTS5): 20.
            fts_text = " OR ".join('{text} : "%s"*' % t for t in tokens)
            rows = conn.execute(
                "SELECT p.url, p.title, p.text, p.crawled_at, "
                "snippet(pages_fts, 1, '<mark>', '</mark>', '…', 24) AS snip, "
                "bm25(pages_fts, 5.0, 1.0) AS rank "
                "FROM pages p JOIN pages_fts ON p.id = pages_fts.rowid "
                "WHERE pages_fts MATCH ?" + excl_sql + " LIMIT 50",
                (fts_text,) + tuple(excl_params),
            ).fetchall()
            for r in rows:
                put(r["url"], r["title"], r["snip"] or _plain_snippet(r["text"]),
                    20, r["rank"], r["crawled_at"],
                    matched=_matched_tokens(tokens, r["title"], r["text"]))

            # Tier 3b — title substring fallback (covers what FTS prefix
            # cannot, e.g. a word in the middle of a longer word): 45.
            for tok in tokens:
                like = "%" + tok + "%"
                rows = conn.execute(
                    "SELECT url, title, text, crawled_at FROM pages "
                    "WHERE lower(title) LIKE ?"
                    + (" AND site_id NOT IN (%s)" % ",".join("?" * len(exclude))
                       if exclude else "")
                    + " LIMIT 50",
                    (like,) + tuple(excl_params),
                ).fetchall()
                for r in rows:
                    put(r["url"], r["title"], _plain_snippet(r["text"]), 45,
                        crawled_at=r["crawled_at"], matched={tok})

        # Rank: HOW MANY query words matched first (any word counts —
        # one word, or two-three words, each matching word adds up),
        # then the existing Name > title > URL > text tier order.
        if sort == "newest":
            results = sorted(
                found.values(),
                key=lambda r: (r["crawled_at"], len(r["matched"]),
                               r["score"]),
                reverse=True,
            )
        else:
            results = sorted(
                found.values(),
                key=lambda r: (-len(r["matched"]), -r["score"],
                               r["fts_rank"]),
            )
        results = results[:limit]
        for r in results:
            # "matched" is a set (not JSON-safe) — expose only the count.
            r["words_matched"] = len(r.pop("matched", set()))
        return results

    @_heal_guard
    def suggest_correction(self, query):
        """Did-you-mean: closest indexed words for mistyped query words.

        Returns a corrected query string, or None. Only used when the
        original query finds nothing.
        """
        tokens = tokenize(query)
        if not tokens:
            return None
        # Vocabulary from the indexed pages themselves (titles + text)
        # and the site names. (fts5vocab is not available in every
        # SQLite build, so the pages table is the portable source.)
        vocab = set()
        with self._connect() as conn:
            for (title, text) in conn.execute(
                "SELECT title, text FROM pages LIMIT 5000"
            ).fetchall():
                vocab.update(tokenize(title or ""))
                vocab.update(tokenize((text or "")[:4000]))
            for (name,) in conn.execute("SELECT name FROM sites").fetchall():
                vocab.update(tokenize(name or ""))
        vocab = set(w for w in vocab if len(w) >= 3)
        if len(vocab) > 20000:
            vocab = set(list(vocab)[:20000])
        if not vocab:
            return None
        corrected = []
        changed = False
        for tok in tokens:
            if tok in vocab:
                corrected.append(tok)
            else:
                close = difflib.get_close_matches(tok, vocab, n=1, cutoff=0.7)
                if close:
                    corrected.append(close[0])
                    changed = True
                else:
                    corrected.append(tok)
        if not changed:
            return None
        fixed = " ".join(corrected)
        return fixed if fixed != query.strip().lower() else None

    @_heal_guard
    def suggest(self, query, limit=8, exclude_site_ids=None):
        """Live suggestions for partial input (2+ characters)."""
        if len((query or "").strip()) < 2:
            return []
        return [
            {"title": r["title"], "url": r["url"]}
            for r in self.search(query, limit=limit,
                                 exclude_site_ids=exclude_site_ids)
        ]


def _plain_snippet(text, length=160):
    if not text:
        return ""
    t = " ".join(text.split())
    return t[:length] + ("…" if len(t) > length else "")
