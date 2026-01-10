#!/usr/bin/env python3
"""
Download HTML versions of Bluetooth specifications

Usage:
    python scripts/download_html_specs.py [--limit N]
    python scripts/download_html_specs.py --limit 5 --delay 3
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.crawlers.html_downloader import HTMLSpecDownloader


async def main():
    """Download HTML specifications"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Download HTML Bluetooth specifications'
    )
    parser.add_argument(
        '--limit',
        type=int,
        default=None,
        help='Max number of specs to download (default: all)'
    )
    parser.add_argument(
        '--delay',
        type=float,
        default=2.5,
        help='Delay between requests in seconds (default: 2.5)'
    )
    parser.add_argument(
        '--cache-dir',
        default='data/cache',
        help='Cache directory with spec metadata (default: data/cache)'
    )
    parser.add_argument(
        '--html-dir',
        default='data/html',
        help='HTML output directory (default: data/html)'
    )
    parser.add_argument(
        '--skip-url-check',
        action='store_true',
        help='Skip URL existence check (faster but may fail more)'
    )
    
    args = parser.parse_args()
    
    print("⚠️  IMPORTANT: This script will download HTML specifications from bluetooth.com")
    print(f"   Rate limiting: {args.delay} seconds between requests")
    print(f"   Limit: {args.limit if args.limit else 'all specifications'}")
    print()
    
    downloader = HTMLSpecDownloader(
        cache_dir=args.cache_dir,
        html_dir=args.html_dir,
        delay_seconds=args.delay
    )
    
    stats = await downloader.download_specs(
        limit=args.limit,
        skip_url_check=args.skip_url_check
    )
    
    return stats


if __name__ == "__main__":
    asyncio.run(main())
