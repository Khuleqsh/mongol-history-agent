import json
import re
from datetime import datetime, timezone

from .config import GAPS, PROMPT, PROMPTS, TAVILY_API_KEY
from .llm import make_llm
from .search import Searcher
from .verify import revise_answer, verify_answer
from .web import LANGS, search_web, search_wikipedia

LEVELS = {
    "standard": "",
    "brief": "\n\nLevel: brief. At most ~120 words: a short answer and a 3-step timeline. Skip follow-up questions.",
    "student": (
        "\n\nLevel: student (age 14-18). Use simple words, define unfamiliar terms (khan, yassa, ger ...), "
        "explain why each event mattered, and give a short timeline."
    ),
    "researcher": (
        "\n\nLevel: researcher. Be precise about dating, variant readings and source provenance; "
        "state the type of each source and list contested points explicitly."
    ),
}

TOOLS = [
    {
        "name": "search_history",
        "description": (
            "Hybrid (semantic + keyword) multilingual search over the history archive. "
            "The FIRST query must be the user's own question. Name variants are expanded automatically."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "queries": {"type": "array", "items": {"type": "string"}, "minItems": 1},
                "top_k": {"type": "integer", "default": 6},
                "year_from": {"type": "integer", "description": "Only passages mentioning a year >= this. BCE years are negative (209 BC = -209)."},
                "year_to": {"type": "integer", "description": "Only passages mentioning a year <= this. BCE years are negative."},
            },
            "required": ["queries"],
        },
    },
    {
        "name": "search_wikipedia",
        "description": (
            "Live Wikipedia search. Use it when search_history finds nothing relevant or too little. "
            "Wikipedia is a secondary source; prefer archive passages when both exist."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "lang": {"type": "string", "enum": list(LANGS), "description": "Wikipedia edition; en is the most complete"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "report_gap",
        "description": "Log that the archive lacks sources for this topic.",
        "input_schema": {
            "type": "object",
            "properties": {"topic": {"type": "string"}},
            "required": ["topic"],
        },
    },
]


WEB_TOOL = {
    "name": "search_web",
    "description": (
        "Search the whole web. Use only after search_history and search_wikipedia found nothing or too little. "
        "Least reliable source: prefer scholarly, museum, archive and official sites."
    ),
    "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
}


def load_prompt(name: str) -> str:
    return (PROMPTS / f"{name}.md").read_text(encoding="utf-8")


class Agent:
    def __init__(self, llm=None, searcher=None, prompt: str | None = None) -> None:
        self.llm = llm or make_llm()
        self.searcher = searcher or Searcher()
        self.prompt_name = prompt or PROMPT
        self.system_base = load_prompt(self.prompt_name)
        self.model = self.llm.model
        self.provider = self.llm.name

    def ask(
        self,
        question: str,
        level: str = "standard",
        history: list[dict] | None = None,
        verify: bool = False,
        max_turns: int = 8,  # архив + gap + Википедиагийн хэдэн хайлт багтана
    ) -> dict:
        system = self.system_base + LEVELS.get(level, "")
        conv = self.llm.start(system, history or [], question)
        labels: dict[str, str] = {}
        cited: dict[str, dict] = {}
        passages: dict[str, str] = {}
        state = {"gap": False, "searched": False, "question": question}

        answer = ""
        for _ in range(max_turns):
            step = self.llm.step(conv, TOOLS + ([WEB_TOOL] if TAVILY_API_KEY else []))
            if not step.tool_calls:
                answer = step.text
                break
            results = [(c, self._run(c.name, c.args, labels, cited, passages, state)) for c in step.tool_calls]
            self.llm.add_tool_results(conv, results)
        else:
            answer = "Хайлт хэт удаан үргэлжилсэн тул дуусгаж чадсангүй. Асуултаа жижиглэн дахин асууна уу."
        if not answer.strip():
            answer = "Загвар хариулт өгсөнгүй. Дахин оролдоно уу."

        unsupported: list[dict] = []
        if verify and passages and re.search(r"\[S\d+\]", answer):
            unsupported = verify_answer(self.llm, answer, passages)
            if unsupported:
                answer = revise_answer(self.llm, answer, passages, unsupported)

        used = set(re.findall(r"\[(S\d+)\]", answer))
        return {
            "answer": answer,
            "sources": {k: v for k, v in cited.items() if k in used},
            "invalid_citations": sorted(used - set(cited)),
            "gap": state["gap"],
            "searched": state["searched"],
            "unsupported_removed": unsupported,
        }

    def _run(self, name, args, labels, cited, passages, state) -> str:
        if name == "report_gap":
            state["gap"] = True
            GAPS.parent.mkdir(parents=True, exist_ok=True)
            with GAPS.open("a", encoding="utf-8") as f:
                rec = {
                    "ts": datetime.now(timezone.utc).isoformat(),
                    "question": state["question"],
                    "topic": args["topic"],
                }
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            return "Gap logged."
        if name == "search_wikipedia":
            try:
                hits = search_wikipedia(args["query"], args.get("lang", "en"))
            except Exception as e:  # noqa: BLE001 - сүлжээгүй үед агент архивын хариултаараа үргэлжилнэ
                return f"Wikipedia unavailable: {e}"
        elif name == "search_web" and TAVILY_API_KEY:
            try:
                hits = search_web(args["query"], TAVILY_API_KEY)
            except Exception as e:  # noqa: BLE001 - квот/сүлжээ: агент бусад эх сурвалжаараа үргэлжилнэ
                return f"Web search unavailable: {e}"
        elif name == "search_history":
            hits = self.searcher.search(
                args["queries"],
                top_k=args.get("top_k", 6),
                year_from=args.get("year_from"),
                year_to=args.get("year_to"),
            )
        else:
            return f"Unknown tool: {name}"
        state["searched"] = True
        if not hits:
            return "No results."
        lines = []
        for h in hits:
            label = labels.setdefault(h["id"], f"S{len(labels) + 1}")
            cited[label] = {k: h.get(k, "") for k in ("title", "author", "year", "lang", "kind", "section", "chunk", "url")}
            passages[label] = h["text"]
            where = f', {h["section"]}' if h.get("section") else ""
            head = f'[{label}] {h["title"]} — {h["author"]} {h["year"]} ({h["lang"]}, {h.get("kind", "")}){where}, chunk {h["chunk"]}'
            lines.append(head + "\n" + h["text"])
        return "\n\n".join(lines)
