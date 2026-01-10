"""
ChromaDB Integration for Bluetooth Specifications

Manages vector storage and retrieval for the RAG system.
"""

import chromadb
from chromadb.config import Settings
from pathlib import Path
from typing import List, Dict, Optional
import json
from tqdm import tqdm


class SpecVectorStore:
    """Manage specification chunks in ChromaDB"""
    
    def __init__(self, persist_directory: str = "data/chroma"):
        """
        Initialize ChromaDB client
        
        Args:
            persist_directory: Directory to persist the database
        """
        self.persist_dir = Path(persist_directory)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB with persistence
        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Create or get collection
        self.collection = self.client.get_or_create_collection(
            name="bluetooth_specs",
            metadata={"description": "Bluetooth specification chunks for RAG"}
        )
    
    def add_chunks(self, chunks: List[Dict], show_progress: bool = True, batch_size: int = 5000) -> int:
        """
        Add chunks to the vector store
        
        Args:
            chunks: List of chunk dicts with 'content', 'chunk_id', metadata
            show_progress: Show progress bar
            batch_size: Maximum batch size for ChromaDB (default: 5000)
            
        Returns:
            Number of chunks added
        """
        if not chunks:
            return 0
        
        total_added = 0
        
        # Process in batches to avoid ChromaDB limits
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            
            documents = []
            metadatas = []
            ids = []
            
            iterator = tqdm(batch, desc=f"  Batch {i//batch_size + 1}", leave=False) if show_progress else batch
            
            for chunk in iterator:
                # Extract content
                documents.append(chunk['content'])
                
                # Build metadata (filter out None values - ChromaDB doesn't accept them)
                metadata = {
                    'spec_name': chunk.get('spec_name') or '',
                    'spec_version': chunk.get('spec_version') or '',
                    'page_number': chunk.get('page_number') or 0,
                    'section_number': chunk.get('section_number') or '',
                    'section_title': chunk.get('section_title') or '',
                    'section': chunk.get('section') or '',
                    'html_url': chunk.get('html_url') or '',
                    'char_count': chunk.get('char_count') or 0,
                    'images': json.dumps(chunk.get('images', [])) if chunk.get('images') else '[]'
                }
                # Remove empty strings for cleaner metadata (but keep empty arrays for images)
                metadata = {k: v for k, v in metadata.items() if v not in ('', None) or k == 'images'}
                metadatas.append(metadata)
                
                # Create unique ID
                spec_name = chunk.get('spec_name', 'unknown').replace(' ', '_')
                chunk_id = chunk.get('chunk_id', total_added + len(documents) - 1)
                ids.append(f"{spec_name}_{chunk_id}")
            
            # Add batch to collection (ChromaDB handles embedding automatically)
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            
            total_added += len(batch)
        
        return total_added
    
    def query(
        self,
        query_text: str,
        n_results: int = 5,
        filter_spec: Optional[str] = None
    ) -> Dict:
        """
        Query the vector store
        
        Args:
            query_text: Query string
            n_results: Number of results to return
            filter_spec: Optional spec name to filter by
            
        Returns:
            Query results with documents, metadata, distances
        """
        where = None
        if filter_spec:
            where = {"spec_name": filter_spec}
        
        results = self.collection.query(
            query_texts=[query_text],
            n_results=n_results,
            where=where
        )
        
        return {
            'documents': results['documents'][0] if results['documents'] else [],
            'metadatas': results['metadatas'][0] if results['metadatas'] else [],
            'distances': results['distances'][0] if results['distances'] else []
        }
    
    def get_stats(self) -> Dict:
        """Get statistics about the vector store"""
        count = self.collection.count()
        
        return {
            'total_chunks': count,
            'collection_name': self.collection.name,
            'persist_directory': str(self.persist_dir)
        }
    
    def load_processed_files(self, processed_dir: Path) -> int:
        """
        Load all processed chunk files into ChromaDB
        
        Args:
            processed_dir: Directory containing processed JSON files
            
        Returns:
            Total number of chunks added
        """
        json_files = list(processed_dir.glob("*_chunks.json"))
        
        if not json_files:
            print(f"No processed files found in {processed_dir}")
            return 0
        
        total_chunks = 0
        
        print(f"📥 Loading {len(json_files)} processed files into ChromaDB...")
        
        for json_file in tqdm(json_files, desc="Loading files"):
            with open(json_file) as f:
                data = json.load(f)
            
            if 'chunks' in data:
                chunks_added = self.add_chunks(data['chunks'], show_progress=False)
                total_chunks += chunks_added
        
        print(f"✓ Loaded {total_chunks} chunks from {len(json_files)} files")
        
        return total_chunks
    
    def reset(self):
        """Delete all data and reset the collection"""
        self.client.delete_collection("bluetooth_specs")
        self.collection = self.client.get_or_create_collection(
            name="bluetooth_specs",
            metadata={"description": "Bluetooth specification chunks for RAG"}
        )
