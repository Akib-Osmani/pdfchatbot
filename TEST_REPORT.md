# Test report result (29/30) 

Test Questions are made by AI and tested by AI and verified the request response by me before giving it to production

## The test set

30 questions  lies in [`tests/questions.json`](tests/questions.json). Mr. X's 4 questions are B1, F1, C1 and N1.

| Type | Count | What it checks |
|---|---|---|
| text | 6 | definitions and explanations from the running text |
| table | 6 | reading the right row and column of a table |
| figure | 6 | facts that exist only inside a figure: tree branches, plot labels, fitted line |
| calculation | 6 | using the book's formula or model, with the arithmetic done in Python |
| false premise | 2 | the question assumes something the book contradicts |
| not in the book | 4 | the bot must say "I don't know" with no sources: SVM inventors, XGBoost defaults, ResNet-50, Adam's learning rate |

Every expected answer and page was looked up in the PDF.


The traps are deliberate:
- N5 (ResNet-50) invites guessing "50" from the name.
- N6 (Adam) sits next to Table 2.3.1, which calls Adam a "robust default" but gives no rate.
- C1 matches exercise 3.1 (p.19) almost word for word, but the model needed is in the worked example on p.16.

## How answers are graded

`scripts/evaluate.py` sends every question through the real pipeline and grades it automatically:
- **Not in the book:** passes only if the answer starts with "I don't know" **and** `sources` is empty.
- **Every other question:** passes if all four hold:
  1. it does not say "I don't know";
  2. each keyword group is present (for B1, "k-nearest"/"k-NN" and "kernel SVM");
  3. a cited source is on an expected page;
  4. for calculations, the Python calculator really ran.

Limits of this grading:
- Keywords can't judge reasoning.
- A correct answer phrased differently can fail.

Found while reading the answers:
- **T4, all runs: passed, but misleading.** To "is dropout still used when making predictions?" it answers "**Yes**, all
  units are used when making predictions". The facts are right; the "Yes" says the opposite.
- **N1, all runs: failed, but correct.** It says ridge does not zero weights and shrinks them; it never says lasso does.
- C4 (run 3) says "from excerpt 1", which is a detail of the prompt leaking into the answer. That is cosmetic, not wrong.


The full answers are in `tests/results/run1.md`, `run2.md` and `run3.md`.

## Results

Model: `gemini-3.5-flash-lite` (see README for why). Temperature is left at the model's default, so answers vary
between runs.

- **Run 1** used thinking level "low" and found two real bugs (C2 and C6, see Mistakes 12–13).
- After the fixes, thinking level "medium", a clearer rule 3, a "what if" sentence in rule 5, and a source fallback
  for named tables/figures, the evaluation was run **twice more** (runs 2 and 3) without further changes.

| Type | Run 1 (before fixes) | Run 2 | Run 3 | Notes |
|---|---|---|---|---|
| text | 6/6 | 6/6 | 6/6 | T4 passes in every run, but see the note above |
| table | 6/6 | 6/6 | 6/6 | |
| figure | 6/6 | 6/6 | 6/6 | |
| calculation | 4/6 | 6/6 | 6/6 | run 1: C2 "I don't know" after calculating; C6 no sources |
| false premise | 1/2 | 1/2 | 1/2 | N1 in every run: correct, but doesn't mention lasso |
| not in the book | 4/4 | 4/4 | 4/4 | |
| **total** | **27/30** | **29/30** | **29/30** | |

Average per question (from `tests/results/run*.md`):

| Run | Seconds | Tokens in / out | Calculation questions only |
|---|---|---|---|
| 1 (low) | 12.2 | 1992 / 55 | 21.1 s |
| 2 (medium) | 13.6 | 2014 / 384 | 23.0 s |
| 3 (medium) | 14.8 | 2080 / 379 | 24.3 s |

"Medium" thinking costs about 7× the output tokens but only 1–3 s more per question on average.

## Retrieval experiments (no LLM, `python -m scripts.experiments`)

These take the 26 answerable questions and record the rank of the first chunk from an expected page. hit@k means that
chunk is in the top k; Gemini receives the top 6. MRR is the average of 1/rank, and 1.0 would mean always first.

**First lesson:** hit@6 was 26/26 for *every* setting. This book is small, so six chunks almost always contain the
answer, and hit@6 cannot compare settings. That is why hit@1, hit@3 and MRR were added.

**E1: chunk size** (hybrid search)

| Setting | hit@1 | hit@3 | hit@6 | MRR |
|---|---|---|---|---|
| 600 characters (218 chunks) | 24/26 | 26/26 | 26/26 | 0.96 |
| **1200 characters (158 chunks)** | 23/26 | 26/26 | 26/26 | 0.94 |
| 2000 characters (148 chunks) | 24/26 | 26/26 | 26/26 | 0.96 |

Finding: chunk size barely matters for retrieval here; the differences are one question. 1200 was kept for the reasons
in the README (512-token embedding window, focused context).

**E2: search method** (1200 characters)

| Setting | hit@1 | hit@3 | hit@6 | MRR |
|---|---|---|---|---|
| dense only | 23/26 | 26/26 | 26/26 | 0.94 |
| keyword only (BM25) | 20/26 | 26/26 | 26/26 | 0.88 |
| **hybrid (RRF)** | 23/26 | 26/26 | 26/26 | 0.94 |

Finding: dense and hybrid tie on these questions; hybrid ranks T2's page 2nd instead of 3rd. The deciding case is
N4, "What is XGBoost's default learning rate?". Only keyword search finds p.35, the single passage naming XGBoost:
hybrid puts it at rank 3, and dense search doesn't find it in the top 6. With that passage Gemini can say "the book
names XGBoost but gives no defaults" instead of guessing. Hybrid was kept.

**E3: figure descriptions**

| Setting | hit@1 | hit@3 | hit@6 | MRR | figure questions passed (`--no-visuals` eval) |
|---|---|---|---|---|---|
| caption + text labels found inside the figure | 22/26 | 26/26 | 26/26 | 0.92 | 4/6 (F1, F2: "I don't know") |
| **caption + vision description** | 23/26 | 26/26 | 26/26 | 0.94 | 6/6 (runs 2 and 3) |

Retrieval alone hardly shows the difference: captions and labels already match the questions (hit@3 26/26). The
difference is in the *answers*. For example, the loan tree's labels come out as a jumbled list ("Income above 40k? yes
no Has guarantor? Debt ratio above 0.45? yes yes no no Approve Reject Reject Approve"), which doesn't say which
branch leads where. With them, Gemini rightly answered "I don't know" to both tree questions. The four plot questions
pass even without descriptions, because their key facts are real text inside these vector figures: "AUC=0.86",
"η = 0.6", "Degree 12 (overfit)", "Fit: ŷ = 1.91x + 3.43". So the descriptions matter most for structure (trees,
flowcharts), and for figures stored as images, which this book doesn't have.

## Mistakes found, and why they happened

> what happened, the root cause, and whether it is fixed. Facts:

1. **Table A.1.1 (Mr. X's B1) would be answered wrongly by standard tools.**

   | Tool | What it did to Table A.1.1 |
   |---|---|
   | PyMuPDF `find_tables` (2.2) | added a fake column; wrapped cells became separate rows |
   | pymupdf4llm | merged the k-NN row with linear regression, and Kernel SVM with gradient boosting |

   Root cause: booktabs tables have no vertical lines and cells wrap. Fixed with our own parser, and all 15 tables were checked by hand.
2. **The first version of our parser emptied Tables 1.2.1 and 5.3.1**, and merged two columns of 5.3.2.
   Root cause: it assumed table text is smaller than body text, but these use 10 pt. Fixed by ending each table at its 3rd rule.
3. **Chapter 6 started in the wrong section.** The heading "6.1 *k*-Nearest Neighbours" was missed, so Figure 6.1.1 was filed under "Chapter 5 Exercises".
   Root cause: the italic *k* broke the "all spans bold" heading rule. Fixed with "first span bold".
4. **No formulas were found at first.** Root cause: the equations mix two fonts, and Bayes' theorem is split over two blocks. Fixed by font-based detection.
   
5. **Single requests hung for 10+ minutes.** Root cause: the SDK's own retry sleeps as long as the server's
   `Retry-After` header says (one 429 asked for 51347 s), and the timeout doesn't apply while it sleeps. Found with a
   stack dump of the hung process. Fixed: our own 2 short retries and a 60 s timeout per call (unit-tested).
   
6. **The prompt leaked a test answer.** Rule 6 used the loan example "0.5 > 0.45", which is question F1. Replaced by a
   general rule (walk the tree one condition at a time) before the graded runs.
   
7. **Figure descriptions:** the first pass had Markdown/LaTeX in 13 of 22 and copied captions as if printed in the
    image; the regenerated ones were clean but had new errors (Figure 9.3.1's 90% line at "0.8", a "negative" slope for
    Leaky ReLU, entropy/Gini curves "crossing" at p = 0.15). 13 corrections by hand, each checked against the crop.
    
8. **N1 (Mr. X's ridge question): correct but incomplete in every run so far.** "No, ridge regression does not set
    weights to exactly zero ... it shrinks them". It never says that lasso does, which the grader requires (set before
    any run). Kept as a FAIL; not "fixed" with a prompt tweak, because that would tune the prompt to this question.

