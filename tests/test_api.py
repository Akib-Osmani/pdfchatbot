"""API behaviour with a fake searcher and a fake Gemini: no network, no API key."""
import pytest
from fastapi.testclient import TestClient

from app import ingest, llm, main

CHUNKS = [
    {"id": 0, "type": "table", "label": "Table 3.5.1", "section": "3.5 Regularisation", "page": 18, "text": "..."},
    {"id": 1, "type": "text", "label": "", "section": "3.5 Regularisation", "page": 17, "text": "..."},
]


class FakeSearcher:
    chunks = CHUNKS

    def search(self, question, k=6):
        return CHUNKS


def gemini_says(text, calculations=()):
    return lambda system, prompt: {"text": text, "calculations": list(calculations),
                                   "input_tokens": 10, "output_tokens": 5, "seconds": 0.1}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setitem(main.state, "searcher", FakeSearcher())
    return TestClient(main.app)


def test_answer_and_sources_follow_the_contract(client, monkeypatch):
    monkeypatch.setattr(llm, "ask", gemini_says("No. Only lasso sets weights exactly to zero [1][2]."))
    r = client.post("/ask", json={"question": "Does ridge regression set weights to exactly zero?"})
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"answer", "sources"}
    assert body["sources"] == [
        {"section": "3.5 Regularisation", "page": 18, "type": "table", "label": "Table 3.5.1"},
        {"section": "3.5 Regularisation", "page": 17, "type": "text", "label": ""},
    ]
    assert body["answer"] == "No. Only lasso sets weights exactly to zero (Table 3.5.1, p. 18; 3.5 Regularisation, p. 17)."
    assert r.headers["X-Input-Tokens"] == "10"


def test_calculation_shows_python_working(client, monkeypatch):
    monkeypatch.setattr(llm, "ask", gemini_says("About $179,500 [2].", [("40 + 2.1*70 - 1.5*5", "179.5")]))
    body = client.post("/ask", json={"question": "70 m2, 5 years old: price?"}).json()
    assert body["answer"].endswith("Working (computed in Python): 40 + 2.1*70 - 1.5*5 = 179.5")


def test_a_named_table_counts_as_a_source_when_no_number_is_cited(client, monkeypatch):
    monkeypatch.setattr(llm, "ask", gemini_says("According to Table 3.5.1, only lasso zeroes weights."))
    body = client.post("/ask", json={"question": "Does ridge set weights to zero?"}).json()
    assert body["sources"] == [{"section": "3.5 Regularisation", "page": 18, "type": "table", "label": "Table 3.5.1"}]


def test_not_in_book_returns_no_sources(client, monkeypatch):
    monkeypatch.setattr(llm, "ask", gemini_says("I don't know — the book does not cover this. [1]"))
    body = client.post("/ask", json={"question": "Who invented support vector machines?"}).json()
    assert body == {"answer": "I don't know — the book does not cover this.", "sources": []}


@pytest.mark.parametrize("payload", [{}, {"question": ""}, {"question": "   "}, {"question": "x" * 1001},
                                     {"question": 5}, {"q": "wrong field"}])
def test_invalid_questions_get_422(client, payload):
    assert client.post("/ask", json=payload).status_code == 422


def test_llm_failure_gets_502(client, monkeypatch):
    def fail(system, prompt):
        raise llm.LLMError("Gemini rate limit reached (free tier); wait a minute and try again")
    monkeypatch.setattr(llm, "ask", fail)
    r = client.post("/ask", json={"question": "What is dropout?"})
    assert r.status_code == 502 and "rate limit" in r.json()["detail"]


def test_gemini_overload_is_retried_twice_then_reported(monkeypatch):
    class Overloaded(Exception):
        status_code = 503

    class WrongRequest(Exception):
        status_code = 400

    calls = []

    def fake_client(error):
        def create(**request):
            calls.append(request)
            raise error("Gemini says no")
        return type("Client", (), {"interactions": type("Interactions", (), {"create": staticmethod(create)})})

    monkeypatch.setattr(llm.time, "sleep", lambda seconds: None)
    with pytest.raises(llm.LLMError, match="overloaded"):
        llm._create(fake_client(Overloaded), input="hi")
    assert len(calls) == 3 and calls[0]["timeout"] == llm.REQUEST_TIMEOUT
    calls.clear()
    with pytest.raises(llm.LLMError):
        llm._create(fake_client(WrongRequest), input="hi")
    assert len(calls) == 1   # a bad request is not retried


def test_rate_limit_message_says_when_to_retry():
    class DailyLimit(Exception):
        status_code = 429

    assert llm._explain(DailyLimit("limit: 20 ... Please retry in 14h15m47s.")).endswith("try again in 14h15m47s")
    assert llm._explain(DailyLimit("Resource exhausted")).endswith("try again in a minute")


def test_missing_key_is_reported(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(llm.LLMError, match="GEMINI_API_KEY"):
        llm.ask("system", "prompt")


def test_unreadable_book_at_startup_is_reported(tmp_path, monkeypatch):
    monkeypatch.setitem(main.state, "searcher", None)
    monkeypatch.setitem(main.state, "error", None)
    monkeypatch.setattr(main, "CHUNKS_PATH", tmp_path / "chunks.json")                       # no saved chunks
    monkeypatch.setattr(main, "load_pdf", lambda: ingest.load_pdf(tmp_path / "missing.pdf"))  # and no PDF
    with TestClient(main.app) as client:   # "with" runs the startup code
        assert client.post("/ask", json={"question": "What is dropout?"}).status_code == 503
        assert "PDF not found" in client.get("/health").json()["error"]


def test_unavailable_book_gets_503(client, monkeypatch):
    monkeypatch.setitem(main.state, "searcher", None)
    monkeypatch.setitem(main.state, "error", "PDFReadError: PDF not found: data/missing.pdf")
    r = client.post("/ask", json={"question": "What is dropout?"})
    assert r.status_code == 503 and "PDF not found" in r.json()["detail"]
    assert client.get("/health").json()["status"] == "unavailable"
