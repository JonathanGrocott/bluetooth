#!/usr/bin/env python3
"""Debug version of PDF processing to find where it hangs"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.processors import PDFProcessor
import json

def main():
    print("=" * 60)
    print("Debug PDF Processing")
    print("=" * 60)
    
    # Load metadata
    print("\n1. Loading metadata...")
    cache_file = Path("data/cache/priority_specs.json")
    with open(cache_file) as f:
        data = json.load(f)
        specs = data['specs']
    print(f"   ✓ Loaded {len(specs)} specs")
    
    # Find PDFs
    print("\n2. Finding PDFs...")
    pdf_dir = Path("data/pdfs")
    pdfs = list(pdf_dir.glob("*.pdf"))
    print(f"   ✓ Found {len(pdfs)} PDFs")
    
    # Create processor
    print("\n3. Creating processor...")
    processor = PDFProcessor(chunk_size=1000, chunk_overlap=200)
    print("   ✓ Processor created")
    
    # Process first PDF only
    print("\n4. Processing first PDF...")
    pdf = pdfs[0]
    print(f"   File: {pdf.name}")
    print(f"   Size: {pdf.stat().st_size / 1024:.1f} KB")
    
    spec_meta = {
        'name': pdf.stem.replace('_', ' '),
        'version': '1.0',
        'type': 'Test',
        'status': 'Test'
    }
    
    print("\n   Starting extraction...")
    result = processor.process_pdf(pdf, spec_meta)
    
    if result:
        print(f"\n   ✓ SUCCESS!")
        print(f"     Pages: {result['stats']['total_pages']}")
        print(f"     Chunks: {result['stats']['total_chunks']}")
        print(f"     Characters: {result['stats']['total_characters']:,}")
    else:
        print("\n   ✗ FAILED")

if __name__ == "__main__":
    main()
