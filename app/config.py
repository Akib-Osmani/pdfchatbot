"""All settings in one place. Each can be overridden by an environment variable or the .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
PDF_PATH = Path(os.getenv("PDF_PATH", DATA_DIR / "Machine_Learning_Essentials.pdf"))
CHUNKS_PATH = DATA_DIR / "chunks.json"
VISUALS_PATH = DATA_DIR / "visual_descriptions.json"   # figure descriptions + equation transcriptions
FIGURES_DIR = DATA_DIR / "figures"                      # PNG crops of figures and equations
INDEX_DIR = DATA_DIR / "index"                          # FAISS index (rebuilt by `python -m app.ingest`)
MODELS_DIR = DATA_DIR / "models"                        # embedding-model download cache

# First choice was gemini-4-hydrogen, but its free tier allows only 20 requests a day (one evaluation run needs ~45),
# and on 8 Dec the larger Flash models kept timing out under load. Flash-Lite answered quickly. Override in .env.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
# "medium", not "low": at "low" Flash-Lite failed a what-if calculation (C2) 4 times out of 4, mostly by calculating the
# answer and then saying "I don't know"; at "medium" it passed 2 of 2.
THINKING_LEVEL = os.getenv("THINKING_LEVEL", "medium")
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
CHUNK_CHARS = int(os.getenv("CHUNK_CHARS", "1200"))     # soft limit for text chunks (see README)
TOP_K = int(os.getenv("TOP_K", "6"))                    # chunks given to the LLM per question
