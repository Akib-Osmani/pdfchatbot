"""HTTP API.  Run:  uvicorn app.main:app   then open http://127.0.0.1:8000

POST /ask       {"question": "..."} -> {"answer": "...", "sources": [{section, page, type, label}]}
GET  /health    index status, counts, model
GET  /elements  table rows and figure images, for the web page's preview panel
GET  /          the web page
"""
import json
import logging
import os
from collections import Counter
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints

from app import llm, rag
from app.config import CHUNKS_PATH, FIGURES_DIR, GEMINI_MODEL, ROOT
from app.ingest import build_chunks, load_pdf
from app.llm import LLMError
from app.search import Searcher

log = logging.getLogger("uvicorn.error")
state = {"searcher": None, "error": None}


def load_searcher():
    """Use the saved chunks and index; build them from the PDF when missing."""
    if not CHUNKS_PATH.exists():
        chunks = build_chunks(load_pdf())   # raises PDFReadError if the PDF is missing or unreadable
        CHUNKS_PATH.write_text(json.dumps(chunks, indent=1, ensure_ascii=False), encoding="utf-8")
    return Searcher()


@asynccontextmanager
async def lifespan(app):
    try:
        state["searcher"], state["error"] = load_searcher(), None
    except Exception as e:  # keep the server up; /ask answers 503 and /health shows why
        state["error"] = f"{type(e).__name__}: {e}"
        log.error("Book index unavailable: %s", state["error"])
    if os.getenv("WARM_UP") and state["searcher"]:
        # The first Gemini call imports ~465 modules: about 45 s on a 0.1-CPU host such as Render's free
        # plan. Pay it here, before the server takes requests. Costs one tiny request per start.
        try:
            llm.ask("Reply with one word.", "OK")
        except Exception as e:
            log.warning("Warm-up call failed: %s", e)
    yield


app = FastAPI(title="Machine Learning Essentials chatbot", lifespan=lifespan)
app.mount("/figures", StaticFiles(directory=FIGURES_DIR, check_dir=False), name="figures")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")   # web page assets (author photo)


class AskRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class Source(BaseModel):
    section: str
    page: int = Field(ge=1)
    type: Literal["text", "table", "figure", "formula"]
    label: str


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]


@app.post("/ask", response_model=AskResponse)
def ask(body: AskRequest, response: Response):
    if state["searcher"] is None:
        raise HTTPException(503, f"The book index is not available ({state['error']})")
    try:
        result = rag.answer(body.question, state["searcher"])
    except LLMError as e:
        raise HTTPException(502, str(e))
    debug = result["debug"]   # cost and speed go in headers so the JSON body stays exactly as specified
    response.headers.update({"X-Response-Time-ms": str(round(debug["seconds"] * 1000)), "X-Model": GEMINI_MODEL,
                             "X-Input-Tokens": str(debug["input_tokens"]),
                             "X-Output-Tokens": str(debug["output_tokens"])})
    return {"answer": result["answer"], "sources": result["sources"]}


@app.get("/health")
def health():
    chunks = state["searcher"].chunks if state["searcher"] else []
    count = Counter(c["type"] for c in chunks)
    return {"status": "ok" if chunks else "unavailable", "error": state["error"], "model": GEMINI_MODEL,
            "api_key_set": bool(os.getenv("GEMINI_API_KEY")), "chunks": len(chunks),
            "tables": count["table"], "figures": count["figure"], "formulas": count["formula"]}


@app.get("/elements")
def elements():
    chunks = state["searcher"].chunks if state["searcher"] else []
    return {c["label"]: {"type": c["type"], "page": c["page"], "rows": c.get("rows"),
                         "image": f"figures/{c['image']}" if c.get("image") else None}
            for c in chunks if c["label"]}


@app.get("/", include_in_schema=False)
def page():
    return FileResponse(ROOT / "static" / "index.html")
