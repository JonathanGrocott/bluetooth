"""
HTML Specification Processor

Processes HTML specifications into semantic chunks for RAG indexing.
Preserves document structure and hierarchy.
"""

import json
import re
from pathlib import Path
from typing import List, Dict, Optional
from bs4 import BeautifulSoup, Tag, NavigableString
from datetime import datetime


class HTMLProcessor:
    """Process HTML specifications into semantic chunks"""
    
    def __init__(
        self,
        min_chunk_size: int = 500,
        max_chunk_size: int = 2000,
        preserve_tables: bool = True,
        extract_images: bool = True
    ):
        """
        Initialize processor
        
        Args:
            min_chunk_size: Minimum characters per chunk
            max_chunk_size: Maximum characters per chunk
            preserve_tables: Keep tables intact in chunks
            extract_images: Extract and include image metadata
        """
        self.min_chunk_size = min_chunk_size
        self.max_chunk_size = max_chunk_size
        self.preserve_tables = preserve_tables
        self.extract_images = extract_images
    
    def extract_text_with_context(self, element: Tag, heading_context: List[str]) -> str:
        """
        Extract text from element, preserving context
        
        Args:
            element: BeautifulSoup element
            heading_context: List of parent headings
            
        Returns:
            Formatted text with context
        """
        # Get element text
        text = element.get_text(separator=' ', strip=True)
        
        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    def get_heading_hierarchy(self, soup: BeautifulSoup) -> List[Dict]:
        """
        Extract document heading hierarchy
        
        Args:
            soup: BeautifulSoup object
            
        Returns:
            List of heading dicts with level and text
        """
        headings = []
        for tag in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
            level = int(tag.name[1])
            text = tag.get_text(strip=True)
            
            # Try to get section number if present
            section_num = None
            if tag.find(class_=re.compile('section-?number|num')):
                section_num = tag.find(class_=re.compile('section-?number|num')).get_text(strip=True)
            
            headings.append({
                'level': level,
                'text': text,
                'section_num': section_num,
                'element': tag
            })
        
        return headings
    
    def extract_images_from_section(self, section: Tag, html_url: Optional[str] = None) -> List[Dict]:
        """
        Extract image metadata from a section
        
        Args:
            section: BeautifulSoup section element
            html_url: Base URL for image resolution
            
        Returns:
            List of image metadata dicts
        """
        if not self.extract_images:
            return []
        
        images = []
        for img in section.find_all('img'):
            src = img.get('src', '')
            
            # Filter to specification-specific images (exclude logos, UI elements)
            if any(pattern in src for pattern in ['Files/Specification', '/image/', '/diagram/', '/figure/']):
                # Try to find caption
                caption = self._find_figure_caption(img)
                
                # Try to extract figure number
                figure_num = self._extract_figure_number(caption)
                
                images.append({
                    'url': src,
                    'alt': img.get('alt', ''),
                    'caption': caption,
                    'figure_number': figure_num
                })
        
        return images
    
    def _find_figure_caption(self, img: Tag) -> str:
        """Find caption for an image by checking parent elements"""
        # Check up to 5 levels up in parent hierarchy
        parent = img.parent
        for _ in range(5):
            if not parent:
                break
            
            # Look for figcaption
            figcaption = parent.find('figcaption')
            if figcaption:
                return figcaption.get_text(strip=True)
            
            # Look for caption class
            caption_elem = parent.find(class_=re.compile('caption|figure-label|title', re.I))
            if caption_elem:
                text = caption_elem.get_text(strip=True)
                # Avoid overly long captions
                if len(text) < 300:
                    return text
            
            parent = parent.parent
        
        # Check for text in figure div
        figure_parent = img.find_parent(class_=re.compile('figure', re.I))
        if figure_parent:
            # Get all text but exclude the image alt text
            text_parts = []
            for elem in figure_parent.find_all(['p', 'div', 'span']):
                text = elem.get_text(strip=True)
                if text and text != img.get('alt', '') and len(text) < 200:
                    text_parts.append(text)
            if text_parts:
                return ' '.join(text_parts[:2])  # Max 2 elements
        
        return ""
    
    def _extract_figure_number(self, caption: str) -> Optional[str]:
        """Extract figure number like 'Figure 2.1' or 'Fig. 3-4'"""
        if not caption:
            return None
        
        # Match patterns like "Figure 2.1", "Fig. 3-4", "Figure 2.1:"
        match = re.search(r'(?:Figure|Fig\.?)\s+([\d\.\-]+)', caption, re.I)
        if match:
            return match.group(1)
        
        return None
    
    def chunk_by_sections(
        self,
        soup: BeautifulSoup,
        spec_name: str,
        spec_version: str,
        html_url: Optional[str] = None
    ) -> List[Dict]:
        """
        Create chunks based on document sections
        
        Args:
            soup: BeautifulSoup object
            spec_name: Specification name
            spec_version: Specification version
            
        Returns:
            List of chunk dicts
        """
        chunks = []
        chunk_id = 0
        
        # Get all major sections
        # Try different common section markers
        sections = (
            soup.find_all('section') or
            soup.find_all('div', class_=re.compile('section|chapter')) or
            soup.find_all('div', id=re.compile('section'))
        )
        
        if not sections:
            # Fallback: chunk by headings
            return self.chunk_by_headings(soup, spec_name, spec_version)
        
        for section in sections:
            # Get section heading
            heading = section.find(['h1', 'h2', 'h3', 'h4'])
            section_title = heading.get_text(strip=True) if heading else "Untitled Section"
            
            # Get section number if present
            section_num = None
            if heading and heading.find(class_=re.compile('section-?number|num')):
                section_num = heading.find(class_=re.compile('section-?number|num')).get_text(strip=True)
            
            # Extract images from this section
            section_images = self.extract_images_from_section(section, html_url)
            
            # Extract content
            # Remove heading from content
            content_elements = []
            for elem in section.children:
                if elem == heading:
                    continue
                if isinstance(elem, Tag):
                    content_elements.append(elem)
            
            # Build chunk text
            chunk_text = ""
            
            for elem in content_elements:
                if isinstance(elem, Tag):
                    # Handle tables specially
                    if elem.name == 'table' and self.preserve_tables:
                        table_text = self.extract_table_text(elem)
                        
                        # If adding table would exceed max, save current chunk first
                        if chunk_text and len(chunk_text) + len(table_text) > self.max_chunk_size:
                            if len(chunk_text) >= self.min_chunk_size:
                                chunks.append({
                                    'chunk_id': chunk_id,
                                    'spec_name': spec_name,
                                    'spec_version': spec_version,
                                    'html_url': html_url,
                                    'section': section_title,
                                    'section_num': section_num,
                                    'content': chunk_text.strip(),
                                    'char_count': len(chunk_text),
                                    'images': section_images
                                })
                                chunk_id += 1
                                chunk_text = ""
                        
                        chunk_text += "\n\n" + table_text
                    else:
                        text = elem.get_text(separator=' ', strip=True)
                        if text:
                            chunk_text += "\n\n" + text
            
            # Clean up chunk text
            chunk_text = re.sub(r'\n{3,}', '\n\n', chunk_text).strip()
            
            # Split if too large
            if len(chunk_text) > self.max_chunk_size:
                # Split by paragraphs
                paragraphs = chunk_text.split('\n\n')
                current_chunk = ""
                
                for para in paragraphs:
                    if len(current_chunk) + len(para) > self.max_chunk_size:
                        if len(current_chunk) >= self.min_chunk_size:
                            chunks.append({
                                'chunk_id': chunk_id,
                                'spec_name': spec_name,
                                'spec_version': spec_version,
                                'html_url': html_url,
                                'section': section_title,
                                'section_num': section_num,
                                'content': current_chunk.strip(),
                                'char_count': len(current_chunk),
                                'images': section_images
                            })
                            chunk_id += 1
                        current_chunk = para
                    else:
                        current_chunk += "\n\n" + para if current_chunk else para
                
                # Add remaining
                if current_chunk and len(current_chunk) >= self.min_chunk_size:
                    chunks.append({
                        'chunk_id': chunk_id,
                        'spec_name': spec_name,
                        'spec_version': spec_version,
                        'html_url': html_url,
                        'section': section_title,
                        'section_num': section_num,
                        'content': current_chunk.strip(),
                        'char_count': len(current_chunk),
                        'images': section_images
                    })
                    chunk_id += 1
            elif chunk_text and len(chunk_text) >= self.min_chunk_size:
                chunks.append({
                    'chunk_id': chunk_id,
                    'spec_name': spec_name,
                    'spec_version': spec_version,
                    'html_url': html_url,
                    'section': section_title,
                    'section_num': section_num,
                    'content': chunk_text,
                    'char_count': len(chunk_text),
                    'images': section_images
                })
                chunk_id += 1
        
        return chunks
    
    def chunk_by_headings(
        self,
        soup: BeautifulSoup,
        spec_name: str,
        spec_version: str,
        html_url: Optional[str] = None
    ) -> List[Dict]:
        """
        Fallback: chunk by heading hierarchy
        
        Args:
            soup: BeautifulSoup object
            spec_name: Specification name
            spec_version: Specification version
            
        Returns:
            List of chunk dicts
        """
        chunks = []
        chunk_id = 0
        
        # Get main content area
        main_content = (
            soup.find('main') or
            soup.find('article') or
            soup.find('div', class_=re.compile('content|body|main')) or
            soup.find('body')
        )
        
        if not main_content:
            return []
        
        # Extract all images from main content
        all_images = self.extract_images_from_section(main_content, html_url)
        
        current_section = "Introduction"
        current_chunk = ""
        
        for elem in main_content.descendants:
            if isinstance(elem, Tag):
                # Check if it's a heading
                if elem.name in ['h1', 'h2', 'h3']:
                    # Save previous chunk
                    if current_chunk and len(current_chunk) >= self.min_chunk_size:
                        chunks.append({
                            'chunk_id': chunk_id,
                            'spec_name': spec_name,
                            'spec_version': spec_version,
                            'html_url': html_url,
                            'section': current_section,
                            'content': current_chunk.strip(),
                            'char_count': len(current_chunk),
                            'images': all_images
                        })
                        chunk_id += 1
                    
                    # Start new section
                    current_section = elem.get_text(strip=True)
                    current_chunk = ""
                
                # Add content to current chunk
                elif elem.name in ['p', 'li', 'div']:
                    text = elem.get_text(separator=' ', strip=True)
                    if text and len(text) > 20:  # Skip very short snippets
                        current_chunk += "\n\n" + text
                        
                        # Check if chunk is getting too large
                        if len(current_chunk) > self.max_chunk_size:
                            chunks.append({
                                'chunk_id': chunk_id,
                                'spec_name': spec_name,
                                'spec_version': spec_version,
                                'html_url': html_url,
                                'section': current_section,
                                'content': current_chunk.strip(),
                                'char_count': len(current_chunk),
                                'images': all_images
                            })
                            chunk_id += 1
                            current_chunk = ""
        
        # Add final chunk
        if current_chunk and len(current_chunk) >= self.min_chunk_size:
            chunks.append({
                'chunk_id': chunk_id,
                'spec_name': spec_name,
                'spec_version': spec_version,
                'html_url': html_url,
                'section': current_section,
                'content': current_chunk.strip(),
                'char_count': len(current_chunk),
                'images': all_images
            })
        
        return chunks
    
    def extract_table_text(self, table: Tag) -> str:
        """
        Extract table as formatted text
        
        Args:
            table: Table element
            
        Returns:
            Formatted table text
        """
        rows = table.find_all('tr')
        table_text = "[TABLE]\n"
        
        for row in rows:
            cells = row.find_all(['th', 'td'])
            cell_texts = [cell.get_text(strip=True) for cell in cells]
            table_text += " | ".join(cell_texts) + "\n"
        
        return table_text
    
    def process_html_file(
        self,
        html_file: Path,
        spec_name: str,
        spec_version: str,
        html_url: Optional[str] = None
    ) -> List[Dict]:
        """
        Process single HTML file into chunks
        
        Args:
            html_file: Path to HTML file
            spec_name: Specification name
            spec_version: Specification version
            html_url: URL to the HTML specification
            
        Returns:
            List of chunk dicts
        """
        with open(html_file, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Remove script and style tags
        for tag in soup(['script', 'style', 'nav', 'header', 'footer']):
            tag.decompose()
        
        # Chunk by sections
        chunks = self.chunk_by_sections(soup, spec_name, spec_version, html_url)
        
        return chunks
    
    def process_all_html(
        self,
        html_dir: Path,
        output_dir: Path
    ) -> Dict:
        """
        Process all HTML files in directory
        
        Args:
            html_dir: Directory containing HTML files
            output_dir: Directory to save chunk JSON files
            
        Returns:
            Processing summary
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        
        html_files = list(html_dir.glob("*.html"))
        
        print("=" * 70)
        print("HTML Specification Processor")
        print("=" * 70)
        print(f"HTML files found: {len(html_files)}")
        print(f"Output directory: {output_dir}")
        print(f"Chunk size: {self.min_chunk_size}-{self.max_chunk_size} characters")
        print()
        
        processed_specs = []
        
        for i, html_file in enumerate(html_files, 1):
            # Load metadata
            metadata_file = html_file.with_suffix('.json')
            if not metadata_file.exists():
                print(f"[{i}/{len(html_files)}] {html_file.name} - no metadata, skipping")
                continue
            
            with open(metadata_file) as f:
                metadata = json.load(f)
            
            spec_name = metadata['name']
            spec_version = metadata['version']
            html_url = metadata.get('html_url')
            
            print(f"[{i}/{len(html_files)}] Processing {spec_name} v{spec_version}...")
            
            try:
                chunks = self.process_html_file(html_file, spec_name, spec_version, html_url)
                
                if not chunks:
                    print(f"   ⚠ No chunks extracted")
                    continue
                
                # Save chunks
                safe_name = spec_name.replace('/', '_').replace(' ', '_')
                output_file = output_dir / f"{safe_name}_v{spec_version}_chunks.json"
                
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump({
                        'spec_name': spec_name,
                        'spec_version': spec_version,
                        'chunks': chunks,
                        'total_chunks': len(chunks),
                        'total_characters': sum(c['char_count'] for c in chunks),
                        'processed_at': datetime.now().isoformat()
                    }, f, indent=2, ensure_ascii=False)
                
                processed_specs.append({
                    'spec_name': spec_name,
                    'spec_version': spec_version,
                    'output_file': str(output_file),
                    'stats': {
                        'total_chunks': len(chunks),
                        'total_characters': sum(c['char_count'] for c in chunks)
                    }
                })
                
                print(f"   ✓ {len(chunks)} chunks created ({sum(c['char_count'] for c in chunks):,} characters)")
                
            except Exception as e:
                print(f"   ✗ Error: {str(e)}")
                continue
        
        # Save summary
        summary = {
            'processed_count': len(processed_specs),
            'processing_date': datetime.now().isoformat(),
            'specs': processed_specs
        }
        
        summary_file = output_dir / 'processing_summary.json'
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)
        
        print()
        print("=" * 70)
        print("Processing Complete")
        print("=" * 70)
        print(f"Specifications processed: {len(processed_specs)}")
        print(f"Total chunks: {sum(s['stats']['total_chunks'] for s in processed_specs)}")
        print(f"Summary saved to: {summary_file}")
        
        return summary
