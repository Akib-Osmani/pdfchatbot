"""Describe every figure, and transcribe every display equation, once with Gemini vision.

Run:  python -m scripts.describe_figures [--force]

Writes data/visual_descriptions.json, which is committed so nobody else needs a vision call.
CHECK EVERY ENTRY AGAINST THE PDF BY HAND and fix mistakes directly in the JSON file.
Items already in the file are skipped (unless --force) and progress is saved after every item,
so after a free-tier rate limit you just run the script again. At the end the chunks are rebuilt.
"""
import argparse
import json
import sys

from app import ingest
from app.config import CHUNKS_PATH, FIGURES_DIR, VISUALS_PATH
from app.llm import LLMError, describe_image

FIGURE_PROMPT = """This is {label} from a machine-learning textbook. Its caption: "{caption}"
Describe the figure so that someone who cannot see it can answer questions about it.
- Give every visible text label and number exactly as printed.
- Plots: the axes and their ranges, legend entries, curves and trends, crossings, maxima and minima.
- Decision trees: list every root-to-leaf path as an IF ... THEN ... rule.
- Flowcharts and diagrams: the steps in order, with arrow directions and loops.
Only state what is visible in the image, and do not repeat the caption.
Write plain text: no Markdown (no ** or #) and no LaTeX (no $ or backslashes). Write symbols as
characters, e.g. η, σ, ŷ, ×. At most 250 words."""

EQUATION_PROMPT = ("Transcribe equation ({number}) in this image as one line of plain text, "
                   "using / for fractions and ^ for powers. Output only the equation.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--force", action="store_true", help="redo items that already have a description")
    force = parser.parse_args().force
    visuals = json.loads(VISUALS_PATH.read_text(encoding="utf-8")) if VISUALS_PATH.exists() else {}
    for chunk in json.loads(CHUNKS_PATH.read_text(encoding="utf-8")):
        if "image" not in chunk:
            continue
        key = chunk["image"].removesuffix(".png").replace("_", " ").title()   # "Figure 7.1.1", "Equation 2.2.1"
        if key in visuals and not force:
            continue
        if key.startswith("Figure"):
            prompt = FIGURE_PROMPT.format(label=key, caption=chunk["text"].split("\n")[0])
        else:
            prompt = EQUATION_PROMPT.format(number=key.split()[1])
        try:
            visuals[key] = describe_image(prompt, (FIGURES_DIR / chunk["image"]).read_bytes())
        except LLMError as e:
            sys.exit(f"Stopped at {key}: {e}\nEverything before it is saved; run the script again to continue.")
        VISUALS_PATH.write_text(json.dumps(visuals, indent=1, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        print(f"{key}: {visuals[key][:90]}...")
    ingest.main()   # rebuild chunks.json and the search index with the descriptions


if __name__ == "__main__":
    main()
