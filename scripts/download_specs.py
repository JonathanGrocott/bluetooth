#!/usr/bin/env python3
"""
Download Bluetooth specification PDFs

Usage:
    python scripts/download_specs.py [--limit N]
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.crawlers import SpecificationDownloader


async def main():
    """Download specifications"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Download Bluetooth specs')
    parser.add_argument('--limit', type=int, default=None,
                       help='Max number of specs to download (default: all)')
    parser.add_argument('--cache-dir', default='data/cache',
                       help='Cache directory (default: data/cache)')
    parser.add_argument('--pdf-dir', default='data/pdfs',
                       help='PDF output directory (default: data/pdfs)')
    
    args = parser.parse_args()
    
    downloader = SpecificationDownloader(
        cache_dir=args.cache_dir,
        pdf_dir=args.pdf_dir
    )
    
    stats = await downloader.download_specs(limit=args.limit)
    
    return stats


if __name__ == "__main__":
    asyncio.run(main())
