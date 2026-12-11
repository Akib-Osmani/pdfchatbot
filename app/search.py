"""Find the chunks most relevant to a question.

Three signals, merged with Reciprocal Rank Fusion (each list adds 1/(60 + rank) to a chunk's score):
  1. dense: bge-small embeddings + FAISS exact cosine search -> matches meaning
     ("slow to scale" ~ "Scales to big data: slow")
  2. keyword: BM25 -> matches exact terms ("lasso", "Hamming", "2.3.1")
  3. label lookup: "Table 3.5.1" / "Figure 7.1.1" in the question puts that chunk first
"""
import json
import re

import faiss
import numpy as np
from fastembed import TextEmbedding
from rank_bm25 import BM25Okapi

from app.config import CHUNKS_PATH, EMBED_MODEL, INDEX_DIR, MODELS_DIR, TOP_K

INDEX_PATH = INDEX_DIR / "chunks.faiss"
LABEL_RE = re.compile(r"\b(table|fig(?:ure)?\.?)\s*([0-9a]+\.\d+\.\d+)", re.I)
RRF_K = 60
CANDIDATES = 20   # how deep each list goes before fusion


def tokenize(text):
    """Lower-case words; keeps "k-nn", "2.3.1" and "r^2" whole."""
    return re.findall(r"[a-z0-9]+(?:[.\-^][a-z0-9]+)*", text.lower())


def passage(chunk):
    """What is embedded and keyword-indexed: section title + chunk text."""
    return f"{chunk['section']}\n{chunk['text']}"


def load_embedder():
    return TextEmbedding(EMBED_MODEL, cache_dir=str(MODELS_DIR))   # ~130 MB, downloaded once


def embed(texts, embedder, query=False):
    vectors = embedder.query_embed(texts) if query else embedder.passage_embed(texts)
    vectors = np.array(list(vectors), dtype="float32")
    faiss.normalize_L2(vectors)   # unit length, so inner product = cosine similarity
    return vectors


def build_index(chunks, embedder=None):
    vectors = embed([passage(c) for c in chunks], embedder or load_embedder())
    index = faiss.IndexFlatIP(vectors.shape[1])   # exact search: ~160 vectors need no approximation
    index.add(vectors)
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(INDEX_PATH))
    return index


class Searcher:
    def __init__(self, chunks=None, embedder=None, save=True):
        self.chunks = chunks if chunks is not None else json.loads(CHUNKS_PATH.read_text(encoding="utf-8"))
        self.embedder = embedder or load_embedder()
        index = faiss.read_index(str(INDEX_PATH)) if save and INDEX_PATH.exists() else None
        if index is None or index.ntotal != len(self.chunks):
            if save:
                index = build_index(self.chunks, self.embedder)
            else:   # experiments: index in memory only
                index = faiss.IndexFlatIP(384)
                index.add(embed([passage(c) for c in self.chunks], self.embedder))
        self.index = index
        self.bm25 = BM25Okapi([tokenize(passage(c)) for c in self.chunks])

    def search(self, question, k=TOP_K, dense=True, keyword=True):
        scores = {}
        if dense:
            _, ids = self.index.search(embed([question], self.embedder, query=True), CANDIDATES)
            for rank, i in enumerate(ids[0], start=1):
                scores[int(i)] = scores.get(int(i), 0) + 1 / (RRF_K + rank)
        if keyword:
            bm25 = self.bm25.get_scores(tokenize(question))
            for rank, i in enumerate(np.argsort(-bm25)[:CANDIDATES], start=1):
                if bm25[i] > 0:
                    scores[int(i)] = scores.get(int(i), 0) + 1 / (RRF_K + rank)
        ranked = sorted(scores, key=scores.get, reverse=True)

        wanted = {("Table " if kind.lower() == "table" else "Figure ") + num.upper()
                  for kind, num in LABEL_RE.findall(question)}
        named = [i for i, c in enumerate(self.chunks) if c["label"] in wanted]
        ranked = named + [i for i in ranked if i not in named]
        return [self.chunks[i] for i in ranked[:k]]
