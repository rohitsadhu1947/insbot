"""Section-aware chunking for insurance prospectus content."""

from __future__ import annotations

import re
from app.config import CHUNK_SIZE_TARGET, CHUNK_SIZE_MAX, CHUNK_OVERLAP


def estimate_tokens(text: str) -> int:
    """Rough token estimate: ~0.75 tokens per word for English text."""
    return int(len(text.split()) * 1.3)


def chunk_blocks(
    blocks: list[dict],
    product_name: str,
    product_code: str,
    company: str = "",
    company_display: str = "",
) -> list[dict]:
    """Chunk parsed PDF blocks into retrieval-ready chunks with metadata.

    Strategy:
    - Tables are atomic (never split)
    - Prose is split at section/heading boundaries
    - Each chunk gets a contextual prefix including company
    """
    chunks = []
    current_section = "Overview"
    current_heading = ""
    prose_buffer = []
    prose_token_count = 0

    for block in blocks:
        # Track section headings
        if block["is_heading"]:
            section = _detect_section(block["text"])
            if section:
                current_section = section
            current_heading = block["text"].strip()

        if block["content_type"] == "table":
            # Flush any accumulated prose first
            if prose_buffer:
                chunks.extend(
                    _flush_prose(prose_buffer, prose_token_count, product_name, product_code, current_section, company, company_display)
                )
                prose_buffer = []
                prose_token_count = 0

            # Tables are atomic chunks
            prefix = f"[Company: {company_display}] [Product: {product_name}] [Section: {current_section}]"
            table_text = f"{prefix}\n{current_heading}\n\n{block['text']}" if current_heading else f"{prefix}\n{block['text']}"

            chunks.append({
                "text": table_text,
                "content_type": "table",
                "section": current_section,
                "page_number": block["page_number"],
                "product_name": product_name,
                "product_code": product_code,
                "company": company,
                "company_display": company_display,
            })
        else:
            # Accumulate prose blocks
            block_tokens = estimate_tokens(block["text"])

            # If adding this block would exceed target and buffer is non-empty,
            # check if we should flush
            if prose_buffer and prose_token_count + block_tokens > CHUNK_SIZE_TARGET:
                # If current block is a heading, flush before starting new section
                if block["is_heading"]:
                    chunks.extend(
                        _flush_prose(prose_buffer, prose_token_count, product_name, product_code, current_section, company, company_display)
                    )
                    prose_buffer = []
                    prose_token_count = 0
                # If buffer is already at max, force flush
                elif prose_token_count >= CHUNK_SIZE_MAX:
                    chunks.extend(
                        _flush_prose(prose_buffer, prose_token_count, product_name, product_code, current_section, company, company_display)
                    )
                    prose_buffer = []
                    prose_token_count = 0

            prose_buffer.append({
                **block,
                "section": current_section,
            })
            prose_token_count += block_tokens

    # Flush remaining prose
    if prose_buffer:
        chunks.extend(
            _flush_prose(prose_buffer, prose_token_count, product_name, product_code, current_section, company, company_display)
        )

    return chunks


def _flush_prose(
    buffer: list[dict],
    token_count: int,
    product_name: str,
    product_code: str,
    section: str,
    company: str = "",
    company_display: str = "",
) -> list[dict]:
    """Convert accumulated prose blocks into chunks, splitting if too large."""
    if not buffer:
        return []

    prefix = f"[Company: {company_display}] [Product: {product_name}] [Section: {section}]"
    full_text = "\n".join(b["text"] for b in buffer)
    page_number = buffer[0]["page_number"]

    if token_count <= CHUNK_SIZE_MAX:
        return [{
            "text": f"{prefix}\n{full_text}",
            "content_type": "prose",
            "section": section,
            "page_number": page_number,
            "product_name": product_name,
            "product_code": product_code,
            "company": company,
            "company_display": company_display,
        }]

    # Split large prose into overlapping chunks
    chunks = []
    words = full_text.split()
    target_words = int(CHUNK_SIZE_TARGET / 1.3)
    overlap_words = int(CHUNK_OVERLAP / 1.3)
    start = 0

    while start < len(words):
        end = min(start + target_words, len(words))
        chunk_text = " ".join(words[start:end])
        chunks.append({
            "text": f"{prefix}\n{chunk_text}",
            "content_type": "prose",
            "section": section,
            "page_number": page_number,
            "product_name": product_name,
            "product_code": product_code,
            "company": company,
            "company_display": company_display,
        })
        start = end - overlap_words if end < len(words) else len(words)

    return chunks


SECTION_PATTERNS = {
    "Benefits": r"(?i)(section\s*a|benefits\s*(under|of)|death\s*benefit|maturity\s*benefit)",
    "Eligibility": r"(?i)(eligibility|plan\s*at\s*a\s*glance|snapshot|who\s*can\s*buy)",
    "Charges": r"(?i)(charges|fees|deductions|premium\s*allocation)",
    "Funds": r"(?i)(fund\s*details|fund\s*options|investment\s*strategy|fund\s*selection)",
    "Terms and Conditions": r"(?i)(terms?\s*and\s*conditions?|section\s*e|exclusions?|free.?look)",
    "Illustrations": r"(?i)(illustrat|example|scenario|sample\s*benefit)",
    "Riders": r"(?i)(rider|add.?on|additional\s*cover|critical\s*illness\s*rider)",
    "Overview": r"(?i)(about\s*the\s*plan|introduction|key\s*features|overview)",
}


def _detect_section(heading_text: str) -> str | None:
    """Detect section category from heading text."""
    for section, pattern in SECTION_PATTERNS.items():
        if re.search(pattern, heading_text):
            return section
    return None
