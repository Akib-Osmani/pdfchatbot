# Retrieval experiments

Made by `python -m scripts.experiments` (no Gemini calls). 26 answerable questions from tests/questions.json.

## E1: chunk size (hybrid search)

| Setting | hit@1 | hit@3 | hit@6 | MRR | first useful chunk below rank 3 |
|---|---|---|---|---|---|
| 600 characters (218 chunks) | 24/26 | 26/26 | 26/26 | 0.96 | none |
| 1200 characters (158 chunks) | 23/26 | 26/26 | 26/26 | 0.94 | none |
| 2000 characters (148 chunks) | 24/26 | 26/26 | 26/26 | 0.96 | none |

## E2: search method (1200 characters)

| Setting | hit@1 | hit@3 | hit@6 | MRR | first useful chunk below rank 3 |
|---|---|---|---|---|---|
| dense only | 23/26 | 26/26 | 26/26 | 0.94 | none |
| keyword only | 20/26 | 26/26 | 26/26 | 0.88 | none |
| hybrid | 23/26 | 26/26 | 26/26 | 0.94 | none |

## E3: figure chunks without / with vision descriptions

| Setting | hit@1 | hit@3 | hit@6 | MRR | first useful chunk below rank 3 |
|---|---|---|---|---|---|
| caption + labels inside the figure | 22/26 | 26/26 | 26/26 | 0.92 | none |
| caption + vision description | 23/26 | 26/26 | 26/26 | 0.94 | none |
