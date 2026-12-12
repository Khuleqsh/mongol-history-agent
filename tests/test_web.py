import pytest

pytest.importorskip("rank_bm25")

from mha.web import search_wikipedia  # noqa: E402

ARTICLE = (
    "Roman von Ungern-Sternberg was a Russian general.\n\n"
    "== Mongolia ==\nIn February 1921 his troops took Urga from the Chinese garrison.\n\n"
    "== Death ==\nHe was executed in Novosibirsk in September 1921."
)


def fake_fetch(lang, **p):
    if p.get("list") == "search":
        return {"query": {"search": [{"title": "Roman von Ungern-Sternberg"}]}}
    return {"query": {"pages": {"1": {"title": "Roman von Ungern-Sternberg", "extract": ARTICLE}}}}


def test_wikipedia_returns_best_matching_section_with_url():
    hits = search_wikipedia("Ungern took Urga 1921", lang="en", top_k=1, fetch=fake_fetch)
    assert hits[0]["section"] == "Mongolia" and "Urga" in hits[0]["text"]
    assert hits[0]["url"] == "https://en.wikipedia.org/wiki/Roman_von_Ungern-Sternberg"
    assert hits[0]["kind"] == "wikipedia" and hits[0]["title"].startswith("Wikipedia: ")


def test_wikipedia_unknown_lang_falls_back_to_en_and_empty_search():
    seen = []

    def empty(lang, **p):
        seen.append(lang)
        return {"query": {"search": []}}

    assert search_wikipedia("x", lang="xx", fetch=empty) == [] and seen == ["en"]


def test_search_web_maps_tavily_results():
    from mha.web import search_web

    sent = {}

    def post(url, body, key):
        sent.update(url=url, body=body, key=key)
        return {"results": [
            {"title": "Siege of Urga", "url": "https://www.example.edu/urga", "content": "Urga fell on 4 February 1921."},
            {"title": "empty", "url": "https://x.org", "content": ""},  # хоосон хэсэг ишлэл болохгүй
        ]}

    hits = search_web("Urga 1921", "tvly-k", post=post)
    assert sent["key"] == "tvly-k" and sent["body"]["query"] == "Urga 1921"
    assert len(hits) == 1 and hits[0]["author"] == "www.example.edu" and hits[0]["kind"] == "web"
    assert hits[0]["url"] == "https://www.example.edu/urga" and "1921" in hits[0]["text"]
