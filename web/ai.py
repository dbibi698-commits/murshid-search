"""Murshid Search — optional AI features (Gemini).

Both features use the GEMINI_API_KEY environment variable and the
gemini-flash-latest model. If the key is not set, both features stay off
and plain text search keeps working — nothing here is required.

- Image search: describe an uploaded photo and return short keywords,
  which are then searched against the engine's own index.
- AI Answer: a short plain-words answer to a query, grounded ONLY in
  the indexed pages passed as context. If the context does not contain
  the answer, it must say so plainly and never invent facts.
"""

import base64
import io
import os
import re

import requests
from PIL import Image

MODEL = "gemini-flash-latest"
API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"
    % MODEL
)
TIMEOUT = 15


def key_is_set():
    return bool(os.environ.get("GEMINI_API_KEY"))


def _call(parts, timeout=TIMEOUT):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    resp = requests.post(
        API_URL,
        params={"key": key},
        json={"contents": [{"parts": parts}]},
        timeout=timeout,
    )
    resp.raise_for_status()
    data = resp.json()
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError, TypeError):
        return None


def prepare_image(image_bytes):
    """Downscale an uploaded image to a small JPEG for the vision call."""
    img = Image.open(io.BytesIO(image_bytes))
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGB")
    img.thumbnail((1024, 1024))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80)
    return buf.getvalue()


def describe_image(image_bytes):
    """Return short keywords describing an image, or None on any failure."""
    try:
        small = prepare_image(image_bytes)
        b64 = base64.b64encode(small).decode("ascii")
        text = _call([
            {"text": "Describe this image in 5 to 10 short search keywords "
                     "only (nouns and key objects, comma separated). "
                     "No sentences, no extra words."},
            {"inline_data": {"mime_type": "image/jpeg", "data": b64}},
        ])
        if not text:
            return None
        # Keep it to plain keywords.
        return " ".join(text.replace(",", " ").split())
    except Exception:
        return None


def _detect_greeting_lang(query):
    """Language of a greeting query: 'bn' (Bengali script), 'bn_ro'
    (romanized Bengali), 'hi' (Devanagari), 'hi_ro' (romanized Hindi),
    or 'en'. Returns None when the query is not a greeting."""
    q = (query or "").strip().lower()
    q = re.sub(r"[^\w\s\u0980-\u09ff\u0900-\u097f]", " ", q)
    q = re.sub(r"\s+", " ", q).strip()
    if not q or len(q.split()) > 5:
        return None
    # Bengali script / Devanagari script first (unambiguous).
    if re.search(r"[\u0980-\u09ff]", q):
        if q in _BN_GREETINGS or any(q.startswith(g + " ") for g in _BN_GREETINGS):
            return "bn"
        return None
    if re.search(r"[\u0900-\u097f]", q):
        if q in _HI_GREETINGS or any(q.startswith(g + " ") for g in _HI_GREETINGS):
            return "hi"
        return None
    if q in _EN_GREETINGS or any(q.startswith(g + " ") for g in _EN_GREETINGS):
        return "en"
    if q in _BN_RO_GREETINGS or any(
        q.startswith(g + " ") for g in _BN_RO_GREETINGS
    ):
        return "bn_ro"
    if q in _HI_RO_GREETINGS or any(
        q.startswith(g + " ") for g in _HI_RO_GREETINGS
    ):
        return "hi_ro"
    return None


_EN_GREETINGS = {
    "hi", "hii", "hiii", "hello", "helo", "hey", "heyy", "good morning",
    "good afternoon", "good evening", "good night", "good day",
    "how are you", "how are u", "how r you", "whats up", "what's up",
    "namaste", "good morning sir", "hello sir",
}

_BN_GREETINGS = {
    "হাই", "হ্যালো", "হেই", "কেমন আছো", "কেমন আছেন", "কেমন আছ",
    "ভালো আছো", "ভালো আছেন", "কি খবর", "কী খবর", "খবর কি",
    "আসসালামু আলাইকুম", "সালাম", "নমস্কার", "শুভ সকাল", "শুভ দুপুর",
    "শুভ বিকাল", "শুভ রাত্রি", "শুভ সন্ধ্যা",
}

_BN_RO_GREETINGS = {
    "kemon acho", "kemon achho", "kemon achen", "kemon aso",
    "kemon achis", "valo acho", "valo achen", "bhalo acho",
    "ki khobor", "khobor ki", "assalamu alaikum", "salam", "nomoskar",
    "shubho sokal", "shuvo sokal", "shubho dupur", "shubho bikal",
    "shubho ratri", "hello bhai", "hi bhai", "hey bhai",
}

_HI_GREETINGS = {
    "नमस्ते", "नमस्कार", "कैसे हो", "कैसे हैं", "कैसे है",
    "सुप्रभात", "शुभ प्रभात", "शुभ दोपहर", "शुभ संध्या", "शुभ रात्रि",
    "हैलो", "हाय", "क्या हाल है", "क्या हाल हैं",
}

_HI_RO_GREETINGS = {
    "kaise ho", "kaise hain", "kaise hai", "kya haal hai",
    "kya haal hain", "suprabhat", "shubh prabhat", "shubh ratri",
    "namaste ji", "hello ji",
}

_GREETING_REPLIES = {
    "en": ("Hello! I'm doing well — how are you? Type what you want "
           "to search and I'll look through your sites."),
    "bn": ("হ্যালো! আমি ভালো আছি — তুমি কেমন আছো? কী খুঁজবে বলো, "
           "আমি তোমার সাইটগুলো খুঁজে দেব।"),
    "bn_ro": ("Hello! Ami bhalo achi — tumi kemon acho? Ki khujbe bolo, "
              "ami tomar site-gulo khunje debo."),
    "hi": ("नमस्ते! मैं ठीक हूँ — तुम कैसे हो? क्या खोजना है, बताओ, "
           "मैं तुम्हारी साइट्स में ढूँढ दूँगा।"),
    "hi_ro": ("Namaste! Main theek hoon — tum kaise ho? Kya khojna hai, "
              "bolo, main tumhari sites mein dhoondh doonga."),
}


def greeting_reply(query):
    """Friendly reply for greetings / small talk.

    Pure local string match — no Gemini call, no key needed. Returns
    the reply string, or None when the query is not a greeting.
    """
    lang = _detect_greeting_lang(query)
    if not lang:
        return None
    return _GREETING_REPLIES[lang]


def ai_answer_general(query):
    """Answer from the model's own general knowledge (tier 2).

    Used ONLY when the index has no matching results. The caller must
    label the answer as general knowledge, never as an index result.
    Returns the answer string, or None if the AI is off/unavailable.
    """
    if not key_is_set():
        return None
    prompt = (
        "Answer the user's question briefly, in plain words, in the "
        "same language as the question, from your own general knowledge. "
        "Keep it short — a few lines at most. Do not invent links, "
        "sources, or web addresses.\n\nQuestion: %s" % query
    )
    try:
        text = _call([{"text": prompt}])
        return text or None
    except Exception:
        return None


def ai_answer(query, contexts):
    """Answer ONLY from the given indexed-page contexts.

    contexts: list of dicts with title + snippet.
    Returns the answer string, or None if the AI is off/unavailable.
    """
    if not key_is_set():
        return None
    if not contexts:
        return "Ei bisoye index-e kichu paini"
    context_text = "\n\n".join(
        "Title: %s\n%s" % (c.get("title", ""), c.get("snippet", ""))
        for c in contexts[:5]
    )
    prompt = (
        "Answer the user's question using ONLY the context below. "
        "If the context does not contain the answer, reply with exactly "
        "this line and nothing else: Ei bisoye index-e kichu paini\n"
        "Keep the answer short, in plain words, in the same language "
        "as the question. Do not add any facts that are not in the context.\n\n"
        "Question: %s\n\nContext:\n%s" % (query, context_text)
    )
    try:
        text = _call([{"text": prompt}])
        return text or None
    except Exception:
        return None
