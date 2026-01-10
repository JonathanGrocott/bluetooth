#!/usr/bin/env python3
"""
Extract Bluetooth specification metadata from bluetooth.com

Usage:
    python scripts/extract_specs.py
    python scripts/extract_specs.py --all-versions
    python scripts/extract_specs.py --include-withdrawn
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.crawlers import SpecificationExtractor


async def main():
    """Extract specification metadata"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Extract Bluetooth specifications from bluetooth.com'
    )
    parser.add_argument(
        '--all-versions',
        action='store_true',
        help='Keep all versions (default: latest only)'
    )
    parser.add_argument(
        '--include-withdrawn',
        action='store_true',
        help='Include withdrawn specs (default: exclude)'
    )
    parser.add_argument(
        '--include-deprecated',
        action='store_true',
        help='Include deprecated specs (default: exclude)'
    )
    parser.add_argument(
        '--include-draft',
        action='store_false',
        dest='exclude_draft',
        help='Include draft specs (default: exclude)'
    )
    parser.add_argument(
        '--cache-dir',
        default='data/cache',
        help='Cache directory (default: data/cache)'
    )
    parser.add_argument(
        '--output',
        default='priority_specs.json',
        help='Output filename (default: priority_specs.json)'
    )
    
    args = parser.parse_args()
    
    # Build exclusion list
    exclude_statuses = []
    
    if not args.include_withdrawn:
        exclude_statuses.append('Withdrawn')
    
    if not args.include_deprecated:
        exclude_statuses.append('Deprecated')
    
    if args.exclude_draft:
        exclude_statuses.append('Draft')
    
    # Extract and filter
    extractor = SpecificationExtractor(cache_dir=args.cache_dir)
    
    print("=" * 60)
    print("Bluetooth Specification Extractor")
    print("=" * 60)
    print(f"Latest versions only: {not args.all_versions}")
    print(f"Excluding: {', '.join(exclude_statuses) if exclude_statuses else 'None'}")
    print()
    
    stats = await extractor.extract_and_filter(
        latest_only=not args.all_versions,
        exclude_statuses=exclude_statuses if exclude_statuses else None,
        output_file=args.output
    )
    
    print()
    print("=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"Total extracted: {stats['total_extracted']}")
    print(f"After filtering: {stats['total_filtered']}")
    print(f"Reduction: {stats['total_extracted'] - stats['total_filtered']} specs")
    print()
    
    return stats


if __name__ == "__main__":
    asyncio.run(main())
