#!/bin/bash
# Complete HTML extraction and indexing workflow for Bluetooth specifications

set -e  # Exit on error

echo "========================================="
echo "Bluetooth HTML Extraction & RAG Pipeline"
echo "========================================="
echo ""

# Step 1: Discover HTML URLs (if not already done)
if [ ! -f "data/cache/html_urls.json" ]; then
    echo "Step 1: Discovering HTML URLs from bluetooth.com..."
    python scripts/discover_html_urls.py --delay 1.0
    echo ""
else
    echo "Step 1: HTML URLs already discovered ✓"
    echo ""
fi

# Step 2: Download HTML specifications
echo "Step 2: Downloading HTML specifications..."
echo "⚠️  This respects rate limiting (2.5s delays)"
python scripts/download_html_specs.py --delay 2.5 "$@"
echo ""

# Step 3: Process HTML into chunks
echo "Step 3: Processing HTML into semantic chunks..."
python scripts/process_html.py
echo ""

# Step 4: Load into ChromaDB vector store
echo "Step 4: Loading chunks into ChromaDB..."
python scripts/load_vectorstore.py --input-dir data/processed_html_enhanced
echo ""

echo "========================================="
echo "✅ Complete! Your RAG index is ready."
echo "========================================="
echo ""
echo "Summary:"
echo "  - HTML URLs discovered: $(cat data/cache/html_urls.json | grep html_url | wc -l | tr -d ' ')"
echo "  - HTML files: $(ls data/html/*.html 2>/dev/null | wc -l | tr -d ' ')"
echo "  - Processed chunks: $(ls data/processed_html_enhanced/*.json 2>/dev/null | wc -l | tr -d ' ')"
echo ""
echo "Start the API server: python api/server.py"
echo "Start the frontend: cd frontend && npm run dev"
