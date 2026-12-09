import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# .env-ийг бусад тохиргооноос ӨМНӨ уншина: эс бөгөөс MHA_PROVIDER/MHA_MODEL нь .env-ээс авагдахгүй.
try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass
# HuggingFace загварууд (~2GB) төслийн хавтас дотор хадгалагдана: хавтсаа устгахад бүгд устна.
os.environ.setdefault("HF_HOME", str(ROOT / ".cache" / "huggingface"))

DATA = ROOT / "data"
RAW = DATA / "raw"
INDEX = DATA / "index"
SOURCES = DATA / "sources.json"
ALIASES = DATA / "aliases.json"
GAPS = DATA / "gaps.jsonl"
FEEDBACK = DATA / "feedback.jsonl"
PROMPTS = ROOT / "prompts"
EVAL_DIR = ROOT / "eval"

# Provider: "gemini" (анхдагч, үнэгүй tier-тэй) эсвэл "anthropic"
PROVIDER = os.getenv("MHA_PROVIDER", "gemini").lower()
DEFAULT_MODELS = {
    # Flash-Lite нь free tier дээр өдрийн хүсэлтийн хязгаар илүү өндөр гэж мэдээлэгддэг. AI Studio-оос өөрийн түлхүүрийн хандах боломжтой загварыг шалгаарай.
    "gemini": "gemini-3.5-flash-lite",
    "anthropic": "claude-sonnet-5-5",
}
MODEL = os.getenv("MHA_MODEL") or DEFAULT_MODELS.get(PROVIDER, "")
# bge-m3: 100+ хэл дэмждэг тул Монгол, англи, орос, хятад асуулт нэг орон зайд хайгдана.
EMBED_MODEL = os.getenv("MHA_EMBED_MODEL", "BAAI/bge-m3")
# Cross-encoder reranker. Хоосон string ("") бол унтраана.
RERANK_MODEL = os.getenv("MHA_RERANK_MODEL", "BAAI/bge-reranker-v2-m3")
PROMPT = os.getenv("MHA_PROMPT", "v2")
