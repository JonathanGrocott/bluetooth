#!/usr/bin/env python3
"""
Quick POC Test - Process one small PDF and test ChromaDB

This validates the complete pipeline works before processing all PDFs.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.processors import PDFProcessor
from src.utils import SpecVectorStore
import json


def main():
    print("=" * 60)
    print("Bluetooth RAG - Quick POC Test")
    print("=" * 60)
    
    # Step 1: Find smallest PDF
    pdf_dir = Path("data/pdfs")
    pdfs = list(pdf_dir.glob("*.pdf"))
    
    if not pdfs:
        print("❌ No PDFs found. Run: python scripts/download_specs.py --limit 5")
        return
    
    # Sort by size and pick smallest
    pdfs.sort(key=lambda p: p.stat().st_size)
    test_pdf = pdfs[0]
    
    print(f"\n1️⃣  Processing test PDF")
    print(f"   File: {test_pdf.name}")
    print(f"   Size: {test_pdf.stat().st_size / 1024:.1f} KB\n")
    
    # Step 2: Process PDF
    processor = PDFProcessor(chunk_size=1000, chunk_overlap=200)
    
    spec_meta = {
        'name': test_pdf.stem.replace('_', ' '),
        'version': '1.0',
        'type': 'Specification',
        'status': 'Adopted'
    }
    
    result = processor.process_pdf(test_pdf, spec_meta)
    
    if not result:
        print("❌ Processing failed")
        return
    
    print(f"\n   ✓ Extracted {result['stats']['total_pages']} pages")
    print(f"   ✓ Created {result['stats']['total_chunks']} chunks")
    print(f"   ✓ Total characters: {result['stats']['total_characters']:,}")
    
    # Step 3: Save chunks
    output_dir = Path("data/processed")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / f"{test_pdf.stem}_chunks.json"
    with open(output_file, 'w') as f:
        json.dump(result, f, indent=2)
    
    print(f"\n   💾 Saved: {output_file}")
    
    # Step 4: Load into ChromaDB
    print(f"\n2️⃣  Testing ChromaDB")
    
    vector_store = SpecVectorStore(persist_directory="data/chroma")
    
    # Reset if needed
    # vector_store.reset()
    
    chunks_added = vector_store.add_chunks(result['chunks'], show_progress=True)
    print(f"\n   ✓ Added {chunks_added} chunks to ChromaDB")
    
    # Step 5: Test query
    print(f"\n3️⃣  Testing semantic search")
    
    test_queries = [
        "What are the test requirements?",
        "How does initialization work?",
        "What are the conformance requirements?"
    ]
    
    for query in test_queries:
        print(f"\n   Q: {query}")
        results = vector_store.query(query, n_results=2)
        
        if results['documents']:
            for i, (doc, meta, dist) in enumerate(zip(
                results['documents'],
                results['metadatas'],
                results['distances']
            ), 1):
                print(f"   {i}. [{meta.get('spec_name', 'Unknown')} p{meta.get('page_number', '?')}] "
                      f"(distance: {dist:.3f})")
                print(f"      {doc[:150]}...")
    
    # Stats
    stats = vector_store.get_stats()
    print(f"\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"Total chunks in DB: {stats['total_chunks']}")
    print(f"Collection: {stats['collection_name']}")
    print(f"Location: {stats['persist_directory']}")
    print(f"\n✅ POC Test Complete!")
    print("\nNext steps:")
    print("  1. Download more PDFs: python scripts/download_specs.py --limit 20")
    print("  2. Process all PDFs: python scripts/process_pdfs.py")
    print("  3. Load all into ChromaDB: python scripts/load_vectorstore.py")


if __name__ == "__main__":
    main()
