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
