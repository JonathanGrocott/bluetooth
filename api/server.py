#!/usr/bin/env python3
"""
FastAPI server for Bluetooth RAG

Provides endpoints to query the vector store and get AI responses.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
import os
import json
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

from src.utils import SpecVectorStore

# Load environment variables from .env file
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

app = FastAPI(title="Bluetooth RAG API")

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files from React build (for production)
frontend_dist = Path(__file__).parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/assets", StaticFiles(directory=frontend_dist / "assets"), name="assets")


# Initialize
vector_store = SpecVectorStore(persist_directory="data/chroma")

# Initialize OpenAI client
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    print("❌ Error: OPENAI_API_KEY not found in environment")
    print("   Please set it in the .env file")
    raise ValueError("OPENAI_API_KEY is required")

openai_client = OpenAI(api_key=api_key)


class QueryRequest(BaseModel):
    query: str
    n_results: Optional[int] = 15
    model: Optional[str] = "gpt-4o-mini"


class QueryResponse(BaseModel):
    answer: str
    sources: List[dict]
    images: List[dict]
    query: str


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "ok", "service": "Bluetooth RAG API"}


@app.get("/stats")
def get_stats():
    """Get vector store statistics"""
    stats = vector_store.get_stats()
    return stats


@app.post("/query", response_model=QueryResponse)
async def query_rag(request: QueryRequest):
    """
    Query the RAG system
    
    1. Retrieve relevant chunks from ChromaDB
    2. Build context from chunks
    3. Send to OpenAI with prompt
    4. Return answer with sources
    """
    try:
        # Retrieve relevant chunks
        results = vector_store.query(request.query, n_results=request.n_results)
        
        if not results['documents']:
            raise HTTPException(status_code=404, detail="No relevant documents found")
        
        # Build context from retrieved chunks
        context_parts = []
        sources = []
        images_with_distance = []  # Track images with their chunk's distance for sorting
        
        for doc, meta, dist in zip(
            results['documents'],
            results['metadatas'],
            results['distances']
        ):
            # Use section info for context instead of page
            context_ref = meta.get('section', 'Section')
            context_parts.append(f"[{meta.get('spec_name')} - {context_ref}]\n{doc}\n")
            sources.append({
                'spec_name': meta.get('spec_name'),
                'html_url': meta.get('html_url'),
                'section': meta.get('section'),
                'distance': float(dist),
                'content': doc[:200] + "..." if len(doc) > 200 else doc
            })
            
            # Collect images from chunks (images are JSON-encoded in metadata)
            if meta.get('images'):
                try:
                    chunk_images = json.loads(meta['images']) if isinstance(meta['images'], str) else meta['images']
                    for img in chunk_images:
                        # Avoid duplicate images by URL
                        if not any(existing['url'] == img['url'] for existing in images_with_distance):
                            images_with_distance.append({
                                'url': img['url'],
                                'alt': img.get('alt', ''),
                                'caption': img.get('caption', ''),
                                'figure_number': img.get('figure_number'),
                                'spec_name': meta.get('spec_name'),
                                'section': meta.get('section'),
                                'distance': float(dist)  # Track relevance
                            })
                except (json.JSONDecodeError, TypeError):
                    pass  # Skip malformed image data
        
        # Sort images by chunk distance (most relevant first) and limit to 30
        images_with_distance.sort(key=lambda x: x['distance'])
        images = [{k: v for k, v in img.items() if k != 'distance'} 
                  for img in images_with_distance[:30]]
        
        context = "\n---\n".join(context_parts)
        
        # Enhance prompt to mention images if available
        image_context = ""
        if images:
            image_context = "\n\nRelevant diagrams and figures:\n"
            for img in images[:5]:  # Limit to 5 most relevant
                caption = img.get('caption') or img.get('alt') or 'Diagram'
                if img.get('figure_number'):
                    image_context += f"- Figure {img['figure_number']}: {caption}\n"
                else:
                    image_context += f"- {caption}\n"
            image_context += "\nMention these diagrams in your answer when relevant.\n"
        
        # Build prompt
        prompt = f"""You are a Bluetooth specification expert. Answer the question based on the provided context from official Bluetooth specifications.

Context from Bluetooth specifications:
{context}{image_context}

Question: {request.query}

Instructions:
- Answer based on the provided context
- Be specific and technical when appropriate
- If the context doesn't contain enough information, say so
- Cite which specification and section when possible
- Mention relevant diagrams/figures when they help explain the answer

Answer:"""
        
        # Query OpenAI
        response = openai_client.chat.completions.create(
            model=request.model,
            messages=[
                {"role": "system", "content": "You are a helpful Bluetooth specification expert."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1000
        )
        
        answer = response.choices[0].message.content
        
        return QueryResponse(
            answer=answer,
            sources=sources,
            images=images,
            query=request.query
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    """Serve React frontend for all non-API routes."""
    frontend_dist = Path(__file__).parent.parent / "frontend" / "dist"
    
    # Check if frontend build exists
    if not frontend_dist.exists():
        return {"message": "Frontend not built. Run 'cd frontend && npm run build'"}
    
    # Serve index.html for all routes (SPA routing)
    index_file = frontend_dist / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    
    raise HTTPException(status_code=404, detail="Frontend not found")


if __name__ == "__main__":
    import uvicorn
    
    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  Warning: OPENAI_API_KEY not set")
        print("   Set it with: export OPENAI_API_KEY='your-key'")
    
    # Get port from environment (for Cloud Run compatibility)
    port = int(os.getenv("PORT", 8000))
    
    print("Starting Bluetooth RAG API server...")
    print(f"API docs: http://localhost:{port}/docs")
    
    uvicorn.run(app, host="0.0.0.0", port=port)
