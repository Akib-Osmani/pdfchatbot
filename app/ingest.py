"""Turn the book PDF into search-ready chunks (data/chunks.json) and figure images (data/figures/).

Run:  python -m app.ingest

The rules below come from looking at how this book is typeset (measured with PyMuPDF):
  * body text ~10 pt; section headings 14.3 pt bold ("7.1 Decision Trees");
    chapter titles 24.8 pt; chapter numbers 59.8 pt
  * running header above y=45 and page number below y=680 (both dropped)
  * tables: caption ABOVE the table, three horizontal "booktabs" rules, no vertical lines
  * figures: vector drawings (not images) with the caption BELOW
  * display equations: Computer Modern font (CMR10...), numbered like "(2.2.1)"
"""
import json
import re
from collections import Counter
from dataclasses import dataclass

import pymupdf

from app.config import CHUNK_CHARS, CHUNKS_PATH, FIGURES_DIR, PDF_PATH, VISUALS_PATH
from app.search import INDEX_PATH, build_index

HEADER_Y, FOOTER_Y = 45, 680           # running header / page-number zones
TEXT_WIDTH = 403                        # width of a full body paragraph, in points
CAPTION_RE = re.compile(r"^(Table|Figure) ([0-9A]+\.\d+\.\d+)\.")
SECTION_RE = re.compile(r"^((?:\d+|A)\.\d+) \S")
EQUATION_RE = re.compile(r"\((\d+\.\d+\.\d+)\)$")


class PDFReadError(Exception):
    """The PDF is missing, corrupt, encrypted or contains no text."""


@dataclass
class Block:
    rect: pymupdf.Rect
    size: float          # largest font size in the block
    bold: bool           # starts in bold (headings; "6.1 k-Nearest..." has an italic k)
    math: bool           # uses a Computer Modern font, as display equations do
    lines: list
    text: str


def load_pdf(path=PDF_PATH):
    if not path.is_file():
        raise PDFReadError(f"PDF not found: {path}")
    try:
        doc = pymupdf.open(path)
    except Exception as e:  # corrupt file or not a PDF at all
        raise PDFReadError(f"PDF could not be read: {e}") from e
    if doc.needs_pass:
        raise PDFReadError("PDF is password-protected")
    if doc.page_count == 0:
        raise PDFReadError("PDF has no pages")
    return doc


def join_broken(left, right, vocab):
    """Join two pieces of text that a line break separated.

    A line-end hyphen is removed only if the joined word appears elsewhere in the book
    ("con-" + "tains" -> "contains"); otherwise it is a real compound ("high-dimensional").
    """
    if not left or not right:
        return left or right
    if left.endswith(("–", "—")):                    # dash at line end: "expectation–" + "maximisation"
        return left + right
    if left.endswith("-") and right[0].islower():
        head, tail = re.search(r"[A-Za-z]*-$", left).group()[:-1], re.match(r"[a-z]*", right).group()
        return left[:-1] + right if (head + tail).lower() in vocab else left + right
    return f"{left} {right}"


def read_blocks(page, vocab):
    """The page's text blocks in reading order, without running header and page number."""
    blocks = []
    for b in page.get_text("dict", sort=True)["blocks"]:
        spans = [s for line in b.get("lines", []) for s in line["spans"] if s["text"].strip()]
        rect = pymupdf.Rect(b["bbox"])
        if not spans or rect.y1 < HEADER_Y or rect.y0 > FOOTER_Y:
            continue
        lines = []
        for line in b["lines"]:   # superscripts become "^2", so "m2" reads "m^2"
            text = "".join("^" + s["text"].strip() if s["flags"] & 1 and s["text"].strip() else s["text"]
                           for s in line["spans"])
            if text.strip():
                lines.append(" ".join(text.split()))
        text = ""
        for line in lines:
            text = join_broken(text, line, vocab)
        blocks.append(Block(rect, max(s["size"] for s in spans), "Bold" in spans[0]["font"],
                            any(s["font"].startswith("CM") for s in spans), lines, text))
    return blocks


# ---------- tables and figures ----------

def table_region(page, caption, blocks):
    """From the caption down to the table's bottom rule (booktabs draws 3 rules: top, middle, bottom)."""
    top = caption.rect.y1
    rules = sorted(d["rect"].y0 for d in page.get_drawings()
                   if d["type"] == "s" and d.get("color") == (0.0, 0.0, 0.0)
                   and d["rect"].height < 1 and d["rect"].width > 100 and d["rect"].y0 > top)
    if len(rules) >= 2:
        bottom = rules[min(2, len(rules) - 1)] + 1
    else:  # no rules (the confusion matrix): stop just above the next full-width paragraph
        bottom = min((b.rect.y0 for b in blocks
                      if b.rect.y0 > top and b.size >= 9.5 and b.rect.width > 0.8 * TEXT_WIDTH), default=FOOTER_Y) - 2
    return pymupdf.Rect(36, top, page.rect.width - 36, bottom)


def parse_table(page, region, vocab, gap=9):
    """Rebuild rows and columns from word positions.

    Lines: words whose vertical centres are within 3 pt.
    Columns: vertical strips with no words in them, at least `gap` points wide
    (measured: gaps between columns >= 10.5 pt, gaps inside a cell <= 6.8 pt). A word alone
    on its line is left out here: a centred header such as "Predicted" spans two columns.
    Rows: a line whose first cell is empty, or with fewer than half its cells filled,
    continues the row above (a cell that wrapped onto two lines).
    """
    # ponytail: rotated labels (the confusion matrix's vertical "Actual") are dropped, not rebuilt
    words = [w for w in page.get_text("words", clip=region) if w[3] - w[1] < 15]
    lines = []
    for w in sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0])):
        y = (w[1] + w[3]) / 2
        if lines and abs(lines[-1][0] - y) < 3:
            lines[-1][1].append(w)
        else:
            lines.append([y, [w]])

    spans = sorted((w[0], w[2]) for _, line_words in lines if len(line_words) > 1 for w in line_words)
    if not spans:
        return []
    cols = [list(spans[0])]
    for x0, x1 in spans[1:]:
        if x0 - cols[-1][1] > gap:
            cols.append([x0, x1])
        else:
            cols[-1][1] = max(cols[-1][1], x1)

    rows = []
    for _, line_words in lines:
        cells = [""] * len(cols)
        for w in sorted(line_words, key=lambda w: w[0]):
            x = (w[0] + w[2]) / 2   # nearest column (distance 0 when inside it)
            i = min(range(len(cols)), key=lambda i: max(cols[i][0] - x, 0, x - cols[i][1]))
            cells[i] = f"{cells[i]} {w[4]}".strip()
        if rows and (not cells[0] or sum(map(bool, cells)) < (len(cols) + 1) // 2):
            rows[-1] = [join_broken(a, b, vocab) for a, b in zip(rows[-1], cells)]
        else:
            rows.append(cells)
    return rows


def to_markdown(rows):
    if not rows:
        return ""
    lines = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * len(rows[0])]
    return "\n".join(lines + ["| " + " | ".join(r) + " |" for r in rows[1:]])


def figure_region(page, caption, blocks):
    """From the last full-width paragraph (or heading) above the caption down to the caption."""
    above = [b.rect.y1 for b in blocks if b.rect.y1 <= caption.rect.y0 + 1 and b.size >= 9.5
             and (b.rect.width > 0.6 * TEXT_WIDTH or b.size > 12)]
    return pymupdf.Rect(36, max(above, default=40), page.rect.width - 36, caption.rect.y0)


def save_png(page, rect, label):
    """Render part of a page at 4x resolution (sharp in the web page's full-screen view), e.g. data/figures/figure_7.1.1.png."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    name = label.lower().replace(" ", "_") + ".png"
    page.get_pixmap(clip=rect, dpi=288).save(FIGURES_DIR / name)
    return name


def inside(block, region):
    r = block.rect
    return region.contains(pymupdf.Point((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2))


def extract_floats(page, page_no, blocks, vocab, visuals):
    """Tables and figures on one page -> (chunks, indices of the blocks they cover)."""
    chunks, taken = [], set()
    for ci, cap in enumerate(blocks):
        match = CAPTION_RE.match(cap.text)
        if not match or cap.size > 9.5:   # body text that merely mentions "Table 1.2.1" is 10 pt
            continue
        kind, number = match.groups()
        label = f"{kind} {number}"
        if kind == "Table":
            region = table_region(page, cap, blocks)
            rows = parse_table(page, region, vocab)
            chunk = {"type": "table", "label": label, "text": f"{cap.text}\n{to_markdown(rows)}", "rows": rows}
        else:
            region = figure_region(page, cap, blocks)
            labels = " ".join(b.text for i, b in enumerate(blocks) if i != ci and inside(b, region))
            description = visuals.get(label) or f"Text labels inside the figure: {labels}"
            # the image drops 7 pt at the top and 3 pt at the bottom: the bottom of a shaded box above (2.2.1, 7.1.2)
            # and slivers of the neighbouring text lines; in all 18 figures the drawing starts >= 11.5 pt from the edges
            chunk = {"type": "figure", "label": label, "text": f"{cap.text}\n{description}",
                     "image": save_png(page, region + (0, 7, 0, -3), label)}
        chunk["page"] = page_no
        chunks.append(chunk)
        taken |= {ci} | {i for i, b in enumerate(blocks) if inside(b, region)}
    return chunks, taken


# ---------- running text ----------

def chapter_name(number, title):
    return f"Appendix {number}: {title}" if number == "A" else f"Chapter {number}: {title}"


def update_section(block, where, headings):
    """If the block is a heading, update where["section"] and return True."""
    if block.size > 50:                                   # big chapter number, sometimes with its title
        where["chapter"] = block.lines[0]
        if len(block.lines) > 1:
            where["section"] = chapter_name(where["chapter"], " ".join(block.lines[1:]))
        return True
    if abs(block.size - 24.8) < 0.5:                      # chapter title, "Preface", "Contents"
        where["section"] = chapter_name(where["chapter"], block.text) if where["chapter"] else block.text
        return True
    if abs(block.size - 14.3) < 0.5 and block.bold and SECTION_RE.match(block.text):
        where["section"] = block.text
        headings[block.text.split(" ")[0]] = block.text   # "7.1" -> "7.1 Decision Trees"
        return True
    if block.text == "Exercises" and block.bold:
        where["section"] = f"Chapter {where['chapter']} Exercises"
        return True
    if block.text == "Chapter Summary":
        where["section"] = f"Chapter {where['chapter']} Summary"
        return True
    return False


def equation_end(body, i):
    """If body[i] starts a display equation, return the index of its last block (the one ending "(2.2.1)").
    A fraction can be split over touching blocks: Bayes' numerator and "P(evidence). (2.2.1)"."""
    j = i
    while j < len(body) and body[j].math:
        if EQUATION_RE.search(body[j].text):
            return j
        if j + 1 == len(body) or body[j + 1].rect.y0 > body[j].rect.y1 + 2:
            return None
        j += 1
    return None


def add_paragraph(items, text, where, page_no, vocab):
    last = items[-1] if items else None
    if (last and last["type"] == "para" and last["page"] != page_no and last["section"] == where["section"]
            and not last["text"].endswith((".", "?", "!", ":")) and text[0].islower()):
        last["text"] = join_broken(last["text"], text, vocab)   # paragraph continues on the next page
    else:
        items.append({"type": "para", "label": "", "section": where["section"], "page": page_no, "text": text})


def split_long(text, limit):
    """Split a paragraph longer than `limit` at sentence ends."""
    if len(text) <= limit:
        return [text]
    pieces, current = [], ""
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if current and len(current) + len(sentence) + 1 > limit:
            pieces.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    return pieces + [current]


def pack(items, limit):
    """Merge consecutive paragraphs of the same section and page into chunks of at most `limit` characters.
    Tables, figures, formulas and worked examples are never split or merged."""
    chunks, current = [], None
    for item in items:
        if item["type"] != "para":
            chunks.append(item)
            current = None
            continue
        for piece in split_long(item["text"], limit):
            if (current and current["section"] == item["section"] and current["page"] == item["page"]
                    and len(current["text"]) + len(piece) < limit):
                current["text"] += "\n" + piece
            else:
                current = {**item, "type": "text", "text": piece}
                chunks.append(current)
    return chunks


def load_visuals():
    """Figure descriptions and equation transcriptions, made once by scripts/describe_figures.py."""
    try:
        return json.loads(VISUALS_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        print(f"Warning: {VISUALS_PATH.name} is unreadable ({e}); figures fall back to their captions and labels")
        return {}


def build_chunks(doc, chunk_chars=CHUNK_CHARS, visuals=None):
    visuals = load_visuals() if visuals is None else visuals
    vocab = set(re.findall(r"[a-z]+", " ".join(page.get_text() for page in doc).lower()))
    floats, items, headings = [], [], {}
    where = {"section": "Title page", "chapter": ""}
    for page in doc:
        page_no = page.number + 1
        blocks = [b for b in read_blocks(page, vocab) if ". . . ." not in b.text]   # drop contents-page lines
        page_floats, taken = extract_floats(page, page_no, blocks, vocab, visuals)
        for f in page_floats:
            f["section"] = where["section"]   # fallback; replaced below by the section in the label's number
        floats += page_floats
        body = [b for i, b in enumerate(blocks) if i not in taken]

        i = 0
        while i < len(body):
            block = body[i]
            end = equation_end(body, i)
            if update_section(block, where, headings):
                i += 1
            elif block.text.startswith("Worked Example:") and i + 1 < len(body):   # header + its box
                items.append({"type": "text", "label": "", "section": where["section"], "page": page_no,
                              "text": f"{block.text}\n{body[i + 1].text}"})
                i += 2
            elif end is not None:   # display equation: keep it together with the paragraph introducing it
                number = EQUATION_RE.search(body[end].lines[-1]).group(1)
                rect = pymupdf.Rect(body[i].rect)
                for b in body[i:end + 1]:
                    rect |= b.rect
                image = save_png(page, rect + (-6, -4, 6, 4), f"Equation {number}")
                equation = visuals.get(f"Equation {number}") or " ".join(b.text for b in body[i:end + 1])
                intro = items.pop() if items and items[-1]["type"] == "para" else None
                items.append({"type": "formula", "label": "", "section": where["section"],
                              "page": intro["page"] if intro else page_no, "image": image,
                              "text": (intro["text"] + "\n" if intro else "") + f"Equation ({number}): {equation}"})
                i = end + 1
            else:
                add_paragraph(items, block.text, where, page_no, vocab)
                i += 1

    for f in floats:   # "Figure 3.4.1" belongs to section 3.4 even when it floats onto a 3.5 page
        f["section"] = headings.get(f["label"].split(" ")[1].rsplit(".", 1)[0], f["section"])
    chunks = sorted(pack(items, chunk_chars) + floats, key=lambda c: c["page"])
    if not chunks:
        raise PDFReadError("PDF contains no extractable text (is it a scanned image?)")
    keys = ("type", "label", "section", "page", "text", "rows", "image")
    return [{"id": n, **{k: c[k] for k in keys if k in c}} for n, c in enumerate(chunks)]


def main():
    doc = load_pdf()
    chunks = build_chunks(doc)
    CHUNKS_PATH.write_text(json.dumps(chunks, indent=1, ensure_ascii=False), encoding="utf-8")
    count = Counter(c["type"] for c in chunks)
    examples = sum(c["text"].startswith("Worked Example:") for c in chunks)
    print(f"{len(chunks)} chunks from {doc.page_count} pages: {count['text']} text "
          f"({examples} worked examples), {count['table']} tables, {count['figure']} figures, "
          f"{count['formula']} formulas -> {CHUNKS_PATH}")
    build_index(chunks)
    print(f"Search index -> {INDEX_PATH}")


if __name__ == "__main__":
    main()
