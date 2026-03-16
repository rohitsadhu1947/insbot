#!/usr/bin/env python3
"""CLI script to run the full PDF ingestion pipeline."""

import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ingestion.ingest import run_ingestion

if __name__ == "__main__":
    print("=" * 60)
    print("Axis Max Life Insurance - PDF Ingestion Pipeline")
    print("=" * 60)
    count = run_ingestion()
    print(f"\nDone! {count} chunks ready for retrieval.")
