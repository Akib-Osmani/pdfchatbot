# Machine Learning Essentials: a chatbot that answers only from the book

## Quick start

You need Python 3.12, 3.13 or 3.14 and a free Gemini API key from https://aistudio.google.com/apikey. Each box is one command:
copy it, paste it into the terminal, press Enter, and let it finish before the next one.

### Windows (PowerShell)

**1. Get the code**

```powershell
git clone https://github.com/Akib-Osmani/pdfchatbot.git
```

```powershell
cd pdfchatbot
```

**2. Create a virtual environment.** With Python 3.13 or 3.14 instead, write `-3.13` or `-3.14`. If `py` is not
recognised or finds no such version, install Python 3.12 from https://www.python.org/downloads/ (it includes `py`),
or use Docker below.

```powershell
py -3.12 -m venv .venv
```

**3. Install the packages** (about a minute). This runs the environment's own Python, so nothing has to be
activated and PowerShell's script policy can't block it.

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

**4. Add your key.** The first command creates `.env` and never overwrites an existing one. In Notepad, paste your
key right after `GEMINI_API_KEY=` and save.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

```powershell
notepad .env
```

**5. Start the server.** The first start takes about 30 seconds (it downloads the embedding model; a warning about
`HF_TOKEN` is normal). When it prints `Uvicorn running on http://127.0.0.1:8000`, open http://127.0.0.1:8000 for the
web page or http://127.0.0.1:8000/docs for the interactive API docs. Ctrl+C stops the server.

```powershell
.venv\Scripts\python -m uvicorn app.main:app
```

If it stops with `[Errno 13]` or `[Errno 10048]`, port 8000 is blocked by Windows or used by another program.
Start it on port 8500 instead and open http://127.0.0.1:8500:

```powershell
.venv\Scripts\python -m uvicorn app.main:app --port 8500
```

### macOS / Linux

The same steps. With Python 3.13 or 3.14, write `python3.13` or `python3.14`. On Debian/Ubuntu, if creating the
environment fails, install the matching venv package first (for example `python3.12-venv`).

```bash
git clone https://github.com/Akib-Osmani/pdfchatbot.git
```

```bash
cd pdfchatbot
```

```bash
python3.12 -m venv .venv
```

```bash
.venv/bin/python -m pip install -r requirements.txt
```

```bash
[ -f .env ] || cp .env.example .env
```

Open `.env` in a text editor, paste your key right after `GEMINI_API_KEY=` and save. Then start the server:

```bash
.venv/bin/python -m uvicorn app.main:app
```

If port 8000 is in use, start it on port 8500 instead and open http://127.0.0.1:8500:

```bash
.venv/bin/python -m uvicorn app.main:app --port 8500
```

### Docker (no Python needed)

Start Docker Desktop first. The commands need the code (step 1) and your `.env` (step 4). The image already
contains the search index and the embedding model.

```bash
docker build -t pdf-chatbot .
```

```bash
docker run --env-file .env -p 8000:8000 pdf-chatbot
```

If port 8000 is blocked, use port 8500 and open http://127.0.0.1:8500:

```bash
docker run --env-file .env -p 8500:8000 pdf-chatbot
```

### Ask from a terminal

While the server runs, from a second terminal (write 8500 instead of 8000 if you used that port).

PowerShell:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ask -ContentType "application/json" -Body '{"question": "Which algorithms are slow to scale to big data?"}'
```

macOS/Linux:

```bash
curl -X POST http://127.0.0.1:8000/ask -H "Content-Type: application/json" -d '{"question": "Which algorithms are slow to scale to big data?"}'
```

### Good to know

The extraction results are committed: `data/chunks.json`, the figure crops in `data/figures/` and the checked
figure descriptions in `data/visual_descriptions.json`. Nothing has to be re-extracted and no vision call is
needed. On the first start the app downloads the 64 MB embedding model into `data/models/` and builds the
search index in `data/index/`.

Other commands: run them with the environment's Python, so write `.venv\Scripts\python` (Windows) or
`.venv/bin/python` (macOS/Linux) where the table says `python`.

| Command | What it does | Gemini key? |
|---|---|---|
| `python -m app.ingest` | PDF → `data/chunks.json`, figure and equation crops, search index | no |
| `python -m scripts.describe_figures` | describes figures and equations once with Gemini vision (then check them by hand) | yes |
| `python -m pytest` | 26 unit tests: calculator, extraction, API, grading | no |
| `python -m scripts.experiments` | retrieval experiments E1–E3 → `tests/results/experiments.md` | no |
| `python -m scripts.evaluate` | 30-question evaluation → `tests/results/run1.md` | yes |

## API

`POST /ask` with `{"question": "..."}` returns:

```json
{
  "answer": "...",
  "sources": [{"section": "7.1 Decision Trees", "page": 33, "type": "figure", "label": "Figure 7.1.1"}]
}
```

- `page` is the PDF page (1–48). Printed page numbers are 4 lower: the cover, preface and two contents pages come first.
- `type` is `text`, `table`, `figure` or `formula`. `label` is the table/figure number, or `""`.
- When the book doesn't contain the answer: `{"answer": "I don't know — the book does not cover this.", "sources": []}`.

| Case | Status | Body |
|---|---|---|
| Normal answer | 200 | `{"answer", "sources"}` as above |
| Not in the book | 200 | the "I don't know" answer with `"sources": []` |
| Question empty, blank, missing, over 1000 characters, or invalid JSON | 422 | FastAPI's validation details |
| Gemini failed: no key, wrong key, rate limit, outage, no answer within 60 s, no network | 502 | `{"detail": "Gemini rate limit reached (free tier); try again in 47s"}` |
| PDF missing or unreadable, so no index could be built | 503 | `{"detail": "The book index is not available (PDFReadError: PDF not found: ...)"}` |

Overload (5xx) and rate-limit (429) answers are retried twice, after 2 s and 8 s, and every Gemini call has a 60 s
timeout. The retries are our own code: the SDK's built-in retry waits as long as the server's `Retry-After` header
asks, with no upper limit, and during testing that turned single requests into 10-minute hangs.

Other endpoints:
- `GET /health` reports the status, the reason if broken, the chunk/table/figure/formula counts, the model, and whether a key is set.
- `GET /elements` returns table rows and figure image URLs, used by the web page.
- `GET /` is the web page.

**Cost and speed** come back as response headers, so the JSON stays exactly as specified: `X-Response-Time-ms`,
`X-Input-Tokens`, `X-Output-Tokens` and `X-Model`. Averages from the final evaluation runs: 13.6–14.8 s and about
2,050 tokens in / 380 out per question (free tier: $0).

## How it works: the main choices

### Reading the PDF

Facts:
- PyMuPDF gives each text block's font, size, boldness and position, and the vector drawings and page rendering.
- The book's typography carries its structure:

  | Element | Typography |
  |---|---|
  | Body text | 10 pt |
  | Section headings ("7.1 Decision Trees") | 14.3 pt, bold |
  | Chapter titles | 24.8 pt |
  | Chapter numbers | 59.8 pt |
  | Running header | above y = 45, dropped |
  | Page number | below y = 680, dropped |

- No ML is needed for layout: rules measured on this book.
- The two contents pages are skipped (their dot leaders match every query).
- Sections come from the headings, not the PDF bookmarks. Some bookmarks point to the previous page: "4.2" points to p.20, but the heading is on p.21.
- Line-end hyphens are removed only when the joined word appears elsewhere in the book, so "con-tains" → "contains" but "high-dimensional" keeps its hyphen.
- Superscripts are written as `^` ("m^2", "R^2").

### Tables (all 15 extracted with rows and columns intact)

Facts:
- PyMuPDF's own table finder isn't reliable on this book:

  | Tool | Result |
  |---|---|
  | PyMuPDF 1.28 | finds nothing (no vertical lines), or splits words ("me│dium") |
  | PyMuPDF 2.2 (used here) | finds the tables, but Table A.1.1 gets an extra column and wrapped cells become separate rows |
  | pymupdf4llm | merges "k-nearest neighbours" with "Linear / logistic regression" and "Kernel SVM" with "Gradient boosting": exactly the rows behind Mr. X's "which algorithms are slow" question |

- So we wrote our own parser, about 40 lines (`parse_table` in `app/ingest.py`):
  1. **Region:** from the caption ("Table X.Y.Z." sits above the table) down to the 3rd horizontal rule. The tables use booktabs style: top, middle and bottom rules, and no vertical lines.
  2. **Columns:** vertical whitespace gaps of at least 9 pt. Gaps measured between columns are ≥ 10.5 pt; gaps inside cells are ≤ 6.8 pt.
  3. **Rows:** a line whose first cell is empty, or that fills fewer than half its cells, continues the row above. This repairs wrapped cells.
- Each table becomes one chunk: caption + Markdown table. Its section comes from its number: Table 3.5.1 → section 3.5.
- The rows are also kept as JSON for the web page.
- Limitation: Table 5.3.1 (the confusion matrix) has no rules and a rotated "Actual" label. The cells are right, but the "Actual" label is lost.

### Figures (how they are made searchable)

Facts:
- All 18 figures are vector drawings, not images, so there is nothing to "extract". Each is cropped from the page (from the last full-width paragraph above the caption down to the caption) and saved as a 288-dpi PNG in `data/figures/`, sharp enough for the web page's full-screen view.
- Some facts exist only inside figures:
  - the branches of the loan tree (Figure 7.1.1)
  - ŷ = 1.91x + 3.43 (Figure 3.2.1)
  - AUC 0.86 vs 0.95 (Figure 5.3.1)
  - η = 0.1 vs 0.6 (Figure 2.3.1)
- Each crop was described once by Gemini vision (`scripts/describe_figures.py`). The prompt asks for every label and number, IF-THEN rules for trees, and ordered steps for flowcharts, in plain text, without repeating the caption.
- All 22 outputs (18 figures + 4 equations) were checked against the crops by hand.
  - The first pass put Markdown and LaTeX in 13 descriptions, and copied captions from the prompt as if they were printed in the image. The prompt was tightened and those 13 were regenerated.
  - The second pass made new small errors, for example the 90% line in Figure 9.3.1 placed at 0.8. 13 corrections were made by hand.
- The descriptions are committed in `data/visual_descriptions.json`, so nobody needs a vision call.
- A figure chunk = caption + description, embedded and searched like text. Its section comes from its number. Figure 3.4.1 floats onto a §3.5 page but is filed under §3.4.
- Fallback without a description: caption + the text labels found inside the figure.
- The web page shows the cited figure's crop beside the answer; clicking it opens it full screen, with zoom.

### Formulas and calculations

Facts:
- Display equations are found by font: Computer Modern, ending in a number like "(2.2.1)". The 4 numbered equations become `formula` chunks together with the paragraph that introduces them.
- Their extracted text is garbled: the sigmoid comes out as "1 1 + e − z", because fractions are flattened. Gemini vision transcribes them once, for example "sigmoid(z) = 1 / (1 + e^-z)".
- **Arithmetic is never done by the LLM.** Gemini must call the `calculate` tool. `app/calculator.py` evaluates the expression with Python's `ast` module and a whitelist:
  - allowed: numbers, + − × ÷, powers, comparisons, exp/log/sqrt/…
  - anything else is rejected: no `eval`, no names, no attributes, no huge powers
- The answer ends with "Working (computed in Python): 40 + 2.1*70 - 1.5*5 = 179.5".
- Results are printed with 10 significant digits, because in floating point 40 + 2.1×70 − 1.5×5 is 179.50000000000003.

### Chunking (text chunks up to 1200 characters, about 250–300 tokens)

Facts:
- Paragraphs are packed per section and page up to 1200 characters, with no overlap. Chunks end at paragraph boundaries, and a paragraph cut by a page break is glued back together.
- **Never split:** a table, a figure (caption + description), a worked example (header + body), or an equation with its introducing paragraph.
- Result: 158 chunks.

  | Type | Chunks |
  |---|---|
  | text | 121 (10 are worked examples) |
  | table | 15 |
  | figure | 18 |
  | formula | 4 |

- Why 1200:
  1. The book is definition-dense: one concept per 40–100-word paragraph, so a chunk holds 2–4 related concepts.
  2. The embedding model reads only 512 tokens, so a longer chunk's tail would be invisible to search.
  3. Six chunks ≈ 1.8k tokens of context: cheap, fast and focused.
  4. Experiment E1: 600, 1200 and 2000 characters all found a useful chunk in the top 3 for 26/26 questions (MRR 0.92–0.94). Size barely matters for search on this book, so the choice rests on 1–3.

### Search (hybrid: meaning + exact words + labels)

Facts:
- Dense search embeds every chunk with BAAI/bge-small-en-v1.5 (384 dimensions, runs locally, free) and stores the vectors in FAISS `IndexFlatIP`. That is exact cosine search: with 158 vectors there is no reason to approximate. The book itself (p.30) notes that approximate search trades accuracy for speed.
- Keyword search uses BM25 (rank_bm25). It catches exact words, which embeddings blur ("lasso", "XGBoost").
- Reciprocal Rank Fusion merges the two top-20 lists: each list adds 1/(60 + rank), so the two score scales never need comparing.
- If the question names "Table 3.5.1" or "Figure 7.1.1", that chunk is put first.
- The top 6 go to Gemini.
- Experiment E2: dense-only and hybrid tie on the 26 answerable questions. For "What is XGBoost's default learning rate?", only keyword search finds p.35, the one passage that names XGBoost. Hybrid was kept for exact rare words.

### Answering, citations and "I don't know"

Facts:
- Gemini gets only the numbered excerpts `[1]..[6]` and seven rules (`app/rag.py`):
  1. Use only the excerpts.
  2. Cite `[n]` after every claim.
  3. Reply exactly "I don't know — the book does not cover this." when the excerpts contain neither the answer nor the formula and numbers to calculate it.
  4. Correct false premises first.
  5. Always use the calculator; a "what if" question redoes one of the book's calculations with the new number.
  6. Follow figure descriptions exactly.
  7. Be concise.
- The cited `[n]` become `sources`. In the text they are rewritten as "(Table 3.5.1, p. 18)", so the API never shows numbers that only meant something inside the prompt.
- If the model names a table or figure ("According to Figure 3.2.1") instead of citing `[n]`, that excerpt becomes the source.
- An "I don't know" answer always gets `sources: []`.

## Models and services used

| Part | What | Cost |
|---|---|---|
| Answers and the one-off figure descriptions | Google `gemini-3.5-flash-lite` (thinking level "medium") via `google-genai` 3.8 (Interactions API), with function calling for the calculator and image input for figures | free tier |
| Embeddings | `BAAI/bge-small-en-v1.5` through fastembed (ONNX, runs locally) | free |
| Vector search | FAISS `IndexFlatIP` | free |
| Keyword search | rank_bm25 | free |
| PDF | PyMuPDF 2.2 | free |

The model is set in `.env` (`GEMINI_MODEL`, `THINKING_LEVEL`). The first choice was `gemini-4-hydrogen`, but its
free tier allows only 20 requests per day, while one evaluation run needs more than 36 (one per question plus one
per calculator round). On 8 Dec the larger Flash models were often overloaded (503) or timed out, and Flash-Lite
answered in 5–20 s.

Thinking level "medium" instead of "low": at "low", Flash-Lite failed the "what if" question C2 (the medical test at
10%) in 4 of 4 tries. Three times it calculated the right answer with the tool and then replied "I don't know"; once
it answered without citing anything. At "medium" it passed 2 of 2 and every later run. Over full evaluation runs,
medium uses about 7× the output tokens but only 1–3 s more per question (12.2 s at low against 13.6 and 14.8 s).
`THINKING_LEVEL=low` in `.env` gives the cheaper setting.

## What does not work well yet

- The rules are tuned to this book's typography (font sizes, booktabs rules, caption formats). A different PDF would need the constants re-measured.
- Table 5.3.1 (confusion matrix) loses its rotated "Actual" label.
- Six words that occur only once in the book keep a line-break hyphen ("con-trastive", "inter-actions", …). The cover title reads "MachineLearning" because the PDF has no space there.
- Answers about curves are only as precise as the figure descriptions. Plots can only be read approximately.
- A paragraph that continues onto the next page is cited with the page where it starts.
- Answers vary from run to run (temperature is left at the model's default). The evaluation scored 27/30 before the
  fixes (run 1) and 29/30 in both runs after them (see TEST_REPORT.md).
- The default model is the small Flash-Lite, chosen for its free-tier limits. Its answers are sometimes incomplete or
  awkward: for the ridge question it never says that lasso is the one that zeroes weights (fails in every run), and
  to "is dropout still used when predicting?" it answers "Yes, all units are used", right facts with a misleading "Yes".
- The free tier has rate limits, and Google may use free-tier data to improve its products (see Privacy).
- The front matter (preface) is sometimes retrieved for broad questions. It is harmless, but it takes a slot.
- No chat history and no streaming: see Bonus features.
- The evaluation grades with keywords, so every failure was checked by hand (see TEST_REPORT.md).

## Bonus features

| Bonus | Status |
|---|---|
| Web page | done: example questions, the cited table or figure shown beside the answer, time and tokens per answer, figures open full screen with zoom, phone layout |
| Cost and speed tracking | done: response headers + averages in the evaluation |
| Docker | done: the index and embedding model are baked into the image |
| CI | done: GitHub Actions runs the unit tests on every push, no key needed |
| Streaming | skipped: citations are rewritten after the full answer arrives |
| Chat history | skipped: keeps `/ask` stateless and exactly in the required format |

## Privacy

Questions and the retrieved book excerpts are sent to Google's Gemini API. On the free tier Google may use this
data to improve its products, so don't type personal data. The API key is read from `.env`, which is git-ignored.

## Project layout

```
app/        config.py · ingest.py (PDF → chunks) · search.py · calculator.py · llm.py (Gemini) · rag.py · main.py (API)
scripts/    describe_figures.py (one-off vision pass) · evaluate.py (30 questions) · experiments.py (E1–E3)
data/       the PDF · chunks.json · visual_descriptions.json · figures/*.png   (index/ and models/ are rebuilt)
static/     index.html (web page) · author.jpg (footer photo)
tests/      questions.json · results/ · unit tests
docs/       architecture.drawio (diagram source, opens in draw.io) · architecture.png
```

See [ARCHITECTURE.md](ARCHITECTURE.md), [TEST_REPORT.md](TEST_REPORT.md) and [AI_USAGE.md](AI_USAGE.md).
