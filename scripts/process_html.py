#!/usr/bin/env python3
"""
Process HTML specifications into chunks

Usage:
    python scripts/process_html.py
    python scripts/process_html.py --min-chunk 500 --max-chunk 2000
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.processors.html_processor import HTMLProcessor


def main():
    """Process HTML into chunks"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Process HTML specifications into semantic chunks'
    )
    parser.add_argument(
        '--html-dir',
        default='data/html',
        help='Directory containing HTML files (default: data/html)'
    )
    parser.add_argument(
        '--output-dir',
        default='data/processed_html',
        help='Output directory (default: data/processed_html)'
    )
    parser.add_argument(
        '--min-chunk',
        type=int,
        default=500,
        help='Minimum chunk size in characters (default: 500)'
    )
    parser.add_argument(
        '--max-chunk',
        type=int,
        default=2000,
        help='Maximum chunk size in characters (default: 2000)'
    )
    parser.add_argument(
        '--no-preserve-tables',
        action='store_true',
        help='Do not preserve tables intact'
    )
    
    args = parser.parse_args()
    
    processor = HTMLProcessor(
        min_chunk_size=args.min_chunk,
        max_chunk_size=args.max_chunk,
        preserve_tables=not args.no_preserve_tables
    )
    
    summary = processor.process_all_html(
        html_dir=Path(args.html_dir),
        output_dir=Path(args.output_dir)
    )
    
    return summary


if __name__ == "__main__":
    main()
