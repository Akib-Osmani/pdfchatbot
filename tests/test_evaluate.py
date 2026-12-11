"""The eval's automatic grading (scripts/evaluate.py), checked on hand-written answers."""
from scripts.evaluate import grade, load_questions

QUESTIONS = {q["id"]: q for q in load_questions()}


def result(answer, pages=(), calculations=()):
    return {"answer": answer, "sources": [{"page": p} for p in pages], "debug": {"calculations": list(calculations)}}


def test_keywords_pages_and_calculator():
    b5, c1 = QUESTIONS["B5"], QUESTIONS["C1"]
    assert grade(b5, result("tanh outputs values from −1 to 1 (Table 8.2.1, p. 40).", [40])) == []
    assert grade(b5, result("tanh outputs values from 0 to 1.", [40])) == ["missing '-1 to 1'"]
    assert grade(b5, result("From −1 to 1.", [12])) == ["no source on page 39/40"]
    assert grade(c1, result("About $179,500.", [16])) == ["calculator not used"]
    assert grade(c1, result("About $179,500.", [16], [("40 + 2.1*70 - 1.5*5", "179.5")])) == []
    assert grade(QUESTIONS["B2"], result("Naïve Bayes, decision trees, random forests, gradient boosting.", [47])) == []


def test_not_in_book_needs_idk_and_no_sources():
    n3 = QUESTIONS["N3"]
    assert grade(n3, result("I don’t know — the book does not cover this.")) == []
    assert grade(n3, result("Vladimir Vapnik.", [35])) == ["should say I don't know, with no sources"]
    assert grade(QUESTIONS["N1"], result("I don't know — the book does not cover this.")) != []
