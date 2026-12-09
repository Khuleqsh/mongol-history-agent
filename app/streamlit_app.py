"""Ажиллуулах: pip install -e '.[ui]' && streamlit run app/streamlit_app.py"""
import json
import re
from pathlib import Path

import streamlit as st

from mha.agent import Agent
from mha.config import RAW, SOURCES
from mha.feedback import log_feedback
from mha.ingest import ALLOWED_LICENSES, build_index, validate_sources

st.set_page_config(page_title="Монголын түүхийн судлаач", page_icon="📜")
st.title("📜 Монголын түүхийн судлаач")


@st.cache_resource
def get_agent() -> Agent:
    return Agent()


def add_source(upload, title: str, author: str, year: str, lang: str, kind: str, license: str) -> list[str]:
    """Файлыг data/raw-д хадгалж sources.json-д бүртгээд индексийг дахин бүтээнэ. Алдааны жагсаалт буцаана."""
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    name = Path(upload.name).name  # замын тэмдэгтийг хасна
    rel = f"personal/{name}" if license == "personal-use" else name  # personal/ нь git-д орохгүй
    sid = re.sub(r"\W+", "_", Path(name).stem).strip("_").lower() or "source"
    while any(s["id"] == sid for s in sources):
        sid += "_2"
    if (RAW / rel).exists():
        return [f"{rel} нэртэй файл аль хэдийн байна. Файлын нэрээ өөрчилнө үү."]
    entry = {"id": sid, "file": rel, "title": title, "author": author, "year": year,
             "lang": lang, "kind": kind, "license": license, "url": ""}
    (RAW / rel).parent.mkdir(parents=True, exist_ok=True)
    (RAW / rel).write_bytes(upload.getvalue())
    errors = validate_sources(sources + [entry])
    if errors:
        (RAW / rel).unlink()
        return errors
    SOURCES.write_text(json.dumps(sources + [entry], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    build_index()  # shortcut: бүх архивийг дахин embed хийнэ; архив томрох үед зөвхөн шинэ файлыг нэмдэг болго
    return []


with st.sidebar.expander("➕ Эх сурвалж нэмэх"):
    with st.form("add_source", clear_on_submit=True):
        up = st.file_uploader("Файл (.md, .txt, .pdf)", type=["md", "txt", "pdf"])
        title = st.text_input("Гарчиг *")
        author = st.text_input("Зохиогч / орчуулагч")
        year = st.text_input("Он (хэвлэгдсэн)")
        lang = st.selectbox("Хэл", ["mn", "en", "ru", "zh", "other"])
        kind = st.selectbox("Төрөл", ["primary", "secondary", "reference"],
                            help="primary: шастир, баримт бичиг; secondary: судалгаа; reference: лавлах")
        lic = st.selectbox("Лиценз", sorted(ALLOWED_LICENSES),
                           help="Зохиогчийн эрхтэй ном бол personal-use сонгоно (зөвхөн энэ компьютерт).")
        if st.form_submit_button("Нэмээд индекслэх"):
            if not up or not title.strip():
                st.error("Файл болон гарчиг заавал.")
            else:
                with st.spinner("Индекс бүтээж байна (хэдэн минут болж магадгүй)..."):
                    errs = add_source(up, title.strip(), author.strip(), year.strip(), lang, kind, lic)
                if errs:
                    st.error("\n".join(errs))
                else:
                    get_agent.clear()
                    st.success(f"Нэмэгдлээ: {title}")

try:
    agent = get_agent()
except Exception as e:  # noqa: BLE001 - түлхүүр дутуу, индекс алга зэргийг ойлгомжтой харуулна
    st.error(f"Агентыг эхлүүлж чадсангүй: {e}\n\n`.env` файлд GEMINI_API_KEY байгаа эсэх, `mha ingest` ажилласан эсэхийг шалгана уу.")
    st.stop()

level = st.sidebar.selectbox("Тайлбарын түвшин", ["standard", "brief", "student", "researcher"])
verify = st.sidebar.checkbox("Ишлэлийг давхар шалгах (удаан)", value=False)

if "chat" not in st.session_state:
    st.session_state.chat = []

for i, m in enumerate(st.session_state.chat):
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m["role"] == "assistant":
            with st.expander("Эх сурвалж"):
                for label, s in m["sources"].items():
                    sec = f', {s["section"]}' if s.get("section") else ""
                    link = f' — [нээх]({s["url"]})' if s.get("url") else ""
                    st.write(f'**[{label}]** {s["title"]} — {s["author"]} {s["year"]} ({s["lang"]}){sec}{link}')
                if m.get("invalid"):
                    st.warning("Олдоогүй ишлэл: " + ", ".join(m["invalid"]))
            c1, c2, _ = st.columns([1, 1, 8])
            if c1.button("👍", key=f"up{i}"):
                log_feedback(m["question"], m["content"], "good")
            if c2.button("👎", key=f"down{i}"):
                log_feedback(m["question"], m["content"], "bad")

q = st.chat_input("Асуултаа бич (Монгол / English / Русский / 中文)")
if q:
    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.chat]
    st.session_state.chat.append({"role": "user", "content": q})
    with st.spinner("Архивт хайж байна..."):
        try:
            r = agent.ask(q, level=level, history=history, verify=verify)
        except Exception as e:  # noqa: BLE001 - квот, сүлжээний алдааг чатад харуулна
            r = {"answer": f"⚠ Алдаа: {e}", "sources": {}, "invalid_citations": []}
    st.session_state.chat.append(
        {"role": "assistant", "content": r["answer"], "question": q, "sources": r["sources"],
         "invalid": r["invalid_citations"]}
    )
    st.rerun()
