import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# .env-ийг бусад тохиргооноос ӨМНӨ уншина: эс бөгөөс MHA_PROVIDER/MHA_MODEL нь .env-ээс авагдахгүй.
try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass
# HuggingFace загварууд төслийн хавтас дотор хадгалагдана: хавтсаа устгахад бүгд устна.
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
# multilingual-e5-small (~470MB): 100 хэл, 8GB-аас бага RAM-тай компьютерт тохиромжтой.
# RAM ихтэй бол MHA_EMBED_MODEL=BAAI/bge-m3 (~2.3GB) хэл хоорондын хайлтад илүү сайн. Солисны дараа `mha ingest`.
EMBED_MODEL = os.getenv("MHA_EMBED_MODEL", "intfloat/multilingual-e5-small")
# e5 загварууд "query: " / "passage: " угтвартай сургагдсан; угтваргүй бол хайлтын чанар буурдаг.
QUERY_PREFIX, DOC_PREFIX = ("query: ", "passage: ") if "e5" in EMBED_MODEL.lower() else ("", "")
# Cross-encoder reranker. Хоосон string ("") бол унтраана.
RERANK_MODEL = os.getenv("MHA_RERANK_MODEL", "BAAI/bge-reranker-v2-m3")
PROMPT = os.getenv("MHA_PROMPT", "v2")
# Байвал агент бүх интернэтээс хайна (tavily.com, үнэгүй багц). Байхгүй бол архив + Википедиа.
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
