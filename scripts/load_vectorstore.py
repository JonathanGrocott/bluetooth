#!/usr/bin/env python3
"""
Load processed chunks into ChromaDB

Usage:
    python scripts/load_vectorstore.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils import SpecVectorStore
import json
from tqdm import tqdm


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Load processed chunks into ChromaDB')
    parser.add_argument('--input-dir', default='data/processed_html_enhanced',
                       help='Directory containing processed chunk files (default: data/processed_html_enhanced)')
    args = parser.parse_args()
    
    print("=" * 60)
    print("Loading Chunks into ChromaDB")
    print("=" * 60)
    
    # Initialize vector store
    print("\n1️⃣  Initializing ChromaDB...")
    vector_store = SpecVectorStore(persist_directory="data/chroma")
    
    # Check existing data
    stats = vector_store.get_stats()
    if stats['total_chunks'] > 0:
        print(f"\n   ⚠️  Database already contains {stats['total_chunks']} chunks")
        response = input("   Reset and reload? (y/n): ")
        if response.lower() == 'y':
            vector_store.reset()
            print("   ✓ Database reset")
        else:
            print("   Skipping load")
            return
    
    # Load all processed files
    print("\n2️⃣  Loading processed chunks...")
    
    processed_dir = Path(args.input_dir)
    print(f"   Using chunks from: {processed_dir}")
    
    chunk_files = list(processed_dir.glob("*_chunks.json"))
    
    if not chunk_files:
        print("   ❌ No chunk files found in data/processed/")
        return
    
    print(f"   Found {len(chunk_files)} files\n")
    
    total_chunks = 0
    
    for chunk_file in tqdm(chunk_files, desc="   Processing files"):
        with open(chunk_file) as f:
            data = json.load(f)
        
        chunks = data.get('chunks', [])
        if chunks:
            num_added = vector_store.add_chunks(chunks, show_progress=False)
            total_chunks += num_added
    
    print(f"\n   ✓ Loaded {total_chunks:,} chunks into ChromaDB")
    
    # Show final stats
    print("\n3️⃣  Vector Store Statistics")
    stats = vector_store.get_stats()
    print(f"   Total chunks: {stats['total_chunks']:,}")
    print(f"   Collection: {stats['collection_name']}")
    print(f"   Location: {stats['persist_directory']}")
    
    # Test query
    print("\n4️⃣  Testing query...")
    test_query = "How does device pairing work?"
    results = vector_store.query(test_query, n_results=3)
    
    print(f"\n   Query: '{test_query}'\n")
    for i, (doc, meta, dist) in enumerate(zip(
        results['documents'],
        results['metadatas'],
        results['distances']
    ), 1):
        print(f"   {i}. {meta.get('spec_name')} (page {meta.get('page_number')})")
        print(f"      Distance: {dist:.3f}")
        print(f"      {doc[:150]}...\n")
    
    print("=" * 60)
    print("✅ ChromaDB Ready!")
    print("=" * 60)


if __name__ == "__main__":
    main()
