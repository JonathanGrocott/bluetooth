#!/usr/bin/env python3
"""
Discover HTML URLs for Bluetooth specifications by visiting each spec page.

This script scrapes the Bluetooth SIG specifications page to extract all adopted
specifications, then visits each spec's page to find the HTML download link.
"""

import asyncio
import json
import re
from pathlib import Path
from typing import Dict, List, Optional
from playwright.async_api import async_playwright


SPECS_PAGE_URL = "https://www.bluetooth.com/specifications/specs/"


async def scrape_specifications_table() -> List[Dict[str, str]]:
    """
    Scrape the Bluetooth specifications page and extract all specifications.
    """
    print("🔍 Scraping Bluetooth specifications page...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        try:
            # Navigate to the specifications page
            await page.goto(SPECS_PAGE_URL, wait_until='networkidle', timeout=60000)
            
            # Scroll to load all content
            previous_height = 0
            current_height = await page.evaluate('document.body.scrollHeight')
            
            while previous_height != current_height:
                previous_height = current_height
                await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                await asyncio.sleep(0.5)
                current_height = await page.evaluate('document.body.scrollHeight')
            
            # Extract table data
            specs = await page.evaluate('''() => {
                const table = document.querySelector('table');
                if (!table) return [];
                
                const rows = Array.from(table.querySelectorAll('tbody tr'));
                return rows.map(row => {
                    const cells = row.querySelectorAll('td');
                    return {
                        spec_name: cells[1]?.textContent?.trim() || '',
                        version: cells[2]?.textContent?.trim() || '',
                        type: cells[3]?.textContent?.trim() || '',
                        status: cells[4]?.textContent?.trim() || '',
                        spec_url: cells[1]?.querySelector('a')?.href || ''
                    };
                }).filter(row => 
                    row.spec_name && 
                    row.status === 'Adopted' && 
                    row.type === 'Specification'
                );
            }''')
            
            print(f"✅ Found {len(specs)} adopted specifications")
            return specs
            
        finally:
            await browser.close()


async def extract_html_url_from_spec_page(page, spec_url: str, spec_name: str, version: str) -> Optional[str]:
    """
    Visit a specification page and extract the HTML download link.
    """
    try:
        await page.goto(spec_url, wait_until='networkidle', timeout=30000)
        
        # Look for HTML download link in the documents table
        html_url = await page.evaluate('''() => {
            // Find all links that contain "(HTML)" or "HTML" text
            const links = Array.from(document.querySelectorAll('a'));
            
            // First try to find a link with "(HTML)" in the text
            let htmlLink = links.find(link => 
                link.textContent.includes('(HTML)')
            );
            
            // If not found, try to find any link with "HTML" that's not a PDF
            if (!htmlLink) {
                htmlLink = links.find(link => {
                    const text = link.textContent.toLowerCase();
                    const href = link.href.toLowerCase();
                    return text.includes('html') && 
                           !href.includes('.pdf') &&
                           (href.includes('/html/') || href.includes('index-en.html'));
                });
            }
            
            return htmlLink ? htmlLink.href : null;
        }''')
        
        return html_url
        
    except Exception as e:
        print(f"    ⚠️  Error accessing page: {str(e)[:50]}")
        return None


async def discover_html_urls(
    output_file: str = "data/cache/html_urls.json",
    delay: float = 1.0,
    limit: Optional[int] = None
) -> Dict[str, Dict[str, str]]:
    """
    Discover HTML URLs for Bluetooth specifications by visiting each spec page.
    
    Args:
        output_file: Path to save the discovered URLs
        delay: Delay between page visits (seconds)
        limit: Optional limit on number of specs to process (for testing)
    
    Returns:
        Dictionary mapping spec names to their HTML URLs and metadata
    """
    # Scrape specifications from the website
    specs = await scrape_specifications_table()
    
    if not specs:
        print("❌ No specifications found")
        return {}
    
    # Group by spec name to get latest versions
    specs_by_name: Dict[str, List[Dict]] = {}
    for spec in specs:
        name = spec.get('spec_name', '').strip()
        if name:
            if name not in specs_by_name:
                specs_by_name[name] = []
            specs_by_name[name].append(spec)
    
    # Sort each group by version to get latest first
    for name in specs_by_name:
        specs_by_name[name].sort(key=lambda x: x.get('version', ''), reverse=True)
    
    # Process specifications
    total_specs = len(specs_by_name)
    if limit:
        total_specs = min(total_specs, limit)
    
    print(f"📋 Processing {total_specs} unique specifications...")
    print(f"⏱️  Estimated time: ~{total_specs * delay / 60:.1f} minutes\n")
    
    html_urls = {}
    processed = 0
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        try:
            for spec_name, versions in list(specs_by_name.items())[:limit]:
                processed += 1
                
                # Try latest version first
                spec = versions[0]
                version = spec.get('version', '')
                spec_url = spec.get('spec_url', '')
                
                if not spec_url:
                    print(f"  [{processed}/{total_specs}] ⚠️  {spec_name} - No spec URL")
                    continue
                
                print(f"  [{processed}/{total_specs}] Checking {spec_name} v{version}...")
                
                # Extract HTML URL from spec page
                html_url = await extract_html_url_from_spec_page(page, spec_url, spec_name, version)
                
                if html_url:
                    html_urls[spec_name] = {
                        'version': version,
                        'html_url': html_url,
                        'spec_page_url': spec_url
                    }
                    print(f"    ✅ Found HTML URL")
                else:
                    print(f"    ❌ No HTML link found")
                
                # Rate limiting
                await asyncio.sleep(delay)
                
        finally:
            await browser.close()
    
    # Save results
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        json.dump(html_urls, f, indent=2)
    
    print(f"\n📊 Results:")
    print(f"  Total unique specifications: {len(specs_by_name)}")
    print(f"  Processed: {processed}")
    print(f"  HTML URLs found: {len(html_urls)}")
    print(f"  Success rate: {len(html_urls)/processed*100:.1f}%")
    print(f"  Saved to: {output_path}")
    
    return html_urls


async def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Discover HTML URLs for Bluetooth specifications'
    )
    parser.add_argument(
        '--output',
        default='data/cache/html_urls.json',
        help='Output JSON file path (default: data/cache/html_urls.json)'
    )
    parser.add_argument(
        '--delay',
        type=float,
        default=1.0,
        help='Delay between page visits in seconds (default: 1.0)'
    )
    parser.add_argument(
        '--limit',
        type=int,
        help='Limit number of specs to process (for testing)'
    )
    
    args = parser.parse_args()
    
    await discover_html_urls(
        output_file=args.output,
        delay=args.delay,
        limit=args.limit
    )


if __name__ == '__main__':
    asyncio.run(main())
