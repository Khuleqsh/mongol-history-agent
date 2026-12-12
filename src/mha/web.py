"""Википедиагаас шууд хайх (архивт байхгүй үед). Түлхүүр, нэмэлт сан шаардахгүй: Wikipedia-ийн нийтийн API."""
import json
import re
import urllib.parse
import urllib.request

from .text import chunk_text, split_sections, tokenize

LANGS = ("mn", "en", "ru", "zh")
_UA = "mongol-history-agent/0.3 (educational research tool)"  # Wikipedia-ийн дүрмээр User-Agent заавал
_HEADING = re.compile(r"^=+\s*(.*?)\s*=+\s*$", re.MULTILINE)


def _get(lang: str, **params) -> dict:
    url = f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode({**params, "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)


def search_wikipedia(query: str, lang: str = "en", top_k: int = 4, pages: int = 2, fetch=_get) -> list[dict]:
    """Хамгийн тохирох нийтлэлүүдийг татаж, асуултад хамгийн ойр хэсгүүдийг Searcher-тэй ижил хэлбэрээр буцаана."""
    from rank_bm25 import BM25Okapi

    if lang not in LANGS:
        lang = "en"
    titles = [h["title"] for h in fetch(lang, action="query", list="search", srsearch=query, srlimit=pages)["query"]["search"]]
    chunks = []
    for title in titles:
        page = next(iter(fetch(lang, action="query", prop="extracts", explaintext=1, redirects=1, titles=title)["query"]["pages"].values()))
        text = _HEADING.sub(r"# \1", page.get("extract", ""))  # "== Гарчиг ==" → "# Гарчиг" (split_sections-д)
        url = f"https://{lang}.wikipedia.org/wiki/" + urllib.parse.quote(page.get("title", title).replace(" ", "_"))
        for heading, body in split_sections(text) or [("", text)]:
            for c in chunk_text(body):
                chunks.append({"title": f"Wikipedia: {page.get('title', title)}", "section": heading, "text": c, "url": url})
    if not chunks:
        return []
    scores = BM25Okapi([tokenize(f'{c["section"]} {c["text"]}') for c in chunks]).get_scores(tokenize(query))
    best = sorted(range(len(chunks)), key=lambda i: -scores[i])[:top_k]
    return [
        {**chunks[i], "id": f'wiki:{lang}:{chunks[i]["url"]}:{i}', "author": "Wikipedia", "year": "",
         "lang": lang, "kind": "wikipedia", "chunk": i}
        for i in best
    ]


def _post(url: str, body: dict, key: str) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"}
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def search_web(query: str, key: str, max_results: int = 5, post=_post) -> list[dict]:
    """Tavily-аар бүх интернэтээс хайна (TAVILY_API_KEY хэрэгтэй). Хуудас бүрийн хамааралтай хэсгийг холбоостой нь буцаана."""
    data = post("https://api.tavily.com/search", {"query": query, "max_results": max_results, "search_depth": "basic"}, key)
    return [
        {"id": f'web:{r["url"]}', "text": r.get("content", ""), "title": f'Web: {r.get("title") or r["url"]}',
         "author": urllib.parse.urlparse(r["url"]).netloc, "year": "", "lang": "", "kind": "web",
         "section": "", "chunk": 0, "url": r["url"]}
        for r in data.get("results", []) if r.get("url") and r.get("content")
    ]
