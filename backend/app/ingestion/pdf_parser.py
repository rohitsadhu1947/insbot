"""PDF parser using PyMuPDF - extracts text and tables from insurance prospectus PDFs."""

from __future__ import annotations

import fitz
from pathlib import Path
from typing import Union


def extract_page_text(page: fitz.Page) -> list[dict]:
    """Extract text blocks from a page, preserving reading order."""
    blocks = []
    text_dict = page.get_text("dict", sort=True)

    current_block = {"text": "", "is_heading": False}

    for block in text_dict.get("blocks", []):
        if block["type"] != 0:  # skip image blocks
            continue

        block_text = ""
        is_heading = False

        for line in block.get("lines", []):
            line_text = ""
            for span in line.get("spans", []):
                line_text += span["text"]
                # Detect headings: bold or larger font
                if span.get("flags", 0) & 2**4 or span.get("size", 11) > 13:
                    is_heading = True
            block_text += line_text.strip() + "\n"

        block_text = block_text.strip()
        if not block_text:
            continue

        blocks.append({
            "text": block_text,
            "is_heading": is_heading,
            "bbox": block["bbox"],
        })

    return blocks


def extract_tables(page: fitz.Page) -> list[dict]:
    """Extract tables from a page using PyMuPDF's table detection."""
    tables = []
    try:
        tab_finder = page.find_tables()
        for table in tab_finder.tables:
            rows = table.extract()
            if not rows or len(rows) < 2:
                continue

            # Convert to markdown table
            md_lines = []
            headers = [str(cell).strip() if cell else "" for cell in rows[0]]
            md_lines.append("| " + " | ".join(headers) + " |")
            md_lines.append("| " + " | ".join(["---"] * len(headers)) + " |")

            for row in rows[1:]:
                cells = [str(cell).strip().replace("\n", " ") if cell else "" for cell in row]
                # Pad/trim to match header count
                while len(cells) < len(headers):
                    cells.append("")
                cells = cells[: len(headers)]
                md_lines.append("| " + " | ".join(cells) + " |")

            tables.append({
                "markdown": "\n".join(md_lines),
                "bbox": table.bbox,
                "row_count": len(rows),
                "col_count": len(headers),
            })
    except Exception:
        pass  # Table detection may fail on some pages

    return tables


def parse_pdf(pdf_path: Union[str, Path]) -> list[dict]:
    """Parse a PDF and return a list of content blocks (text and tables).

    Returns list of dicts with keys:
        - text: the content string
        - content_type: "table" | "prose" | "heading"
        - page_number: 1-indexed page number
        - is_heading: bool (for prose blocks)
    """
    pdf_path = Path(pdf_path)
    doc = fitz.open(str(pdf_path))
    all_blocks = []

    for page_num in range(len(doc)):
        page = doc[page_num]
        page_number = page_num + 1

        # Extract tables first
        tables = extract_tables(page)
        table_bboxes = [t["bbox"] for t in tables]

        for table in tables:
            all_blocks.append({
                "text": table["markdown"],
                "content_type": "table",
                "page_number": page_number,
                "is_heading": False,
                "row_count": table["row_count"],
            })

        # Extract text blocks, skipping those that overlap with tables
        text_blocks = extract_page_text(page)
        for block in text_blocks:
            # Skip if this text block is inside a table region
            if _overlaps_table(block["bbox"], table_bboxes):
                continue

            all_blocks.append({
                "text": block["text"],
                "content_type": "heading" if block["is_heading"] else "prose",
                "page_number": page_number,
                "is_heading": block["is_heading"],
            })

    doc.close()
    return all_blocks


def _overlaps_table(text_bbox: tuple, table_bboxes: list[tuple], threshold: float = 0.5) -> bool:
    """Check if a text block overlaps significantly with any table region."""
    tx0, ty0, tx1, ty1 = text_bbox
    text_area = max((tx1 - tx0) * (ty1 - ty0), 1)

    for tb in table_bboxes:
        ttx0, tty0, ttx1, tty1 = tb
        # Calculate intersection
        ix0 = max(tx0, ttx0)
        iy0 = max(ty0, tty0)
        ix1 = min(tx1, ttx1)
        iy1 = min(ty1, tty1)

        if ix0 < ix1 and iy0 < iy1:
            intersection = (ix1 - ix0) * (iy1 - iy0)
            if intersection / text_area > threshold:
                return True
    return False
