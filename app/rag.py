"""Question -> answer grounded in the book.

retrieve top chunks -> number them [1]..[k] in the prompt -> Gemini answers citing [n]
-> the cited [n] become `sources`, and are rewritten as readable "(Table 3.5.1, p. 18)".
"""
import re

from app import llm
from app.config import TOP_K

IDK = "I don't know — the book does not cover this."

SYSTEM = f"""You answer questions about the textbook "Machine Learning Essentials" using ONLY the numbered excerpts given with each question.

Rules:
1. Use only facts stated in the excerpts. Never add outside knowledge, even when you know the answer.
2. Cite the excerpt behind every claim with its number in square brackets, e.g. [2] or [1][3].
3. If the excerpts neither contain the answer nor give the formula and numbers needed to calculate it, reply with exactly "{IDK}" and nothing else.
4. If the question assumes something the excerpts contradict, say so first, then give what the book says, with citations.
5. For ANY arithmetic or comparison of numbers, call the calculate tool; never work numbers out yourself. Use the book's own formula, model or numbers, and show the formula, the values substituted and the result. A "what if" question that changes a number in one of the book's examples is answered by redoing the example's calculation with the new number.
6. Excerpts of type "figure" describe the book's figures. Follow them exactly: walk a decision tree from the root, one condition at a time.
7. Be concise: 1-5 sentences of plain text. No Markdown, no LaTeX."""

CITATION_RE = re.compile(r"(?:\[\d+(?:\s*,\s*\d+)*\])+")


def build_prompt(question, chunks):
    excerpts = []
    for n, c in enumerate(chunks, start=1):
        label = f" | {c['label']}" if c["label"] else ""
        excerpts.append(f"[{n}] {c['type']}{label} | {c['section']} | page {c['page']}\n{c['text']}")
    return f"Question: {question}\n\nExcerpts from the book:\n\n" + "\n\n".join(excerpts)


def is_idk(text):
    return text.lower().replace("’", "'").startswith(("i don't know", "i do not know"))


def cite(text, chunks):
    """Replace [n] markers with readable references; return (new text, cited chunks in order)."""
    cited = []

    def readable(match):
        numbers = [int(n) for n in re.findall(r"\d+", match.group())]
        refs = []
        for n in dict.fromkeys(numbers):
            if 1 <= n <= len(chunks):
                c = chunks[n - 1]
                cited.append(c)
                refs.append(f"{c['label'] or c['section']}, p. {c['page']}")
        return f" ({'; '.join(refs)})" if refs else ""

    text = CITATION_RE.sub(readable, text)
    if not cited:   # no [n] at all: the model may have named the table or figure instead ("According to Figure 3.2.1")
        cited = [c for c in chunks if c["label"] and c["label"] in text]
    return re.sub(r"\s+([.,;:])", r"\1", re.sub(r" {2,}", " ", text)).strip(), cited


def answer(question, searcher, k=TOP_K):
    chunks = searcher.search(question, k=k)
    reply = llm.ask(SYSTEM, build_prompt(question, chunks))
    if is_idk(reply["text"]):   # not in the book: no sources, by contract
        text, cited = re.sub(r" {2,}", " ", CITATION_RE.sub("", reply["text"])).strip(), []
    else:
        text, cited = cite(reply["text"], chunks)
        working = [f"{expr} = {result}" for expr, result in reply["calculations"] if not result.startswith("Error")]
        if working:
            text += "\n\nWorking (computed in Python): " + "; ".join(working)

    sources = []
    for c in cited:
        source = {"section": c["section"], "page": c["page"], "type": c["type"], "label": c["label"]}
        if source not in sources:
            sources.append(source)
    debug = {"retrieved": [c["id"] for c in chunks], "calculations": reply["calculations"],
             "input_tokens": reply["input_tokens"], "output_tokens": reply["output_tokens"],
             "seconds": reply["seconds"]}
    return {"answer": text, "sources": sources, "debug": debug}
