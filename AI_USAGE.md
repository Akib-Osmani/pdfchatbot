# How AI was used



## Tools

| Tool | Used for |
|---|---|
| Claude Code (Claude Opus 5.5) | inspecting the PDF's layout, planning, writing most of the code and tests, drafting these doc outlines |
| Google Gemini 3.5 Flash-Lite | part of the product: it writes the answers, and it described the 18 figures and transcribed the 4 equations once  |

## What the AI did and what I did

- Files are written by AI and I reviewed it files by file and module by module;
 - Run locally to test it before pushing it to github and only hosted it after that;
 - Checked all 22 vision outputs against the PDF and seem okay from my side;
 - Testing is done by my own made questions as well as AI suggested questions and verified their report: is it really giving correct information or not;
 - Decision for libraries and AI plan are from my side;
 - Checked and review the structure and environment files before 

## AI mistakes, and how they were found

 **"PyMuPDF's find_tables fails on every table."** This was true for PyMuPDF 1.28. With 2.2, the version actually installed, it finds the tables but breaks Table A.1.1. Found by testing in the project's own environment. The decision to write our own parser still held.
  
**The AI assumed PyMuPDF's dehyphenation flag would join "con- tains".** Printing the extracted text showed it doesn't. It was replaced by a rule that checks the book's own vocabulary.

**Claude's plan picked `gemini-4-hydrogen` without checking its free-tier quota.** It allows 20 requests per day, too few for even one evaluation run. Found when Gemini returned 429; the default became `gemini-3.5-flash-lite`.

**Gemini's figure descriptions contained confident errors**, and regenerating them produced different errors instead of fixing them: "Sigmod", four support vectors instead of three, captions copied from the prompt as if printed in the image, the 90% line placed at 0.8, a "negative" slope for Leaky ReLU, entropy and Gini curves "crossing" where they don't. Found by comparing every description with its crop; 13 corrections by hand.

