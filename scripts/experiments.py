"""Retrieval experiments for the test report. No Gemini calls, so they are free and take seconds.

Run:  python -m scripts.experiments

For each answerable question (the "I don't know" ones are left out) we find the rank of the first chunk
from an expected page. hit@k = questions with that chunk in the top k (Gemini gets the top 6);
MRR = average of 1/rank (1.0 = always first). hit@6 alone was 26/26 for every setting, so it can't tell them apart.
  E1  chunk size: 600 / 1200 / 2000 characters (hybrid search)
  E2  search method: dense only / keyword (BM25) only / hybrid (1200 characters)
  E3  figure chunks without and with the vision descriptions
"""
from app.config import VISUALS_PATH
from app.ingest import build_chunks, load_pdf
from app.search import Searcher, load_embedder
from scripts.evaluate import RESULTS_DIR, load_questions

HEADER = "| Setting | hit@1 | hit@3 | hit@6 | MRR | first useful chunk below rank 3 |\n|---|---|---|---|---|---|"


def first_rank(searcher, q, **options):
    """Rank (1 = top) of the first chunk from an expected page among the top 20, or None."""
    for rank, chunk in enumerate(searcher.search(q["question"], k=20, **options), start=1):
        if chunk["page"] in q["pages"]:
            return rank
    return None


def row(setting, searcher, questions, **options):
    ranks = {q["id"]: first_rank(searcher, q, **options) for q in questions}
    n = len(ranks)
    hit = lambda k: f"{sum(1 for r in ranks.values() if r and r <= k)}/{n}"
    mrr = sum(1 / r for r in ranks.values() if r) / n
    late = ", ".join(f"{i} ({r or '>20'})" for i, r in ranks.items() if not r or r > 3) or "none"
    return f"| {setting} | {hit(1)} | {hit(3)} | {hit(6)} | {mrr:.2f} | {late} |"


def main():
    questions = [q for q in load_questions() if not q.get("idk")]
    doc, embedder = load_pdf(), load_embedder()
    out = ["# Retrieval experiments", "", "Made by `python -m scripts.experiments` (no Gemini calls). "
           f"{len(questions)} answerable questions from tests/questions.json.", ""]

    out += ["## E1: chunk size (hybrid search)", "", HEADER]
    searchers = {}
    for size in (600, 1200, 2000):
        chunks = build_chunks(doc, chunk_chars=size)
        searchers[size] = Searcher(chunks, embedder, save=False)
        out.append(row(f"{size} characters ({len(chunks)} chunks)", searchers[size], questions))

    out += ["", "## E2: search method (1200 characters)", "", HEADER]
    for setting, options in [("dense only", {"keyword": False}), ("keyword only", {"dense": False}), ("hybrid", {})]:
        out.append(row(setting, searchers[1200], questions, **options))

    out += ["", "## E3: figure chunks without / with vision descriptions", "", HEADER]
    plain = Searcher(build_chunks(doc, visuals={}), embedder, save=False)
    out.append(row("caption + labels inside the figure", plain, questions))
    if VISUALS_PATH.exists():
        out.append(row("caption + vision description", searchers[1200], questions))
    else:
        out.append(f"\n(no {VISUALS_PATH.name} yet: run python -m scripts.describe_figures first)")

    text = "\n".join(out) + "\n"
    print(text)
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "experiments.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
