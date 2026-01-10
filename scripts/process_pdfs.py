#!/usr/bin/env python3
"""
Process downloaded PDFs into chunks

Usage:
    python scripts/process_pdfs.py
"""

import sys
import json
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.processors import PDFProcessor


def main():
    """Process PDFs into chunks"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Process PDF specifications')
    parser.add_argument('--pdf-dir', default='data/pdfs',
                       help='Directory containing PDFs (default: data/pdfs)')
    parser.add_argument('--cache-dir', default='data/cache',
                       help='Cache directory with metadata (default: data/cache)')
    parser.add_argument('--output-dir', default='data/processed',
                       help='Output directory (default: data/processed)')
    parser.add_argument('--chunk-size', type=int, default=1000,
                       help='Chunk size in characters (default: 1000)')
    parser.add_argument('--chunk-overlap', type=int, default=200,
                       help='Chunk overlap in characters (default: 200)')
    
    args = parser.parse_args()
    
    # Load spec metadata
    specs_file = Path(args.cache_dir) / "priority_specs.json"
    with open(specs_file) as f:
        data = json.load(f)
        specs_metadata = data['specs']
    
    # Process PDFs
    processor = PDFProcessor(
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap
    )
    
    summary = processor.process_all_pdfs(
        pdf_dir=Path(args.pdf_dir),
        specs_metadata=specs_metadata,
        output_dir=Path(args.output_dir)
    )
    
    return summary


if __name__ == "__main__":
    main()
