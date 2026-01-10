"""
Bluetooth Specification Downloader

Downloads PDF specifications from bluetooth.com using Playwright
to handle dynamic content and authentication.
"""

import asyncio
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from playwright.async_api import async_playwright, Browser


class SpecificationDownloader:
    """Downloads Bluetooth specification PDFs with rate limiting"""
    
    def __init__(self, cache_dir: str = "data/cache", pdf_dir: str = "data/pdfs"):
        """
        Initialize the downloader
        
        Args:
            cache_dir: Directory containing spec metadata
            pdf_dir: Directory to save downloaded PDFs
        """
        self.cache_dir = Path(cache_dir)
        self.pdf_dir = Path(pdf_dir)
        self.pdf_dir.mkdir(parents=True, exist_ok=True)
        self.download_log = self.pdf_dir / "download_log.json"
        self.rate_limit_seconds = 3
        
    def _spec_name_to_url(self, spec_name: str) -> str:
        """
        Convert specification name to detail page URL
        
        Args:
            spec_name: Name of specification (e.g., "Core Specification v6.2")
            
        Returns:
            URL to specification detail page
        """
        url_slug = spec_name.lower()
        url_slug = url_slug.replace(' v', '-').replace('.', '-')
        url_slug = url_slug.replace(' ', '-').replace('/', '-')
        return f"https://www.bluetooth.com/specifications/specs/{url_slug}/"
    
    async def _download_single_spec(self, spec: Dict, browser: Browser) -> Optional[Dict]:
        """
        Download PDF for a single specification
        
        Args:
            spec: Specification metadata dict with 'name' key
            browser: Playwright browser instance
            
        Returns:
            Download metadata dict or None if failed
        """
        spec_name = spec['name']
        print(f"   🔍 {spec_name}")
        
        # Create safe filename
        safe_name = spec_name.replace(' ', '_').replace('/', '_').replace('.', '-')
        filepath = self.pdf_dir / f"{safe_name}.pdf"
        
        # Get detail page URL
        detail_url = self._spec_name_to_url(spec_name)
        print(f"      Page: {detail_url}")
        
        page = await browser.new_page()
        
        try:
            # Navigate to spec detail page
            await page.goto(detail_url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(2000)
            
            # Find the main PDF download link
            pdf_url = await self._find_pdf_url(page)
            
            if not pdf_url:
                print(f"      ⚠️  No PDF link found")
                return None
            
            print(f"      URL: {pdf_url[:60]}...")
            
            # Download using Playwright's download handler
            async with page.expect_download() as download_info:
                await page.click(f'a[href="{pdf_url}"]')
            
            download = await download_info.value
            await download.save_as(filepath)
            
            file_size = filepath.stat().st_size / 1024  # KB
            print(f"      ✓ Saved: {filepath.name} ({file_size:.1f} KB)")
            
            return {
                "filepath": str(filepath),
                "downloaded_at": datetime.now().isoformat(),
                "source_url": pdf_url,
                "detail_page": detail_url,
                "size_kb": file_size
            }
            
        except Exception as e:
            print(f"      ✗ Error: {str(e)[:80]}")
            return None
        finally:
            await page.close()
    
    async def _find_pdf_url(self, page) -> Optional[str]:
        """Find the main PDF download URL on a spec detail page"""
        pdf_links = await page.query_selector_all('a[href*="download"]')
        
        # Look for main PDF (just "PDF" text)
        for link in pdf_links:
            href = await link.get_attribute('href')
            text = await link.inner_text()
            
            if href and 'pdf' in href.lower() and text.strip().upper() == 'PDF':
                return href
        
        # Fallback to first PDF link
        for link in pdf_links:
            href = await link.get_attribute('href')
            if href and 'pdf' in href.lower():
                return href
        
        return None
    
    def _load_download_log(self) -> Dict:
        """Load existing download log"""
        if self.download_log.exists():
            with open(self.download_log) as f:
                return json.load(f)
        return {}
    
    def _save_download_log(self, log: Dict) -> None:
        """Save download log"""
        with open(self.download_log, 'w') as f:
            json.dump(log, f, indent=2)
    
    async def download_specs(self, limit: Optional[int] = None) -> Dict:
        """
        Download specification PDFs
        
        Args:
            limit: Maximum number of specs to download (None = all)
            
        Returns:
            Dictionary with download statistics
        """
        # Load priority specs
        specs_file = self.cache_dir / "priority_specs.json"
        with open(specs_file) as f:
            data = json.load(f)
            specs = data['specs']
        
        # Load existing downloads
        downloaded = self._load_download_log()
        
        download_count = limit if limit else len(specs)
        print(f"📥 Downloading {download_count} specification PDFs...")
        print(f"⚠️  Rate limiting: {self.rate_limit_seconds}s between requests\n")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            
            success_count = 0
            skipped_count = 0
            
            for i, spec in enumerate(specs[:limit]):
                spec_name = spec['name']
                
                # Skip if already downloaded
                if spec_name in downloaded:
                    print(f"   ✓ {spec_name} - Already downloaded\n")
                    skipped_count += 1
                    continue
                
                print(f"{i+1}.")
                result = await self._download_single_spec(spec, browser)
                
                if result:
                    downloaded[spec_name] = result
                    success_count += 1
                
                # Rate limiting
                if i < min(limit if limit else len(specs), len(specs)) - 1:
                    print(f"      Waiting {self.rate_limit_seconds}s...\n")
                    await asyncio.sleep(self.rate_limit_seconds)
            
            await browser.close()
        
        # Save download log
        self._save_download_log(downloaded)
        
        print(f"✓ Complete!")
        print(f"  New downloads: {success_count}")
        print(f"  Skipped (already downloaded): {skipped_count}")
        print(f"  Total in library: {len(downloaded)}")
        
        return {
            "success": success_count,
            "skipped": skipped_count,
            "total": len(downloaded)
        }
