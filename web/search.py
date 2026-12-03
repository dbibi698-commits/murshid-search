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
import os
import re
import sqlite3
import threading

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


class SearchEngine:
    def __init__(self, db_path):
        self.db_path = db_path
        self._write_lock = threading.RLock()
        try:
            with self._connect() as conn:
                conn.executescript(SCHEMA)
                conn.execute("PRAGMA journal_mode=WAL")
                # A corrupt database still opens but fails on read, so
                # verify integrity on every boot. "ok" = healthy.
                row = conn.execute("PRAGMA integrity_check").fetchone()
                if row is None or (row[0] or "").strip().lower() != "ok":
                    raise sqlite3.DatabaseError(
                        "integrity_check failed: %s"
                        % (row[0] if row else "no result")
                    )
        except sqlite3.DatabaseError:
            self._rebuild_corrupt_db()
            with self._connect() as conn:
                conn.executescript(SCHEMA)
                conn.execute("PRAGMA journal_mode=WAL")

    def _rebuild_corrupt_db(self):
        """Delete a corrupt database so the app can start fresh.

        Only called when the startup integrity check actually fails —
        a healthy database is never touched.
        """
        print("DB corrupt — rebuilding fresh index", flush=True)
        for suffix in ("", "-shm", "-wal", "-journal"):
            try:
                os.remove(self.db_path + suffix)
            except FileNotFoundError:
                pass
            except OSError:
                pass

    def _connect(self):
        conn = sqlite3.connect(self.db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        return conn

    # -- sites (the Admin's URL list) ------------------------------------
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

    def get_site(self, site_id):
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM sites WHERE id = ?", (site_id,)
            ).fetchone()
            return dict(row) if row else None

    def delete_site(self, site_id):
        with self._write_lock, self._connect() as conn:
            conn.execute("DELETE FROM pages WHERE site_id = ?", (site_id,))
            conn.execute("DELETE FROM sites WHERE id = ?", (site_id,))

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

    def page_count(self):
        with self._connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0]

    def stats(self):
        with self._connect() as conn:
            total_pages = conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0]
            total_sites = conn.execute("SELECT COUNT(*) FROM sites").fetchone()[0]
            return {"total_pages": total_pages, "total_sites": total_sites}

    # -- search -----------------------------------------------------------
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
