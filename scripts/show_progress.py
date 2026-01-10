#!/usr/bin/env python3
"""Show download and processing progress"""

from pathlib import Path
import json

# Count PDFs
pdf_dir = Path("data/pdfs")
pdfs = list(pdf_dir.glob("*.pdf"))

# Load target count
cache_file = Path("data/cache/priority_specs.json")
with open(cache_file) as f:
    data = json.load(f)
    total_specs = len(data['specs'])

# Count processed
processed_dir = Path("data/processed")
chunk_files = list(processed_dir.glob("*_chunks.json"))

# Load ChromaDB stats
try:
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from src.utils import SpecVectorStore
    vs = SpecVectorStore()
    stats = vs.get_stats()
    chroma_chunks = stats['total_chunks']
except:
    chroma_chunks = 0

print("=" * 60)
print("📊 Bluetooth RAG Progress")
print("=" * 60)
print(f"\n📥 Download:  {len(pdfs):3d} / {total_specs} PDFs")
print(f"⚙️  Process:   {len(chunk_files):3d} / {len(pdfs)} PDFs chunked")
print(f"💾 ChromaDB:  {chroma_chunks:,} chunks indexed")
print(f"\n📁 Locations:")
print(f"   PDFs:       {pdf_dir}")
print(f"   Chunks:     {processed_dir}")
print(f"   ChromaDB:   data/chroma")
print("=" * 60)
