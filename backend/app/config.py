import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env", override=True)
PROJECT_ROOT = BASE_DIR.parent

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
CHROMADB_PATH = os.getenv("CHROMADB_PATH", str(BASE_DIR / "chroma_data"))
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")
PDF_DIR = os.getenv("PDF_DIR", str(PROJECT_ROOT))
COLLECTION_NAME = "insurance_products"

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE_TARGET = 1000
CHUNK_SIZE_MAX = 1500
CHUNK_OVERLAP = 150
RETRIEVAL_TOP_K = 12
COMPARISON_TOP_K = 28  # More chunks for cross-company comparisons (7 per company × 4)
MAX_CONVERSATION_TURNS = 6
