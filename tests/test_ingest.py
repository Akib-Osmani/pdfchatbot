"""Extraction checks against the real book (no network, no API key)."""
from collections import Counter

import pytest

from app.config import CHUNK_CHARS
from app.ingest import PDFReadError, build_chunks, load_pdf


@pytest.fixture(scope="module")
def chunks():
    return build_chunks(load_pdf(), visuals={})   # without the committed figure descriptions


def find(chunks, label):
    return next(c for c in chunks if c["label"] == label)


def test_everything_is_found(chunks):
    count = Counter(c["type"] for c in chunks)
    assert (count["table"], count["figure"], count["formula"]) == (15, 18, 4)
    assert sum(c["text"].startswith("Worked Example:") for c in chunks) == 10


def test_mr_x_table_keeps_rows_together(chunks):
    table = find(chunks, "Table A.1.1")
    assert (table["page"], table["section"]) == (47, "A.1 Algorithm Selection Guide")
    assert [row[0] for row in table["rows"] if row[3] == "slow"] == ["k-nearest neighbours", "Kernel SVM"]


def test_floats_carry_number_section_and_page(chunks):
    tree = find(chunks, "Figure 7.1.1")
    assert (tree["page"], tree["section"]) == (33, "7.1 Decision Trees")
    assert find(chunks, "Figure 3.4.1")["section"] == "3.4 The Bias–Variance Trade-off"   # sits on a 3.5 page
    assert find(chunks, "Table 3.5.1")["text"].count("\n| Sets weights exactly to zero | no | no | yes |") == 1


def test_chunk_sizes(chunks):
    for c in chunks:
        assert 1 <= c["page"] <= 48
        assert len(c["text"]) < 2000   # stays inside bge-small's 512-token window
        if c["type"] == "text" and not c["text"].startswith("Worked Example:"):
            assert len(c["text"]) <= CHUNK_CHARS


def test_atomic_units_are_not_split(chunks):
    example = next(c for c in chunks if c["text"].startswith("Worked Example: Reading a fitted model"))
    assert "intercept of 40" in example["text"] and "220 thousand dollars" in example["text"]
    bayes = next(c for c in chunks if "Equation (2.2.1)" in c["text"])
    assert bayes["type"] == "formula" and bayes["text"].startswith("Definition 2.2.1")


def test_unreadable_pdf_is_reported(tmp_path):
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"this is not a pdf")
    for path in (broken, tmp_path / "missing.pdf"):
        with pytest.raises(PDFReadError):
            load_pdf(path)
