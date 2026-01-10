#!/bin/bash
# Full pipeline: Download → Process → Load into ChromaDB

set -e  # Exit on error

echo "🔵 Bluetooth RAG - Full Pipeline"
echo "================================"
echo ""

# Step 1: Download (if not already running)
if pgrep -f "download_specs.py" > /dev/null; then
    echo "1️⃣  Download already running, waiting for completion..."
else
    echo "1️⃣  Starting download..."
    python3 scripts/download_specs.py
fi

# Wait for download to complete
while pgrep -f "download_specs.py" > /dev/null; do
    python3 scripts/show_progress.py
    echo ""
    echo "   Waiting for download to complete..."
    sleep 10
done

echo ""
echo "✅ Download complete!"
echo ""

# Step 2: Process PDFs
echo "2️⃣  Processing PDFs into chunks..."
python3 scripts/process_pdfs.py

echo ""
echo "✅ Processing complete!"
echo ""

# Step 3: Reset and load ChromaDB
echo "3️⃣  Loading chunks into ChromaDB..."
python3 -c "
from src.utils import SpecVectorStore
vs = SpecVectorStore()
print('   Resetting existing database...')
vs.reset()
print('   ✓ Database reset')
"

python3 scripts/load_vectorstore.py

echo ""
echo "================================"
echo "✅ Pipeline Complete!"
echo "================================"
echo ""

# Final stats
python3 scripts/show_progress.py

echo ""
echo "Ready to run:"
echo "  Terminal 1: python3 api/server.py"
echo "  Terminal 2: cd frontend && npm run dev"
