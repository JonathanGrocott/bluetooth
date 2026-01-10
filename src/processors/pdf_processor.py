"""
PDF Processor for Bluetooth Specifications

Extracts text, detects structure, and creates chunks for embedding.
"""

import fitz  # PyMuPDF
import json
import re
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
from tqdm import tqdm


class PDFProcessor:
    """Process PDF specifications into chunks for RAG"""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize PDF processor
        
        Args:
            chunk_size: Target size for text chunks (characters)
            chunk_overlap: Overlap between chunks (characters)
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def extract_text_from_pdf(self, pdf_path: Path) -> tuple[List[Dict], Dict]:
        """
        Extract text from PDF with page metadata
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Tuple of (pages list, metadata dict)
        """
        print(f"   📄 {pdf_path.name}")
        
        pages = []
        metadata = {}
        
        try:
            doc = fitz.open(pdf_path)
            
            # Extract metadata
            metadata = {
                'title': doc.metadata.get('title', ''),
                'author': doc.metadata.get('author', ''),
                'subject': doc.metadata.get('subject', ''),
                'creator': doc.metadata.get('creator', ''),
                'producer': doc.metadata.get('producer', ''),
                'creation_date': doc.metadata.get('creationDate', ''),
                'total_pages': len(doc)
            }
            
            for page_num in tqdm(range(len(doc)), desc=f"      Pages", leave=False, disable=len(doc) < 20):
                page = doc[page_num]
                text = page.get_text()
                
                pages.append({
                    'page_number': page_num + 1,
                    'text': text,
                    'char_count': len(text)
                })
            
            doc.close()
            
            total_chars = sum(p['char_count'] for p in pages)
            print(f"      ✓ {len(pages)} pages, {total_chars:,} chars")
            
            return pages, metadata
            
        except Exception as e:
            print(f"      ✗ Error: {str(e)[:60]}")
            return [], {}
    
    def detect_sections(self, text: str) -> List[Dict]:
        """
        Detect section headers in text
        
        Args:
            text: Full document text
            
        Returns:
            List of detected sections with positions
        """
        sections = []
        
        # Common patterns for section headers
        patterns = [
            r'^(\d+\.[\d\.]*)\s+(.+)$',  # Numbered: "1.2.3 Title"
            r'^([A-Z][A-Z\s]{3,})$',     # ALL CAPS: "INTRODUCTION"
            r'^(Chapter|Section|Appendix)\s+(\d+)',  # "Chapter 5"
        ]
        
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            line_stripped = line.strip()
            
            if not line_stripped or len(line_stripped) > 100:
                continue
            
            for pattern in patterns:
                match = re.match(pattern, line_stripped)
                if match:
                    sections.append({
                        'line_number': i,
                        'section_number': match.group(1),
                        'title': match.groups()[-1],
                        'position': text.find(line)
                    })
                    break
        
        return sections
    
    def create_chunks(self, pages: List[Dict], spec_metadata: Dict) -> List[Dict]:
        """
        Create overlapping chunks from pages
        
        Args:
            pages: List of page dicts with text
            spec_metadata: Metadata about the specification
            
        Returns:
            List of chunks with metadata
        """
        print(f"   ✂️  Chunking (size={self.chunk_size}, overlap={self.chunk_overlap})")
        
        chunks = []
        
        # Combine all pages
        full_text = ""
        page_boundaries = []
        
        for page in pages:
            page_boundaries.append(len(full_text))
            full_text += page['text'] + "\n\n"
        
        # Detect sections
        sections = self.detect_sections(full_text)
        
        # Create chunks
        start = 0
        chunk_id = 0
        
        while start < len(full_text):
            end = start + self.chunk_size
            
            # Try to end at sentence boundary
            if end < len(full_text):
                sentence_end = full_text.rfind('. ', start, end + 100)
                if sentence_end > start:
                    end = sentence_end + 1
            
            chunk_text = full_text[start:end].strip()
            
            if not chunk_text:
                # Skip empty chunks but ensure we advance
                start = end
                if start >= len(full_text):
                    break
                continue
            
            # Determine page number
            page_num = 1
            for i, boundary in enumerate(page_boundaries):
                if start >= boundary:
                    page_num = i + 1
            
            # Find current section
            current_section = None
            for section in sections:
                if section['position'] <= start:
                    current_section = section
            
            chunk = {
                'chunk_id': chunk_id,
                'content': chunk_text,
                'char_count': len(chunk_text),
                'start_pos': start,
                'end_pos': end,
                'page_number': page_num,
                'spec_name': spec_metadata.get('name'),
                'spec_version': spec_metadata.get('version'),
                'section_number': current_section['section_number'] if current_section else None,
                'section_title': current_section['title'] if current_section else None
            }
            
            chunks.append(chunk)
            chunk_id += 1
            
            # Next chunk with overlap - ensure we always advance
            next_start = end - self.chunk_overlap
            if next_start <= start:
                # Prevent infinite loop if overlap is >= chunk_size
                next_start = start + 1
            start = next_start
        
        print(f"      ✓ {len(chunks)} chunks created")
        
        return chunks
    
    def process_pdf(self, pdf_path: Path, spec_metadata: Dict) -> Optional[Dict]:
        """
        Complete processing pipeline for a PDF
        
        Args:
            pdf_path: Path to PDF file
            spec_metadata: Specification metadata
            
        Returns:
            Dict with chunks and metadata, or None if failed
        """
        # Extract text
        pages, pdf_metadata = self.extract_text_from_pdf(pdf_path)
        
        if not pages:
            return None
        
        # Create chunks
        chunks = self.create_chunks(pages, spec_metadata)
        
        # Combine metadata
        combined_metadata = {
            **spec_metadata,
            **pdf_metadata,
            'processed_at': datetime.now().isoformat()
        }
        
        return {
            'metadata': combined_metadata,
            'chunks': chunks,
            'stats': {
                'total_pages': len(pages),
                'total_chunks': len(chunks),
                'total_characters': sum(p['char_count'] for p in pages)
            }
        }
    
    def process_all_pdfs(
        self,
        pdf_dir: Path,
        specs_metadata: List[Dict],
        output_dir: Path
    ) -> Dict:
        """
        Process all PDFs in a directory
        
        Args:
            pdf_dir: Directory containing PDFs
            specs_metadata: List of spec metadata dicts
            output_dir: Where to save processed results
            
        Returns:
            Summary statistics
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        
        pdf_files = list(pdf_dir.glob("*.pdf"))
        print(f"📁 Found {len(pdf_files)} PDFs\n")
        
        if not pdf_files:
            print("   No PDFs to process")
            return {}
        
        processed_results = []
        
        for pdf_path in tqdm(pdf_files, desc="Processing PDFs"):
            # Match metadata by filename
            spec_meta = self._find_matching_metadata(pdf_path, specs_metadata)
            
            if not spec_meta:
                print(f"\n⚠️  No metadata for {pdf_path.name}, using defaults")
                spec_meta = {
                    'name': pdf_path.stem.replace('_', ' '),
                    'version': 'unknown',
                    'type': 'unknown',
                    'status': 'unknown'
                }
            
            # Process PDF
            print(f"\n{len(processed_results) + 1}. {spec_meta['name']}")
            result = self.process_pdf(pdf_path, spec_meta)
            
            if result:
                # Save individual result
                output_file = output_dir / f"{pdf_path.stem}_chunks.json"
                with open(output_file, 'w') as f:
                    json.dump(result, f, indent=2)
                
                print(f"      💾 Saved: {output_file.name}")
                
                processed_results.append({
                    'spec_name': spec_meta['name'],
                    'spec_version': spec_meta['version'],
                    'pdf_file': str(pdf_path),
                    'output_file': str(output_file),
                    'stats': result['stats']
                })
        
        # Save summary
        summary = {
            'processed_count': len(processed_results),
            'processing_date': datetime.now().isoformat(),
            'specs': processed_results,
            'totals': {
                'total_pages': sum(r['stats']['total_pages'] for r in processed_results),
                'total_chunks': sum(r['stats']['total_chunks'] for r in processed_results),
                'total_characters': sum(r['stats']['total_characters'] for r in processed_results)
            }
        }
        
        summary_file = output_dir / "processing_summary.json"
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)
        
        print("\n" + "=" * 60)
        print("📊 Summary")
        print("=" * 60)
        print(f"PDFs processed: {summary['processed_count']}")
        print(f"Total pages: {summary['totals']['total_pages']}")
        print(f"Total chunks: {summary['totals']['total_chunks']}")
        print(f"Total characters: {summary['totals']['total_characters']:,}")
        print(f"\n📁 Results: {output_dir}")
        
        return summary
    
    def _find_matching_metadata(self, pdf_path: Path, specs_metadata: List[Dict]) -> Optional[Dict]:
        """Find metadata matching a PDF filename"""
        # Try exact match with version
        for spec in specs_metadata:
            expected = f"{spec['name'].replace('/', '_').replace(' ', '_')}_v{spec['version'].replace('/', '_').replace(' ', '_')}.pdf"
            if pdf_path.name == expected:
                return spec
        
        # Try match without version
        for spec in specs_metadata:
            expected = f"{spec['name'].replace('/', '_').replace(' ', '_').replace('.', '-')}.pdf"
            if pdf_path.name == expected:
                return spec
        
        return None
