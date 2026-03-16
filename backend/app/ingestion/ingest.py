"""Orchestrates the full PDF → ChromaDB ingestion pipeline."""

from __future__ import annotations

import json
from pathlib import Path

import chromadb

from app.config import CHROMADB_PATH, COLLECTION_NAME, PDF_DIR
from app.ingestion.pdf_parser import parse_pdf
from app.ingestion.chunker import chunk_blocks
from app.ingestion.embedder import embed_texts


def load_product_registry() -> list[dict]:
    registry_path = Path(__file__).resolve().parent.parent.parent / "data" / "product_registry.json"
    with open(registry_path) as f:
        return json.load(f)["products"]


def run_ingestion():
    """Run the full ingestion pipeline for all PDFs."""
    products = load_product_registry()
    pdf_base = Path(PDF_DIR)

    # Initialize ChromaDB
    client = chromadb.PersistentClient(path=CHROMADB_PATH)

    # Delete existing collection if present
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    all_chunks = []
    total_chunks = 0

    for product in products:
        pdf_path = pdf_base / product["directory"] / product["filename"]
        if not pdf_path.exists():
            print(f"WARNING: PDF not found: {pdf_path}")
            continue

        print(f"\nProcessing: {product['full_name']} ({pdf_path.name})")

        # Parse PDF
        blocks = parse_pdf(pdf_path)
        print(f"  Extracted {len(blocks)} blocks")

        # Chunk (with company metadata)
        chunks = chunk_blocks(
            blocks,
            product["full_name"],
            product["short_code"],
            company=product.get("company", ""),
            company_display=product.get("company_display", ""),
        )
        print(f"  Created {len(chunks)} chunks")

        # Add product-level metadata to each chunk
        for chunk in chunks:
            chunk["uin"] = product.get("uin", "")
            chunk["product_type"] = product["type"]
            chunk["product_category"] = product["category"]
            chunk["source_filename"] = product["filename"]

        all_chunks.extend(chunks)
        total_chunks += len(chunks)

    print(f"\nTotal chunks across all products: {total_chunks}")
    print("Generating embeddings...")

    # Embed all chunks
    texts = [c["text"] for c in all_chunks]
    embeddings = embed_texts(texts)

    print("Storing in ChromaDB...")

    # Store in ChromaDB in batches
    batch_size = 100
    for i in range(0, len(all_chunks), batch_size):
        batch = all_chunks[i : i + batch_size]
        batch_embeddings = embeddings[i : i + batch_size]

        ids = [f"chunk_{i + j}" for j in range(len(batch))]
        documents = [c["text"] for c in batch]
        metadatas = [
            {
                "product_name": c["product_name"],
                "product_code": c["product_code"],
                "company": c.get("company", ""),
                "company_display": c.get("company_display", ""),
                "uin": c["uin"],
                "product_type": c["product_type"],
                "product_category": c["product_category"],
                "section": c["section"],
                "content_type": c["content_type"],
                "page_number": c["page_number"],
                "source_filename": c["source_filename"],
            }
            for c in batch
        ]

        collection.add(
            ids=ids,
            documents=documents,
            embeddings=batch_embeddings,
            metadatas=metadatas,
        )

    print(f"Ingestion complete. {collection.count()} chunks stored in ChromaDB.")
    return collection.count()
