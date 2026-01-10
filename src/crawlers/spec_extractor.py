"""
Bluetooth Specification Extractor

Extracts specification metadata from bluetooth.com with filtering options.
"""

import asyncio
import json
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
from playwright.async_api import async_playwright
from packaging import version


class SpecificationExtractor:
    """Extract and filter Bluetooth specification metadata"""
    
    def __init__(self, cache_dir: str = "data/cache"):
        """
        Initialize the extractor
        
        Args:
            cache_dir: Directory to save spec metadata
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.specs_url = "https://www.bluetooth.com/specifications/specs/"
    
    async def extract_all_specs(self) -> List[Dict]:
        """
        Extract all specifications from the website
        
        Returns:
            List of spec metadata dicts
        """
        print(f"🔍 Extracting specs from {self.specs_url}")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            try:
                await page.goto(self.specs_url, wait_until="networkidle", timeout=30000)
                await page.wait_for_timeout(2000)
                
                # Find all table rows
                rows = await page.query_selector_all('tr, [role="row"]')
                
                specs = []
                for row in rows:
                    cells = await row.query_selector_all('td, [role="cell"]')
                    
                    if len(cells) >= 4:
                        try:
                            # Extract data from cells
                            spec_type = (await cells[0].inner_text()).strip()
                            name = (await cells[1].inner_text()).strip()
                            version = (await cells[2].inner_text()).strip()
                            status = (await cells[3].inner_text()).strip()
                            
                            # Get deprecation date if exists
                            deprecation_date = None
                            if len(cells) >= 6:
                                dep_text = (await cells[5].inner_text()).strip()
                                if dep_text and dep_text != '-':
                                    deprecation_date = dep_text
                            
                            if name and version:
                                specs.append({
                                    'name': name,
                                    'version': version,
                                    'type': spec_type,
                                    'status': status,
                                    'discovered_at': datetime.now().isoformat(),
                                    'deprecation_date': deprecation_date
                                })
                        except Exception as e:
                            # Skip malformed rows
                            continue
                
                await browser.close()
                
                print(f"   ✓ Extracted {len(specs)} specifications")
                return specs
                
            except Exception as e:
                await browser.close()
                raise Exception(f"Failed to extract specs: {str(e)}")
    
    def _parse_version(self, version_str: str) -> Optional[version.Version]:
        """
        Parse version string into comparable Version object
        
        Args:
            version_str: Version string (e.g., "1.6.3", "v6.2")
            
        Returns:
            Version object or None if unparseable
        """
        # Clean version string
        clean_ver = version_str.lower().strip()
        clean_ver = clean_ver.replace('v', '')
        clean_ver = re.sub(r'[^0-9.]', '', clean_ver)
        
        if not clean_ver or clean_ver == '.':
            return None
        
        try:
            return version.parse(clean_ver)
        except:
            return None
    
    def filter_latest_versions(self, specs: List[Dict]) -> List[Dict]:
        """
        Filter to keep only the latest version of each spec
        
        Args:
            specs: List of spec dicts
            
        Returns:
            Filtered list with only latest versions
        """
        print(f"🔍 Filtering for latest versions...")
        
        # Group by spec name
        grouped = {}
        for spec in specs:
            name = spec['name']
            if name not in grouped:
                grouped[name] = []
            grouped[name].append(spec)
        
        # For each group, keep only the latest version
        latest_specs = []
        for name, spec_versions in grouped.items():
            if len(spec_versions) == 1:
                latest_specs.append(spec_versions[0])
            else:
                # Try to parse versions
                parsed = []
                for spec in spec_versions:
                    ver = self._parse_version(spec['version'])
                    if ver:
                        parsed.append((ver, spec))
                
                if parsed:
                    # Sort by version and take latest
                    parsed.sort(key=lambda x: x[0], reverse=True)
                    latest = parsed[0][1]
                    latest_specs.append(latest)
                    
                    # Report what was filtered
                    filtered_versions = [s['version'] for _, s in parsed[1:]]
                    print(f"   {name}: kept v{latest['version']}, filtered {filtered_versions}")
                else:
                    # Can't parse versions, keep first one
                    latest_specs.append(spec_versions[0])
        
        print(f"   ✓ Reduced from {len(specs)} to {len(latest_specs)} specs")
        return latest_specs
    
    def filter_by_status(
        self,
        specs: List[Dict],
        exclude_statuses: Optional[List[str]] = None
    ) -> List[Dict]:
        """
        Filter specs by status
        
        Args:
            specs: List of spec dicts
            exclude_statuses: List of statuses to exclude (e.g., ["Withdrawn", "Deprecated"])
            
        Returns:
            Filtered list
        """
        if not exclude_statuses:
            return specs
        
        print(f"🔍 Filtering by status (excluding: {', '.join(exclude_statuses)})...")
        
        filtered = []
        excluded_count = {}
        
        for spec in specs:
            status = spec.get('status', '').strip()
            
            # Check if status should be excluded
            if any(ex.lower() in status.lower() for ex in exclude_statuses):
                excluded_count[status] = excluded_count.get(status, 0) + 1
                continue
            
            # Check deprecation date
            if spec.get('deprecation_date'):
                excluded_count['Deprecated (has date)'] = excluded_count.get('Deprecated (has date)', 0) + 1
                continue
            
            filtered.append(spec)
        
        for status, count in excluded_count.items():
            print(f"   Excluded {count} {status} specs")
        
        print(f"   ✓ {len(filtered)} specs remaining")
        return filtered
    
    def save_specs(self, specs: List[Dict], filename: str = "all_specs.json") -> Path:
        """
        Save specs to JSON file
        
        Args:
            specs: List of spec dicts
            filename: Output filename
            
        Returns:
            Path to saved file
        """
        output_file = self.cache_dir / filename
        
        data = {
            'specs': specs,
            'count': len(specs),
            'extracted_at': datetime.now().isoformat()
        }
        
        with open(output_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"💾 Saved to {output_file}")
        return output_file
    
    async def extract_and_filter(
        self,
        latest_only: bool = True,
        exclude_statuses: Optional[List[str]] = None,
        output_file: str = "filtered_specs.json"
    ) -> Dict:
        """
        Complete extraction and filtering pipeline
        
        Args:
            latest_only: Keep only latest version of each spec
            exclude_statuses: List of statuses to exclude
            output_file: Output filename
            
        Returns:
            Statistics dict
        """
        # Extract all specs
        all_specs = await self.extract_all_specs()
        
        # Apply filters
        filtered_specs = all_specs
        
        if latest_only:
            filtered_specs = self.filter_latest_versions(filtered_specs)
        
        if exclude_statuses:
            filtered_specs = self.filter_by_status(filtered_specs, exclude_statuses)
        
        # Save results
        self.save_specs(filtered_specs, output_file)
        
        # Return stats
        return {
            'total_extracted': len(all_specs),
            'total_filtered': len(filtered_specs),
            'latest_only': latest_only,
            'excluded_statuses': exclude_statuses or []
        }
