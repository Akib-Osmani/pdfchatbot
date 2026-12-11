"""Ask the test questions (tests/questions.json) through the real pipeline and grade the answers.

Run:  python -m scripts.evaluate [--name run1] [--type figure] [--no-visuals] [--sleep 5]

Writes tests/results/<name>.json and tests/results/<name>.md. Results are saved after every question,
and a run with the same --name skips questions already answered: after a free-tier rate limit,
wait a minute and run the same command again.

Grading is simple keyword matching, so read every failure (and some passes) yourself:
  * "not-in-book" questions pass only if the answer starts with "I don't know" AND sources == [].
  * every other question passes if it does not say "I don't know", every keyword group matches
    (one alternative per group is enough), a cited source is on an expected page, and for
    calculations the Python calculator really ran.
"""
import argparse
import json
import re
import time
import unicodedata

from app import rag
from app.config import CHUNK_CHARS, GEMINI_MODEL, ROOT, THINKING_LEVEL, TOP_K
from app.ingest import build_chunks, load_pdf
from app.llm import LLMError
from app.search import Searcher

QUESTIONS_PATH = ROOT / "tests" / "questions.json"
RESULTS_DIR = ROOT / "tests" / "results"


def load_questions(kind=None):
    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    return [q for q in questions if kind in (None, q["type"])]


def normalise(text):
    """Lower case, accents dropped ("naïve" -> "naive"), every dash and minus sign -> "-"."""
    text = "".join(ch for ch in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(ch))
    return re.sub("[−–—]", "-", text)


def grade(q, result):
    """The list of problems with an answer; an empty list means it passes."""
    said_idk = rag.is_idk(result["answer"])
    if q.get("idk"):
        return [] if said_idk and not result["sources"] else ["should say I don't know, with no sources"]
    answer, problems = normalise(result["answer"]), []
    if said_idk:
        problems.append("said I don't know")
    for group in q["must_include"]:   # an alternative must start a word: "scal" matches "scaling", not "rescaled"
        if not any(re.search(r"(?<!\w)" + re.escape(alt), answer) for alt in group):
            problems.append(f"missing '{group[0]}'")
    if not {s["page"] for s in result["sources"]} & set(q["pages"]):
        problems.append(f"no source on page {'/'.join(map(str, q['pages']))}")
    if q.get("calc") and not any(not r.startswith("Error") for _, r in result["debug"]["calculations"]):
        problems.append("calculator not used")
    return problems


def report(name, results, no_visuals):
    rows = list(results.values())
    setting = f"`{GEMINI_MODEL}` (thinking: {THINKING_LEVEL}), top-{TOP_K} chunks, text chunks up to {CHUNK_CHARS} characters"
    lines = [f"# Evaluation run `{name}`", "", setting + (", **figure descriptions off**" if no_visuals else "") + ".", "",
             "| Type | Passed | Avg seconds | Avg tokens in / out |", "|---|---|---|---|"]
    for kind in list(dict.fromkeys(r["type"] for r in rows)) + ["all"]:
        group = [r for r in rows if kind in (r["type"], "all")]
        passed = sum(not r["problems"] for r in group)
        avg = lambda key: sum(r["debug"][key] for r in group) / len(group)
        lines.append(f"| {kind} | {passed}/{len(group)} | {avg('seconds'):.1f} | "
                     f"{avg('input_tokens'):.0f} / {avg('output_tokens'):.0f} |")
    lines += ["", "| ID | Type | Result | Problems | Expected page retrieved? | Cited |", "|---|---|---|---|---|---|"]
    for r in rows:
        cited = ", ".join(f"{s['label'] or s['section']} p{s['page']}" for s in r["sources"]) or "none"
        retrieved = "n/a" if r.get("idk") else ("yes" if set(r["retrieved_pages"]) & set(r["pages"]) else "**no**")
        lines.append(f"| {r['id']} | {r['type']} | {'PASS' if not r['problems'] else '**FAIL**'} | "
                     f"{'; '.join(r['problems'])} | {retrieved} | {cited} |")
    lines += ["", "## Answers", ""]
    for r in rows:
        lines += [f"### {r['id']} ({r['type']}): {'PASS' if not r['problems'] else 'FAIL'}", "",
                  f"**Question:** {r['question']}", "", f"**Expected:** {r['expected']}", "",
                  "**Answer:**", "", r["answer"], ""]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Grade the chatbot on tests/questions.json")
    parser.add_argument("--name", default="run1", help="results file name; use it again to continue a stopped run")
    parser.add_argument("--type", help="only questions of this type, e.g. figure")
    parser.add_argument("--no-visuals", action="store_true", help="figure chunks without the vision descriptions (E3)")
    parser.add_argument("--sleep", type=float, default=0, help="seconds to wait between questions (free-tier limits)")
    args = parser.parse_args()

    if args.no_visuals:   # experiment E3: figure chunks keep only the caption and the words found inside the figure
        searcher = Searcher(build_chunks(load_pdf(), visuals={}), save=False)
    else:
        searcher = Searcher()
    RESULTS_DIR.mkdir(exist_ok=True)
    json_path = RESULTS_DIR / f"{args.name}.json"
    results = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else {}
    for q in load_questions(args.type):
        if q["id"] in results:
            continue
        try:
            result = rag.answer(q["question"], searcher)
        except LLMError as e:
            print(f"Stopped at {q['id']}: {e}\nRun the same command again to continue.")
            break
        results[q["id"]] = {**q, "answer": result["answer"], "sources": result["sources"], "debug": result["debug"],
                            "retrieved_pages": [searcher.chunks[i]["page"] for i in result["debug"]["retrieved"]],
                            "problems": grade(q, result)}
        json_path.write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding="utf-8")
        problems = results[q["id"]]["problems"]
        print(f"{q['id']}: {'PASS' if not problems else 'FAIL: ' + '; '.join(problems)} ({result['debug']['seconds']} s)")
        time.sleep(args.sleep)
    if results:
        (RESULTS_DIR / f"{args.name}.md").write_text(report(args.name, results, args.no_visuals), encoding="utf-8")
        print(f"Report -> {RESULTS_DIR / (args.name + '.md')}")


if __name__ == "__main__":
    main()
