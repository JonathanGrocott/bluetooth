"""
HTML Specification Downloader

Downloads HTML versions of Bluetooth specifications with respectful rate limiting.
"""

import asyncio
import json
import aiohttp
import ssl
import certifi
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from bs4 import BeautifulSoup
import time


class HTMLSpecDownloader:
    """Download HTML specifications with rate limiting"""
    
    def __init__(
        self,
        cache_dir: str = "data/cache",
        html_dir: str = "data/html",
        delay_seconds: float = 2.5
    ):
        """
        Initialize downloader
        
        Args:
            cache_dir: Directory with spec metadata and discovered HTML URLs
            html_dir: Directory to save HTML files
            delay_seconds: Delay between requests (default: 2.5 seconds)
        """
        self.cache_dir = Path(cache_dir)
        self.html_dir = Path(html_dir)
        self.html_dir.mkdir(parents=True, exist_ok=True)
        self.delay_seconds = delay_seconds
        
        # Load discovered HTML URLs
        self.html_urls = self.load_html_urls()
        
        # Track download progress
        self.log_file = self.html_dir / "download_log.json"
        self.load_progress()
    
    def load_html_urls(self) -> Dict:
        """Load discovered HTML URLs from cache"""
        urls_file = self.cache_dir / 'html_urls.json'
        if urls_file.exists():
            with open(urls_file) as f:
                return json.load(f)
        else:
            print("⚠️  No html_urls.json found. Run scripts/discover_html_urls.py first.")
            return {}
    
    def load_progress(self):
        """Load download progress from log file"""
        if self.log_file.exists():
            with open(self.log_file) as f:
                self.progress = json.load(f)
        else:
            self.progress = {
                'downloaded': [],
                'failed': [],
                'skipped': [],
                'last_updated': None
            }
    
    def save_progress(self):
        """Save download progress to log file"""
        self.progress['last_updated'] = datetime.now().isoformat()
        with open(self.log_file, 'w') as f:
            json.dump(self.progress, f, indent=2)
    
    def get_html_url(self, spec: Dict) -> Optional[str]:
        """
        Get HTML URL for a specification from discovered URLs
        
        Args:
            spec: Specification metadata dict with 'name' key
            
        Returns:
            HTML URL or None if not found
        """
        name = spec.get('name', '')
        
        # Look up in discovered URLs
        if name in self.html_urls:
            return self.html_urls[name].get('html_url')
        
        return None
    
    async def check_url_exists(self, session: aiohttp.ClientSession, url: str) -> bool:
        """
        Check if URL exists with HEAD request
        
        Args:
            session: aiohttp session
            url: URL to check
            
        Returns:
            True if URL exists
        """
        try:
            # Use browser-like headers
            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            }
            async with session.head(url, timeout=10, headers=headers) as response:
                return response.status == 200
        except:
            return False
    
    async def download_html(
        self,
        session: aiohttp.ClientSession,
        spec: Dict,
        url: str
    ) -> bool:
        """
        Download HTML specification
        
        Args:
            session: aiohttp session
            spec: Specification metadata
            url: HTML URL to download
            
        Returns:
            True if successful
        """
        spec_name = spec['name'].replace('/', '_').replace(' ', '_')
        output_file = self.html_dir / f"{spec_name}_v{spec['version']}.html"
        
        # Skip if already downloaded
        if output_file.exists():
            print(f"   ⊙ {spec['name']} v{spec['version']} - already downloaded")
            self.progress['skipped'].append(spec['name'])
            return True
        
        try:
            print(f"   ↓ Downloading {spec['name']} v{spec['version']}...")
            
            # Use browser-like headers to avoid 403 errors
            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Referer': 'https://www.bluetooth.com/'
            }
            
            async with session.get(url, timeout=30, headers=headers) as response:
                if response.status == 200:
                    content = await response.text()
                    
                    # Save HTML content
                    with open(output_file, 'w', encoding='utf-8') as f:
                        f.write(content)
                    
                    # Save metadata
                    metadata = {
                        **spec,
                        'html_url': url,
                        'downloaded_at': datetime.now().isoformat(),
                        'html_file': str(output_file)
                    }
                    
                    metadata_file = output_file.with_suffix('.json')
                    with open(metadata_file, 'w') as f:
                        json.dump(metadata, f, indent=2)
                    
                    self.progress['downloaded'].append(spec['name'])
                    print(f"      ✓ Saved to {output_file.name}")
                    return True
                else:
                    print(f"      ✗ HTTP {response.status}")
                    self.progress['failed'].append({
                        'name': spec['name'],
                        'reason': f'HTTP {response.status}',
                        'url': url
                    })
                    return False
                    
        except Exception as e:
            print(f"      ✗ Error: {str(e)}")
            self.progress['failed'].append({
                'name': spec['name'],
                'reason': str(e),
                'url': url
            })
            return False
    
    async def download_specs(
        self,
        limit: Optional[int] = None,
        skip_url_check: bool = False
    ) -> Dict:
        """
        Download HTML specifications
        
        Args:
            limit: Maximum number to download (None = all)
            skip_url_check: Skip URL existence check (faster but may fail more)
            
        Returns:
            Download statistics
        """
        # Check if we have discovered URLs
        if not self.html_urls:
            raise FileNotFoundError(
                "No HTML URLs found. Run scripts/discover_html_urls.py first to discover URLs."
            )
        
        # Create spec list from discovered URLs
        specs = []
        for name, info in self.html_urls.items():
            specs.append({
                'name': name,
                'version': info['version'],
                'html_url': info['html_url'],
                'spec_page_url': info.get('spec_page_url', '')
            })
        
        if limit:
            specs = specs[:limit]
        
        print("=" * 70)
        print("HTML Specification Downloader")
        print("=" * 70)
        print(f"Specifications to process: {len(specs)}")
        print(f"Rate limit: {self.delay_seconds} seconds between requests")
        print(f"Output directory: {self.html_dir}")
        print()
        
        # Configure SSL context with certifi CA bundle
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        connector = aiohttp.TCPConnector(ssl=ssl_context)
        
        async with aiohttp.ClientSession(connector=connector) as session:
            for i, spec in enumerate(specs, 1):
                print(f"[{i}/{len(specs)}] {spec['name']} v{spec['version']}")
                
                # Try to get HTML URL
                url = self.get_html_url(spec)
                
                if not url:
                    print(f"   ⊘ Cannot determine HTML URL - skipping")
                    self.progress['failed'].append({
                        'name': spec['name'],
                        'reason': 'Cannot determine HTML URL'
                    })
                    continue
                
                # Check if URL exists (optional)
                if not skip_url_check:
                    exists = await self.check_url_exists(session, url)
                    if not exists:
                        print(f"   ⊘ HTML not available at {url}")
                        self.progress['failed'].append({
                            'name': spec['name'],
                            'reason': 'HTML URL not found',
                            'url': url
                        })
                        await asyncio.sleep(self.delay_seconds)
                        continue
                
                # Download the HTML
                await self.download_html(session, spec, url)
                
                # Save progress
                self.save_progress()
                
                # Rate limiting - be respectful!
                if i < len(specs):
                    print(f"   ⏱  Waiting {self.delay_seconds}s...")
                    await asyncio.sleep(self.delay_seconds)
                
                print()
        
        # Final summary
        print("=" * 70)
        print("Download Complete")
        print("=" * 70)
        print(f"Downloaded: {len(self.progress['downloaded'])}")
        print(f"Skipped (already exists): {len(self.progress['skipped'])}")
        print(f"Failed: {len(self.progress['failed'])}")
        print()
        
        if self.progress['failed']:
            print("Failed downloads:")
            for item in self.progress['failed']:
                if isinstance(item, dict):
                    print(f"  - {item['name']}: {item['reason']}")
                else:
                    print(f"  - {item}")
        
        return {
            'total': len(specs),
            'downloaded': len(self.progress['downloaded']),
            'skipped': len(self.progress['skipped']),
            'failed': len(self.progress['failed'])
        }
