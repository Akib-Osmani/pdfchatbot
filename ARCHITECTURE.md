# Architecture


## The two flows

![Architecture diagram. Indexing runs once: the PDF's layout blocks become six chunk types in data/chunks.json, which are embedded with bge-small and stored in a FAISS index. Answering runs per question: POST /ask, validate, search (FAISS + BM25, Reciprocal Rank Fusion, top 6), prompt, Gemini with a Python calculator, cited sources, JSON.](docs/architecture.png)


\* The figure descriptions and equation transcriptions come from a one-off Gemini vision pass
(`scripts/describe_figures.py`). They were checked by hand and are committed in `data/visual_descriptions.json`.

## What happens on one request

1. FastAPI checks the body: `question` must be 1–1000 characters after trimming, otherwise 422.
2. `search.py` finds the top 6 chunks: a label lookup, then dense and keyword lists merged by RRF.
3. `rag.py` numbers the chunks `[1]..[6]`, with type, label, section and page, and sends them to Gemini with the rules.
4. When Gemini calls `calculate`, `llm.py` runs it in Python and sends the result back. That's at most 4 rounds.
5. `rag.py` turns the cited `[n]` into `sources` and readable "(Table 3.5.1, p. 18)" references, and appends the Python working.
6. `main.py` returns `{answer, sources}` and puts time and tokens in headers. A Gemini failure → 502; no book index → 503.
   
## One chunk (from `data/chunks.json`)

```json
{
 "id": 52,
 "type": "table",
 "label": "Table 3.5.1",
 "section": "3.5 Regularisation",
 "page": 18,
 "text": "Table 3.5.1. Ordinary, ridge and lasso regression compared.\n|  | Ordinary least squares | Ridge | Lasso |\n|---|---|---|---|\n| Penalty on weights | none | sum of squares | sum of absolute values |\n| Direct formula available | yes | yes | no |\n| Sets weights exactly to zero | no | no | yes |\n| Handles correlated features | poorly | well | keeps one, drops others |\n| Main benefit | simplicity | stability | feature selection |",
 "rows": [["", "Ordinary least squares", "Ridge", "Lasso"], ["Penalty on weights", "none", "sum of squares", "sum of absolute values"], "..."]
}
```

- `section` and `page` become the API's `sources`.
- `text` is what gets embedded and searched, together with the section title.
- `rows` (tables) and `image` (figures) feed the web page's preview panel.

## Components

| File | Job | Key idea | Lines |
|---|---|---|---|
| `app/config.py` | settings | every value can be overridden by an environment variable / `.env` | 26 |
| `app/ingest.py` | PDF → chunks | layout rules measured on this book; own table parser; atomic tables, figures, equations, worked examples | 368 |
| `app/search.py` | find the right chunks | dense (FAISS) + keyword (BM25) merged by RRF; a named table/figure goes first | 86 |
| `app/calculator.py` | arithmetic | `ast` whitelist instead of `eval`; results to 10 significant digits | 50 |
| `app/llm.py` | Gemini | function-calling loop for the calculator; 2 retries on overload, 60 s timeout; every failure → `LLMError` with a readable message | 120 |
| `app/rag.py` | one answer | prompt with numbered excerpts → Gemini → `[n]` → sources; "I don't know" → no sources | 78 |
| `app/main.py` | HTTP API | validation (422), Gemini errors (502), missing book (503), cost/speed headers | 103 |
| `scripts/describe_figures.py` | figure descriptions | one vision call per figure/equation, resumable, checked by hand | 57 |
| `scripts/evaluate.py` | evaluation | 30 questions, keyword + page + calculator checks, resumable | 121 |
| `scripts/experiments.py` | retrieval experiments | chunk size, search method, figure descriptions; no LLM calls | 69 |
| `static/index.html` | web page | example questions, sources, the cited table or figure beside the answer, full-screen figure view with zoom | 470 |

